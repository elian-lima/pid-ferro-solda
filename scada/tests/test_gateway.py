"""Testes isolados: os pacotes abaixo sao fixtures e nunca entram no ScadaBR real."""
import asyncio
import math
import sys
import time
import unittest
import tempfile
from types import SimpleNamespace
from unittest.mock import patch
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gateway_pid import PidStore, SerialLogMirror, float_words, words_float, write_status
from configurar_scada import build_config, DEFINITIONS, POSITIONS
from firmware_contract import FIRMWARE, firmware_contract
from pymodbus.client import AsyncModbusTcpClient
from pymodbus.datastore import ModbusServerContext
from pymodbus.server import ModbusTcpServer


def fixtures(store):
    for line in ('C,8.0000,0.0500,40.0000,300.0', 'M,19.0,1',
                 'D,1000,26.25,300.0,0.0,0,0', 'E,19.0,0.0,1,0', 'P,42'):
        store.ingest(line)


class ParserTests(unittest.TestCase):
    def test_locked_status_file_preserves_online_data_and_recovers(self):
        store = PidStore()
        fixtures(store)
        store.serial_name = 'COM_TEST'
        store.commands.append('OFF')
        with tempfile.TemporaryDirectory() as directory:
            args = SimpleNamespace(data_dir=Path(directory), serial='auto')
            with patch.object(Path, 'replace', side_effect=PermissionError('arquivo em uso')):
                self.assertFalse(write_status(args, store))
            self.assertTrue(store.online)
            self.assertEqual(store.serial_name, 'COM_TEST')
            self.assertEqual(store.values['pecas'], 42)
            self.assertEqual(list(store.commands), ['OFF'])
            self.assertTrue(write_status(args, store))
            self.assertFalse(store.status_write_failed)
            self.assertTrue((Path(directory) / 'status.json').is_file())

    def test_protocol_matches_selected_v2_firmware(self):
        contract = firmware_contract()
        self.assertEqual(FIRMWARE.name, 'pid_ferro_solda_v2.ino')
        self.assertEqual(contract['baudrate'], 115200)
        self.assertEqual(contract['pacotes_campos'], {'D': 7, 'C': 5, 'M': 4, 'E': 5, 'P': 2, 'V': 5})
        for command in ('SP', 'KP', 'KI', 'KD', 'RPM', 'SENT', 'MOTOR', 'ZERAR'):
            self.assertIn(command, contract['comandos'])

    def test_original_protocol_nan_and_boot_lines(self):
        store = PidStore()
        self.assertFalse(store.ingest('rst:0x1 (POWERON_RESET)'))
        fixtures(store)
        self.assertTrue(store.online)
        self.assertEqual(store.values['pecas'], 42)
        self.assertEqual(store.values['rpm_calculada'], 0)
        store.ingest('D,1250,nan,300.0,0.0,1,1')
        self.assertFalse(store.validate(3, 0, 2))
        self.assertTrue(store.getValues(1, 3)[0])
        self.assertTrue(store.getValues(1, 4)[0])
        with self.assertRaises(ValueError):
            store.setValues(5, 0, [True])
        store.setValues(5, 0, [False])
        self.assertEqual(list(store.commands), ['OFF'])
        store.ingest('ERRO pare a esteira antes de trocar o sentido')
        self.assertTrue(store.getValues(1, 6)[0])
        store.disconnect()
        self.assertFalse(store.online)
        self.assertEqual(len(store.commands), 0)

    def test_graphical_view_and_permissions_match_gateway(self):
        config = build_config()
        points = {point['xid']: point for point in config['dataPoints']}
        self.assertEqual(len(points), 21)
        self.assertEqual(config['dataSources'][0]['port'], 5021)
        view = config['graphicalViews'][0]
        self.assertEqual(view['anonymousAccess'], 'NONE')
        for component in view['viewComponents']:
            if component['type'] == 'SIMPLE':
                point = points[component['dataPointXid']]
                if component['displayControls']:
                    self.assertEqual(component['settableOverride'], point['pointLocator']['settableOverride'])
                else:
                    self.assertFalse(component['settableOverride'])
            elif component['type'] == 'IMAGE_CHART':
                self.assertTrue(set(component['children'].values()).issubset(points))
        self.assertEqual(len([component for component in view['viewComponents'] if component['type'] == 'SIMPLE']), len(POSITIONS) + 2)
        for key, _, offset, _, writable in DEFINITIONS[:10]:
            point = points['DP_PID_' + key]
            self.assertEqual(point['pointLocator']['offset'], offset)
            self.assertEqual(point['pointLocator']['settableOverride'], writable)


class MonitorTests(unittest.IsolatedAsyncioTestCase):
    async def test_multiple_monitors_receive_bytes_and_input_is_discarded(self):
        mirror = SerialLogMirror()
        server = await asyncio.start_server(mirror.connect, '127.0.0.1', 0)
        clients = []
        try:
            port = server.sockets[0].getsockname()[1]
            for _ in range(2):
                clients.append(await asyncio.open_connection('127.0.0.1', port))
            # The second connection callback has to run before publishing.
            for _ in range(20):
                if len(mirror.clients) == 2:
                    break
                await asyncio.sleep(0.01)
            self.assertEqual(len(mirror.clients), 2)
            clients[0][1].write(b'ON\nMOTOR ON\n')
            await clients[0][1].drain()
            payload = b'D,1000,26.25,300.0,0.0,0,0\n'
            mirror.publish(payload)
            for reader, _ in clients:
                self.assertEqual(await asyncio.wait_for(reader.readexactly(len(payload)), 1), payload)
            mirror.publish(b'P,42\n')
            for reader, _ in clients:
                self.assertEqual(await asyncio.wait_for(reader.readline(), 1), b'P,42\n')
        finally:
            for _, writer in clients:
                writer.close()
                await writer.wait_closed()
            server.close()
            await server.wait_closed()
            await mirror.close()


class TcpTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.store = PidStore()
        self.server = ModbusTcpServer(ModbusServerContext(slaves={1: self.store}, single=False),
                                      address=('127.0.0.1', 0))
        self.assertTrue(await self.server.listen())
        self.client = AsyncModbusTcpClient('127.0.0.1', port=self.server.transport.sockets[0].getsockname()[1])
        self.assertTrue(await self.client.connect())

    async def asyncTearDown(self):
        self.client.close()
        await self.server.shutdown()

    async def test_no_defaults_or_commands_without_hardware(self):
        self.assertEqual((await self.client.read_coils(4, count=1, slave=1)).bits[0], False)
        self.assertTrue((await self.client.read_holding_registers(0, count=2, slave=1)).isError())
        self.assertTrue((await self.client.write_coil(0, True, slave=1)).isError())
        self.assertEqual(list(self.store.commands), [])

    async def test_stops_have_priority_even_when_command_queue_is_full(self):
        fixtures(self.store)
        await self.client.write_coil(0, True, slave=1)
        await self.client.write_coil(1, True, slave=1)
        for _ in range(14):
            self.assertFalse((await self.client.write_registers(2, float_words(300), slave=1)).isError())
        self.assertEqual(len(self.store.commands), 16)
        self.assertFalse((await self.client.write_coil(0, False, slave=1)).isError())
        self.assertEqual(self.store.commands[0], 'OFF')
        self.assertNotIn('ON', self.store.commands)
        self.assertFalse((await self.client.write_coil(1, False, slave=1)).isError())
        self.assertEqual(list(self.store.commands)[:2], ['MOTOR OFF', 'OFF'])
        self.assertNotIn('MOTOR ON', self.store.commands)
        self.assertLessEqual(len(self.store.commands), 16)
        self.store.commands.clear()
        for _ in range(16):
            await self.client.write_registers(2, float_words(300), slave=1)
        self.assertFalse((await self.client.write_coil(0, False, slave=1)).isError())
        self.assertEqual(self.store.commands[0], 'OFF')
        self.assertEqual(len(self.store.commands), 16)

    async def test_float_order_and_confirmed_setpoint(self):
        fixtures(self.store)
        values = await self.client.read_holding_registers(0, count=2, slave=1)
        self.assertEqual(words_float(values.registers), 26.25)
        response = await self.client.write_registers(2, float_words(350), slave=1)
        self.assertFalse(response.isError())
        self.assertEqual(self.store.commands.popleft(), 'SP 350.0000')
        self.assertEqual(words_float((await self.client.read_holding_registers(2, count=2, slave=1)).registers), 300)
        self.store.ingest('C,8.0000,0.0500,40.0000,350.0')
        self.assertEqual(words_float((await self.client.read_holding_registers(2, count=2, slave=1)).registers), 350)
        self.assertTrue((await self.client.write_register(2, 0, slave=1)).isError())
        self.assertTrue((await self.client.write_registers(2, float_words(451), slave=1)).isError())
        self.assertTrue((await self.client.write_registers(8, float_words(math.nan), slave=1)).isError())
        self.assertEqual(list(self.store.commands), [])

    async def test_commands_motor_interlock_and_disconnect(self):
        fixtures(self.store)
        response = await self.client.write_coil(0, True, slave=1)
        self.assertFalse(response.isError())
        self.assertTrue(response.value)
        self.assertEqual(self.store.commands.popleft(), 'ON')
        self.assertFalse((await self.client.read_coils(0, count=1, slave=1)).bits[0])
        self.store.ingest('D,1250,26.25,300.0,10.0,1,0')
        self.assertTrue((await self.client.read_coils(0, count=1, slave=1)).bits[0])
        self.store.ingest('E,19.0,10.0,1,1')
        self.assertTrue((await self.client.write_coil(2, False, slave=1)).isError())
        self.assertFalse((await self.client.write_coil(1, False, slave=1)).isError())
        self.assertEqual(self.store.commands.popleft(), 'MOTOR OFF')
        self.store.ingest('E,19.0,0.0,1,0')
        self.assertFalse((await self.client.write_coil(2, False, slave=1)).isError())
        self.assertEqual(self.store.commands.popleft(), 'SENT 0')
        self.assertFalse((await self.client.write_coil(5, True, slave=1)).isError())
        self.assertEqual(self.store.commands.popleft(), 'ZERAR')
        count = await self.client.read_holding_registers(16, count=2, slave=1)
        self.assertEqual(count.registers, [0, 42])
        self.store.last_data = time.monotonic() - 4
        self.assertTrue((await self.client.read_holding_registers(0, count=2, slave=1)).isError())
        self.assertFalse((await self.client.read_coils(4, count=1, slave=1)).bits[0])


if __name__ == '__main__':
    unittest.main()
