# Builds dist\UniScore\UniScore.exe, a portable zip and (if Inno Setup is
# installed) a Windows installer.   Usage:  .\packaging\build.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$py = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) { $py = "python" }

& $py tools\make_icon.py
& $py -m PyInstaller packaging\uniscore.spec --noconfirm --distpath dist --workpath build
Copy-Item LICENSE, THIRD_PARTY_NOTICES.md, README.md dist\UniScore\ -Force

$version = (& $py -c "import sys; sys.path.insert(0,'src'); import uniscore; print(uniscore.__version__)").Trim()
$zip = "dist\UniScore-$version-windows-portable.zip"
if (Test-Path $zip) { Remove-Item $zip }
Compress-Archive -Path dist\UniScore -DestinationPath $zip

$iscc = @("${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 6\ISCC.exe") |
    Where-Object { Test-Path $_ } | Select-Object -First 1
if ($iscc) { & $iscc "/DAppVersion=$version" packaging\installer.iss }
else { Write-Host "Inno Setup not found: skipped the installer (the portable zip is complete)." }
