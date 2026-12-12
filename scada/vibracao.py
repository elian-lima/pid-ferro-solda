"""Le o pacote V no espelho de logs e publica apenas leituras em Modbus TCP."""
import argparse
import asyncio
import json
import logging
import os
import time
import uuid
from pathlib import Path

from pymodbus.datastore import ModbusSequentialDataBlock, ModbusSlaveContext, ModbusServerContext
from pymodbus.server import ModbusTcpServer

ROOT = Path(__file__).resolve().parent
LOG = logging.getLogger('vibracao')


class VibrationStore(ModbusSlaveContext):
    def __init__(self):
        super().__init__(hr=ModbusSequentialDataBlock(0, [0] * 5),
                         co=ModbusSequentialDataBlock(0, [False] * 4), zero_mode=True)
        self.last_data = 0
        self.values = None

    @property
    def online(self):
        return self.last_data > 0 and time.monotonic() - self.last_data < 3

    def disconnect(self):
        self.last_data = 0
        self.values = None

    def ingest(self, line):
        fields = line.strip().split(',')
        if fields[0] != 'V':
            return False
        if len(fields) != 5:
            raise ValueError('Pacote V deve conter eventos, ativa, alarme, detectada')
        events, active, alarm, detected = map(int, fields[1:])
        if not 0 <= events <= 0xFFFFFFFF or any(flag not in (0, 1) for flag in (active, alarm, detected)):
            raise ValueError('Valores de vibracao fora da faixa')
        self.values = dict(eventos=events, ativa=active, alarme=alarm, detectada=detected)
        self.last_data = time.monotonic()
        return True

    def validate(self, fx, address, count=1):
        if fx == 3:
            return self.online and 0 <= address and 0 < count and address + count <= 5
        if fx == 1:
            return 0 <= address and 0 < count and address + count <= 4 and (self.online or address == 3)
        return False  # Nenhuma funcao de escrita e aceita.

    def getValues(self, fx, address, count=1):
        v = self.values or dict(eventos=0, ativa=0, alarme=0, detectada=0)
        if fx == 1:
            values = [bool(v['detectada']), bool(v['ativa']), bool(v['alarme']), self.online]
        else:
            values = [v['detectada'], v['eventos'] >> 16, v['eventos'] & 0xFFFF, v['ativa'], v['alarme']]
        return values[address:address + count]


async def collect(args, store):
    while True:
        writer = None
        try:
            reader, writer = await asyncio.open_connection('127.0.0.1', args.mirror_port)
            LOG.info('Lendo pacotes V no espelho local %s; sem acesso a COM6', args.mirror_port)
            while True:
                raw = await asyncio.wait_for(reader.readline(), 4)
                if not raw:
                    raise ConnectionError('Espelho de logs desconectado')
                try:
                    store.ingest(raw.decode('ascii').strip())
                except (ValueError, UnicodeError) as error:
                    LOG.warning('Pacote ignorado: %s', error)
        except (OSError, TimeoutError, ConnectionError) as error:
            store.disconnect()
            LOG.warning('%s; nova tentativa em 2 s', error)
            await asyncio.sleep(2)
        finally:
            if writer:
                writer.close()


async def run(args):
    args.data_dir.mkdir(parents=True, exist_ok=True)
    store = VibrationStore()
    server = ModbusTcpServer(ModbusServerContext(slaves={1: store}, single=False),
                            address=('127.0.0.1', args.port))
    collector = None
    try:
        if not await server.listen():
            raise OSError(f'Porta {args.port} indisponivel')
        (args.data_dir / 'vibracao-runtime.json').write_text(
            json.dumps(dict(id=os.getpid(), instance=args.instance)), encoding='utf-8')
        collector = asyncio.create_task(collect(args, store))
        LOG.info('Vibracao Modbus TCP 127.0.0.1:%s, unidade 1, somente leitura', args.port)
        while not collector.done():
            state = dict(online=store.online, atualizado_em=time.time(), **(store.values or {}))
            try:
                (args.data_dir / 'vibracao-status.json').write_text(json.dumps(state), encoding='utf-8')
            except OSError:
                pass  # Indisponibilidade do disco nao interrompe a coleta.
            stop = args.data_dir / 'vibracao-stop.txt'
            if stop.exists() and stop.read_text(encoding='utf-8-sig').strip() == args.instance:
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mirror-port', type=int, default=5022)
    parser.add_argument('--port', type=int, default=5023)
    parser.add_argument('--data-dir', type=Path, default=ROOT / 'dados')
    parser.add_argument('--instance', default=uuid.uuid4().hex)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    logging.getLogger('pymodbus').setLevel(logging.CRITICAL)
    try:
        asyncio.run(run(args))
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    main()
