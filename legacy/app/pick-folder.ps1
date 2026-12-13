[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
Add-Type -AssemblyName System.Windows.Forms
[Windows.Forms.Application]::EnableVisualStyles()
$chooser = New-Object Windows.Forms.FolderBrowserDialog
$chooser.Description = '选择已导出的聊天 JSON 文件夹'
$chooser.ShowNewFolderButton = $false
try {
    $decision = $chooser.ShowDialog()
    if ($decision -eq [Windows.Forms.DialogResult]::OK) {
        [Console]::Out.WriteLine($chooser.SelectedPath)
    } else {
        [Console]::Out.WriteLine('CANCELLED')
    }
} finally {
    $chooser.Dispose()
}
