[CmdletBinding()]
param([string]$InstallRoot='', [switch]$NoShortcut, [switch]$NoLaunch,
      [string]$ShortcutDirectory='')
$ErrorActionPreference='Stop'
$source=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
if (-not [Environment]::Is64BitOperatingSystem) { throw 'Windows x64 required' }
if (-not [Runtime.InteropServices.RuntimeInformation]::IsOSPlatform(
     [Runtime.InteropServices.OSPlatform]::Windows)) { throw 'Windows is required' }
if (-not $InstallRoot) {
  $InstallRoot=if(Test-Path 'D:\'){'D:\Apps\ChatArchiveOffline'}else{Join-Path $env:LOCALAPPDATA 'Programs\ChatArchiveOffline'}
}
$InstallRoot=[IO.Path]::GetFullPath($InstallRoot)
Write-Host ('ChatArchive offline setup -> '+$InstallRoot)
$exe=Join-Path $source 'bin\ChatArchive-MCP.exe'
foreach($name in @('vendor\qq\QQChatExporter-Installer-v6.4.3.exe',
                  'vendor\qq\NapCat-Framework-QCE-v6.4.3.zip',
                  'vendor\qq\NapCat-QCE-Windows-x64-v6.4.3.zip',
                  'vendor\wechat\Weport\Weport.exe',
                  'vendor\wechat\WeFlowCLI\weflow.exe',
                  'app\launch.ps1','app\setup-qq.ps1','app\pick-folder.ps1',
                  'ui\index.html','ui\theme.css','ui\theme-init.js',
                  'README.md','AGENTS.md')){
  if(-not(Test-Path -LiteralPath (Join-Path $source $name))){ throw ('Incomplete offline bundle: '+$name) }
}
if(-not (Test-Path $exe)){throw 'Missing packaged MCP executable'}
$exists=Test-Path -LiteralPath $InstallRoot
if($exists -and $source.TrimEnd('\') -ine $InstallRoot.TrimEnd('\')){
  # Never copy over an existing installation with local private archives.
  if((Get-ChildItem -LiteralPath $InstallRoot -Force -ErrorAction SilentlyContinue|Select-Object -First 1)){
    throw ('Destination already contains files. Existing data untouched: '+$InstallRoot)
  }
}
if($source.TrimEnd('\') -ine $InstallRoot.TrimEnd('\')){
  New-Item -ItemType Directory -Force -Path $InstallRoot | Out-Null
  foreach($name in @('vendor','bin','app','mcp','ui','licenses')){
    Copy-Item -LiteralPath (Join-Path $source $name) -Destination $InstallRoot -Recurse -Force
  }
  foreach($name in @('README.md','AGENTS.md','Install-ChatArchive.cmd','ChatArchive.cmd',
                     'vendor-SHA256.json')){
    Copy-Item -LiteralPath (Join-Path $source $name) -Destination $InstallRoot -Force
  }
}
foreach($sub in @('exports\QQ\current','exports\WeChat','agent','tools')){
  New-Item -Path (Join-Path $InstallRoot $sub) -ItemType Directory -Force | Out-Null
}
foreach($name in @('exports\QQ\current\friends.json','exports\QQ\current\groups.json',
                   'exports\WeChat\export_index.json')){
  $p=Join-Path $InstallRoot $name
  if(-not(Test-Path -LiteralPath $p)){[IO.File]::WriteAllText($p,'[]',[Text.UTF8Encoding]::new($false))}
}
& (Join-Path $InstallRoot 'app\agent-config.ps1') -Root $InstallRoot
if($LASTEXITCODE -and $LASTEXITCODE -ne 0){throw 'Agent configuration generation failed'}
$target=Join-Path $InstallRoot 'ChatArchive.cmd'
if(-not $NoShortcut){
  $desktop=if($ShortcutDirectory){$ShortcutDirectory}else{[Environment]::GetFolderPath('DesktopDirectory')}
  if(-not(Test-Path $desktop)){throw 'Desktop directory unavailable'}
  & (Join-Path $InstallRoot 'app\create-shortcut.ps1') -Root $InstallRoot -ShortcutDirectory $desktop
  if(-not $?){throw 'Desktop shortcut creation failed'}
  Write-Host 'INSTALL_OK SHORTCUT_CONFIGURED'
}else{Write-Host 'INSTALL_OK SHORTCUT_SKIPPED_FOR_TEST'}
Write-Host 'No GitHub download, Python install or chat data upload was performed.'
if(-not $NoLaunch){Start-Process -FilePath $target -WorkingDirectory $InstallRoot}

