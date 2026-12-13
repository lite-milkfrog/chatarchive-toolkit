param(
 [ValidateSet('Scan','Configure','Start','Doctor','InstallAdapter')][string]$Action='Scan',
 [string]$Root,
 [string]$WeportRoot,
 [string]$LegacyRoot
)
$ErrorActionPreference='Stop'
$Here=$PSScriptRoot
function First-Existing([string[]]$Candidates) {
 foreach($p in $Candidates){if($p -and (Test-Path -LiteralPath $p)){return (Resolve-Path -LiteralPath $p).Path}}
 return $null
}
function Find-Child($base,$rel) { if($base){$p=Join-Path $base $rel;if(Test-Path -LiteralPath $p){return $p}};return $null }
function Test-Port([int]$Port){
 $c=New-Object System.Net.Sockets.TcpClient
 try{$a=$c.BeginConnect('127.0.0.1',$Port,$null,$null);if(-not $a.AsyncWaitHandle.WaitOne(350)){return $false};$c.EndConnect($a);return $true}catch{return $false}finally{$c.Close()}
}
$driveRoots=@(Get-PSDrive -PSProvider FileSystem | ForEach-Object {$_.Root})
$roots=@($Root,$env:CHATARCHIVE_HOME)
foreach($d in $driveRoots){$roots+=Join-Path $d 'Apps\ChatArchive'}
if($env:LOCALAPPDATA){$roots+=Join-Path $env:LOCALAPPDATA 'Programs\ChatArchive'}
$homePath=First-Existing $roots
$legacy=@($LegacyRoot)
foreach($d in $driveRoots){$legacy+=Join-Path $d 'Apps\ChatArchiveOffline'}
if($env:LOCALAPPDATA){$legacy+=Join-Path $env:LOCALAPPDATA 'Programs\ChatArchiveOffline'}
$old=First-Existing $legacy
$wp=@($WeportRoot)
$runningWeport=@(Get-Process -Name Weport,WeFlow -ErrorAction SilentlyContinue | ForEach-Object {if($_.Path){Split-Path $_.Path}} | Select-Object -Unique)
$wp+=$runningWeport
if($old){$wp+=Join-Path $old 'vendor\wechat\Weport'}
if($homePath){$wp+=Join-Path $homePath 'WeChat\Weport'}
foreach($d in $driveRoots){$wp+=Join-Path $d 'Apps\Weport';$wp+=Join-Path $d 'AppsChatArchiveWeChatWeport'}
if($env:LOCALAPPDATA){$wp+=Join-Path $env:LOCALAPPDATA 'Programs\Weport'}
$weportInstalls=@($wp | Where-Object {$_ -and (Test-Path -LiteralPath (Join-Path $_ 'Weport.exe'))} | Select-Object -Unique)
$wpHome=$weportInstalls | Select-Object -First 1
$napcatDesktop=@(Get-Process -Name NapCatQQ-Desktop -ErrorAction SilentlyContinue | ForEach-Object {if($_.Path){$_.Path}} | Select-Object -Unique)
foreach($d in $driveRoots){$np=Join-Path $d 'AgentData\Applications\NapCatQQ-Desktop\program\PFiles\NapCatQQ Desktop\NapCatQQ-Desktop.exe';if(Test-Path -LiteralPath $np){$napcatDesktop+= $np}}
$napcatDesktop=@($napcatDesktop | Select-Object -Unique)
$cli=$null
foreach($b in @($homePath,$old)){
 if($b){foreach($rel in @('WeChat\WeFlowCLI','vendor\wechat\WeFlowCLI','tools\WeFlowCLI')){
  $p=Find-Child $b $rel
  if($p){$cli=Get-ChildItem -LiteralPath $p -Filter weflow.exe -File -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty FullName;if($cli){break}}
 }}
 if($cli){break}
}
$ports=[ordered]@{chatarchive=(Test-Port 8988);qce=(Test-Port 40653);weport=(Test-Port 5032);wac=(Test-Port 9330);legacy_dashboard=(Test-Port 43872)}
$entries=[ordered]@{
 native_mcp=Find-Child $homePath 'mcp\run_service.py'
 native_python=Find-Child $homePath 'mcp\.venv\Scripts\python.exe'
 qq_exporter=Find-Child $homePath '07-QQ-Exporter.cmd'
 qce_runtime=Find-Child $homePath 'QQ\NewNapCat\Runtime'
 qq_archive=Find-Child $homePath '06-QQ-Archive.cmd'
 wechat_archive=Find-Child $homePath '05-WeChat-Archive.cmd'
 weport_exe=Find-Child $wpHome 'Weport.exe'
 weport_bridge=Find-Child $wpHome 'resources\mcp\mcp-stdio-bridge.cjs'
 weflow_cli=$cli
 legacy_dashboard=Find-Child $old 'ChatArchive.cmd'
 legacy_installer=Find-Child $old 'Install-ChatArchive.cmd'
 legacy_mcp=Find-Child $old 'bin\ChatArchive-MCP.exe'
 portable_python=Find-Child $Here '.venv\Scripts\python.exe'
}
$report=[ordered]@{schema=1;root=$homePath;legacy_root=$old;weport_root=$wpHome;weport_installations=$weportInstalls;napcat_desktop_installations=$napcatDesktop;entries=$entries;ports=$ports;warning='Ports are not evidence of account authorization or current message availability.'}
function Show-Report { $report | ConvertTo-Json -Depth 5 }
function Open-Entry($p){if(-not $p){throw 'Entry not found. See UPSTREAM.md; run Scan again.'};Start-Process -FilePath $p -WorkingDirectory (Split-Path $p)}
switch($Action){
 'Scan' { Show-Report;break }
 'Doctor' { Show-Report; if(Get-Command Get-NetTCPConnection -ErrorAction SilentlyContinue){Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue | Where-Object LocalPort -in 8988,40653,5032,9330,43872 | Select-Object LocalAddress,LocalPort | Format-Table -AutoSize | Out-Host};Write-Host 'Next: native MCP tool enumeration; authorized bounded read only if requested.';break }
 'Configure' {
  $runtime=Join-Path $Here 'runtime';New-Item -ItemType Directory -Path $runtime -Force|Out-Null
  $report | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $runtime 'scan.json') -Encoding UTF8
  $m=[ordered]@{chatarchive=[ordered]@{type='http';url='http://127.0.0.1:8988/mcp'}}
  if($entries.portable_python -and ($homePath -or $old)){
   $dataRoot=if($homePath){$homePath}else{$old}
   $m.chatarchive_portable=[ordered]@{command=$entries.portable_python;args=@((Join-Path $Here 'server.py'),'--stdio');env=@{CHATARCHIVE_HOME=$dataRoot;CHATARCHIVE_WEFLOW_EXE=$cli}}
  }elseif($entries.legacy_mcp){$m.chatarchive_offline=[ordered]@{command=$entries.legacy_mcp;args=@('--stdio');env=@{CHATARCHIVE_HOME=$old}}}
  if($entries.weport_bridge){$m.weport=[ordered]@{command='node';args=@($entries.weport_bridge,'--port','5032','--token','REPLACE_LOCALLY_WITH_APP_AUTHORIZED_TOKEN')}}
  @{mcpServers=$m}|ConvertTo-Json -Depth 7|Set-Content -LiteralPath (Join-Path $runtime 'mcp-config.example.json') -Encoding UTF8
  Write-Host 'Generated runtime templates only. Merge selectively; no actual client config changed.';Show-Report;break
 }
 'InstallAdapter' {
  $python=Get-Command python -ErrorAction SilentlyContinue
  if(-not $python){throw 'Install Python 3.10+ from its official source first.'}
  & $python.Source -m venv (Join-Path $Here '.venv');if($LASTEXITCODE){throw 'venv failed'}
  $p=Join-Path $Here '.venv\Scripts\python.exe'
  & $p -m pip install -r (Join-Path $Here 'requirements.txt');if($LASTEXITCODE){throw 'dependency install failed'}
  Write-Host 'Portable adapter dependencies installed. Existing installations unchanged.';break
 }
 'Start' {
  Show-Report
  Write-Host '1 Existing ChatArchive MCP; 2 QQ QCE; 3 Weport GUI; 4 WeFlow CLI help; 5 QQ archive; 6 WeChat archive; 7 Legacy dashboard; 8 Portable MCP; 9 NapCatQQ Desktop; 0 Exit'
  $choice=Read-Host 'Choose one authorized action'
  switch($choice){
   '1' {if(Test-Port 8988){Write-Host 'Already listening; unchanged.'}elseif($entries.native_python -and $entries.native_mcp){Start-Process -FilePath $entries.native_python -ArgumentList ('"'+$entries.native_mcp+'"') -WorkingDirectory (Split-Path $entries.native_mcp)}else{throw 'Native MCP not installed; use option 8 after InstallAdapter.'}}
   '2' {if(Test-Port 40653){Start-Process 'http://127.0.0.1:40653/qce'}else{Open-Entry $entries.qq_exporter}}
   '3' {Open-Entry $entries.weport_exe}
   '4' {if(-not $entries.weflow_cli){throw 'WeFlow CLI missing'};& $entries.weflow_cli --help}
   '5' {Open-Entry $entries.qq_archive}
   '6' {Open-Entry $entries.wechat_archive}
   '7' {Open-Entry $entries.legacy_dashboard}
   '8' {
    if(Test-Port 8988){Write-Host 'Port 8988 already in use; refusing duplicate instance.';break}
    if(-not $entries.portable_python){throw 'Run InstallAdapter.cmd first'}
    if(-not ($homePath -or $old)){throw 'Install the offline base or select an existing root.'}
    $env:CHATARCHIVE_HOME=if($homePath){$homePath}else{$old}
    if($cli){$env:CHATARCHIVE_WEFLOW_EXE=$cli}
    Start-Process -FilePath $entries.portable_python -ArgumentList ('"'+(Join-Path $Here 'server.py')+'"') -WorkingDirectory $Here
   }
   '9' {if(Get-Process -Name NapCatQQ-Desktop -ErrorAction SilentlyContinue){Write-Host 'NapCatQQ Desktop is already running; unchanged.'}else{Open-Entry ($napcatDesktop|Select-Object -First 1)}}
   '0' {break}
   default {throw 'Invalid choice'}
  };break
 }
}
