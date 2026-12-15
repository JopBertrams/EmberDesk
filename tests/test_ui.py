"""Tk interaction regression tests with mocked Bluetooth and shell transport."""
import time
import tkinter as tk
import unittest
from unittest.mock import Mock, patch

from emberdesk.backend import Reading
from emberdesk.i18n import get_language, set_language
from emberdesk.ui import App


class ControlTests(unittest.TestCase):
    def start_app(self, config=None):
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f'No Tk display: {exc}')
        # Mock only the boundary. All widgets, settings and alert logic are real.
        with patch('emberdesk.ui.Worker'), patch('emberdesk.ui.Tray'), \
             patch('emberdesk.ui.settings.load', return_value=config or {}), \
             patch('emberdesk.ui.settings.save'):
            self.app = App(root)
        self.root = root
        self.addCleanup(set_language, "en")
        self.addCleanup(self.app.quit)
        return self.app

    def connected_app(self):
        a = self.start_app({'address': '11:22:33:44:55:66', 'name': 'Ember Mug 2', 'language': 'nl'})
        a.display_reading(Reading(56.5, 57, 78, False, 5, '#d85c37'))
        self.root.update_idletasks()
        return a

    def test_stepper_requires_apply_and_keeps_confirmed_target(self):
        a = self.connected_app()
        self.assertEqual(a.edit.get(), '57,0')
        self.assertTrue(a.apply_button.instate(['disabled']))
        a.plus.invoke()
        a.plus.invoke()
        self.assertEqual(a.edit.get(), '58,0')
        self.assertEqual(a.target_text.get(), 'Actief: 57 °C')
        a.worker.send.assert_not_called()
        a.display_reading(Reading(56.6, 57, 77, False, 5))
        self.assertEqual(a.edit.get(), '58,0')  # polling must not erase a draft
        a.apply_button.invoke()
        a.worker.send.assert_called_once_with('target', 58)
        self.assertTrue(a.plus.instate(['disabled']))
        a.display_reading(Reading(56.6, 58, 77, False, 5))
        a.writing = False
        a._controls()
        self.assertEqual(a.target_text.get(), 'Actief: 58 °C')
        self.assertTrue(a.apply_button.instate(['disabled']))

    def test_bounds_and_decimal_input(self):
        a = self.connected_app()
        a.edit.set('63,0')
        self.assertTrue(a.plus.instate(['disabled']))
        a.step_target(.5)
        self.assertEqual(a.edit.get(), '63,0')
        a.edit.set('49,0')
        self.assertTrue(a.minus.instate(['disabled']))
        a.edit.set('64')
        a.apply()
        a.worker.send.assert_not_called()
        a.edit.set('57,25')
        a.apply()
        a.worker.send.assert_called_once_with('target', 57.25)

    def test_preset_off_and_resume(self):
        a = self.connected_app()
        a.preset(60)
        a.worker.send.assert_called_with('target', 60)
        a.display_reading(Reading(58, 60, 78, False, 5))
        a.writing = False
        a._controls()
        a.off.invoke()
        a.worker.send.assert_called_with('target', 0)
        a.display_reading(Reading(58, 0, 78, False, 7))
        a.writing = False
        a._controls()
        self.assertEqual(a.edit.get(), 'Uit')
        self.assertEqual(a.target_text.get(), 'Actief: uit')
        self.assertTrue(a.apply_button.instate(['disabled']))
        a.plus.invoke()
        self.assertEqual(a.edit.get(), '60,0')
        self.assertFalse(a.apply_button.instate(['disabled']))

    def test_disconnected_and_stale_values(self):
        a = self.connected_app()
        old = a.reading
        a.display_reading(Reading(20, 0, 1, False, 1), time.monotonic()-60)
        self.assertEqual(a.reading, old)
        a._status('offline', 'Connection lost')
        self.assertEqual(a.temp_text.get(), '—')
        self.assertEqual(a.edit.get(), '—')
        self.assertEqual(a.target_entry.cget('state'), 'disabled')
        a.plus.invoke()
        a.worker.send.assert_not_called()

    def test_hidden_window_alert_and_settings(self):
        a = self.connected_app()
        a.tray = Mock()
        self.root.withdraw()
        a.engine.configure({'battery': {'enabled': True, 'percent': 25}})
        a.display_reading(Reading(56.5, 57, 20, False, 5))
        title, body = a.tray.notify.call_args.args
        self.assertEqual(title, 'Batterij bijna leeg')
        self.assertTrue(body)
        self.assertEqual(self.root.state(), 'withdrawn')
        a.open_settings()
        self.root.update_idletasks()
        self.assertTrue(a.settings_view.window.winfo_ismapped())
        self.assertEqual(self.root.state(), 'withdrawn')
        a.settings_view.close()

    def test_first_start_opens_setup(self):
        a = self.start_app()
        self.root.update_idletasks()
        self.assertIsNotNone(a.settings_view)
        self.assertIsNone(a.address)
        self.assertEqual(a.target_entry.cget('state'), 'disabled')

    def test_default_english_and_saved_dutch(self):
        a = self.start_app({'address': 'AA', 'name': 'Ember Mug'})
        a.display_reading(Reading(56.5, 57, 78, False, 5))
        self.assertEqual(get_language(), 'en')
        self.assertEqual(a.temp_text.get(), '56.5')
        self.assertEqual(a.edit.get(), '57.0')
        self.assertEqual(a.target_text.get(), 'Active: 57 °C')
        self.assertEqual(a.liquid_text.get(), 'Heating')
        a.open_settings()
        view = a.settings_view
        self.assertEqual(view.window.title(), 'EmberDesk · Settings')
        self.assertEqual(view.tabs.tab(2, 'text'), 'General')
        self.assertEqual(view.language_combo.get(), 'English')
        self.assertEqual(tuple(view.language_combo['values']), ('English', 'Dutch'))

    def test_switch_language_live_preserves_worker_sample_and_draft(self):
        a = self.connected_app()
        a.tray = Mock()
        a.engine.configure({'battery': {'enabled': True, 'percent': 25}})
        a.display_reading(Reading(56.5, 57, 20, False, 5))
        a.tray.notify.reset_mock()
        old_engine, old_worker, old_reading = a.engine, a.worker, a.reading
        old_stamp, old_clock = a.last_read, a.engine.last_sample
        old_latch = a.engine.states['battery'].last_sent
        a.plus.invoke()
        a.open_settings()
        old_view = a.settings_view
        old_view.tabs.select(2)
        old_view.language_combo.current(0)
        # Save the same rule configuration that was active before switching.
        self.root.withdraw()
        with patch('emberdesk.ui.settings.save') as save:
            old_view.save()
        self.assertEqual(save.call_args.args[0]['language'], 'en')
        self.assertIs(a.worker, old_worker)
        self.assertIs(a.engine, old_engine)
        self.assertIs(a.reading, old_reading)
        self.assertEqual(a.last_read, old_stamp)
        self.assertEqual(a.engine.last_sample, old_clock)
        self.assertEqual(a.engine.states['battery'].last_sent, old_latch)
        a.worker.send.assert_not_called()
        a.tray.notify.assert_not_called()
        a.tray.refresh_language.assert_called_once_with(old_reading)
        self.assertEqual(self.root.state(), 'withdrawn')
        self.assertEqual(a.edit.get(), '57.5')
        self.assertEqual(a.target_text.get(), 'Active: 57 °C')
        self.assertEqual(a.settings_view.tabs.index('current'), 2)
        self.assertEqual(a.settings_view.language_combo.get(), 'English')
        # Switch back without restarting; the original Dutch copy returns.
        a.settings_view.language_combo.current(1)
        with patch('emberdesk.ui.settings.save'):
            a.settings_view.save()
        self.assertEqual(a.edit.get(), '57,5')
        self.assertEqual(a.liquid_text.get(), 'Verwarmt')
        self.assertEqual(a.settings_view.language_combo.get(), 'Nederlands')
        self.assertEqual(a.settings_view.tabs.tab(2, 'text'), 'Algemeen')

    def test_unsaved_language_is_not_applied_and_failed_save_rolls_back(self):
        a = self.connected_app()
        a.open_settings()
        view = a.settings_view
        view.language_combo.current(0)
        with patch('emberdesk.ui.settings.save', side_effect=OSError('read only')):
            view.save()
        self.assertEqual(a.cfg['language'], 'nl')
        self.assertEqual(get_language(), 'nl')
        self.assertIs(a.settings_view, view)
        with patch('emberdesk.ui.messagebox.askyesno', return_value=False) as confirm:
            view.close()
            confirm.assert_called_once()
        self.assertIs(a.settings_view, view)
        with patch('emberdesk.ui.messagebox.askyesno', return_value=True):
            view.close()
        self.assertIsNone(a.settings_view)
        self.assertEqual(get_language(), 'nl')

    def test_queued_worker_messages_follow_new_language(self):
        a = self.connected_app()
        a.open_settings()
        a.settings_view.language_combo.current(0)
        with patch('emberdesk.ui.settings.save'):
            a.settings_view.save()
        a._status('offline', 'Connection lost')
        a.info('Not connected. The change was not sent.', True)
        self.assertEqual(a.liquid_text.get(), 'Connection lost')
        self.assertEqual(a.message.get(), 'Not connected. The change was not sent.')
        a.settings_view.language_combo.current(1)
        with patch('emberdesk.ui.settings.save'):
            a.settings_view.save()
        self.assertEqual(a.liquid_text.get(), 'Verbinding weggevallen')
        a.info('Not connected. The change was not sent.', True)
        self.assertEqual(a.message.get(), 'Niet verbonden. De wijziging is niet verstuurd.')
