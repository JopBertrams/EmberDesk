# EmberDesk 1.0.0 for Windows

[English](#english) · [Nederlands](#nederlands)

## English

A compact, independent Windows 10/11 system tray app inspired by EmberMate for macOS. Communicates directly via Bluetooth Low Energy (BLE) and GATT, with no Ember cloud account or subscription.

### Installation and updates

1. Exit any running instance of EmberDesk using **Quit** in the system tray.
2. Extract the complete ZIP into a **new, clean directory**, for example `C:\Tools\EmberDesk`. Use a different directory temporarily if needed so obsolete files are not left behind.
3. Install [Python 3.12 (64-bit) for Windows](https://www.python.org/downloads/windows/) with the Python Launcher (`py`) if it is not already installed.
4. Run `install.cmd`. It creates `.venv` and installs the three required packages (internet access is required).
5. Open `start.cmd`. Previous pairing, notification and language preferences are loaded from `%LOCALAPPDATA%\EmberDesk\settings.json`. If no mug has been paired, Settings opens automatically. Enable Bluetooth, select **Search**, select your mug and click **Pair mug**.
6. If **Start with Windows** was enabled, open Settings and click **Save** to update the startup path to the new installation directory. After a successful test, the previous installation directory can be removed; do not remove your user settings in `%LOCALAPPDATA%`.

Can't see your mug? Turn it on, disconnect it from your phone and, if necessary, hold the button underneath the mug until the LED flashes blue (some Travel Mugs display `PAIR`). Search again. Some mugs require initial setup using the official app. EmberDesk does not reset your mug. On Windows 11, you can drag the icon from the tray overflow into the visible taskbar notification area if desired.

### Operation

- Left-click the fixed mug icon to open the controls. The tooltip shows the current temperature, confirmed target temperature and battery level. Right-click for **Open EmberDesk**, **Refresh now**, **Settings** and **Quit**. Closing the window or pressing Escape hides it; the app keeps running in the background.
- Temperature, liquid state, battery and charging status share one readout. The target temperature can be set between 49 and 63 °C: use the plus and minus buttons (0.5 °C per step) or type a value. Click **Apply** or press Enter to send a changed value. The **Active** value and selected preset update only once the mug has returned the confirmed setting.
- The four fixed presets and **Off** are sent immediately. Off stops heating; it does not turn the mug off completely. When heating is off, the first plus or minus click selects the last known active target (57 °C if no target is known in the current session).
- **Settings** contains three tabs: **Mug** (pairing and LED color), **Notifications** (reminders and test notification), and **General** (startup and language). The mug selection is stored after a successful connection; notification rules, startup and language are stored on Save.
- A fresh reading is requested every five seconds; push events may trigger an earlier update. Stale data is cleared and controls are disabled. After a disconnect, EmberDesk tries to reconnect after fifteen seconds. Unconfirmed old writes are not replayed. A new search interrupts the existing connection; closing settings without choosing a new mug restores the saved connection.

### Language

English is the default, including for previous installations without a saved language preference. Open **Settings > General > Language**, select **English** or **Dutch**, and click **Save**. Both the main window and settings, tray context menu and tooltip, messages and new notifications switch to the chosen language without restarting the application or reconnecting the mug. Your language choice is saved as `"language": "en"` or `"language": "nl"` in `settings.json`. Changing language alone preserves the current reading, unsent target draft and notification rule state. The Windows notification app name remains **EmberDesk**. System-provided window chrome and native dialog buttons may follow the Windows display language. Installation and build command scripts use English.

### Notifications

Open **Settings > Notifications**, enable the rules you want and click **Save**. All rules are disabled by default on a fresh installation; previous preferences are retained. The values below are configurable defaults. Use **Test notification** to check Windows notification delivery, even without an active mug connection.

| Rule           | Default values                    | Condition / repetition                                                                                                                                         |
| -------------- | --------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Drink reminder | After 20 min; repeat every 15 min | Mug contains liquid and is off the charging coaster; a repeat interval of 0 means once only. Emptying the mug or placing it on the charger begins a new cycle. |
| Low battery    | At or below 25%                   | Off the charger only; one alert until charging or recovery to 3 percentage points above the threshold.                                                         |
| At temperature | 0.5 °C tolerance                  | Liquid present, heating enabled, within tolerance for at least 5 seconds; once per drink cycle/target.                                                         |
| Drink too cold | At or below 45 °C for 2 min       | Filled mug off the charger; one alert until recovery of at least 2 °C above the threshold, emptying or charging.                                               |

The drink reminder is a timer based on measured liquid and charging status, not individual sip detection. A lost connection or more than 20 seconds without a reading pauses the timers: the next fresh reading begins a new waiting period. Unknown optional data does not trigger a rule. One-time notifications remain latched during a disconnect to avoid duplicate alerts; placing the mug on the charging coaster or emptying it may rearm a rule. Timers and notification latches are not stored when the app exits. Configured thresholds are saved. Simultaneous triggers are combined so that notifications do not immediately overwrite each other.

EmberDesk uses native Windows tray notifications through `pystray.Icon.notify` (Shell_NotifyIcon). The application identity, registered display name and notification title are `EmberDesk`; the notification type and explanation are in the body. The main window does not need to be open. Windows notification settings, Do Not Disturb, focus settings and the notification area determine whether and how long a notification is actually shown. Use **Test notification** to check this locally; no active mug connection is required. Old notifications in the notification center are not renamed retroactively.

### Build a standalone Windows executable

Run `build.cmd` on Windows after `install.cmd`. PyInstaller creates `dist\EmberDesk\EmberDesk.exe` and its runtime files. Keep the entire distribution directory; no separate Python installation is needed on the target machine. The executable is unsigned and is not included in this source ZIP.

### How EmberMate communicates

The original project uses SwiftUI `MenuBarExtra` for the macOS menu, CoreBluetooth's `CBCentralManager` for scanning and connecting, and a `CBPeripheralDelegate` for GATT reads, writes and notifications. The mug itself does not use an Apple-specific protocol. Its standard service is:

```text
fc543622-236c-4c94-8fa9-944a3e5353fa
```

The properties are GATT characteristics using the UUID pattern `fc54XXXX-236c-4c94-8fa9-944a3e5353fa`:

| XXXX | Property            | Communication                                                |
| ---- | ------------------- | ------------------------------------------------------------ |
| 0002 | Current temperature | Read, 16-bit unsigned little-endian / 100                    |
| 0003 | Target temperature  | Read / write, same encoding                                  |
| 0004 | Temperature unit    | Read / write (not changed by EmberDesk; UI uses Celsius)     |
| 0007 | Battery             | Read, first byte = percentage, second byte = charging status |
| 0008 | Liquid state        | Read, integer 0–7                                            |
| 0012 | Push event          | Notify; event ID indicates which property changed            |
| 0014 | LED color           | Read / write, four RGBA bytes                                |

For example, 57.0 °C becomes decimal 5700 = `0x1644`. Little-endian yields `44 16`. The direct adapter sends this with `write_gatt_char(TARGET, data, response=True)` and verifies the target temperature read back from the mug. Temperature limits and the 0 command are based on the public Python library; EmberMate itself uses a range of 50–63 °C.

### Code structure

| File                         | Responsibility                                                                      |
| ---------------------------- | ----------------------------------------------------------------------------------- |
| `emberdesk/protocol.py`      | Direct GATT UUIDs, encoding, discovery, pairing, notifications and readback         |
| `emberdesk/backend.py`       | Asynchronous BLE worker, command queue, validated values and reconnection           |
| `emberdesk/ui.py`            | Tk controls, temperature stepper, settings and error messages                       |
| `emberdesk/tray.py`          | Fixed ICO, tooltip, context menu and native notification transport                  |
| `emberdesk/windows.py`       | Windows AppUserModelID and per-user display name and icon registration              |
| `emberdesk/notifications.py` | Notification rules, validation, timers, repetition and hysteresis                   |
| `emberdesk/settings.py`      | Local settings and Windows startup                                                  |
| `emberdesk/i18n.py`          | English source messages, Dutch translations and locale-aware temperature formatting |
| `tests/`                     | Unit and UI regression tests with mocked system boundaries                          |

### Testing

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

All 46 tests passed in a Linux environment with a virtual display. They cover the direct Bluetooth protocol, reconnection, notification rules, Windows identity calls using mocks, target temperature controls, visible/hidden windows and both languages, including live switching and preservation of reminder state. The UI tests require a working Tk display and otherwise skip themselves. Native Windows shell behavior, notification display, executable packaging and physical BLE hardware are not verified here; check the app name, supplied ICO and Windows build locally with **Test notification** and your paired mug. Windows may retain older notifications under the previous identity.

### Sources

- [EmberMate – BluetoothManager.swift](https://github.com/matthewnitschke/EmberMate/blob/master/EmberMate/BluetoothManager.swift)
- [EmberMate – EmberMug.swift](https://github.com/matthewnitschke/EmberMate/blob/master/EmberMate/EmberMug.swift)
- [EmberMate – menu bar](https://github.com/matthewnitschke/EmberMate/blob/master/EmberMate/ember_mateApp.swift)
- [Reverse-engineered Ember GATT documentation](https://github.com/orlopau/ember-mug)
- [python-ember-mug](https://github.com/sopelj/python-ember-mug)
- [pystray – system notifications](https://pystray.readthedocs.io/en/latest/usage.html#displaying-notifications)
- [Bleak Windows backend](https://bleak.readthedocs.io/en/latest/backends/windows.html)

The direct Python implementation was written independently based on documented protocol facts. EmberMate and python-ember-mug have their own MIT licenses. EmberDesk is not affiliated with Ember Technologies.

---

## Nederlands

**EmberDesk 1.0.0 voor Windows**

Een compacte, onafhankelijke Windows 10/11-app in het systeemvak, geïnspireerd op EmberMate voor macOS. Rechtstreeks via Bluetooth Low Energy (BLE) en GATT, zonder Ember-cloud of abonnement.

### Installatie en update

1. Sluit een bestaande EmberDesk-instantie af via **Quit** / **Afsluiten** in het systeemvak.
2. Pak deze volledige ZIP uit in een **nieuwe, schone map**, bijvoorbeeld `C:\Tools\EmberDesk`. Gebruik zo nodig een tijdelijke andere map, zodat oude bestanden niet blijven staan.
3. Installeer [Python 3.12 (64-bit) voor Windows](https://www.python.org/downloads/windows/) inclusief de Python Launcher (`py`), indien nog niet aanwezig.
4. Voer `install.cmd` uit. Dit maakt `.venv` aan en installeert de drie vereiste packages (internet vereist).
5. Open `start.cmd`. Eerdere mokkoppeling, meldingsinstellingen en taalvoorkeur worden ingelezen uit `%LOCALAPPDATA%\EmberDesk\settings.json`. Als er nog geen mok is gekoppeld, opent Instellingen automatisch. Zet Bluetooth aan, kies **Search** / **Zoeken**, selecteer je mok en druk op **Pair mug** / **Mok koppelen**.
6. Als **Start with Windows** / **Starten met Windows** was ingeschakeld, open Settings / Instellingen en druk op **Save** / **Opslaan** om de verwijzing naar de nieuwe installatiemap te vernieuwen. De vorige installatiemap kan na een geslaagde test verwijderd worden; verwijder de map met gebruikersinstellingen in `%LOCALAPPDATA%` niet.

Mok niet zichtbaar? Zet de mok aan, verbreek de verbinding met de telefoon en houd zo nodig de knop onder de mok ingedrukt tot de LED blauw knippert (op sommige Travel Mugs verschijnt `PAIR`). Zoek opnieuw. Sommige mokken vereisen initiële configuratie via de officiële app. De app reset de mok niet. Sleep op Windows 11 desgewenst het pictogram achter het pijltje in het systeemvak naar het zichtbare deel van de taakbalk.

### Bediening

- Links klikken op het vaste mokpictogram opent de bediening. De tooltip toont actuele temperatuur, bevestigde doeltemperatuur en batterij. Rechts klikken opent **EmberDesk openen**, **Nu verversen**, **Instellingen** en **Afsluiten**. Sluiten van het venster of Escape verbergt het venster; de app blijft op de achtergrond draaien.
- Temperatuur, vloeistofstatus, batterij en laadstatus staan in één uitleesvlak. De doeltemperatuur is instelbaar tussen 49 en 63 °C: gebruik de plus- en minknoppen (0,5 °C per stap) of typ een waarde. Klik **Instellen** of druk Enter om een gewijzigde waarde te versturen. De waarde bij **Actief** en de geselecteerde preset worden pas bijgewerkt nadat de mok de instelling heeft teruggegeven.
- De vier vaste presets en **Uit** worden direct verstuurd. Uit stopt de verwarming; het schakelt de mok niet volledig uit. Als verwarmen uit staat, selecteert de eerste plus- of minklik het laatst bekende actieve doel (57 °C als er deze sessie geen bekend doel is).
- In **Instellingen** zijn drie tabbladen: **Mok** (koppeling en LED-kleur), **Meldingen** (herinneringen en testmelding), **Algemeen** (autostart en taal). De mokkeuze wordt na een geslaagde verbinding opgeslagen; meldingsregels, autostart en taal pas via Opslaan.
- Iedere vijf seconden wordt een actuele meting gelezen; push-events kunnen een eerdere update veroorzaken. Verlopen gegevens verdwijnen en bediening wordt uitgeschakeld. Bij verbindingsverlies probeert EmberDesk na vijftien seconden opnieuw te verbinden. Er worden geen onbevestigde oude schrijfacties herhaald. Een nieuwe zoekopdracht onderbreekt de bestaande verbinding; sluiten zonder nieuwe selectie herstelt de opgeslagen verbinding.

### Taal

Engels is de standaardtaal, ook voor bestaande installaties zonder opgeslagen taalvoorkeur. Open **Settings > General > Language** (in het Nederlands: **Instellingen > Algemeen > Taal**), selecteer **Dutch** of **English** (Nederlands of Engels) en klik op **Save** / **Opslaan**. Het hoofdvenster, instellingenvenster, systeemvakmenu, tooltip, foutmeldingen en nieuwe notificaties schakelen direct over, zonder herstart of nieuwe Bluetooth-verbinding. De keuze wordt opgeslagen als `"language": "en"` of `"language": "nl"` in `settings.json`. Alleen wisselen van taal behoudt de huidige meting, een nog niet verstuurde doeltemperatuur en de status van lopende meldingsregels. De app-naam bij Windows-meldingen blijft **EmberDesk**. Systeemonderdelen zoals de titelbalk en standaardknoppen van native dialoogvensters kunnen de Windows-weergavetaal volgen. De installatie- en buildscripts zijn Engelstalig.

### Meldingen

Open **Instellingen > Meldingen** en schakel de gewenste regels in. Druk op **Opslaan**. Alle regels zijn bij een nieuwe installatie uitgeschakeld; bestaande voorkeuren blijven behouden. De waarden in de onderstaande tabel zijn voorstellen die je kunt aanpassen. Gebruik **Testmelding** om de Windows-weergave te controleren, onafhankelijk van een actieve mokverbinding.

| Regel               | Standaardwaarden               | Voorwaarde / herhaling                                                                                            |
| ------------------- | ------------------------------ | ----------------------------------------------------------------------------------------------------------------- |
| Drinkherinnering    | Na 20 min; herhaal elke 15 min | Mok gevuld en naast laadstation; 0 minuten herhaling betekent eenmalig. Leeg of op lader start een nieuwe cyclus. |
| Batterij bijna leeg | Maximaal 25%                   | Alleen naast de lader; één melding tot opladen of herstel tot 3 procentpunt boven grens.                          |
| Op temperatuur      | Marge 0,5 °C                   | Vloeistof aanwezig, verwarming ingeschakeld, minimaal 5 sec binnen marge; eenmaal per drankcyclus/ingesteld doel. |
| Drank te koud       | Maximaal 45 °C gedurende 2 min | Gevulde mok naast lader; één melding tot minimaal 2 °C herstel boven de grens, leeg of op lader.                  |

De drinkherinnering is een timer op basis van de gemeten vloeistof- en laadstatus, geen detectie van individuele slokjes. Een onderbroken verbinding of meer dan 20 seconden zonder meting pauzeert de timers: een volgende verse meting begint een nieuwe wachttijd. Onbekende optionele gegevens activeren geen regel. De eenmalige meldingen blijven tijdens verbindingsverlies gelatcht om dubbele meldingen te vermijden; het plaatsen op het laadstation of leegmaken van de mok kan een regel opnieuw activeren. Timers en meldingslatches worden niet opgeslagen bij het afsluiten van de app. Je ingestelde drempels worden wel opgeslagen. Bij gelijktijdige triggers worden de teksten samengevoegd zodat ze elkaar niet direct overschrijven.

EmberDesk gebruikt de native systeemvakmeldingen van Windows via `pystray.Icon.notify` (Shell_NotifyIcon). De applicatie-identiteit, geregistreerde weergavenaam en titel van een melding zijn `EmberDesk`; het meldingstype en de toelichting staan in de inhoud. Het hoofdvenster hoeft niet open te staan. Windows-instellingen voor meldingen, Niet storen, focus en het systeemvak bepalen of en hoe lang een aangeboden melding daadwerkelijk getoond wordt. Gebruik **Testmelding** om dit lokaal te controleren; er is geen actieve mokverbinding nodig. De naam van oude meldingen in het meldingencentrum verandert niet met terugwerkende kracht.

### Zelf een Windows-executable bouwen

Voer na `install.cmd` op Windows `build.cmd` uit. PyInstaller maakt `dist\EmberDesk\EmberDesk.exe` en de bijbehorende runtimebestanden. Bewaar de volledige distributiemap; dan is geen losse Python-installatie nodig. De EXE is niet ondertekend en is niet in deze ZIP meegeleverd.

### Hoe EmberMate communiceert

Het oorspronkelijke project gebruikt SwiftUI `MenuBarExtra` voor het macOS-menu, `CBCentralManager` uit CoreBluetooth voor het scannen en verbinden, en een `CBPeripheralDelegate` voor GATT-reads, -writes en notificaties. De mug zelf gebruikt geen Apple-specifiek protocol. De standaard-service is:

```text
fc543622-236c-4c94-8fa9-944a3e5353fa
```

De eigenschappen zijn GATT-characteristics met het UUID-patroon `fc54XXXX-236c-4c94-8fa9-944a3e5353fa`:

| XXXX | Eigenschap          | Communicatie                                                           |
| ---- | ------------------- | ---------------------------------------------------------------------- |
| 0002 | Huidige temperatuur | lezen, 16-bit unsigned little-endian / 100                             |
| 0003 | Doeltemperatuur     | lezen / schrijven, zelfde codering                                     |
| 0004 | Temperatuureenheid  | lezen / schrijven (door EmberDesk niet gewijzigd; UI gebruikt Celsius) |
| 0007 | Batterij            | lezen, eerste byte = percentage, tweede byte = laadstatus              |
| 0008 | Vloeistofstatus     | lezen, integer 0–7                                                     |
| 0012 | Push-event          | notify; event-id geeft aan welk gegeven veranderd is                   |
| 0014 | LED-kleur           | lezen / schrijven, vier bytes RGBA                                     |

Bijvoorbeeld 57,0 °C wordt 5700 decimaal = `0x1644`. Little-endian geeft `44 16`. De directe adapter verstuurt dit met `write_gatt_char(TARGET, data, response=True)` en controleert vervolgens de gelezen doeltemperatuur. De temperatuurgrenzen en het 0-commando zijn gebaseerd op de publieke Python-library; EmberMate gebruikt zelf een grens van 50–63 °C.

### Code-indeling

| Bestand                      | Verantwoordelijkheid                                                                 |
| ---------------------------- | ------------------------------------------------------------------------------------ |
| `emberdesk/protocol.py`      | Directe GATT-UUID's, bytecodering, discovery, pairing, notificaties en readback      |
| `emberdesk/backend.py`       | Asynchrone BLE-worker, command queue, gevalideerde waarden en herverbinding          |
| `emberdesk/ui.py`            | Tk-bediening, temperatuurstepper, instellingen en foutmeldingen                      |
| `emberdesk/tray.py`          | Vast ICO, tooltip, contextmenu en native notificatietransport                        |
| `emberdesk/windows.py`       | Windows AppUserModelID en per-user registratie van weergavenaam en icoon             |
| `emberdesk/notifications.py` | Meldingsregels, validatie, timers, herhaling en hysterese                            |
| `emberdesk/settings.py`      | Lokale instellingen en Windows-autostart                                             |
| `emberdesk/i18n.py`          | Engelse bronteksten, Nederlandse vertalingen en taalafhankelijke temperatuurweergave |
| `tests/`                     | Unit- en UI-regressietests met gemockte systeemgrenzen                               |

### Testen

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

De 46 tests zijn geslaagd in een Linux-omgeving met virtueel beeldscherm. Ze testen onder andere de ongewijzigde directe Bluetooth-implementatie, reconnect, notificatieregels, Windows-identiteitsaanroepen via mocks, doeltemperatuur, zichtbare/verborgen vensters en beide talen, inclusief direct omschakelen en behoud van lopende meldingen. De UI-tests vereisen een werkend Tk-display en slaan zichzelf anders over. De werkelijke Windows-shell, meldingsweergave, Windows-build en BLE-hardware zijn hier niet getest; controleer de app-naam, het meegeleverde ICO en de Windows-build lokaal met **Testmelding** en je gekoppelde mok. Windows kan eerdere meldingen onder de oude identiteit in het meldingencentrum laten staan.

### Bronnen

- [EmberMate – BluetoothManager.swift](https://github.com/matthewnitschke/EmberMate/blob/master/EmberMate/BluetoothManager.swift)
- [EmberMate – EmberMug.swift](https://github.com/matthewnitschke/EmberMate/blob/master/EmberMate/EmberMug.swift)
- [EmberMate – menu bar](https://github.com/matthewnitschke/EmberMate/blob/master/EmberMate/ember_mateApp.swift)
- [Reverse-engineered Ember GATT-documentatie](https://github.com/orlopau/ember-mug)
- [python-ember-mug](https://github.com/sopelj/python-ember-mug)
- [pystray - system notifications](https://pystray.readthedocs.io/en/latest/usage.html#displaying-notifications)
- [Bleak Windows-backend](https://bleak.readthedocs.io/en/latest/backends/windows.html)

De directe Python-implementatie is zelfstandig geschreven op basis van de gedocumenteerde protocolfeiten. EmberMate en python-ember-mug hebben hun eigen MIT-licentie. EmberDesk is niet verbonden met Ember Technologies.
