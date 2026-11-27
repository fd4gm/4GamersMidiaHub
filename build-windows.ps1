$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
& '.venv/Scripts/python.exe' -m PyInstaller --noconfirm packaging/windows.spec
if ($LASTEXITCODE -ne 0) { throw 'Falha ao gerar o aplicativo Windows.' }
$releaseFolder = Join-Path $PSScriptRoot 'dist/4GamersMidiaHub-1.0.0'
Copy-Item -LiteralPath 'packaging/LEIA-ME.txt' -Destination $releaseFolder -Force
$archive = Join-Path $PSScriptRoot 'dist/4GamersMidiaHub-1.0.0-Windows-x64.zip'
Compress-Archive -LiteralPath $releaseFolder -DestinationPath $archive -Force
Write-Output "Aplicativo: $releaseFolder/4GamersMidiaHub.exe"
Write-Output "Pacote: $archive"
