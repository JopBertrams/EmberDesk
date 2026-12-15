"""EmberDesk entry point."""
import argparse
import ctypes
import logging
from logging.handlers import RotatingFileHandler
import sys
import tkinter as tk
from tkinter import messagebox

from emberdesk.settings import DATA, load
from emberdesk.i18n import set_language, tr


def main():
    set_language(load().get("language"))
    p = argparse.ArgumentParser(description=tr("EmberDesk — Windows tray companion"))
    p.add_argument("--hidden", action="store_true", help=tr("Start in the system tray"))
    args = p.parse_args()
    if sys.platform == "win32":
        # System DPI aware: Tk scales its text using Windows display scaling.
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass
        from ctypes import wintypes
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.CreateMutexW.restype = wintypes.HANDLE
        kernel.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
        handle = kernel.CreateMutexW(None, False, "Local\\EmberDesk.Singleton")
        if handle and ctypes.get_last_error() == 183:
            ctypes.windll.user32.MessageBoxW(None, tr("EmberDesk is already running in the system tray."), "EmberDesk", 0)
            return
    DATA.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(DATA / "emberdesk.log", maxBytes=500_000, backupCount=2, encoding="utf-8")
    logging.basicConfig(level=logging.INFO, handlers=[handler], format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    if sys.platform == "win32":
        from emberdesk.windows import register_identity
        register_identity()
    root = tk.Tk()
    try:
        from emberdesk.ui import App
        App(root, hidden=args.hidden)
        root.mainloop()
    except Exception:
        logging.exception("Application failed")
        messagebox.showerror("EmberDesk", tr("EmberDesk could not start. See the log file:") + f"\n{DATA / 'emberdesk.log'}")
        raise


if __name__ == "__main__":
    main()
