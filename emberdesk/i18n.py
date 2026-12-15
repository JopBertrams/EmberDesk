"""Application localization. English source messages are stable translation keys.

Only presentation text and numeric formatting depend on the language. Stored
settings, BLE commands, event names, rule identifiers and device names do not.
"""
from __future__ import annotations

DEFAULT_LANGUAGE = "en"
LANGUAGES = ("en", "nl")
_language = DEFAULT_LANGUAGE

DUTCH = {
    "Standby": "Stand-by",
    "Mug is empty": "Mok is leeg",
    "Filling": "Vullen",
    "Cold · heating off": "Koud · verwarming uit",
    "Cooling down": "Koelt af",
    "Heating": "Verwarmt",
    "At temperature": "Op temperatuur",
    "Warm · heating off": "Warm · verwarming uit",
    "Off": "Uit",
    "off": "uit",
    "EmberDesk · Settings": "EmberDesk · Instellingen",
    "Settings": "Instellingen",
    "Pair your mug, choose notifications and configure EmberDesk.": "Koppel je mok, kies meldingen en stel EmberDesk in.",
    "Mug": "Mok",
    "Notifications": "Meldingen",
    "General": "Algemeen",
    "Close": "Sluiten",
    "Save": "Opslaan",
    "Your Ember Mug": "Je Ember Mug",
    "Pair your mug once. EmberDesk remembers your choice and connects automatically afterwards.": "Koppel de mok één keer. EmberDesk onthoudt de keuze en maakt daarna automatisch verbinding.",
    "No mug paired yet": "Nog geen mok gekoppeld",
    "Available mugs": "Beschikbare mokken",
    "Search for an Ember Mug": "Zoek naar een Ember Mug",
    "Search": "Zoeken",
    "Turn on the mug. Disconnect it from your phone if necessary.": "Zet de mok aan. Verbreek zo nodig de verbinding met je telefoon.",
    "Pair mug": "Mok koppelen",
    "Forget mug": "Mok vergeten",
    "Appearance": "Uiterlijk",
    "Change the identification LED color on your mug, if supported by your model.": "Pas de identificatiekleur van de LED op de mok aan, als je model dit ondersteunt.",
    "LED color": "LED-kleur",
    "Change color": "Kleur wijzigen",
    "Start by selecting Search, then choose Pair mug.": "Begin met Zoeken en kies daarna Mok koppelen.",
    "Windows notifications": "Windows-meldingen",
    "Test notification": "Testmelding",
    "These work even when EmberDesk runs in the system tray. Enable the notifications you want to receive.": "Werken ook als EmberDesk alleen in het systeemvak draait. Schakel in wat je wilt ontvangen.",
    "Remind me about a filled mug that is off the charging coaster.": "Herinner me aan een gevulde mok die naast het laadstation staat.",
    "Warn me when the battery is low and the mug is off the charging coaster.": "Waarschuw bij een lage batterij als de mok niet op het laadstation staat.",
    "Notify me once when the drink reaches the set temperature.": "Meld één keer wanneer de drank de ingestelde temperatuur bereikt.",
    "Warn me when a filled mug off the charger stays cold for too long.": "Waarschuw als een gevulde mok naast de lader te lang koud blijft.",
    "After": "Na",
    "Repeat after": "Herhaal na",
    "min (0 = off)": "min (0 = uit)",
    "min (0 = once)": "min (0 = eenmalig)",
    "At or below": "Bij maximaal",
    "Tolerance": "Marge",
    "For": "Gedurende",
    "Fresh readings are required. Windows may suppress notifications.": "Actuele metingen zijn vereist. Windows kan meldingen onderdrukken.",
    "Except for connection loss, notifications require fresh mug readings. Windows may suppress notifications.": "Behalve bij verbindingsverlies zijn actuele metingen vereist. Windows kan meldingen onderdrukken.",
    "Startup": "Opstarten",
    "EmberDesk can start automatically in the background when you sign in to Windows.": "EmberDesk kan automatisch op de achtergrond starten zodra je je aanmeldt bij Windows.",
    "Start with Windows": "Starten met Windows",
    "Connection": "Verbinding",
    "Direct Bluetooth LE connection": "Directe Bluetooth LE-verbinding",
    "All data stays on your PC. No cloud account is required.": "Alle gegevens blijven lokaal op je pc. Er is geen cloudaccount nodig.",
    "No mug found": "Geen mok gevonden",
    "Searching…": "Zoeken…",
    "Paired: {name}": "Gekoppeld: {name}",
    "Remove the saved pairing? You can pair your mug again later.": "De opgeslagen koppeling verwijderen? Je kunt de mok later opnieuw koppelen.",
    "Could not save the Windows startup setting.": "Windows-opstartinstelling kon niet worden opgeslagen.",
    "Save failed. Check the log file.": "Opslaan mislukt. Controleer het logbestand.",
    "Settings saved.": "Instellingen opgeslagen.",
    "Your Windows notifications are set up.": "Je Windows-meldingen zijn ingesteld.",
    "Test notification sent to Windows. Check the notification center.": "Testmelding aangeboden aan Windows. Controleer het meldingencentrum.",
    "System tray notifications are unavailable. Check that EmberDesk is running in the system tray.": "Geen systeemvakmelding beschikbaar. Controleer of EmberDesk in het systeemvak draait.",
    "Unsaved changes": "Niet-opgeslagen wijzigingen",
    "System tray unavailable. The window will remain open.": "Systeemvak niet beschikbaar. Het venster blijft geopend.",
    "Connecting…": "Verbinding maken…",
    "No mug paired": "Geen mok gekoppeld",
    "Not connected": "Niet verbonden",
    "Current temperature": "Huidige temperatuur",
    "Waiting for the mug": "Wacht op de mok",
    "Battery": "Batterij",
    "Unknown": "Onbekend",
    "Target temperature": "Doeltemperatuur",
    "Decrease by 0.5 °C": "0,5 °C lager",
    "Increase by 0.5 °C": "0,5 °C hoger",
    "Apply": "Instellen",
    "49–63 °C · Off stops heating": "49–63 °C · Uit stopt de verwarming",
    "No reading yet": "Nog geen meting",
    "Refresh": "Verversen",
    "Connected": "Verbonden",
    "Connecting to mug…": "Verbinden…",
    "Offline": "Offline",
    "No current reading": "Geen actuele meting",
    "Empty": "Leeg",
    "empty": "leeg",
    "Active: off": "Actief: uit",
    "Active: {temperature} °C": "Actief: {temperature} °C",
    "Unknown status": "Status onbekend",
    "On charging coaster": "Op laadstation",
    "Off charger": "Niet op lader",
    "Updated {time}": "Bijgewerkt {time}",
    "{count} notifications": "{count} meldingen",
    "Time for a sip.": "Tijd voor een slok.",
    "{percent}% remaining.": "{percent}% over.",
    "A notification could not be sent to Windows.": "Een melding kon niet worden aangeboden aan Windows.",
    "Reading expired": "Meting verlopen",
    "Waiting for a fresh reading.": "Wacht op een nieuwe meting.",
    "Could not save settings.": "Instellingen konden niet worden opgeslagen.",
    "Searching for mugs…": "Zoeken naar mokken…",
    "Reconnecting…": "Verbinding herstellen…",
    "Mug not paired": "Mok niet gekoppeld",
    "Mug forgotten. Search again to pair.": "Mok vergeten. Zoek opnieuw om te koppelen.",
    "Refreshing reading…": "Meting wordt vernieuwd…",
    "Enter a temperature between 49 and 63 °C, or choose Off.": "Voer een temperatuur tussen 49 en 63 °C in, of kies Uit.",
    "Choose LED color": "LED-kleur kiezen",
    "Sending change…": "Wijziging versturen…",
    "Bluetooth service stopped. Restart EmberDesk.": "Bluetooth-service gestopt. Start EmberDesk opnieuw.",
    "Connection lost": "Verbinding weggevallen",
    "Warn me if the connection to my mug is lost.": "Waarschuw me als de verbinding met mijn mok wegvalt.",
    "The connection to your Ember Mug has been lost. Check that the mug is on and within Bluetooth range.": "De verbinding met je Ember Mug is weggevallen. Controleer of de mok aanstaat en binnen Bluetooth-bereik is.",
    "Check that the mug is on and not connected to your phone. Retrying in 15 s.": "Controleer of de mok aan staat en niet met je telefoon verbonden is. Nieuwe poging over 15 s.",
    "Not connected yet": "Nog niet verbonden",
    "Choose your mug": "Kies je mok",
    "Put the mug into pairing mode (flashing blue) and search again.": "Zet de mok in koppelmodus (blauw knipperend) en zoek opnieuw.",
    "Search failed": "Zoeken mislukt",
    "Check that Bluetooth is enabled in Windows.": "Controleer of Bluetooth in Windows is ingeschakeld.",
    "Disconnected": "Verbinding verbroken",
    "Not connected. The change was not sent.": "Niet verbonden. De wijziging is niet verstuurd.",
    "Change confirmed by the mug.": "Wijziging bevestigd door de mok.",
    "Change not confirmed. Check the official Ember app and try again.": "Wijziging niet bevestigd. Controleer de officiële Ember-app en probeer opnieuw.",
    "Drink reminder": "Drinkherinnering",
    "Low battery": "Batterij bijna leeg",
    "Drink too cold": "Drank te koud",
    "delay": "wachttijd",
    "repeat interval": "herhaling",
    "battery percentage": "batterijpercentage",
    "temperature tolerance": "temperatuurmarge",
    "temperature threshold": "temperatuurgrens",
    "{title}: {field} must be between {lo} and {hi}.": "{title}: {field} moet tussen {lo} en {hi} liggen.",
    "Don't forget your coffee": "Vergeet je koffie niet",
    "Your mug has been filled and off the charging coaster for a while. Time for a sip!": "Je mok staat al een tijd gevuld naast het laadstation. Tijd voor een slok!",
    "Your Ember has {percent}% battery left. Place the mug on the charging coaster.": "Je Ember heeft nog {percent}% batterij. Zet de mok op het laadstation.",
    "Your drink is at temperature": "Je drankje is op temperatuur",
    "Your Ember is at {current} °C. Target: {target} °C.": "Je Ember is {current} °C. Doel: {target} °C.",
    "Your drink is getting cold": "Je drankje wordt koud",
    "Your Ember is at {current} °C. Drink your coffee or place the mug on the charging coaster.": "Je Ember is {current} °C. Drink je koffie of plaats de mok op het laadstation.",
    "Open EmberDesk": "EmberDesk openen",
    "Refresh now": "Nu verversen",
    "Quit": "Afsluiten",
    "EmberDesk is already running in the system tray.": "EmberDesk draait al in het systeemvak.",
    "EmberDesk could not start. See the log file:": "EmberDesk kon niet starten. Zie het logbestand:",
    "Language": "Taal",
    "Choose the language used by EmberDesk.": "Kies de taal van EmberDesk.",
    "English": "Engels",
    "Dutch": "Nederlands",
    "EmberDesk — Windows tray companion": "EmberDesk — Windows-app voor het systeemvak",
    "Start in the system tray": "Start in het systeemvak",
    "Close without saving changes to notifications, startup or language?": "Sluiten zonder de gewijzigde meldingen, opstartinstelling of taal op te slaan?",
    "EmberDesk | not connected": "EmberDesk | niet verbonden",
    "EmberDesk | {current} | target {target}{battery}": "EmberDesk | {current} | doel {target}{battery}",
}


def normalize_language(value):
    return value if value in LANGUAGES else DEFAULT_LANGUAGE


def set_language(value):
    global _language
    _language = normalize_language(value)
    return _language


def get_language():
    return _language


def tr(message, **values):
    """Translate an English message and interpolate named arguments."""
    template = DUTCH.get(message, message) if _language == "nl" else message
    return template.format(**values) if values else template


def localize_number(text):
    return text.replace(".", ",") if _language == "nl" else text


def number(value, digits=None):
    return localize_number(f"{value:.{digits}f}" if digits is not None else f"{value:g}")
