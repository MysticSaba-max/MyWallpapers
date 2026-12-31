# Fait démarrer claude_direct.py avec Windows, sans fenêtre, et le lance tout de suite.
#     powershell -ExecutionPolicy Bypass -File claude_direct_demarrage.ps1            installe
#     powershell -ExecutionPolicy Bypass -File claude_direct_demarrage.ps1 -Retirer   enlève et arrête
param([switch]$Retirer)
$ErrorActionPreference = 'Stop'
$raccourci = Join-Path ([Environment]::GetFolderPath('Startup')) 'Oeil ASCII - Claude en direct.lnk'
$programme = Join-Path $PSScriptRoot 'claude_direct.py'

# Seulement les copies de ce programme, jamais un autre Python.
Get-CimInstance Win32_Process -Filter "Name like 'python%'" | Where-Object { $_.CommandLine -like "*$programme*" } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }

if ($Retirer) {
    if (Test-Path $raccourci) { Remove-Item $raccourci }
    'Retiré : il ne démarrera plus avec Windows.'
    return
}
$python = @("$env:LOCALAPPDATA\Python\bin\pythonw.exe") + @(Get-Command pythonw -All -ErrorAction SilentlyContinue | ForEach-Object Source) |
    Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $python) { throw 'pythonw.exe introuvable : installe Python.' }
$lien = (New-Object -ComObject WScript.Shell).CreateShortcut($raccourci)
$lien.TargetPath = $python
$lien.Arguments = '"' + $programme + '"'
$lien.WorkingDirectory = $PSScriptRoot
$lien.Save()
explorer.exe $raccourci      # par l'Explorateur : il ne dépend pas de la fenêtre qui a lancé ce script
Start-Sleep 3
$n = @(Get-CimInstance Win32_Process -Filter "Name like 'python%'" | Where-Object { $_.CommandLine -like "*$programme*" }).Count
"Installé : $raccourci"
"Programme en marche : $($n -gt 0)"
