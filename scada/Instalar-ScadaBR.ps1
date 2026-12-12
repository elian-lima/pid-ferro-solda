$ErrorActionPreference = 'Stop'
if ((Get-Service -Name ScadaBR).Status -ne 'Running') {
    throw 'Inicie o servico ScadaBR no Windows e execute este comando novamente.'
}
$pidScadaPython = Join-Path $PSScriptRoot '..\.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $pidScadaPython)) {
    throw 'Crie a .venv e instale scada\requirements.txt conforme scada\README.md antes de instalar.'
}
& $pidScadaPython (Join-Path $PSScriptRoot 'configurar_scada.py')
if ($LASTEXITCODE -ne 0) { throw 'A instalacao no ScadaBR precisa de verificacao; veja a mensagem acima.' }
Start-Process 'http://localhost:8081/ScadaBR/views.shtm'
