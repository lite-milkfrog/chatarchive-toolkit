[CmdletBinding()]
param([string]$Root='', [string]$ShortcutDirectory='')
$ErrorActionPreference='Stop'
if(-not $Root){$Root=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path}
$Root=[IO.Path]::GetFullPath($Root)
if(-not $ShortcutDirectory){
  $ShortcutDirectory=[Environment]::GetFolderPath('DesktopDirectory')
}
if(-not(Test-Path -LiteralPath $ShortcutDirectory)){
  throw 'Shortcut directory unavailable'
}
$launch=Join-Path $Root 'app\launch.ps1'
if(-not(Test-Path -LiteralPath $launch)){throw 'Missing ChatArchive launch script'}
$powershell=Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
$oldTarget=Join-Path $Root 'ChatArchive.cmd'
$shortcutPath=Join-Path $ShortcutDirectory 'ChatArchive.lnk'
$shell=New-Object -ComObject WScript.Shell
$arguments='-NoProfile -STA -WindowStyle Hidden -ExecutionPolicy Bypass -File "'+$launch+'" -Root "'+$Root+'"'
if(Test-Path -LiteralPath $shortcutPath){
  $existing=$shell.CreateShortcut($shortcutPath)
  $ownOldShortcut=($existing.TargetPath -ieq $oldTarget)
  $ownNewShortcut=($existing.TargetPath -ieq $powershell -and
                    [string]$existing.Arguments -like ('*'+$launch+'*'))
  if(-not ($ownOldShortcut -or $ownNewShortcut)){
    $shortcutPath=Join-Path $ShortcutDirectory 'ChatArchive Offline.lnk'
  }
}
$shortcut=$shell.CreateShortcut($shortcutPath)
$shortcut.TargetPath=$powershell
$shortcut.Arguments=$arguments
$shortcut.WorkingDirectory=$Root
$shortcut.Description='ChatArchive: QQ / WeChat / Agent'
$shortcut.IconLocation="$env:SystemRoot\System32\shell32.dll,14"
$shortcut.Save()
Write-Host ('SHORTCUT_OK '+$shortcutPath)
