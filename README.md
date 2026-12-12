# Controle PID de Temperatura

## Objetivo

Controlar a temperatura por malha fechada com PID, com supervisão em interface gráfica.

## Metodologia

- Firmware em ESP32 (Arduino IDE) com PID, controle de motor de passo e contagem por sensor.
- Aquecimento por relé de estado sólido SSR-50DA, com temperatura medida pelo termopar tipo K e o módulo MAX6675.
- Interface em Python (Tkinter e Matplotlib) para configuração, monitoramento e registro dos ensaios em CSV.

## Estrutura

Os arquivos de automação e apresentação também estão reunidos neste repositório:

- [`automacao-forno/`](automacao-forno/README.md): Ladder do ISPSoft, projeto do CODESYS, mapa de sinais, scripts e registros dos testes.
- [`apresentacoes/`](apresentacoes/README.md): prévia em PDF e atalho para a apresentação editável no Canva.

```
firmware/    Código do ESP32
interface/   Supervisório em Python
scripts/     Análises e identificação do processo
docs/        Esquemas, listas de materiais e checklists
```

## Integração com ScadaBR

A pasta [`scada/`](scada/README.md) implementa a supervisão baseada em **`firmware/pid_ferro_solda/pid_ferro_solda_v2.ino`**, com ponte serial do ESP32, fonte Modbus TCP, 17 pontos, lista e representação gráfica nativa. A prévia está em [`scada/preview.html`](scada/preview.html) e o pacote de importação em [`scada/scadabr-pid.json`](scada/scadabr-pid.json).

O firmware e a interface originais permanecem disponíveis. Consulte as instruções da integração antes de iniciar o gateway.

## Licença

Distribuído sob a licença MIT. Veja o arquivo [LICENSE](LICENSE).
