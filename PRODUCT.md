# Product

Windows system-tray companion for Ember temperature-controlled mugs, inspired by EmberMate. For a Windows desktop user who wants to read mug temperature and adjust heating without opening a phone app. Bluetooth is local; no cloud account or network is required for runtime.

## Platform
Windows 10/11 desktop, Bluetooth LE adapter.

## Stack
Assumed for this implementation: Python 3.12, tkinter, pystray, Pillow, direct Bleak / WinRT. Windows source application; physical mug model is unknown.

## Product principles
- Use the supplied fixed tray and window icon; read temperature in the tray tooltip and open controls with one click.
- Device setup is a separate settings window, opened on first use and via the tray context menu.
- User-configurable background reminders help avoid forgetting a filled mug away from the charger; no claims of sip detection.
- Never show stale readings as live; never automatically replay a write.
- Use supported mug temperature limits. Device selection is explicit; remember the selected address locally.
- Production runtime uses real BLE readings only. Test mocks are confined to tests.
- English is the default application language; Dutch preserves the existing copy. Language is chosen in General settings and applied without restarting the BLE worker or notification engine.
