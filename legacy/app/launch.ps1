[CmdletBinding()]
param([string]$Root='')
$ErrorActionPreference='Stop'
if(-not $Root){$Root=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path}
$exe=Join-Path $Root 'bin\ChatArchive-MCP.exe'
if(-not(Test-Path $exe)){throw 'Missing MCP executable; run Install-ChatArchive.cmd'}
$uiExe=Join-Path $Root 'bin\ChatArchive-UI.exe'
if(-not(Test-Path $uiExe)){$uiExe=$exe}
$env:CHATARCHIVE_HOME=$Root
function Test-LocalPort([int]$port) {
  $client=New-Object Net.Sockets.TcpClient
  try {
    $probe=$client.BeginConnect('127.0.0.1',$port,$null,$null)
    if($probe.AsyncWaitHandle.WaitOne(500,$false)){
      $client.EndConnect($probe)
      return $true
    }
  } catch {} finally {$client.Close()}
  return $false
}
function Test-ChatArchiveUI {
  try {
    $response=Invoke-RestMethod -Uri 'http://127.0.0.1:43872/api/status' -TimeoutSec 2
    return ($response.source -eq 'local-port-and-file-inspection')
  } catch {
    return $false
  }
}
if(-not(Test-LocalPort 8988)){
  Start-Process -FilePath $exe -WorkingDirectory $Root -WindowStyle Hidden
  Start-Sleep -Milliseconds 300
}
if(-not(Test-ChatArchiveUI)){
  if(Test-LocalPort 43872){throw 'Port 43872 is already used by another app.'}
  Start-Process -FilePath $uiExe -WorkingDirectory $Root -ArgumentList '--dashboard' -WindowStyle Hidden
  for($i=0;$i -lt 24;$i++){
    if(Test-ChatArchiveUI){break}
    Start-Sleep -Milliseconds 500
  }
}
if(-not(Test-ChatArchiveUI)){
  throw 'ChatArchive Web UI did not start; check the offline executable.'
}
Start-Process 'http://127.0.0.1:43872/'

