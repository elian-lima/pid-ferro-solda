# Projeto CODESYS com PID

Abra [`Forno_PID_Simulado.project`](Forno_PID_Simulado.project) no **CODESYS 3.5 SP21 Patch 4**. O projeto contém o bloco `FB_Forno`, com 17 redes Ladder, o programa `PLC_PRG` e a tarefa cíclica de 20 ms.

- [`PLC_PID.decl.st`](PLC_PID.decl.st): declarações das variáveis e instâncias.
- [`PLC_PID.st`](PLC_PID.st): integração entre as redes Ladder, o PID, a contagem e as condições de falha.
- [`mapa-sinais.csv`](mapa-sinais.csv): mapa dos registradores publicados no ScadaBR.
- [`../automacao-forno/codesys/FB_Forno.xml`](../automacao-forno/codesys/FB_Forno.xml): bloco Ladder em formato PLCopen importável.

No ensaio final, o setpoint foi 60 °C, com Kp = 3, Ki = 0,04 e Kd = 10 nas unidades descritas nos relatórios. A esteira é permitida entre 58 e 62 °C, com operação ativa e sem alarme. Vibração, falha de sensor, sobretemperatura e ausência de novas amostras retiram as permissões. As variáveis são internas e o ensaio utiliza o simulador, sem CLP físico.

Os resultados e os 27 testes da versão PID estão em [`../resultados/`](../resultados/README.md). Os scripts de geração, comunicação e coleta permanecem localmente, fora do versionamento, conforme o recorte do repositório.
