<#
  Build the studio image on this laptop (linux/amd64, for EC2) and push it to a PRIVATE Docker Hub repo.

      .\scripts\build-push.ps1 -User yourhubname -Tag 2026-12-14

  Needs Docker Desktop and `docker login` (Docker Hub). Before building it checks that .env and other secrets are not in
  the build context. Add -NoPush to build only. On EC2: set EXPOSIT_IMAGE=<user>/exposit-studio:<tag>, see docs/DOCKER.md.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$User,
    [Parameter(Mandatory = $true)][string]$Tag,
    [switch]$NoPush
)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
if ($User -notmatch '^[a-z0-9_-]+$') { throw "Docker Hub user names are lower case letters, digits, - and _ ." }
if ($Tag -notmatch '^[A-Za-z0-9_.-]+$') { throw "Bad tag '$Tag'." }

# 1. secrets must not be in the build context: .dockerignore has to exclude them
if (-not (Test-Path .dockerignore)) { throw ".dockerignore is missing: the whole folder, including .env, would be sent to Docker." }
$ignore = Get-Content .dockerignore | ForEach-Object { $_.Trim() }
foreach ($need in '.env', '.env.*', '.git', '.venv/', '.venv-tts/') {
    if ($ignore -notcontains $need) { throw ".dockerignore does not list '$need'. Fix it before building." }
}
# Ask Docker itself what the context contains (a tiny build that lists files), so the check is real, not just a read of the file.
$probe = New-TemporaryFile
try {
    "FROM busybox`nCOPY . /ctx`nRUN find /ctx -maxdepth 3 -name '.env*' -o -maxdepth 3 -name '*.pem' -o -maxdepth 3 -name 'id_rsa*' | tee /found.txt`n" | Set-Content -Encoding ascii $probe
    $out = docker build --no-cache --progress=plain -f $probe . 2>&1 | Out-String
    if ($LASTEXITCODE -ne 0) { throw "The context check build failed:`n$out" }
    $bad = ($out -split "`n") | Where-Object { $_ -match '/ctx/(\.env|.*\.pem|.*id_rsa)' }
    if ($bad) { throw "Secrets would be sent in the build context:`n$($bad -join "`n")" }
} finally { Remove-Item $probe -Force -ErrorAction SilentlyContinue }
Write-Host "Context check passed: no .env, key or pem file in the build context." -ForegroundColor Green

# 2. build for EC2 (x86-64) and push
$image = "$User/exposit-studio:$Tag"
docker build --platform linux/amd64 -t $image .
if ($LASTEXITCODE -ne 0) { throw "docker build failed." }
if ($NoPush) { Write-Host "Built $image (not pushed)."; exit 0 }
docker push $image
if ($LASTEXITCODE -ne 0) { throw "docker push failed. Run 'docker login' first; the repo must exist as PRIVATE on hub.docker.com." }
Write-Host "`nPushed $image. On EC2:  export EXPOSIT_IMAGE=$image  then  bash scripts/ec2-run.sh" -ForegroundColor Green
