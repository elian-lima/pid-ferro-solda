"""Testes isolados: os pacotes abaixo sao fixtures e nunca entram no ScadaBR real."""
import math
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gateway_pid import PidStore, float_words, words_float
from configurar_scada import build_config, DEFINITIONS, POSITIONS
from pymodbus.client import AsyncModbusTcpClient
from pymodbus.datastore import ModbusServerContext
from pymodbus.server import ModbusTcpServer


def fixtures(store):
    for line in ('C,8.0000,0.0500,40.0000,300.0', 'M,19.0,1',
                 'D,1000,26.25,300.0,0.0,0,0', 'E,19.0,0.0,1,0', 'P,42'):
        store.ingest(line)


class ParserTests(unittest.TestCase):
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
        self.assertEqual(len(points), 17)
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
