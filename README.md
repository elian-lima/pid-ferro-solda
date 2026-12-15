# Forno industrial didático com esteira

**Sensores e Instrumentação Eletrônica · Automação Industrial · UEA**

O projeto representa um forno industrial para processamento de placas: o ferro de solda representa o aquecimento do forno, o motor representa a movimentação da esteira, o sensor de presença identifica a passagem das placas e o sensor de vibração acompanha uma condição de operação do equipamento. A temperatura é regulada por PID e os sinais são acompanhados no ScadaBR.

| Aluno | Matrícula |
| --- | --- |
| Elian Lima Pererira | 2315300010 |
| Luiz Felipe Souza da Silva | 2315300062 |

## Relatórios e apresentações finais

| Disciplina | Relatório em PDF | Apresentação | Conteúdo |
| --- | --- | --- | --- |
| Sensores e Instrumentação Eletrônica | [Relatório de Sensores](relatorios/sensores-instrumentacao.pdf) | [PDF](apresentacoes/sensores-instrumentacao.pdf) · [Canva](https://www.canva.com/d/tAtzU7RQ8la_V4R) | Instrumentação, bancada, controle de temperatura e supervisão. |
| Automação Industrial | [Relatório de Automação](relatorios/automacao-industrial.pdf) | [PDF](apresentacoes/automacao-industrial.pdf) · [Canva](https://www.canva.com/d/j1QznBZ-TugOrPA) | Mesma base de Sensores, acrescida do CLP, mapa de sinais, 17 redes Ladder e 27 testes funcionais. |

As duas disciplinas utilizam o mesmo conjunto de resultados. Os atalhos das apresentações também estão na pasta [apresentacoes](apresentacoes).

## Vídeo de Automação Industrial

A demonstração de 4 min 48 s apresenta as redes Ladder no CODESYS, o PID e os resultados registrados no ScadaBR. O vídeo tem narração e legendas em português.

- [Vídeo da demonstração (MP4)](video/forno-industrial-codesys.mp4)
- [Legendas editáveis (SRT)](video/forno-industrial-codesys-pt-br.srt)

## Resultados

Ensaio registrado em **12/12/2026**, com **860 registros** no ScadaBR. Os dados térmicos têm origem em um ensaio computacional; a etapa de Automação utilizou o CLP simulado no CODESYS.

| Parâmetro ou indicador | Valor |
| --- | --- |
| Referência de temperatura (setpoint) | 60 °C |
| Ganho proporcional — Kp | 3 %/°C |
| Ganho integral — Ki | 0,04 %/(°C·s) |
| Ganho derivativo — Kd | 10 %·s/°C |
| Temperatura inicial média | 25,3 °C |
| Pico de temperatura | 63,75 °C |
| Sobressinal acima da referência | 3,75 °C |
| Tempo de subida, de 10% a 90% da variação | 83 s |
| Tempo de acomodação na faixa de 58 a 62 °C | 267,6 s após habilitar o aquecimento, com permanência confirmada por 120 s |
| Menor temperatura após a aplicação de carga fria | 56,5 °C |
| Placas contabilizadas | 4 |
| Resposta à vibração | Desligamento do aquecimento e da esteira, com retenção do alarme |
| Testes funcionais do CLP | 27 de 27 aprovados |

O registro abrange aquecimento, pico, acomodação, aplicação de carga fria, recuperação, passagem das placas e atuação da proteção por vibração. Os critérios funcionais foram verificados; a coleta foi encerrada manualmente após o desligamento e o registro do resfriamento.

### Tabelas de registro

| Arquivo | Conteúdo |
| --- | --- |
| [Registros do processo — CSV](resultados/registros.csv) | 860 linhas com data e hora de Manaus, tempo, temperatura, referência, erro, potência PID, ganhos, presença, vibração, aquecimento, esteira, alarme e contagem de placas. |
| [Testes do CLP — CSV](resultados/testes-clp.csv) | 27 cenários com estados das saídas, contagem de placas e resultado de cada teste. |

Os arquivos CSV usam ponto e vírgula como separador e vírgula decimal. Nos sinais digitais, **0 = desligado/ausente** e **1 = ligado/presente**; na coluna de alarme, **1 = alarme ativo**. O tempo decorrido é o valor registrado pelo processo; a data e hora identificam cada aquisição do ScadaBR.

### Gráficos

**Temperatura e referência:** subida, pico, acomodação, carga fria e desligamento.

![Temperatura e referência ao longo do ensaio](resultados/temperatura.png)

| Gráfico complementar | O que apresenta |
| --- | --- |
| [Potência do PID](resultados/potencia-pid.png) | Ação de controle ao longo do ensaio. |
| [Presença, vibração e contagem de placas](resultados/presenca-vibracao.png) | Detalhe dos pulsos e das quatro placas contabilizadas. |
| [Intertravamentos do CLP](resultados/automacao-clp.png) | Relação entre vibração, estado da esteira e retenção do alarme. |

## Licença

[MIT](LICENSE).
