"""Windows notification-area icon and native notification transport."""
from pathlib import Path
import logging
import sys
from PIL import Image

from .windows import APP_NAME
from .i18n import tr, number

LOG = logging.getLogger(__name__)


def icon_path():
    return Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parents[1])) / 'assets' / 'emberdesk.ico'


def icon_image():
    with Image.open(icon_path()) as image:
        return image.convert('RGBA')


class Tray:
    def __init__(self, publish):
        import pystray
        self._pystray = pystray
        self.publish = publish
        self.icon = pystray.Icon(APP_NAME, icon_image(), tr('EmberDesk | not connected'), menu=self._menu())
        self.last = None
        self.icon.run_detached()

    def _menu(self):
        pystray = self._pystray
        return pystray.Menu(
            pystray.MenuItem(tr('Open EmberDesk'), lambda *_: self.publish('show', None), default=True),
            pystray.MenuItem(tr('Refresh now'), lambda *_: self.publish('refresh', None)),
            pystray.MenuItem(tr('Settings'), lambda *_: self.publish('settings', None)),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(tr('Quit'), lambda *_: self.publish('quit', None)),
        )

    def refresh_language(self, reading):
        self.icon.menu = self._menu()
        self.update(reading)

    def update(self, reading):
        if reading is None:
            title = tr('EmberDesk | not connected')
        else:
            current = tr('empty') if reading.liquid_state == 1 else f'{number(reading.current, 1)} °C'
            target = tr('off') if not reading.target else f'{number(reading.target)} °C'
            battery = '' if reading.battery is None else f' | {reading.battery}%'
            title = tr('EmberDesk | {current} | target {target}{battery}', current=current, target=target, battery=battery)
        if title != self.last:
            # Keep the supplied brand icon; live data is in the tooltip.
            self.icon.title = title
            self.last = title

    def notify(self, title, message):
        """Send a native Shell_NotifyIcon notification, even with no visible UI."""
        if not self.icon.HAS_NOTIFICATION or not self.icon.visible:
            return False
        try:
            self.icon.notify(f"{title}\n{message}" if title else message, title=APP_NAME)
            return True
        except Exception:
            LOG.exception('Could not send Windows notification')
            return False

    def stop(self):
        self.icon.stop()
