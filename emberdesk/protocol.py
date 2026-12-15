"""Ember GATT protocol, independently implemented from the public reverse-engineered specification.

Sources: EmberMate/EmberMug.swift; orlopau/ember-mug; python-ember-mug consts.py.
Only standard temperature, battery, liquid-state and LED characteristics are used.
"""
from __future__ import annotations

import asyncio
import contextlib
import logging
import time

from .backend import Device, Reading, validate_target

LOG = logging.getLogger(__name__)


def uuid(code: int) -> str:
    return f"fc54{code:04x}-236c-4c94-8fa9-944a3e5353fa"


SERVICE = uuid(0x3622)
SERVICES = {SERVICE, uuid(0x3621), uuid(0x21a1)}
CURRENT = uuid(2)
TARGET = uuid(3)
BATTERY = uuid(7)
STATE = uuid(8)
PUSH = uuid(0x12)
LED = uuid(0x14)
MANUFACTURER = 0x03C1


def encode_target(value: float) -> bytes:
    return round(validate_target(value) * 100).to_bytes(2, "little")


def decode_temperature(data: bytes) -> float:
    if len(data) != 2:
        raise ValueError("Temperature must consist of two bytes.")
    value = int.from_bytes(data, "little") / 100
    if not 0 <= value <= 150:
        raise ValueError("Invalid temperature received.")
    return value


def decode_battery(data: bytes) -> tuple[int, bool]:
    if len(data) < 2 or data[0] > 100 or data[1] not in (0,1):
        raise ValueError("Invalid battery data.")
    return data[0], data[1] == 1


def encode_led(value: str) -> bytes:
    if not isinstance(value, str) or not value.startswith("#") or len(value) != 7:
        raise ValueError("Invalid LED color.")
    return bytes.fromhex(value[1:]) + b"\xff"


def decode_led(data: bytes) -> str:
    if len(data) != 4:
        raise ValueError("LED color must consist of four bytes.")
    return "#" + data[:3].hex()


def matches(device, adv) -> bool:
    return (MANUFACTURER in adv.manufacturer_data
            or bool(SERVICES & {u.lower() for u in adv.service_uuids})
            or (adv.local_name or device.name or "").casefold().startswith("ember"))


class DirectBluetoothAdapter:
    """Direct Windows WinRT BLE via Bleak, no Ember-specific library in this path."""
    def __init__(self):
        self.devices = {}
        self.client = None
        self.changed = False
        self.lost = False
        self.last_read = 0.0

    async def scan(self):
        from bleak import BleakScanner
        found = await BleakScanner.discover(timeout=5, return_adv=True)
        self.devices = {}
        results = []
        for device, adv in found.values():
            if matches(device, adv):
                self.devices[device.address.casefold()] = device
                results.append(Device(device.address, adv.local_name or device.name or "Ember Mug"))
        return sorted(results, key=lambda x: (x.name.casefold(), x.address))

    async def connect(self, address):
        from bleak import BleakClient, BleakScanner
        await self.disconnect()
        device = self.devices.pop(address.casefold(), None)
        if device is None:
            device = await BleakScanner.find_device_by_address(address, timeout=10)
        if device is None:
            raise ConnectionError("Mug is unreachable.")
        self.lost = False
        self.changed = False
        self.client = BleakClient(device, pair=True, timeout=20,
                                  disconnected_callback=self._disconnected,
                                  winrt={"use_cached_services": False})
        await self.client.connect()
        if not (self.client.services.get_characteristic(CURRENT) and self.client.services.get_characteristic(TARGET)):
            raise RuntimeError("This device has no known Ember temperature characteristics.")
        if self.client.services.get_characteristic(PUSH):
            try:
                await asyncio.wait_for(self.client.start_notify(PUSH, self._notification), 4)
            except Exception:
                # Heartbeat continues if notification subscription is unsupported.
                LOG.debug("Push events unavailable; using polling", exc_info=True)

    def _disconnected(self, client):
        if self.client is client:
            self.lost = True

    def _notification(self, _sender, data):
        if data and data[0] in (1, 2, 3, 4, 5, 7, 8):
            self.changed = True

    def refresh_due(self):
        return self.lost or (self.changed and time.monotonic() - self.last_read >= 2)

    async def _read(self, characteristic):
        if not self.client or self.lost or not self.client.is_connected:
            raise ConnectionError("Bluetooth connection lost.")
        return bytes(await asyncio.wait_for(self.client.read_gatt_char(characteristic), 6))

    async def _optional(self, characteristic, decode):
        if not self.client.services.get_characteristic(characteristic):
            return None
        try:
            return decode(await self._read(characteristic))
        except Exception:
            LOG.debug("Optional characteristic %s unavailable", characteristic, exc_info=True)
            return None

    async def read(self):
        self.changed = False
        current = decode_temperature(await self._read(CURRENT))
        target = decode_temperature(await self._read(TARGET))
        battery = await self._optional(BATTERY, decode_battery)
        state = await self._optional(STATE, lambda d: int.from_bytes(d, "little") if d else None)
        led = await self._optional(LED, decode_led)
        if self.lost or not self.client.is_connected:
            raise ConnectionError("Bluetooth connection lost.")
        self.last_read = time.monotonic()
        return Reading(current, target, battery[0] if battery else None, battery[1] if battery else None, state, led)

    async def _write(self, characteristic, data):
        if not self.client or not self.client.is_connected or self.lost:
            raise ConnectionError("Bluetooth connection lost.")
        await self.client.write_gatt_char(characteristic, data, response=True)

    async def set_target(self, value):
        value = validate_target(value)
        await self._write(TARGET, encode_target(value))
        result = await self.read()
        if abs(result.target - value) > .1:
            raise RuntimeError("Target temperature not confirmed.")
        return result

    async def set_led(self, value):
        await self._write(LED, encode_led(value))
        result = await self.read()
        if result.led is None or result.led.lower() != value.lower():
            raise RuntimeError("LED color not confirmed.")
        return result

    async def disconnect(self):
        client, self.client = self.client, None
        self.changed = self.lost = False
        if client:
            with contextlib.suppress(Exception):
                await asyncio.wait_for(client.disconnect(), 5)
