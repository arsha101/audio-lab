# Creates "Audio Lab" shortcuts on the Desktop and in the Start menu.
# They run run.bat minimized, so only the browser page shows up.
$repo = Split-Path -Parent $PSScriptRoot
$target = Join-Path $repo "run.bat"
$shell = New-Object -ComObject WScript.Shell
$places = @(
    [Environment]::GetFolderPath("Desktop"),
    (Join-Path ([Environment]::GetFolderPath("StartMenu")) "Programs")
)
foreach ($dir in $places) {
    $lnk = $shell.CreateShortcut((Join-Path $dir "Audio Lab.lnk"))
    $lnk.TargetPath = $target
    $lnk.WorkingDirectory = $repo
    $lnk.WindowStyle = 7  # minimized
    $lnk.IconLocation = "$env:SystemRoot\System32\SndVol.exe,0"
    $lnk.Description = "Open Audio Lab"
    $lnk.Save()
    Write-Host "Shortcut created: $dir\Audio Lab.lnk"
}
