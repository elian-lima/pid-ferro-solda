$ErrorActionPreference = 'Stop'
$pidVibStateFile = Join-Path $PSScriptRoot 'dados\vibracao-processo.json'
if (Test-Path -LiteralPath $pidVibStateFile) {
    $pidVibState = Get-Content -LiteralPath $pidVibStateFile -Raw | ConvertFrom-Json
    $pidVibRunning = Get-Process -Id $pidVibState.id -ErrorAction SilentlyContinue
    if ($pidVibRunning -and $pidVibRunning.StartTime.ToUniversalTime().ToString('o') -eq $pidVibState.started) {
        Write-Output ('Coleta de vibracao ja iniciada: '+$pidVibState.id)
        return
    }
}
New-Item -ItemType Directory -Path (Join-Path $PSScriptRoot 'dados'),(Join-Path $PSScriptRoot 'logs') -Force | Out-Null
$pidVibInstance = [guid]::NewGuid().ToString('N')
$pidVibPython = Join-Path $PSScriptRoot '..\.venv\Scripts\python.exe'
$pidVibScript = Join-Path $PSScriptRoot 'vibracao.py'
$pidVibLauncher = Start-Process -FilePath $pidVibPython -WindowStyle Hidden -WorkingDirectory $PSScriptRoot -ArgumentList @('-u',('"'+$pidVibScript+'"'),'--instance',$pidVibInstance) -RedirectStandardOutput (Join-Path $PSScriptRoot 'logs\vibracao-stdout.log') -RedirectStandardError (Join-Path $PSScriptRoot 'logs\vibracao-stderr.log') -PassThru
$pidVibProcess = $null
for ($pidVibAttempt=0; $pidVibAttempt -lt 40; $pidVibAttempt++) {
    $pidVibRuntimeFile = Join-Path $PSScriptRoot 'dados\vibracao-runtime.json'
    if (Test-Path -LiteralPath $pidVibRuntimeFile) {
        $pidVibRuntime = Get-Content -LiteralPath $pidVibRuntimeFile -Raw | ConvertFrom-Json
        if ($pidVibRuntime.instance -eq $pidVibInstance) {
            $pidVibProcess = Get-Process -Id $pidVibRuntime.id -ErrorAction SilentlyContinue
            if ($pidVibProcess) { break }
        }
    }
    Start-Sleep -Milliseconds 250
}
if (-not $pidVibProcess) { throw 'Coleta de vibracao nao iniciou; veja logs\vibracao-stderr.log.' }
@{id=$pidVibProcess.Id;started=$pidVibProcess.StartTime.ToUniversalTime().ToString('o');instance=$pidVibInstance} | ConvertTo-Json | Set-Content -LiteralPath $pidVibStateFile -Encoding UTF8
Write-Output ('Vibracao: 127.0.0.1:5023, unidade 1. PID '+$pidVibProcess.Id)
