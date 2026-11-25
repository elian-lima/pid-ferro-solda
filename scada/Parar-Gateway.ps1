$ErrorActionPreference = 'Stop'
$pidScadaStateFile = Join-Path $PSScriptRoot 'dados\processo.json'
if (-not (Test-Path -LiteralPath $pidScadaStateFile)) { return }
$pidScadaState = Get-Content -LiteralPath $pidScadaStateFile -Raw | ConvertFrom-Json
$pidScadaProcess = Get-Process -Id $pidScadaState.id -ErrorAction SilentlyContinue
if ($pidScadaProcess) {
    if ($pidScadaProcess.StartTime.ToUniversalTime().ToString('o') -ne $pidScadaState.started) { throw 'PID reutilizado; nenhum processo foi encerrado.' }
    $pidScadaState.instance | Set-Content -LiteralPath (Join-Path $PSScriptRoot 'dados\stop.txt') -Encoding UTF8
    $pidScadaProcess.WaitForExit(7000) | Out-Null
    $pidScadaProcess.Refresh()
    if (-not $pidScadaProcess.HasExited) { throw 'Gateway nao encerrou no prazo. Verifique o log antes de desconectar.' }
}
Remove-Item -LiteralPath $pidScadaStateFile
Write-Output 'Gateway PID encerrado; serial liberada.'
