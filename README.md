# Forno industrial didático com esteira

Projeto de **Sensores e Instrumentação Eletrônica** e **Automação Industrial**. O ferro de solda representa o forno, o motor representa a movimentação da esteira e os sensores acompanham temperatura, presença de placas e vibração.

Autores: Elian Lima Pererira (2315300010) e Luiz Felipe Souza da Silva (2315300062).

## Conteúdo versionado

| Material | Local |
| --- | --- |
| Firmware ESP32 v2 | [`firmware/pid_ferro_solda/pid_ferro_solda_v2.ino`](firmware/pid_ferro_solda/pid_ferro_solda_v2.ino) |
| Projeto CODESYS com PID usado no ensaio final | [`simulacao/`](simulacao/README.md) |
| Bloco Ladder importável e projeto CODESYS anterior | [`automacao-forno/codesys/`](automacao-forno/codesys/README.md) |
| Apresentações de Sensores e Automação | [`apresentacoes/`](apresentacoes/README.md) |
| Relatórios UEA em PDF | [`relatórios/`](relatórios/LEIA-ME-RELATORIOS.md) |
| Tabelas, gráficos, métricas e registros dos testes | [`resultados/`](resultados/README.md) |

A apresentação e o relatório de Automação contêm a base de Sensores e o complemento de CLP, mapa de sinais, 17 redes Ladder e 27 testes. As duas disciplinas usam os mesmos dados do ensaio.

## Resultados do ensaio final

O ensaio de 12/12/2026 foi realizado em simulação, com PID no CODESYS e histórico no ScadaBR. A referência foi de 60 °C, o pico medido foi de 63,75 °C e quatro placas foram contadas. O histórico consolidado contém 860 registros. As condições de execução e de encerramento estão documentadas em [`resultados/README.md`](resultados/README.md).

O firmware v2 corresponde à bancada de referência; os resultados simulados não comprovam sua execução no ESP32. A versão anterior por histerese está identificada separadamente da versão PID.

## Política do Git

O `.gitignore` admite somente firmware v2, projetos e fontes CODESYS, apresentações, relatórios, resultados e documentação essencial. Interfaces Python, ferramentas de aquisição, ISPSoft, ambientes virtuais, configurações locais, caches e arquivos de execução permanecem apenas na cópia local. O repositório contém os entregáveis acadêmicos; a infraestrutura local completa de execução não faz parte deste recorte.

## Licença

Distribuído sob a licença MIT. Consulte [LICENSE](LICENSE).
