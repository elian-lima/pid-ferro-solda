$ErrorActionPreference = 'Stop'
$pidPioRoot = Split-Path -Parent $PSScriptRoot
$pidPioExe = Join-Path $env:USERPROFILE '.platformio\penv\Scripts\platformio.exe'
if (-not (Test-Path -LiteralPath $pidPioExe)) { throw 'PlatformIO Core nao encontrado.' }
Set-Location -LiteralPath $pidPioRoot
$Host.UI.RawUI.WindowTitle = 'PlatformIO - Logs ESP32 COM6 / PID FW v2'
Write-Host 'Recebendo uma copia dos logs da COM6 pela ponte do ScadaBR.'
Write-Host 'Monitor somente leitura. Arquivos salvos na pasta logs do projeto.'
& $pidPioExe device monitor --environment esp32dev
