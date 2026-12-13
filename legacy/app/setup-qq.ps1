[CmdletBinding()]
param([string]$Root='', [ValidateSet('Framework','Standalone')][string]$Mode='Framework')
$ErrorActionPreference='Stop'
if(-not $Root){$Root=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path}
$Root=[IO.Path]::GetFullPath($Root)
$file=if($Mode -eq 'Framework'){'NapCat-Framework-QCE-v6.4.3.zip'}else{'NapCat-QCE-Windows-x64-v6.4.3.zip'}
$zip=Join-Path $Root ('vendor\qq\'+$file)
$dest=Join-Path $Root ('tools\QQ-'+$Mode)
if(-not(Test-Path -LiteralPath $zip)){throw 'Offline QQ package missing.'}
if(Test-Path -LiteralPath $dest){
    if(@(Get-ChildItem -LiteralPath $dest -Force).Count -gt 0){
        Write-Host ('Using already-extracted QQ directory: '+$dest)
    }else{Expand-Archive -LiteralPath $zip -DestinationPath $dest}
}else{
    New-Item -Path $dest -ItemType Directory -Force | Out-Null
    Expand-Archive -LiteralPath $zip -DestinationPath $dest
}
$launcher=if($Mode -eq 'Framework'){
    Join-Path $dest 'napiLoader.bat'
}else{
    Join-Path $dest 'NapCat-QCE-Windows-x64\launcher-user.bat'
}
Write-Host ('QQ_BRIDGE_READY MODE='+$Mode+' PATH='+$dest)
if($Mode -eq 'Framework'){
    Write-Host 'For first setup: close QQ normally, then launch the Framework loader and sign in.'
}
if(Test-Path -LiteralPath $launcher){
    $proceed=Read-Host ('Start the QQ bridge now? [Y/N]')
    if($proceed -match '^[Yy]$'){
        Start-Process -FilePath cmd.exe -ArgumentList ('/k "'+$launcher+'"') -WorkingDirectory (Split-Path $launcher)
    }
}else{
    Write-Host ('Launcher not found. Open extraction folder to inspect: '+$dest)
}
Write-Host 'QCE web: http://127.0.0.1:40653/qce'
