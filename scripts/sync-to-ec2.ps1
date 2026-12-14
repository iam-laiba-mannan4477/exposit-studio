<# Copy .env to the EC2 instance with scp (never through git).
   .\scripts\sync-to-ec2.ps1 -Ip 1.2.3.4 -Key C:\keys\exposit.pem [-RemoteDir /home/ubuntu/exposit-studio] #>
[CmdletBinding()]
param([Parameter(Mandatory = $true)][string]$Ip, [Parameter(Mandatory = $true)][string]$Key,
      [string]$User = 'ubuntu', [string]$RemoteDir = '/home/ubuntu/exposit-studio')
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
if (-not (Test-Path .env)) { throw ".env not found here." }
scp -i $Key -o StrictHostKeyChecking=accept-new .env "${User}@${Ip}:${RemoteDir}/.env"
if ($LASTEXITCODE -ne 0) { throw "scp failed (is the repo cloned at $RemoteDir on the instance?)." }
ssh -i $Key "${User}@${Ip}" "chmod 600 ${RemoteDir}/.env"
Write-Host ".env copied to ${Ip}:${RemoteDir}/.env" -ForegroundColor Green
