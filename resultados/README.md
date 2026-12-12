# Resultado do ensaio térmico compartilhado

Execução `20261212-153757-cfe1ae`, em **12/12/2026, das 15h38min21s às 15h52min40s**, horário de Manaus. Processo inteiramente simulado, sem acionamento da bancada física. Este conjunto de dados será usado nas duas disciplinas; Automação Industrial mantém a base de Sensores e Instrumentação Eletrônica e acrescenta o CLP.

O PID foi executado no CODESYS, o Python representou a planta térmica e o ScadaBR adquiriu e armazenou os dados por Modbus TCP. Os parâmetros do modelo são didáticos, sem identificação da bancada física.

| Parâmetro ou resultado | Valor |
| --- | --- |
| Setpoint | 60 °C |
| Kp / Ki / Kd | 3 / 0,04 / 10, mantidos fixos |
| Unidades de Kp / Ki / Kd | %/°C / %/(°C·s) / %·s/°C |
| Faixa de acomodação | 58–62 °C por 120 s |
| Registros consolidados do ScadaBR | 860 |
| Temperatura inicial média | 25,30 °C |
| Pico antes da carga fria | 63,75 °C |
| Sobressinal | 3,75 °C; 10,81% da amplitude do degrau |
| Tempo até o pico após a partida | 213,56 s |
| Tempo de subida 10–90% | 83 s |
| Início da acomodação confirmada após a partida | 267,56 s, aproximadamente 4 min 28 s |
| Erro médio nos últimos 60 s anteriores à carga fria | −0,016 °C |
| Menor temperatura durante carga fria/recuperação | 56,50 °C |
| Placas contadas | 4 |
| Resposta à vibração | Aquecimento e esteira desligados; alarme memorizado |
| Maior intervalo de aquisição no ScadaBR | 1 s |
| Lacunas superiores a 2,5 s / linhas incompletas | 0 / 0 |

O erro médio resulta de várias leituras e não representa a resolução do sensor. A acomodação foi confirmada por permanência contínua de 120 s na faixa. Os dados não foram suavizados ou interpolados. A carga fria foi aplicada depois da estabilização e provocou queda de temperatura, aumento de potência PID e nova acomodação.

## Arquivos para os relatórios e apresentações

- [Gráfico térmico completo](ensaio-pid-20261212/scadabr/temperatura-e-setpoint.png).
- [Potência PID](ensaio-pid-20261212/scadabr/potencia-pid.png).
- [Pulsos de presença](ensaio-pid-20261212/scadabr/presenca-de-placas.png).
- [Pulso de vibração](ensaio-pid-20261212/scadabr/vibracao.png).
- [Esteira e alarme](ensaio-pid-20261212/scadabr/esteira-e-alarme.png).
- [Tabela consolidada em CSV](ensaio-pid-20261212/analise-scadabr/tabela-registro.csv).
- [CSV original do ScadaBR](ensaio-pid-20261212/scadabr/historico-scadabr.csv).
- [Métricas calculadas](ensaio-pid-20261212/analise-scadabr/metricas.json).
- [27 testes aprovados no simulador CODESYS, versão PID](ensaio-pid-20261212/validacao/testes-27-pid.log).
- [Verificação funcional dos registros](ensaio-pid-20261212/conclusao-verificada.json).

Os gráficos PNG de 1800 × 700 pixels foram gerados pelo próprio ScadaBR a partir de seu histórico. São exportações nativas, não capturas do navegador. Os arquivos com nomes descritivos foram limitados ao intervalo coletado, excluindo as leituras congeladas posteriores. O controle automático do Microsoft Edge foi recusado por falta de autorização para esse aplicativo; não foram feitas capturas visuais da janela.

## Encerramento e rastreabilidade

Todas as etapas funcionais foram registradas: estabilização, carga fria, recuperação, contagem e intertravamento por vibração. O protocolo solicitou parada em aproximadamente 720,59 s. Uma falha no coordenador continuou agendando amostras de parada; por isso, foi solicitada parada cooperativa externa e ficou registrado resfriamento adicional.

O campo `outcome` de `resultado.json` permanece **interrompido**, como produzido originalmente. Não foi reescrito. A conclusão funcional foi documentada separadamente em `conclusao-verificada.json`, com nove critérios conferidos. A tentativa anterior interrompida por conflito temporário de arquivo foi preservada e não integra os resultados acima.

O defeito de encerramento foi corrigido para futuras execuções e coberto por teste de regressão. Os 18 testes locais passaram. O ScadaBR permanece em consulta, com última leitura congelada e fase 7, sem planta ou CLP executando. As ferramentas de execução continuam disponíveis localmente e foram excluídas do versionamento.


## Validação anterior por histerese

A pasta `legado-histerese/` preserva a compilação e os testes da versão anterior, com limites de 29/31/45 °C. Esses arquivos não substituem os resultados do ensaio PID atual.
