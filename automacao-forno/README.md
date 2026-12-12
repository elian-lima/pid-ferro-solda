# Forno industrial com esteira no simulador Delta DVP

O arquivo `Forno_Simulacao.mpu` contém o programa a importar no ISPSoft. A lista de instruções correspondente está em `Forno_Simulacao.il`. A simulação usa exclusivamente bits e registradores internos.

## Sinais para o monitor de dispositivos

| Endereço | Papel | Sinal |
| --- | --- | --- |
| M0 | Entrada virtual | Partida por borda ascendente |
| M1 | Entrada virtual | Parada enquanto ativo |
| M2 | Entrada virtual | Rearme por borda ascendente, com partida liberada e falha ausente |
| M3 | Entrada virtual | Presença de uma placa |
| M4 | Entrada virtual | Vibração acima do limiar |
| M5 | Entrada virtual | Falha do sensor de temperatura |
| M6 | Entrada virtual | Zerar contador com a operação parada |
| D100 | Entrada virtual | Temperatura em °C inteiros |
| M20 | Saída virtual | Aquecimento |
| M21 | Saída virtual | Esteira |
| M22 | Saída virtual | Alarme memorizado |
| D110 | Valor monitorado | Total de placas, limitado a 32 767 |

O aquecimento liga a 29 °C ou menos e desliga a 31 °C ou mais. No intervalo, mantém o estado anterior. A esteira roda de 29 °C a 32 °C inclusive, desde que o sistema esteja em operação. Uma borda de presença incrementa o contador quando a esteira está ligada. Vibração, falha do sensor, valor negativo ou temperatura de 45 °C ou mais desativam os atuadores e memorizam o alarme. Esses limites são parâmetros didáticos do ensaio.

## Teste nativo no ISPSoft

1. Crie um projeto DVP com tipo **SS2** e importe `Forno_Simulacao.mpu` em **File > Import > Programs**. Associe o programa importado à tarefa cíclica e compile.
2. Configure o **DVP Simulator / SS2** no COMMGR. Selecione esse driver na configuração de comunicação do ISPSoft.
3. Envie o programa ao driver do simulador, coloque o simulador em **RUN** e abra **Device Monitor** para escrever os sinais virtuais.
4. Repita a sequência da tabela. Para um pulso, escreva 1 e volte a 0. Execute as linhas em ordem.

| Estímulo | M20 | M21 | M22 | D110 |
| --- | ---: | ---: | ---: | ---: |
| D100 = 25, sem partida | 0 | 0 | 0 | 0 |
| Pulso de M0 | 1 | 0 | 0 | 0 |
| D100 = 29 | 1 | 1 | 0 | 0 |
| M3 = 1 por vários ciclos | 1 | 1 | 0 | 1 |
| M3 = 0 e depois M3 = 1 | 1 | 1 | 0 | 2 |
| D100 = 31 | 0 | 1 | 0 | 2 |
| M4 = 1 | 0 | 0 | 1 | 2 |
| M4 = 0, sem rearme | 0 | 0 | 1 | 2 |
| Pulso de M2 | 0 | 0 | 0 | 2 |
| Pulso de M0 | 0 | 1 | 0 | 2 |
| D100 = 45 | 0 | 0 | 1 | 2 |

## Verificação local

`python testar_logica.py` reproduz os ciclos da lista de instruções em Python e verifica partida, histerese, contagem, parada, falhas e rearme. O arquivo MPU passou pela checagem estrutural e pela comparação de ida e volta com a lista de instruções. A compilação e a execução no simulador do ISPSoft são verificações separadas.

O MPU foi gerado com o [conversor IL para MPU](https://github.com/liangruiben/delta-dvp-ispsoft), revisão `2dcd3bfce09d8df37333c4ab0b8b7cb6a9a6676e`.
