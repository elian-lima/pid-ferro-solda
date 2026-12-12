param([ValidatePattern('^(auto|COM[0-9]+)$')][string]$Porta = 'auto')
$ErrorActionPreference = 'Stop'
$pidScadaStateFile = Join-Path $PSScriptRoot 'dados\processo.json'
if (Test-Path -LiteralPath $pidScadaStateFile) {
    $pidScadaState = Get-Content -LiteralPath $pidScadaStateFile -Raw | ConvertFrom-Json
    $pidScadaRunning = Get-Process -Id $pidScadaState.id -ErrorAction SilentlyContinue
    if ($pidScadaRunning -and $pidScadaRunning.StartTime.ToUniversalTime().ToString('o') -eq $pidScadaState.started) {
        Write-Output ('Gateway PID ja iniciado: '+$pidScadaState.id)
        & (Join-Path $PSScriptRoot 'Iniciar-Vibracao.ps1')
        return
    }
}
New-Item -ItemType Directory -Path (Join-Path $PSScriptRoot 'dados'),(Join-Path $PSScriptRoot 'logs') -Force | Out-Null
$pidScadaInstance = [guid]::NewGuid().ToString('N')
$pidScadaPython = Join-Path $PSScriptRoot '..\.venv\Scripts\python.exe'
$pidScadaScript = Join-Path $PSScriptRoot 'gateway_pid.py'
$pidScadaLauncher = Start-Process -FilePath $pidScadaPython -WindowStyle Hidden -WorkingDirectory $PSScriptRoot -ArgumentList @('-u',('"'+$pidScadaScript+'"'),'--serial',$Porta,'--instance',$pidScadaInstance) -RedirectStandardOutput (Join-Path $PSScriptRoot 'logs\gateway-stdout.log') -RedirectStandardError (Join-Path $PSScriptRoot 'logs\gateway-stderr.log') -PassThru
$pidScadaProcess = $null
$pidScadaRuntimeFile = Join-Path $PSScriptRoot 'dados\runtime.json'
for ($pidScadaAttempt=0; $pidScadaAttempt -lt 40; $pidScadaAttempt++) {
    if (Test-Path -LiteralPath $pidScadaRuntimeFile) {
        $pidScadaRuntime = Get-Content -LiteralPath $pidScadaRuntimeFile -Raw | ConvertFrom-Json
        if ($pidScadaRuntime.instance -eq $pidScadaInstance) {
            $pidScadaProcess = Get-Process -Id $pidScadaRuntime.id -ErrorAction SilentlyContinue
            if ($pidScadaProcess) { break }
        }
    }
    Start-Sleep -Milliseconds 250
}
if (-not $pidScadaProcess) { throw 'Gateway nao iniciou. Consulte scada\logs\gateway-stderr.log.' }
@{id=$pidScadaProcess.Id;started=$pidScadaProcess.StartTime.ToUniversalTime().ToString('o');instance=$pidScadaInstance} | ConvertTo-Json | Set-Content -LiteralPath $pidScadaStateFile -Encoding UTF8
Write-Output ('Gateway PID: 127.0.0.1:5021, unidade 1. PID '+$pidScadaProcess.Id)
& (Join-Path $PSScriptRoot 'Iniciar-Vibracao.ps1')
