import unittest
from unittest.mock import patch, Mock
from types import SimpleNamespace

from emberdesk.backend import Reading
from emberdesk.i18n import set_language
from emberdesk.tray import Tray, icon_path, icon_image


class TrayTests(unittest.TestCase):
    def test_supplied_icon_and_tooltip_remain_separate(self):
        set_language("nl")
        self.addCleanup(set_language, "en")
        self.assertTrue(icon_path().exists())
        self.assertEqual(icon_image().mode, 'RGBA')
        fake = Mock()
        fake.visible = True
        fake.HAS_NOTIFICATION = True
        calls = []
        fake_pystray = SimpleNamespace(Icon=Mock(return_value=fake), Menu=Mock(SEPARATOR=object()), MenuItem=Mock(side_effect=lambda label, action, **kwargs: (label, action, kwargs)))
        with patch.dict('sys.modules', {'pystray': fake_pystray}):
            tray = Tray(lambda *args: calls.append(args))
        self.assertIn('Instellingen', [args[0][0] for args in fake_pystray.MenuItem.call_args_list])
        menu_item = next(c.args for c in fake_pystray.MenuItem.call_args_list if c.args[0]=='Instellingen')
        menu_item[1]()
        self.assertEqual(calls, [('settings', None)])
        initial = fake_pystray.Icon.call_args.args[1]
        fake.icon = initial
        tray.update(Reading(56.5, 57, 78, False, 5))
        self.assertIn('56,5 °C', fake.title)
        self.assertIs(fake.icon, initial)  # No assignment of a generated temperature image.
        self.assertTrue(tray.notify('Title','Message'))
        fake.notify.assert_called_once_with('Title\nMessage', title='EmberDesk')
        set_language('en')
        tray.refresh_language(Reading(56.5, 57, 78, False, 5))
        self.assertIn('Settings', [args[0][0] for args in fake_pystray.MenuItem.call_args_list])
        self.assertIn('56.5 °C | target 57 °C', fake.title)
        fake.visible = False
        self.assertFalse(tray.notify('Title','Message'))
        fake.visible = True
        fake.HAS_NOTIFICATION = False
        self.assertFalse(tray.notify('Title','Message'))
