import asyncio
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vibracao import VibrationStore
from configurar_scada import build_config
from pymodbus.client import AsyncModbusTcpClient
from pymodbus.datastore import ModbusServerContext
from pymodbus.server import ModbusTcpServer


class VibrationTests(unittest.IsolatedAsyncioTestCase):
    async def test_packet_mapping_read_only_and_stale_data_over_real_tcp(self):
        store = VibrationStore()
        server = ModbusTcpServer(ModbusServerContext(slaves={1: store}, single=False), address=('127.0.0.1', 0))
        await server.listen()
        client = AsyncModbusTcpClient('127.0.0.1', port=server.transport.sockets[0].getsockname()[1])
        await client.connect()
        try:
            self.assertTrue((await client.read_holding_registers(0, count=1, slave=1)).isError())
            self.assertFalse(store.ingest('D,1000,25,47,0,0,0'))
            self.assertTrue(store.ingest('V,70000,1,0,1'))
            self.assertEqual((await client.read_holding_registers(0, count=5, slave=1)).registers, [1, 1, 4464, 1, 0])
            self.assertEqual((await client.read_coils(0, count=4, slave=1)).bits[:4], [True, True, False, True])
            self.assertTrue((await client.write_register(0, 0, slave=1)).isError())
            self.assertTrue((await client.write_coil(0, False, slave=1)).isError())
            for bad in ('V,1,2,0,1', 'V,-1,0,0,0', 'V,4294967296,0,0,0', 'V,1,1,1', 'V,nan,0,0,0'):
                with self.assertRaises(ValueError):
                    store.ingest(bad)
            self.assertEqual(store.values['eventos'], 70000)
            store.last_data = time.monotonic() - 4
            self.assertTrue((await client.read_holding_registers(0, count=1, slave=1)).isError())
            self.assertFalse((await client.read_coils(3, count=1, slave=1)).bits[0])
            store.disconnect()
            self.assertIsNone(store.values)
        finally:
            client.close()
            await server.shutdown()

    async def test_native_chart_uses_received_detection_and_all_points_are_read_only(self):
        config = build_config()
        points = {p['xid']: p for p in config['dataPoints'] if p['dataSourceXid'] == 'DS_PID_VIBRACAO'}
        self.assertEqual(len(points), 4)
        self.assertTrue(all(not p['pointLocator']['settableOverride'] for p in points.values()))
        self.assertEqual(points['DP_PID_VIB']['pointLocator']['offset'], 0)
        self.assertEqual(points['DP_PID_VIB']['pointLocator']['modbusDataType'], 'TWO_BYTE_INT_UNSIGNED')
        self.assertEqual(points['DP_PID_VIB_EVENTOS']['pointLocator']['modbusDataType'], 'FOUR_BYTE_INT_UNSIGNED')
        charts = [c for c in config['graphicalViews'][0]['viewComponents'] if c['type'] == 'IMAGE_CHART']
        self.assertEqual(len(charts), 2)
        self.assertEqual(charts[1]['children'], {'point1': 'DP_PID_VIB'})


if __name__ == '__main__':
    unittest.main()
