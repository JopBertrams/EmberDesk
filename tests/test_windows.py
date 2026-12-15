import sys
import unittest
from unittest.mock import Mock, MagicMock, patch

from emberdesk.windows import register_identity
from emberdesk.tray import icon_path


class WindowsIdentityTests(unittest.TestCase):
    def test_registration_matches_visible_application_name(self):
        set_id = Mock(return_value=0)
        shell = Mock(shell32=Mock(SetCurrentProcessExplicitAppUserModelID=set_id))
        registry = MagicMock()
        registry.HKEY_CURRENT_USER = 1
        registry.KEY_SET_VALUE = 2
        registry.REG_SZ = 3
        with patch('emberdesk.windows.sys.platform', 'win32'), \
             patch('emberdesk.windows.ctypes.windll', shell, create=True), \
             patch.dict(sys.modules, {'winreg': registry}):
            register_identity()
        set_id.assert_called_once_with('EmberDesk')
        registry.CreateKeyEx.assert_called_once_with(1, r'Software\Classes\AppUserModelId\EmberDesk', 0, 2)
        key = registry.CreateKeyEx.return_value.__enter__.return_value
        registry.SetValueEx.assert_any_call(key, 'DisplayName', 0, 3, 'EmberDesk')
        registry.SetValueEx.assert_any_call(key, 'IconUri', 0, 3, str(icon_path().resolve()))
