import queue
import time
import unittest
from unittest.mock import patch
from unittest.mock import AsyncMock, Mock

from emberdesk.backend import Device, Reading, Worker
from emberdesk.protocol import DirectBluetoothAdapter


class WorkerTests(unittest.TestCase):
    def setUp(self):
        self.events = queue.Queue()
        self.address = "11:22:33:44:55:66"
        self.connected = False
        self.target = 57.0

        async def connect(address):
            self.connected = True

        async def disconnect():
            self.connected = False

        async def read():
            if not self.connected:
                raise ConnectionError("Disconnected")
            return Reading(56.5, self.target, 78, False, 5, "#d85c37")

        async def set_target(value):
            self.target = value
            return await read()

        self.adapter = Mock(spec=DirectBluetoothAdapter)
        self.adapter.scan = AsyncMock(return_value=[Device(self.address, "Ember Mug")])
        self.adapter.connect = AsyncMock(side_effect=connect)
        self.adapter.disconnect = AsyncMock(side_effect=disconnect)
        self.adapter.read = AsyncMock(side_effect=read)
        self.adapter.set_target = AsyncMock(side_effect=set_target)
        self.adapter.refresh_due.return_value = False
        self.worker = Worker(self.adapter, lambda event, value: self.events.put((event, value)), self.address)
        self.worker.start()

    def tearDown(self):
        self.worker.stop()
        self.worker.thread.join(3)
        self.assertFalse(self.worker.thread.is_alive())

    def until(self, event, predicate=lambda value:True, timeout=4):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            try:
                key, value = self.events.get(timeout=max(.01, end-time.monotonic()))
            except queue.Empty:
                break
            if key == event and predicate(value):
                return value
        self.fail(f"Event {event} was not received")

    def test_change_and_disconnect(self):
        self.until("reading")
        self.worker.send("target", 60)
        self.until("reading", lambda r: r.target==60)
        self.until("notice")
        self.until("write_done")
        self.worker.send("disconnect")
        self.until("status", lambda s: s[0]=="idle")
        self.worker.send("target", 55)
        self.until("error")
        self.assertEqual(self.target,60)

    def test_retry_after_connection_loss(self):
        self.until("reading")
        self.connected = False
        with patch("emberdesk.backend.RETRY_SECONDS", .1):
            self.worker.send("refresh")
            self.until("status", lambda s: s[0]=="offline")
            self.until("status", lambda s: s[0]=="connecting")
            self.until("reading")
        self.assertTrue(self.connected)

    def test_scan_requires_explicit_selection(self):
        self.until("reading")
        self.worker.send("scan")
        devices = self.until("devices")
        self.until("status", lambda s: s[0]=="idle")
        self.assertFalse(self.connected)
        self.worker.send("connect", devices[0].address)
        self.until("reading")
        self.assertTrue(self.connected)

