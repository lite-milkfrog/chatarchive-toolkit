[CmdletBinding()]
param([string]$Root='')
$ErrorActionPreference='Stop'
if(-not $Root){$Root=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path}
$agent=Join-Path $Root 'agent'
New-Item -ItemType Directory -Force -Path $agent | Out-Null
$exe=Join-Path $Root 'bin\ChatArchive-MCP.exe'
if(-not(Test-Path $exe)){throw 'Missing packaged MCP executable'}
$stdio=@{mcpServers=@{chatarchive=@{
  command=$exe;args=@('--stdio');env=@{CHATARCHIVE_HOME=$Root}
}}}|ConvertTo-Json -Depth 10
$http=@{mcpServers=@{chatarchive=@{
  type='streamable-http';url='http://127.0.0.1:8988/mcp'
}}}|ConvertTo-Json -Depth 10
$stdioPath=Join-Path $agent 'chatarchive.stdio.json'
$httpPath=Join-Path $agent 'chatarchive.http.json'
if(-not(Test-Path -LiteralPath $stdioPath)){
  [IO.File]::WriteAllText($stdioPath,$stdio,[Text.UTF8Encoding]::new($false))
}else{Write-Host 'STDIO_CONFIG_EXISTS_PRESERVED'}
if(-not(Test-Path -LiteralPath $httpPath)){
  [IO.File]::WriteAllText($httpPath,$http,[Text.UTF8Encoding]::new($false))
}else{Write-Host 'HTTP_CONFIG_EXISTS_PRESERVED'}
Write-Host 'AGENT_CONFIG_READY'
Write-Host ('STDIO='+ (Join-Path $agent 'chatarchive.stdio.json'))
Write-Host ('HTTP='+ (Join-Path $agent 'chatarchive.http.json'))
