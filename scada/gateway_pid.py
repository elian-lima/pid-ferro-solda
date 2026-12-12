"""Traduz a serial textual do firmware original em Modbus TCP para o ScadaBR."""
import argparse
import asyncio
import csv
import json
import logging
import math
import os
import struct
import time
import uuid
from collections import deque
from datetime import datetime, timedelta, timezone
from pathlib import Path

import serial
from serial.tools import list_ports
from pymodbus.datastore import ModbusSequentialDataBlock, ModbusSlaveContext, ModbusServerContext
from pymodbus.server import ModbusTcpServer

ROOT = Path(__file__).resolve().parent
MANAUS = timezone(timedelta(hours=-4))
LOG = logging.getLogger('pid_scada')
# Enderecos zero-based, float IEEE754 big-endian, exceto contador e millis (uint32).
FIELDS = {0: 'temperatura', 2: 'setpoint', 4: 'saida', 6: 'kp', 8: 'ki', 10: 'kd',
          12: 'rpm_alvo', 14: 'rpm_calculada', 16: 'pecas', 18: 'millis'}
WRITABLE = {2: ('SP', 0, 450), 6: ('KP', 0, 10000), 8: ('KI', 0, 10000),
            10: ('KD', 0, 10000), 12: ('RPM', 1, 300)}


def float_words(value):
    return list(struct.unpack('>HH', struct.pack('>f', value)))


def words_float(words):
    return struct.unpack('>f', struct.pack('>HH', *words))[0]


def finite(text):
    value = float(text)
    if not math.isfinite(value):
        raise ValueError('Numero nao finito')
    return value


def bit(text):
    value = int(text)
    if value not in (0, 1):
        raise ValueError('Estado binario invalido')
    return bool(value)


class PidStore(ModbusSlaveContext):
    def __init__(self):
        super().__init__(hr=ModbusSequentialDataBlock(0, [0] * 20),
                         co=ModbusSequentialDataBlock(0, [False] * 7), zero_mode=True)
        self.values = {}
        self.commands = deque()
        self.echo = {}
        self.last_data = 0.0
        self.last_error = ''
        self.serial_name = None
        self.status_write_failed = False

    @property
    def online(self):
        return self.last_data > 0 and time.monotonic() - self.last_data < 3

    def disconnect(self):
        self.last_data = 0
        self.values.clear()
        self.commands.clear()
        self.echo.clear()
        self.serial_name = None

    def ingest(self, line):
        parts = line.strip().split(',')
        kind = parts[0]
        update = {}
        if kind == 'D' and len(parts) == 7:
            temperature = float(parts[2])
            if math.isinf(temperature):
                raise ValueError('Temperatura infinita')
            millis = int(parts[1])
            if not 0 <= millis <= 0xFFFFFFFF:
                raise ValueError('Tempo fora da faixa uint32')
            update = dict(millis=millis, temperatura=temperature if math.isfinite(temperature) else None,
                          setpoint=finite(parts[3]), saida=finite(parts[4]),
                          habilitado=bit(parts[5]), falha=bit(parts[6]))
            self.last_data = time.monotonic()
        elif kind == 'C' and len(parts) == 5:
            update = dict(zip(('kp', 'ki', 'kd', 'setpoint'), map(finite, parts[1:])))
        elif kind == 'M' and len(parts) in (3, 4):
            update = dict(rpm_alvo=finite(parts[1]), horario=bit(parts[2]))
        elif kind == 'E' and len(parts) == 5:
            update = dict(rpm_alvo=finite(parts[1]), rpm_calculada=finite(parts[2]),
                          horario=bit(parts[3]), motor=bit(parts[4]))
        elif kind == 'P' and len(parts) == 2:
            count = int(parts[1])
            if not 0 <= count <= 0xFFFFFFFF:
                raise ValueError('Contador fora da faixa uint32')
            update = dict(pecas=count)
        elif line.startswith('ERRO'):
            self.last_error = line
            LOG.warning('ESP32: %s', line)
            return True
        else:
            return False  # Mensagens de boot do ESP32 nao sao telemetria.
        self.values.update(update)
        return True

    def validate(self, fx, address, count=1):
        if fx == 3:
            if not self.online or address < 0 or address + count > 20:
                return False
            return all(self.values.get(FIELDS[reg // 2 * 2]) is not None
                       for reg in range(address, address + count))
        if fx == 16:
            return self.online and address in WRITABLE and count == 2
        if fx == 1:
            if address < 0 or address + count > 7:
                return False
            return all(reg in (4, 5, 6) or (self.online and self.coil(reg) is not None)
                       for reg in range(address, address + count))
        if fx in (5, 15):
            return self.online and address in (0, 1, 2, 5) and count == 1
        return False

    def coil(self, address):
        keys = {0: 'habilitado', 1: 'motor', 2: 'horario', 3: 'falha'}
        if address in keys:
            return self.values.get(keys[address])
        return {4: self.online, 5: False, 6: bool(self.last_error)}.get(address)

    def getValues(self, fx, address, count=1):
        if fx == 5:
            return [self.echo[address]]
        if fx == 1:
            return [bool(self.coil(reg)) for reg in range(address, address + count)]
        registers = []
        for offset, key in FIELDS.items():
            value = self.values.get(key)
            if value is None:
                registers.extend([0, 0])  # validate bloqueia leituras destes campos.
            elif offset in (16, 18):
                registers.extend([(int(value) >> 16) & 0xFFFF, int(value) & 0xFFFF])
            else:
                registers.extend(float_words(value))
        return registers[address:address + count]

    def setValues(self, fx, address, values):
        try:
            self._set_command(fx, address, values)
        except ValueError as error:
            self.last_error = str(error)
            LOG.warning('Comando recusado: %s', error)
            raise

    def _set_command(self, fx, address, values):
        if not self.validate(fx, address, len(values)):
            raise ValueError('Escrita indisponivel')
        if fx in (5, 15) and address in (0, 1) and not bool(values[0]):
            stop = 'OFF' if address == 0 else 'MOTOR OFF'
            actuator_commands = {'ON', 'OFF'} if address == 0 else {'MOTOR ON', 'MOTOR OFF'}
            # Retira acionamentos pendentes deste atuador, evitando religar apos a parada.
            self.commands = deque(command for command in self.commands if command not in actuator_commands)
            if len(self.commands) >= 16:
                self.commands.pop()
            self.commands.appendleft(stop)
            self.echo[address] = False
            return
        if len(self.commands) >= 16:
            raise ValueError('Fila de comandos cheia')
        if fx == 16:
            value = words_float(values)
            command, low, high = WRITABLE[address]
            if not math.isfinite(value) or not low <= value <= high:
                raise ValueError(f'{command} fora de {low} a {high}')
            text = f'{command} {value:.4f}'
        else:
            value = bool(values[0])
            if address == 2 and (self.values.get('motor') or self.values.get('rpm_calculada', 0) > 0):
                raise ValueError('Pare a esteira antes de trocar o sentido')
            if address == 0:
                if value and (self.values.get('falha') or self.values.get('temperatura') is None):
                    raise ValueError('Termopar em falha: aquecimento indisponivel')
                text = 'ON' if value else 'OFF'
            elif address == 1:
                text = 'MOTOR ON' if value else 'MOTOR OFF'
            elif address == 2:
                text = 'SENT 1' if value else 'SENT 0'
            else:
                self.echo[address] = value
                if not value:
                    return
                text = 'ZERAR'
            self.echo[address] = value
        self.commands.append(text)


class SerialLogMirror:
    """Copia a recepcao serial para monitores locais, sem aceitar comandos."""

    def __init__(self):
        self.clients = set()

    async def connect(self, reader, writer):
        self.clients.add(writer)
        try:
            # O monitor e somente leitura: entrada digitada nunca chega ao ESP32.
            while await reader.read(4096):
                pass
        except (ConnectionError, OSError):
            pass
        finally:
            self.clients.discard(writer)
            writer.close()
            try:
                await writer.wait_closed()
            except (ConnectionError, OSError):
                pass

    def publish(self, data):
        for writer in tuple(self.clients):
            if writer.is_closing() or writer.transport.get_write_buffer_size() > 65536:
                self.clients.discard(writer)
                writer.close()
                continue
            writer.write(data)

    async def close(self):
        for writer in tuple(self.clients):
            writer.close()
        self.clients.clear()


def detect_port(requested):
    if requested != 'auto':
        return requested
    candidates = [p.device for p in list_ports.comports() if p.vid is not None]
    if len(candidates) > 1:
        raise RuntimeError('Mais de uma serial USB; informe --serial COMx')
    return candidates[0] if candidates else None


def write_status(args, store, reason=None):
    state = dict(online=store.online, serial=store.serial_name or args.serial, atualizado_em=datetime.now(MANAUS).isoformat(timespec='seconds'),
                 erro=reason or store.last_error, **store.values)
    destination = args.data_dir / 'status.json'
    temporary = destination.with_suffix('.tmp')
    try:
        temporary.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding='utf-8')
        temporary.replace(destination)
    except OSError as error:
        # Leitores/OneDrive podem bloquear o replace no Windows. Isso nao e uma
        # falha serial: preservar a conexao e tentar publicar na proxima volta.
        if not store.status_write_failed:
            LOG.warning('Status em disco indisponivel; serial preservada: %s', error)
        store.status_write_failed = True
        return False
    store.status_write_failed = False
    return True


async def serial_loop(args, store, mirror=None):
    port = None
    buffer = bytearray()
    next_get = 0.0
    last_csv = 0.0
    reported_wait = False
    csv_path = args.data_dir / 'historico_pid.csv'
    try:
        while True:
            try:
                if port is None:
                    store.disconnect()
                    name = detect_port(args.serial)
                    if not name:
                        if not reported_wait:
                            LOG.info('Aguardando ESP32 USB; TCP pronto, sem medicoes.')
                            reported_wait = True
                        write_status(args, store, 'ESP32 USB ausente')
                        await asyncio.sleep(2)
                        continue
                    port = serial.Serial(name, 115200, timeout=0, write_timeout=0.5)
                    store.serial_name = name
                    buffer.clear()
                    reported_wait = False
                    LOG.info('Serial %s aberta a 115200 baud', name)
                    await asyncio.sleep(2)
                    port.reset_input_buffer()
                    port.write(b'GET\n')
                    next_get = time.monotonic() + 2
                incoming = port.read(port.in_waiting)
                if incoming:
                    if mirror is not None:
                        mirror.publish(incoming)
                    buffer.extend(incoming)
                    if len(buffer) > 16384:
                        buffer.clear()
                        raise ValueError('Buffer serial excedido')
                    while b'\n' in buffer:
                        raw, _, remaining = buffer.partition(b'\n')
                        buffer[:] = remaining
                        try:
                            store.ingest(raw.decode('ascii').strip())
                        except (UnicodeError, ValueError) as error:
                            LOG.warning('Linha serial descartada: %s', error)
                if not store.online and time.monotonic() >= next_get:
                    store.commands.clear()
                    port.write(b'GET\n')
                    next_get = time.monotonic() + 2
                if store.online and store.commands:
                    command = store.commands.popleft()
                    store.last_error = ''
                    port.write((command + '\n').encode('ascii'))
                    LOG.info('Comando solicitado pelo ScadaBR: %s', command)
                now = time.monotonic()
                if store.online and now - last_csv >= 1:
                    new = not csv_path.exists() or csv_path.stat().st_size == 0
                    with csv_path.open('a', newline='', encoding='utf-8-sig') as output:
                        writer = csv.writer(output, delimiter=';')
                        keys = ('temperatura', 'setpoint', 'saida', 'kp', 'ki', 'kd', 'habilitado', 'falha',
                                'rpm_alvo', 'rpm_calculada', 'motor', 'horario', 'pecas')
                        if new:
                            writer.writerow(['data_hora', *keys])
                        writer.writerow([datetime.now(MANAUS).isoformat(timespec='seconds'),
                                         *(store.values.get(key) for key in keys)])
                    last_csv = now
                write_status(args, store)
                await asyncio.sleep(0.05)
            except (serial.SerialException, OSError, ValueError, RuntimeError) as error:
                LOG.warning('%s', error)
                store.disconnect()
                write_status(args, store, str(error))
                if port is not None:
                    port.close()
                    port = None
                await asyncio.sleep(2)
    finally:
        if port is not None:
            try:
                port.write(b'OFF\nMOTOR OFF\n')
                port.flush()
            except (serial.SerialException, OSError):
                pass
            port.close()
        store.disconnect()
        write_status(args, store, 'Gateway encerrado')


async def run(args):
    args.data_dir.mkdir(parents=True, exist_ok=True)
    store = PidStore()
    server = ModbusTcpServer(ModbusServerContext(slaves={1: store}, single=False), address=(args.host, args.port))
    collector = None
    monitor_server = None
    mirror = SerialLogMirror()
    try:
        if not await server.listen():
            raise OSError(f'Porta TCP {args.port} indisponivel')
        monitor_server = await asyncio.start_server(mirror.connect, '127.0.0.1', args.monitor_port)
        LOG.info('Logs seriais somente leitura em socket://127.0.0.1:%s', args.monitor_port)
        (args.data_dir / 'runtime.json').write_text(json.dumps({'id': os.getpid(), 'instance': args.instance}), encoding='utf-8')
        LOG.info('Modbus TCP em %s:%s, unidade 1', args.host, args.port)
        collector = asyncio.create_task(serial_loop(args, store, mirror))
        stop_file = args.data_dir / 'stop.txt'
        while not collector.done():
            if stop_file.exists() and stop_file.read_text(encoding='utf-8-sig').strip() == args.instance:
                break
            await asyncio.sleep(0.25)
        if collector.done():
            await collector
    finally:
        if collector:
            collector.cancel()
            try:
                await collector
            except asyncio.CancelledError:
                pass
        await server.shutdown()
        if monitor_server:
            monitor_server.close()
            await monitor_server.wait_closed()
        await mirror.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--serial', default='auto')
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=5021)
    parser.add_argument('--monitor-port', type=int, default=5022,
                        help='Porta TCP local para o monitor de logs somente leitura')
    parser.add_argument('--data-dir', type=Path, default=ROOT / 'dados')
    parser.add_argument('--instance', default=uuid.uuid4().hex, help=argparse.SUPPRESS)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    logging.getLogger('pymodbus').setLevel(logging.WARNING)
    try:
        asyncio.run(run(args))
    except KeyboardInterrupt:
        LOG.info('Gateway encerrado')


if __name__ == '__main__':
    main()
