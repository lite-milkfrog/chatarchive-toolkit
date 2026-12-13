[CmdletBinding()]
param([string]$Payload=(Join-Path $PSScriptRoot 'ChatArchive-Offline-Windows-v1.4.0.zip'),[string]$InstallRoot,[switch]$NoShortcut,[switch]$Launch)
$ErrorActionPreference='Stop'
$manifest=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'offline-manifest.json') -Raw | ConvertFrom-Json
if(-not(Test-Path -LiteralPath $Payload)){throw 'Offline payload missing. Obtain the full release or select the original v1.4.0 ZIP with -Payload.'}
$actual=(Get-FileHash -LiteralPath $Payload -Algorithm SHA256).Hash.ToLowerInvariant()
if($actual -ne $manifest.sha256){throw 'Payload SHA256 mismatch; aborting without changes.'}
if(-not $InstallRoot){
 if(Test-Path 'D:\'){$InstallRoot='D:\Apps\ChatArchiveOffline'}
 elseif($env:LOCALAPPDATA){$InstallRoot=Join-Path $env:LOCALAPPDATA 'Programs\ChatArchiveOffline'}
 else{throw 'Specify -InstallRoot'}
}
if((Test-Path -LiteralPath $InstallRoot) -and (Get-ChildItem -LiteralPath $InstallRoot -Force | Select-Object -First 1)){
 throw 'Destination contains files; existing installation preserved. Select an empty directory.'
}
$stage=Join-Path ([IO.Path]::GetTempPath()) ('chatarchive-offline-'+[Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $stage|Out-Null
try{
 Expand-Archive -LiteralPath $Payload -DestinationPath $stage
 $installer=Join-Path $stage 'ChatArchive\app\install.ps1'
 if(-not(Test-Path -LiteralPath $installer)){throw 'Legacy installer missing'}
 & $installer -InstallRoot $InstallRoot -NoShortcut:$NoShortcut -NoLaunch:(-not $Launch)
 if(-not(Test-Path -LiteralPath (Join-Path $InstallRoot 'bin\ChatArchive-MCP.exe'))){throw 'Install verification failed'}
 Write-Host 'OFFLINE_BASE_INSTALLED. Existing accounts and archives untouched.'
}finally{if(Test-Path -LiteralPath $stage){Remove-Item -LiteralPath $stage -Recurse -Force}}
