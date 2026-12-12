# Forno industrial com esteira no CODESYS

Abra `Forno_Industrial.project` no CODESYS 3.5 SP21 Patch 4. A tarefa `MainTask` chama `PLC_PRG` a cada 20 ms. O bloco gráfico `FB_Forno` contém 17 redes Ladder com os intertravamentos, a memória de operação e alarme e os pulsos de partida, rearme e presença. O programa `PLC_PRG` usa Structured Text para transformar a temperatura em permissões booleanas e atualizar o contador.

## Sinais da bancada virtual

As variáveis abaixo estão em `PLC_PRG` e podem ser acompanhadas em uma lista de observação.

| Variável | Papel |
| --- | --- |
| `iTemperatura` | Entrada de temperatura, em °C inteiros |
| `xPartida`, `xParada` | Comandos de partida e parada |
| `xRearme` | Rearme por borda, com partida liberada e falha ausente |
| `xPresenca` | Presença de uma placa |
| `xVibracao` | Vibração acima do limiar |
| `xFalhaSensor` | Falha simulada do sensor térmico |
| `xZerar` | Zera a contagem com a operação parada |
| `xAquecimento`, `xEsteira`, `xAlarme` | Saídas virtuais |
| `iPlacas` | Total de placas registradas |

O aquecimento liga a 29 °C ou menos e desliga a 31 °C ou mais. Entre esses limites, mantém o último estado. A esteira fica disponível entre 29 °C e 32 °C, com o sistema em operação e sem alarme. Vibração, falha de leitura, temperatura negativa ou temperatura de pelo menos 45 °C desligam os atuadores e memorizam o alarme. Depois do rearme, uma nova partida é necessária. Os limites são didáticos.

## Repetir o ensaio

1. Ative **Online > Simulation** para a aplicação e confirme que o CODESYS indica o modo de simulação.
2. Faça login no alvo simulado e coloque a aplicação em execução.
3. Escreva as entradas virtuais na lista de observação. Para um pulso, escreva `TRUE` e depois `FALSE`.
4. Consulte os registros já obtidos em [`../../resultados/legado-histerese/`](../../resultados/legado-histerese/). Os scripts locais de automação dos testes não fazem parte do recorte versionado.

O XML `FB_Forno.xml` é a versão importável do bloco Ladder. O projeto inclui o bloco, o programa de apoio e a tarefa cíclica já associados.

Esta é a versão anterior por histerese. O projeto PID usado no ensaio de 60 °C está em [`../../simulacao/`](../../simulacao/README.md).
