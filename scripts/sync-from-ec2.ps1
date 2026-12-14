<# Pull finished exports and narration audio back from the instance.
   .\scripts\sync-from-ec2.ps1 -Ip 1.2.3.4 -Key C:\keys\exposit.pem [-Plan wtd-devops-long] #>
[CmdletBinding()]
param([Parameter(Mandatory = $true)][string]$Ip, [Parameter(Mandatory = $true)][string]$Key,
      [string]$User = 'ubuntu', [string]$RemoteDir = '/home/ubuntu/exposit-studio', [string]$Plan = '',
      [string]$RemoteData = '/mnt/exposit/data')
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
New-Item -ItemType Directory -Force -Path data/productions | Out-Null
# exports: data/productions/*/export (remote data lives on the extra volume)
scp -i $Key -r "${User}@${Ip}:${RemoteData}/productions/*/export" data/productions/ 2>$null
if ($Plan) {
    New-Item -ItemType Directory -Force -Path "docs/plans/$Plan" | Out-Null
    scp -i $Key -r "${User}@${Ip}:${RemoteDir}/docs/plans/$Plan/audio" "docs/plans/$Plan/"
} else {
    Write-Host "Add -Plan <name> to also copy docs/plans/<name>/audio."
}
Write-Host "Done." -ForegroundColor Green
