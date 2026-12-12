"""Confere o contrato serial do arquivo escolhido como firmware da supervisao."""
import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIRMWARE = ROOT / 'firmware' / 'pid_ferro_solda' / 'pid_ferro_solda_v2.ino'
PACKETS = {'D': 7, 'C': 5, 'M': 4, 'E': 5, 'P': 2, 'V': 5}
COMMANDS = {'SP', 'KP', 'KI', 'KD', 'ON', 'OFF', 'RPM', 'SENT', 'MOTOR', 'ZERAR', 'GET', 'VIB_RESET', 'VIB_PARAR'}


def firmware_contract(path=FIRMWARE):
    path = Path(path)
    raw = path.read_bytes()
    source = raw.decode('utf-8-sig')
    formats = re.findall(r'Serial\.printf\("((?:\\.|[^"\\])*)"', source)
    packets = {fmt.split(',')[0]: len(fmt.split(',')) for fmt in formats if ',' in fmt}
    commands = set(re.findall(r'nome\s*==\s*"([A-Z_]+)"', source))
    baud = re.search(r'Serial\.begin\(\s*(\d+)\s*\)', source)
    if not baud or int(baud.group(1)) != 115200:
        raise ValueError('O firmware selecionado nao usa a serial esperada de 115200 baud.')
    if packets != PACKETS:
        raise ValueError(f'Pacotes do firmware diferem do gateway: {packets}. Esperado: {PACKETS}')
    if commands != COMMANDS:
        raise ValueError(f'Comandos do firmware diferem do gateway: {sorted(commands)}')
    return {'arquivo': str(path.relative_to(ROOT)), 'sha256': hashlib.sha256(raw).hexdigest(),
            'baudrate': 115200, 'pacotes_campos': packets, 'comandos': sorted(commands),
            'pinos': {key: int(value) for key, value in re.findall(r'const int (PIN_\w+)\s*=\s*(\d+)', source)}}
