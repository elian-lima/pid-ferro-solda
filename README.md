# Controle PID de Temperatura

## Objetivo

Controlar a temperatura por malha fechada com PID, com supervisão em interface gráfica.

## Metodologia

- Firmware em ESP32 (Arduino IDE) com PID, controle de motor de passo e contagem por sensor.
- Aquecimento por relé de estado sólido SSR-50DA, com temperatura medida pelo termopar tipo K e o módulo MAX6675.
- Interface em Python (Tkinter e Matplotlib) para configuração, monitoramento e registro dos ensaios em CSV.

## Estrutura

```
firmware/    Código do ESP32
interface/   Supervisório em Python
scripts/     Análises e identificação do processo
docs/        Esquemas, listas de materiais e checklists
```

## Integração com ScadaBR

A pasta [`scada/`](scada/README.md) acrescenta uma ponte para o protocolo serial original do ESP32, uma fonte Modbus TCP, 17 pontos, lista de supervisão e representação gráfica nativa. A prévia está em [`scada/preview.html`](scada/preview.html) e o pacote de importação em [`scada/scadabr-pid.json`](scada/scadabr-pid.json).

O firmware e a interface originais permanecem disponíveis. Consulte as instruções da integração antes de iniciar o gateway.

## Licença

Distribuído sob a licença MIT. Veja o arquivo [LICENSE](LICENSE).
