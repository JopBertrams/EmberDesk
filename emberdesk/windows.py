"""Windows shell identity for taskbar grouping and system notifications."""
import ctypes
import logging
import sys

APP_NAME = "EmberDesk"
APP_ID = "EmberDesk"
LOG = logging.getLogger(__name__)


def register_identity():
    """Set identity before creating any HWNDs; publish the friendly app name.

    Per-user registration needs no elevation. If Windows denies registration,
    still keep the process AppUserModelID and let the existing tray transport run.
    """
    if sys.platform != "win32":
        return
    try:
        set_id = ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID
        set_id.argtypes = [ctypes.c_wchar_p]
        set_id.restype = ctypes.c_long
        hr = set_id(APP_ID)
        if hr < 0:
            LOG.warning("Could not set AppUserModelID: 0x%08X", hr & 0xFFFFFFFF)
    except (AttributeError, OSError):
        LOG.exception("Could not set process identity")
    try:
        import winreg
        from .tray import icon_path
        path = r"Software\Classes\AppUserModelId" + "\\" + APP_ID
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, "DisplayName", 0, winreg.REG_SZ, APP_NAME)
            winreg.SetValueEx(key, "IconUri", 0, winreg.REG_SZ, str(icon_path().resolve()))
    except OSError:
        LOG.exception("Could not register Windows display name")
