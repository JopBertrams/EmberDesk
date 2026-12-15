"""Connection-loss alerts without a BLE device or Windows shell."""
import time
import tkinter as tk
import unittest
from unittest.mock import Mock, patch

from emberdesk.backend import Reading
from emberdesk.i18n import set_language
from emberdesk.notifications import NotificationEngine, clean_config
from emberdesk.ui import App


def engine_with_repeat(minutes=5):
    return NotificationEngine({'connection_lost': {'enabled': True, 'repeat': minutes}})


class ConnectionLossTests(unittest.TestCase):
    def setUp(self):
        set_language('en')
        self.addCleanup(set_language, 'en')

    def test_default_and_interval_validation(self):
        self.assertEqual(clean_config()['connection_lost'], {'enabled': False, 'repeat': 5})
        for value in (0, 1, 180):
            raw = {'connection_lost': {'enabled': True, 'repeat': value}}
            self.assertEqual(clean_config(raw, strict=True)['connection_lost']['repeat'], value)
        for value in (-1, 1.5, 181, 'NaN', True):
            raw = {'connection_lost': {'enabled': True, 'repeat': value}}
            with self.assertRaises(ValueError):
                clean_config(raw, strict=True)

    def test_no_alert_at_startup_or_when_disabled(self):
        engine = engine_with_repeat()
        for status in ('connecting', 'offline', 'connecting', 'offline'):
            engine.connection_status(status)
            self.assertEqual(engine.observe_connection(0), [])
        engine = NotificationEngine()
        engine.connection_status('connected')
        engine.connection_status('offline')
        self.assertEqual(engine.observe_connection(0), [])

    def test_once_per_outage_even_during_retries(self):
        engine = engine_with_repeat(0)
        engine.connection_status('connected')
        engine.connection_status('offline')
        self.assertEqual([a.key for a in engine.observe_connection(10)], ['connection_lost'])
        for i in range(1, 10):
            engine.connection_status('connecting')
            engine.pause()
            self.assertEqual(engine.observe_connection(10 + 60*i), [])
            engine.connection_status('offline')
            self.assertEqual(engine.observe_connection(11 + 60*i), [])
        engine.connection_status('connected')
        self.assertEqual(engine.observe_connection(800), [])
        engine.connection_status('offline')
        self.assertEqual(len(engine.observe_connection(801)), 1)

    def test_repeat_without_readings_and_stop_on_recovery(self):
        engine = engine_with_repeat(2)
        engine.connection_status('connected')
        engine.connection_status('offline')
        self.assertEqual(len(engine.observe_connection(10)), 1)
        engine.connection_status('connecting')
        engine.pause()
        self.assertEqual(engine.observe_connection(129), [])
        self.assertEqual(len(engine.observe_connection(130)), 1)
        engine.connection_status('offline')
        self.assertEqual(engine.observe_connection(131), [])
        # A long sleep produces at most one overdue alert, not a backlog.
        self.assertEqual(len(engine.observe_connection(1000)), 1)
        self.assertEqual(engine.observe_connection(1001), [])
        engine.connection_status('connected')
        self.assertEqual(engine.observe_connection(2000), [])
        engine.connection_status('offline')
        self.assertEqual(len(engine.observe_connection(2001)), 1)

    def test_intentional_disconnect_scan_and_new_mug_cancel_outage(self):
        for stop in ('idle', 'scanning', 'reset'):
            with self.subTest(stop=stop):
                engine = engine_with_repeat(1)
                engine.connection_status('connected')
                engine.connection_status('offline')
                self.assertEqual(len(engine.observe_connection(0)), 1)
                if stop == 'reset':
                    engine.reset()
                else:
                    engine.connection_status(stop)
                engine.connection_status('connecting')
                engine.connection_status('offline')
                self.assertEqual(engine.observe_connection(100), [])

    def test_save_unchanged_and_language_switch_do_not_rearm(self):
        engine = engine_with_repeat(1)
        engine.connection_status('connected')
        engine.connection_status('offline')
        alert, = engine.observe_connection(0)
        self.assertEqual(alert.title, 'Connection lost')
        engine.configure(engine.config)
        set_language('nl')
        engine.connection_status('offline')
        self.assertEqual(engine.observe_connection(1), [])
        alert, = engine.observe_connection(60)
        self.assertEqual(alert.title, 'Verbinding weggevallen')
        self.assertIn('Bluetooth-bereik', alert.message)
        engine.configure({'connection_lost': {'enabled': False, 'repeat': 1}})
        self.assertEqual(engine.observe_connection(120), [])


class ConnectionLossUITests(unittest.TestCase):
    def test_settings_and_background_notification_loop(self):
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f'No Tk display: {exc}')
        self.addCleanup(set_language, 'en')
        cfg = {'address': 'AA', 'name': 'Ember Mug', 'language': 'en'}
        with patch('emberdesk.ui.Worker'), patch('emberdesk.ui.settings.load', return_value=cfg), \
             patch('emberdesk.ui.settings.save'):
            app = App(root)
        self.addCleanup(app.quit)
        app.tray = Mock()
        reading = Reading(56.5, 57, 78, False, 5)
        app.display_reading(reading)
        root.withdraw()
        app.open_settings()
        view = app.settings_view
        key = 'connection_lost'
        self.assertFalse(view.enabled[key].get())
        self.assertTrue(view.field_widgets[key][0].instate(['disabled']))
        view.enabled[key].set(True)
        view.toggle_rule(key)
        self.assertFalse(view.field_widgets[key][0].instate(['disabled']))
        view.fields[key, 'repeat'].set('1')
        with patch('emberdesk.ui.settings.save') as save:
            view.save()
        self.assertEqual(save.call_args.args[0]['notifications'][key], {'enabled': True, 'repeat': 1})
        view.close()
        self.assertIsNone(app.settings_view)
        start = time.monotonic()

        def tick(offset, status=None, fresh=False):
            with patch('emberdesk.ui.time.monotonic', return_value=start+offset):
                if status:
                    app.publish('status', (status, 'Connection lost' if status == 'offline' else 'Connecting…'))
                if fresh:
                    app.publish('reading', reading)
                root.after_cancel(app.drain_id)
                app.drain()

        tick(1, 'offline')
        app.tray.notify.assert_called_once()
        self.assertEqual(app.tray.notify.call_args.args[0], 'Connection lost')
        tick(2, 'connecting')
        tick(60)
        self.assertEqual(app.tray.notify.call_count, 1)
        tick(61)
        self.assertEqual(app.tray.notify.call_count, 2)
        tick(62, fresh=True)
        self.assertTrue(app.connected)
        tick(63)
        self.assertEqual(app.tray.notify.call_count, 2)
        tick(64, 'offline')
        self.assertEqual(app.tray.notify.call_count, 3)
        self.assertEqual(root.state(), 'withdrawn')
