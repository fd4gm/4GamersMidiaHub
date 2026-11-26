$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
if (-not (Test-Path -LiteralPath '.venv/Scripts/pythonw.exe')) {
    throw 'Execute setup.ps1 antes de iniciar o aplicativo.'
}
Start-Process -FilePath "$PSScriptRoot/.venv/Scripts/pythonw.exe" -ArgumentList '-m', 'midiahub' -WorkingDirectory $PSScriptRoot -WindowStyle Hidden
