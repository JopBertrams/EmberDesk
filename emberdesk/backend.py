"""Bluetooth adapter and serialized, non-blocking worker. No UI dependencies."""
from __future__ import annotations

import asyncio
import contextlib
import logging
import math
import queue
import threading
import time
from dataclasses import dataclass
from typing import Callable

LOG = logging.getLogger(__name__)
POLL_SECONDS = 5
RETRY_SECONDS = 15


@dataclass(frozen=True)
class Device:
    address: str
    name: str


@dataclass(frozen=True)
class Reading:
    current: float
    target: float
    battery: int | None
    charging: bool | None
    liquid_state: int | None
    led: str | None = None


def validate_target(value: float) -> float:
    value = float(value)
    if not math.isfinite(value) or (value != 0 and not 49 <= value <= 63):
        raise ValueError('Choose 49 to 63 °C, or 0 to turn heating off.')
    return round(value, 2)



class Worker:
    """Owns BLE and asyncio in one thread. UI sends commands, receives immutable messages."""
    def __init__(self, adapter, publish: Callable, address: str | None = None):
        self.adapter = adapter
        self.publish = publish
        self.address = address
        self.commands = queue.Queue()
        self.stop_event = threading.Event()
        self.thread = threading.Thread(target=self._entry, name="EmberDesk-BLE", daemon=True)
        self.connected = False
        self.next_action = 0.0
        self.loop = None
        self.task = None

    def start(self):
        self.thread.start()

    def send(self, command, value=None):
        if not self.stop_event.is_set():
            self.commands.put((command, value))

    def stop(self):
        self.stop_event.set()
        if self.loop and self.task:
            with contextlib.suppress(RuntimeError):
                self.loop.call_soon_threadsafe(self.task.cancel)

    def _entry(self):
        try:
            asyncio.run(self.run())
        except asyncio.CancelledError:
            pass
        except Exception:
            LOG.exception("BLE worker crashed")
            self.publish("error", 'Bluetooth service stopped. Restart EmberDesk.')

    async def _call(self, task, seconds=30):
        return await asyncio.wait_for(task, seconds)

    async def _drop(self):
        self.connected = False
        await self.adapter.disconnect()

    async def _connect(self):
        self.publish("status", ("connecting", 'Connecting…'))
        await self._call(self.adapter.connect(self.address))
        reading = await self._call(self.adapter.read())
        self.connected = True
        self.publish("connected", self.address)
        self.publish("reading", reading)
        self.next_action = time.monotonic() + POLL_SECONDS

    async def _failure(self, error):
        LOG.warning("Bluetooth operation failed: %s", error, exc_info=True)
        self.connected = False
        self.publish("status", ("offline", 'Connection lost'))
        await self._drop()
        self.publish("error", 'Check that the mug is on and not connected to your phone. Retrying in 15 s.')
        self.next_action = time.monotonic() + RETRY_SECONDS

    async def run(self):
        self.loop = asyncio.get_running_loop()
        self.task = asyncio.current_task()
        try:
            if not self.address:
                self.publish("status", ("idle", 'Not connected yet'))
            while not self.stop_event.is_set():
                try:
                    command, value = self.commands.get_nowait()
                except queue.Empty:
                    command = None
                if command == "scan":
                    # No scan while connected: release the link and pause reconnect until explicit selection.
                    await self._drop()
                    self.address = None
                    self.publish("status", ("scanning", 'Searching for mugs…'))
                    try:
                        devices = await self._call(self.adapter.scan(), 15)
                        self.publish("devices", devices)
                        self.publish("status", ("idle", 'Choose your mug' if devices else 'No mug found'))
                        if not devices:
                            self.publish("error", 'Put the mug into pairing mode (flashing blue) and search again.')
                    except Exception:
                        LOG.exception("Scan failed")
                        self.publish("status", ("idle", 'Search failed'))
                        self.publish("error", 'Check that Bluetooth is enabled in Windows.')
                elif command == "connect":
                    await self._drop()
                    self.address = value
                    self.next_action = 0
                elif command == "disconnect":
                    await self._drop()
                    self.address = None
                    self.publish("status", ("idle", 'Disconnected'))
                elif command == "refresh":
                    self.next_action = 0
                elif command in ("target", "led"):
                    if not self.connected:
                        self.publish("error", 'Not connected. The change was not sent.')
                    else:
                        try:
                            fn = self.adapter.set_target if command == "target" else self.adapter.set_led
                            reading = await self._call(fn(value))
                            self.publish("reading", reading)
                            self.publish("notice", 'Change confirmed by the mug.')
                            self.next_action = time.monotonic() + POLL_SECONDS
                        except Exception:
                            LOG.exception("Write failed or was not confirmed")
                            self.publish("error", 'Change not confirmed. Check the official Ember app and try again.')
                            self.next_action = 0
                    self.publish("write_done", None)
                if self.address and (time.monotonic() >= self.next_action or (self.connected and getattr(self.adapter, "refresh_due", lambda: False)())):
                    try:
                        if not self.connected:
                            await self._connect()
                        else:
                            self.publish("reading", await self._call(self.adapter.read()))
                            self.next_action = time.monotonic() + POLL_SECONDS
                    except Exception as error:
                        await self._failure(error)
                await asyncio.sleep(.15)
        finally:
            await self._drop()
            self.loop = self.task = None
