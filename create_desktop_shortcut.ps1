$ws = New-Object -ComObject WScript.Shell
$desktop = [Environment]::GetFolderPath("Desktop")
$shortcutPath = Join-Path $desktop "Dynamic Laboratory System.lnk"
$targetPath = Join-Path $PSScriptRoot "start_lab.bat"

$shortcut = $ws.CreateShortcut($shortcutPath)
$shortcut.TargetPath = $targetPath
$shortcut.WorkingDirectory = $PSScriptRoot
$shortcut.Description = "Launch Dynamic Laboratory Information System & Machine Bridge"
$shortcut.Save()

Write-Host "Desktop shortcut created at: $shortcutPath"
