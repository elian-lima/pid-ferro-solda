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

## Licença

Distribuído sob a licença MIT. Veja o arquivo [LICENSE](LICENSE).