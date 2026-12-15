"""Pure reminder and connection-loss rules. No Bluetooth, Tk or Windows dependency.

Only fresh samples may trigger reading-based alerts. Unknown state never becomes 'false'
(e.g. an unavailable battery is not proof of charging). No simulated elapsed
battery/drink time during a disconnected interval or suspended computer.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

from .i18n import tr, number

# id: (default, minimum, maximum, integer)
FIELDS = {
    'drink': {'minutes': (20, 1, 180, True), 'repeat': (15, 0, 180, True)},
    'battery': {'percent': (25, 5, 95, True)},
    'ready': {'tolerance': (0.5, 0.2, 3, False)},
    'cold': {'temperature': (45, 20, 63, True), 'minutes': (2, 1, 60, True)},
    'connection_lost': {'repeat': (5, 0, 180, True)},
}
TITLES = {
    'drink': 'Drink reminder', 'battery': 'Low battery',
    'ready': 'At temperature', 'cold': 'Drink too cold',
    'connection_lost': 'Connection lost',
}


def clean_config(raw=None, *, strict=False):
    """Normalize old/corrupt settings; strict mode is used for form validation."""
    raw = raw if isinstance(raw, dict) else {}
    result = {}
    for key, fields in FIELDS.items():
        source = raw.get(key, {})
        source = source if isinstance(source, dict) else {}
        values = {'enabled': source.get('enabled') is True}
        for field, (default, lo, hi, integer) in fields.items():
            value = source.get(field, default)
            try:
                if isinstance(value, bool):
                    raise ValueError
                value = float(str(value).replace(',', '.'))
                if not math.isfinite(value) or not lo <= value <= hi or (integer and not value.is_integer()):
                    raise ValueError
                values[field] = int(value) if integer else value
            except (TypeError, ValueError):
                if strict:
                    raise ValueError(tr('{title}: {field} must be between {lo} and {hi}.', title=tr(TITLES[key]),
                                        field=field_label(field), lo=number(lo), hi=number(hi))) from None
                values[field] = default
        result[key] = values
    return result


def field_label(field):
    return tr({'minutes': 'delay', 'repeat': 'repeat interval', 'percent': 'battery percentage',
               'tolerance': 'temperature tolerance', 'temperature': 'temperature threshold'}[field])


@dataclass(frozen=True)
class Alert:
    key: str
    title: str
    message: str


@dataclass
class RuleState:
    since: float | None = None
    last_sent: float | None = None
    target: float | None = None


class NotificationEngine:
    """State is per connected mug, in memory. All time inputs are monotonic."""
    MAX_GAP = 20

    def __init__(self, config=None):
        self.config = clean_config(config)
        self.reset()

    def configure(self, config):
        new = clean_config(config)
        for key in FIELDS:
            if new[key] != self.config[key]:
                self.states[key] = RuleState()
        self.config = new

    def reset(self):
        self.states = {key: RuleState() for key in FIELDS}
        self.last_sample = None
        self._reset_connection()

    def _reset_connection(self):
        self.had_connection = False
        self.connection_lost = False
        self.states['connection_lost'] = RuleState()

    def connection_status(self, status):
        """Track an outage after a successful connection, across reconnect attempts."""
        if status == 'connected':
            self.had_connection = True
            self.connection_lost = False
            self.states['connection_lost'] = RuleState()
        elif status == 'offline':
            self.connection_lost = self.had_connection
        elif status in ('idle', 'scanning'):
            # Intentional disconnect/search is not an unexpected outage.
            self._reset_connection()
        # 'connecting' preserves the current outage until a fresh reading arrives.

    def observe_connection(self, now):
        """Evaluate the connection rule even when no readings are arriving."""
        rule = self.config['connection_lost']
        if not rule['enabled'] or not self.connection_lost:
            return []
        if self._condition('connection_lost', True, now, repeat=rule['repeat'] * 60):
            return [Alert('connection_lost', tr('Connection lost'),
                          tr('The connection to your Ember Mug has been lost. Check that the mug is on and within Bluetooth range.'))]
        return []

    def pause(self):
        # Do not accumulate time while disconnected; retain the sent latch until
        # a known condition clears it. This prevents reconnect notification spam.
        for key, state in self.states.items():
            if key != 'connection_lost':
                state.since = None
        self.last_sample = None

    def _condition(self, key, active, now, delay=0, repeat=0, *, rearm=True):
        state = self.states[key]
        if active is not True:
            state.since = None
            if active is False and rearm:
                state.last_sent = None
            return False
        if state.since is None:
            state.since = now
        if now - state.since < delay:
            return False
        if state.last_sent is None or (repeat > 0 and now - state.last_sent >= repeat):
            state.last_sent = now
            return True
        return False

    def observe(self, reading, now):
        if self.last_sample is not None and (now < self.last_sample or now - self.last_sample > self.MAX_GAP):
            self.pause()
        self.last_sample = now
        liquid = True if reading.liquid_state in (3, 4, 5, 6, 7) else False if reading.liquid_state == 1 else None
        off_dock = False if reading.charging is True or liquid is False else True if reading.charging is False and liquid is True else None
        alerts = []
        cfg = self.config
        if cfg['drink']['enabled']:
            rule = cfg['drink']
            if self._condition('drink', off_dock, now, rule['minutes'] * 60, rule['repeat'] * 60):
                alerts.append(Alert('drink', tr("Don't forget your coffee"), tr('Your mug has been filled and off the charging coaster for a while. Time for a sip!')))
        if cfg['battery']['enabled']:
            rule = cfg['battery']
            # Three-point hysteresis; charging always rearms this rule.
            if reading.charging is True:
                active = False
            elif reading.charging is not False or reading.battery is None or not 0 <= reading.battery <= 100:
                active = None
            elif reading.battery <= rule['percent']:
                active = True
            elif reading.battery >= rule['percent'] + 3:
                active = False
            else:
                active = None
            if self._condition('battery', active, now):
                alerts.append(Alert('battery', tr('Low battery'), tr('Your Ember has {percent}% battery left. Place the mug on the charging coaster.', percent=reading.battery)))
        if cfg['ready']['enabled']:
            rule = cfg['ready']
            state = self.states['ready']
            target = reading.target
            if liquid is False or target == 0 or (state.target is not None and abs(target - state.target) > 0.1):
                state.since = state.last_sent = None
            state.target = target
            active = (abs(reading.current - target) <= rule['tolerance']) if liquid is True and target > 0 else None
            # Once per drink/target, not every fluctuation around setpoint.
            if self._condition('ready', active, now, 5, rearm=False):
                alerts.append(Alert('ready', tr('Your drink is at temperature'), tr('Your Ember is at {current} °C. Target: {target} °C.', current=number(reading.current), target=number(target))))
        if cfg['cold']['enabled']:
            rule = cfg['cold']
            active = False if off_dock is False else (reading.current <= rule['temperature'] if off_dock is True else None)
            # Hysteresis prevents another alert from tiny temperature changes.
            if off_dock is True and rule['temperature'] < reading.current < rule['temperature'] + 2:
                active = None
            if self._condition('cold', active, now, rule['minutes'] * 60):
                alerts.append(Alert('cold', tr('Your drink is getting cold'), tr('Your Ember is at {current} °C. Drink your coffee or place the mug on the charging coaster.', current=number(reading.current))))
        return alerts
