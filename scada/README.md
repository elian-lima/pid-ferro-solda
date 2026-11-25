# ScadaBR para o PID do ferro de solda

Integracao local do repositorio https://github.com/elian-lima/pid-ferro-solda, baseada no commit `2c25144` (Versao 1). O firmware ESP32 e a interface Tkinter originais foram preservados.

O firmware original usa linhas ASCII na USB a **115200 baud**, nao Modbus RTU. O arquivo `gateway_pid.py` traduz esses pacotes para **Modbus TCP em 127.0.0.1:5021**, unidade 1. O controle PID, o acionamento do rele e os pulsos do motor continuam no ESP32. A porta 5021 deixa a ponte do lab9A, em 5020, independente.

## Estado da entrega

- Repositorio clonado, ambiente `.venv` instalado e ponte implementada.
- Cinco testes passaram, incluindo servidor/cliente TCP reais em porta temporaria, parsing do protocolo, endian dos floats, limites de escrita e bloqueio da troca de sentido com motor em movimento.
- Pacote JSON e previa de layout gerados; nenhuma medicao de ensaio foi inventada.
- **Instalacao concluida no ScadaBR em 24/11/2026**, depois da autorizacao para iniciar o servico: fonte, 17 pontos, lista e representacao grafica importados e conferidos. A tela real respondeu HTTP 200 e foi inspecionada em navegador autenticado.
- Nenhum ESP32 estava conectado durante a instalacao. O gateway esta ativo em 127.0.0.1:5021, aguardando uma serial USB. Nenhum comando de aquecimento ou movimento foi enviado.

## Tela preparada

Abra a [representacao instalada](http://localhost:8081/ScadaBR/views.shtm?viewId=1) ou veja a [captura da tela real](assets/scadabr-instalado.png). A tela mostra desconexao e valores indisponiveis enquanto o ESP32 nao esta conectado. A validacao dos controles e das medicoes no equipamento permanece pendente.

[`preview.html`](preview.html) e [`assets/preview.png`](assets/preview.png) sao as previas estaticas do layout, separadas da tela real instalada.

A tela possui temperatura medida, setpoint, Kp/Ki/Kd, habilitacao do aquecimento, falha do termopar, saida PID, RPM alvo, RPM calculada, controle e sentido da esteira, contador de pecas, reset e estado da comunicacao. O grafico combina temperatura e setpoint dos ultimos 10 minutos. A lista de supervisao possui graficos individuais.

## Instalar no ScadaBR

Os comandos abaixo sao executados a partir da raiz `pid-ferro-solda`.

1. Inicie o servico **ScadaBR** no gerenciador de servicos do Windows. Essa operacao pode exigir permissao de administrador.
2. Confirme que a tela de login abre em http://localhost:8081/ScadaBR/.
3. Execute:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scada\Instalar-ScadaBR.ps1
```

O instalador usa o login padrao local `admin/admin`. Caso tenha sido alterado, defina `SCADABR_USER` e `SCADABR_PASSWORD` no ambiente; nao grave a senha no repositorio. `SCADABR_URL` permite ajustar o endereco da instalacao.

O script salva uma copia das fontes, pontos, listas e representacoes existentes em `scada/backups/`, importa os dados antes da tela e confere os XIDs e os campos importados. A atividade lab9A permanece cadastrada. Depois da instalacao, abra **Representacoes graficas > PID - Ferro de solda e esteira**, ou **Watch List > PID - Ferro de solda**.

Tambem e possivel importar `scadabr-pid.json` pela pagina Importar/Exportar. O script automatizado faz a importacao em duas etapas para garantir que os pontos existam antes de vincular a representacao grafica.

## Conectar o ESP32

Use uma placa com o firmware original deste repositorio. A integracao nao grava firmware automaticamente. Feche a interface Tkinter e o Monitor Serial para que apenas o gateway abra a USB.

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

O limite de ganhos 0..10000 e aplicado pela ponte. A habilitacao de aquecimento fica indisponivel com termopar em falha; `OFF` continua permitido. A temperatura acima de 480 C e tratada como falha pelo firmware original.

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
