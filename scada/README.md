# ScadaBR para o PID do ferro de solda

Integracao do repositorio https://github.com/elian-lima/pid-ferro-solda, baseada no commit `a5ecb25` (arquivos da versao 2). O firmware de referencia e **`firmware/pid_ferro_solda/pid_ferro_solda_v2.ino`**, conforme a selecao do projeto. O arquivo foi preservado integralmente.

`firmware_contract.py` confere a velocidade serial, os tipos de pacotes e os comandos diretamente nesse arquivo antes de gerar ou instalar a supervisao. `firmware-selecionado.json` registra o caminho, o hash SHA256 e os pinos da versao utilizada. A tela, a lista e a fonte sao identificadas como **FW v2**.

O firmware original usa linhas ASCII na USB a **115200 baud**, nao Modbus RTU. O arquivo `gateway_pid.py` traduz esses pacotes para **Modbus TCP em 127.0.0.1:5021**, unidade 1. O controle PID, o acionamento do rele e os pulsos do motor continuam no ESP32. A porta 5021 deixa a ponte do lab9A, em 5020, independente.

## Estado da entrega

- Repositorio clonado, ambiente `.venv` instalado e ponte implementada.
- Os testes cobrem servidor/cliente TCP reais em porta temporaria, parsing do protocolo, endian dos floats, limites de escrita, bloqueio da troca de sentido com motor em movimento, compatibilidade com o arquivo v2 e prioridade dos comandos de parada com a fila cheia.
- Pacote JSON e previa de layout gerados; nenhuma medicao de ensaio foi inventada.
- **Instalacao concluida no ScadaBR em 24/11/2026**, depois da autorizacao para iniciar o servico: fonte, 17 pontos, lista e representacao grafica importados e conferidos. A tela real respondeu HTTP 200 e foi inspecionada em navegador autenticado.
- **Atualizacao FW v2 aplicada em 10/12/2026** com base no arquivo selecionado e no commit `a5ecb25`: 17 pontos, fonte e tela conferidos; sete testes passaram. `logs/validacao-fw-v2.json` registra a verificacao e o hash do firmware. As imagens PNG existentes documentam o layout anterior; a pagina instalada e `preview.html` contem a identificacao atual FW v2.
- A supervisao e a ponte estao preparadas para o firmware selecionado. A validacao das medicoes e dos atuadores depende da conexao do ESP32 com esse firmware.

## Tela preparada

Abra a [representacao instalada](http://localhost:8081/ScadaBR/views.shtm?viewId=1) ou veja a [captura da tela real](assets/scadabr-instalado.png). A tela mostra desconexao e valores indisponiveis enquanto o ESP32 nao esta conectado. A validacao dos controles e das medicoes no equipamento permanece pendente.

[`preview.html`](preview.html) e [`assets/preview.png`](assets/preview.png) sao as previas estaticas do layout, separadas da tela real instalada.

A tela possui temperatura medida, setpoint, Kp/Ki/Kd, habilitacao do aquecimento, falha do termopar, saida PID, RPM alvo, RPM calculada, controle e sentido da esteira, contador de pecas, reset e estado da comunicacao. O grafico combina temperatura e setpoint dos ultimos 10 minutos. A lista de supervisao possui graficos individuais.

## Instalar no ScadaBR

Os comandos abaixo sao executados a partir da raiz `pid-ferro-solda`.

Na primeira instalacao, depois de clonar o repositorio, crie o ambiente e instale as dependencias (Python 3.12):

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\scada\requirements.txt
```

1. Inicie o servico **ScadaBR** no gerenciador de servicos do Windows. Essa operacao pode exigir permissao de administrador.
2. Confirme que a tela de login abre em http://localhost:8081/ScadaBR/.
3. Execute:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scada\Instalar-ScadaBR.ps1
```

O instalador usa o login padrao local `admin/admin`. Caso tenha sido alterado, defina `SCADABR_USER` e `SCADABR_PASSWORD` no ambiente; nao grave a senha no repositorio. `SCADABR_URL` permite ajustar o endereco da instalacao.

O script salva uma copia das fontes, pontos, listas e representacoes existentes em `scada/backups/`, importa os dados antes da tela e confere os XIDs e os campos importados. A atividade lab9A permanece cadastrada. Depois da instalacao, abra **Representacoes graficas > PID - Ferro de solda FW v2**, ou **Watch List > PID - FW v2**. Os XIDs existentes foram mantidos, preservando os historicos.

Tambem e possivel importar `scadabr-pid.json` pela pagina Importar/Exportar. O script automatizado faz a importacao em duas etapas para garantir que os pontos existam antes de vincular a representacao grafica.

## Conectar o ESP32

Use uma placa com **`pid_ferro_solda_v2.ino`**. A integracao nao grava firmware automaticamente. Feche a interface Tkinter e o Monitor Serial para que apenas o gateway abra a USB.

Como o repositorio contem dois arquivos `.ino` completos na mesma pasta, prepare uma pasta de sketch contendo somente a copia exata da v2 antes de abrir na Arduino IDE:

```powershell
.\.venv\Scripts\python.exe .\scada\preparar_firmware.py
```

O comando mostra o caminho de `scada/dados/firmware/pid_ferro_solda_v2/pid_ferro_solda_v2.ino`. Essa copia tem o mesmo hash do arquivo original; o preparo nao altera o firmware nem grava a placa.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scada\Iniciar-Gateway.ps1 -Porta COM11
```

Troque COM11 pela porta USB real. Sem `-Porta`, o gateway escolhe a unica serial USB detectada; havendo mais de uma, exige escolha explicita. Portas Bluetooth nao sao escolhidas automaticamente.

Para encerrar:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scada\Parar-Gateway.ps1
```

O encerramento normal envia `OFF` e `MOTOR OFF` quando a serial ainda esta disponivel, fecha a porta e mantem o historico. Na perda fisica da USB, nao e possivel enviar esses comandos: o firmware original nao possui um watchdog de comunicacao para desligar o processo por ausencia do PC. A verificacao de desligamento independente pertence ao ensaio do hardware.

O gateway so consulta `GET` ao conectar; nao envia `ON`, `MOTOR ON`, setpoint ou ganhos automaticamente. Comandos de acionamento exigem escrita explicita pelo ScadaBR e telemetria recente. Nenhum comando pendente e reaplicado apos desconexao.

## Grafico de vibracao

O painel inclui o grafico **Vibracao / ultimos 10 min**, abaixo do grafico de temperatura, e indicadores de deteccao, eventos, estado ativo e alarme. A leitura e digital: `0` normal, `1` acima do limiar; nao representa amplitude ou aceleracao.

A placa conectada envia `V,eventos,ativa,alarme,detectada`, conforme o parser de `interface_pid_v2.py`. `vibracao.py` recebe uma copia desse pacote no espelho local de logs (5022) e oferece somente leituras Modbus TCP em `127.0.0.1:5023`, unidade 1. Os holding registers sao: deteccao uint16 em 0 e eventos uint32 em 1/2; coils 1 e 2 indicam estado ativo e alarme. A fonte `DS_PID_VIBRACAO` consulta a cada 250 ms; a deteccao tem historico de todas as amostras por sete dias, inclusive zeros. Sem pacotes V recentes (3 s), as leituras ficam indisponiveis.

`Iniciar-Gateway.ps1` tambem inicia essa coleta. Para adiciona-la a uma ponte ja em execucao, sem reiniciar a placa nem o motor, execute `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scada\Iniciar-Vibracao.ps1`.

O firmware v2 captura as bordas do sensor por interrupcao e publica o pacote V a cada 250 ms. A deteccao inclui pulsos entre amostras e sinais mantidos ativos. Confira PIN_VIBRACAO e NIVEL_VIBRACAO com a montagem antes da gravacao.

## Logs no PlatformIO

O projeto `platformio.ini` usa somente `pid_ferro_solda_v2.ino`, por meio do arquivo `platformio/src/main.cpp`. Abrir o projeto ou iniciar o monitor nao grava firmware na placa.

Para manter a coleta do ScadaBR, o gateway continua como unico processo que abre a COM6. Ele publica uma copia dos bytes recebidos em `socket://127.0.0.1:5022`, acessivel apenas nesta maquina. Essa conexao e somente leitura: texto digitado no monitor e descartado e nao aciona o equipamento.

Com a ponte iniciada, execute da raiz do repositorio:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scada\Iniciar-Logs-PlatformIO.ps1
```

O PlatformIO Device Monitor usa os filtros `time` e `log2file`, mostrando os pacotes no terminal e gravando `logs/device-monitor-*.log`. No VS Code, o comando Monitor do ambiente `esp32dev` utiliza a mesma configuracao. Para upload pela COM6, encerre a ponte antes de gravar e reinicie-a depois.

## Mapa Modbus TCP

Todos os offsets abaixo comecam em zero. Os floats usam **4 bytes IEEE754, ordem big-endian, sem swap**. As escritas numericas precisam usar FC16 com dois registradores; FC06 parcial e recusado.

| Ponto | Holding register | Tipo | Escrita / comando serial |
| --- | --- | --- | --- |
| Temperatura | 0-1 | Float32 | Leitura |
| Setpoint | 2-3 | Float32 | `SP`, de 0 a 450 C |
| Saida PID | 4-5 | Float32 | Leitura, % |
| Kp | 6-7 | Float32 | `KP`, de 0 a 10000 |
| Ki | 8-9 | Float32 | `KI`, de 0 a 10000 |
| Kd | 10-11 | Float32 | `KD`, de 0 a 10000 |
| RPM alvo | 12-13 | Float32 | `RPM`, de 1 a 300 |
| RPM calculada | 14-15 | Float32 | Leitura |
| Contador de pecas | 16-17 | UInt32 | Leitura |
| Tempo de execucao | 18-19 | UInt32 | Millis do ESP32; ScadaBR multiplica por 0,001 |

| Ponto | Coil | Escrita / comando serial |
| --- | --- | --- |
| Aquecimento habilitado | 0 | `ON` / `OFF` |
| Esteira em movimento | 1 | `MOTOR ON` / `MOTOR OFF` |
| Sentido horario | 2 | `SENT 1` / `SENT 0`, somente com esteira parada |
| Falha do termopar | 3 | Somente leitura |
| Comunicacao ESP32 | 4 | Somente leitura |
| Zerar contador | 5 | Escrever true envia `ZERAR`; leitura retorna false |
| Comando rejeitado | 6 | Somente leitura; detalhes no log/status |

O limite de ganhos 0..10000 e aplicado pela ponte. A habilitacao de aquecimento fica indisponivel com termopar em falha; `OFF` continua permitido enquanto ha comunicacao valida. `OFF` e `MOTOR OFF` recebem prioridade, mesmo com a fila cheia, e removem acionamentos pendentes do respectivo atuador. A temperatura acima de 480 C e tratada como falha pelo firmware.

## Protocolo original e confirmacao

- `D,millis,temperatura,setpoint,saida,habilitado,falha`: dados termicos.
- `C,kp,ki,kd,setpoint`: configuracao confirmada pelo ESP32.
- `M,rpm_alvo,sentido`: configuracao do motor.
- `E,rpm_alvo,rpm_calculada,sentido,rodando`: estado da esteira.
- `P,contagem`: contador de pecas.
- `ERRO ...`: comando recusado pelo firmware.

O aceite de uma escrita TCP significa que a ponte aceitou o comando. Os valores de leitura continuam mostrando o que o ESP32 reportou; so mudam quando chegam novos pacotes. O protocolo original nao tem identificadores de transacao ou confirmacao eletrica independente. RPM calculada e derivada da rampa de passos do firmware, sem sensor de velocidade.

Se nao chega pacote termico por 3 segundos, as medicoes ficam indisponiveis e comandos sao recusados. Nao se exibem zeros como se fossem medicoes. A coil de comunicacao permanece consultavel e informa desconexao.

## Historico e verificacao

`dados/historico_pid.csv` e criado somente com telemetria real, em intervalos de 1 segundo. Campos sem leitura ficam vazios. `dados/status.json` traz o ultimo estado e os erros. Os logs do gateway ficam em `logs/`. Esses arquivos sao locais e estao no `.gitignore`.

Para repetir os testes e gerar novamente os arquivos sem acessar o ScadaBR:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s .\scada\tests -v
.\.venv\Scripts\python.exe .\scada\configurar_scada.py --gerar
```

Os testes usam fixtures apenas na memoria de um servidor TCP temporario. Nao conectam a serial, nao escrevem no ScadaBR instalado e nao geram dados de processo no historico.
