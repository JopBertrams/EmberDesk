import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

from emberdesk.backend import validate_target
from emberdesk.protocol import (CURRENT, TARGET, BATTERY, STATE, LED, SERVICE,
    DirectBluetoothAdapter, decode_battery, decode_temperature, encode_target, encode_led, decode_led, matches)


class ProtocolTests(unittest.TestCase):
    def test_exact_uuids(self):
        self.assertEqual(SERVICE, "fc543622-236c-4c94-8fa9-944a3e5353fa")
        self.assertEqual(TARGET, "fc540003-236c-4c94-8fa9-944a3e5353fa")

    def test_temperature_little_endian(self):
        self.assertEqual(encode_target(57), b"\x44\x16")
        self.assertAlmostEqual(decode_temperature(b"\x44\x16"), 57)
        self.assertEqual(encode_target(0), b"\x00\x00")
        self.assertEqual(encode_target(49), b"\x24\x13")

    def test_bounds(self):
        for value in (48.99, 63.01, -1, float("nan"), float("inf")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate_target(value)
        self.assertEqual(validate_target(63), 63)

    def test_malformed_temperature(self):
        for data in (b"", b"\x01", b"\xff\xff"):
            with self.assertRaises(ValueError):
                decode_temperature(data)

    def test_battery(self):
        self.assertEqual(decode_battery(b"\x4e\x01\x12\x00"), (78, True))
        self.assertEqual(decode_battery(b"\x00\x00"), (0, False))
        for data in (b"\x4e", b"\xff\x01", b"\x4e\x02"):
            with self.assertRaises(ValueError):
                decode_battery(data)

    def test_led(self):
        self.assertEqual(encode_led("#d85c37"), b"\xd8\x5c\x37\xff")
        self.assertEqual(decode_led(b"\xd8\x5c\x37\xff"), "#d85c37")
        with self.assertRaises(ValueError):
            encode_led("#oops")

    def test_discovery(self):
        device = SimpleNamespace(name="My coffee mug")
        adv = SimpleNamespace(manufacturer_data={0x03C1:b""}, service_uuids=[], local_name=None)
        self.assertTrue(matches(device, adv))
        adv.manufacturer_data.clear()
        self.assertFalse(matches(device, adv))
        adv.service_uuids = [SERVICE.upper()]
        self.assertTrue(matches(device, adv))


class DirectTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.values = {CURRENT: b"\x44\x16", TARGET: b"\x44\x16", BATTERY: b"\x4e\x01", STATE:b"\x06", LED:b"\xd8\x5c\x37\xff"}
        async def read(uuid):
            return self.values[uuid]
        async def write(uuid, data, *, response):
            self.values[uuid] = bytes(data)
        self.client = SimpleNamespace(is_connected=True, services=SimpleNamespace(get_characteristic=lambda u: u if u in self.values else None), read_gatt_char=AsyncMock(side_effect=read), write_gatt_char=AsyncMock(side_effect=write), disconnect=AsyncMock())
        self.adapter = DirectBluetoothAdapter()
        self.adapter.client = self.client

    async def test_real_adapter_read_and_write(self):
        r = await self.adapter.read()
        self.assertEqual((r.current,r.target,r.battery,r.charging,r.liquid_state,r.led), (57,57,78,True,6,"#d85c37"))
        r = await self.adapter.set_target(60)
        self.assertEqual(r.target, 60)
        self.client.write_gatt_char.assert_awaited_with(TARGET, b"\x70\x17", response=True)
        r = await self.adapter.set_led("#010203")
        self.assertEqual(r.led, "#010203")
        r = await self.adapter.set_target(0)
        self.assertEqual(r.target, 0)

    async def test_unconfirmed_write(self):
        self.client.write_gatt_char.side_effect = None
        with self.assertRaises(RuntimeError):
            await self.adapter.set_target(55)

    async def test_lost_and_optional(self):
        del self.values[LED]
        self.assertIsNone((await self.adapter.read()).led)
        self.adapter._disconnected(self.client)
        self.assertTrue(self.adapter.refresh_due())
        with self.assertRaises(ConnectionError):
            await self.adapter.read()
        await self.adapter.disconnect()
        self.client.disconnect.assert_awaited_once()

    async def test_notification(self):
        self.adapter._notification(None, b"\x05")
        self.assertTrue(self.adapter.refresh_due())
        await self.adapter.read()
        self.assertFalse(self.adapter.refresh_due())
