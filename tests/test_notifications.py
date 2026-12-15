import unittest
from dataclasses import replace

from emberdesk.backend import Reading
from emberdesk.notifications import NotificationEngine, clean_config

BASE = Reading(55, 57, 78, False, 5, '#FFFFFF')


def keys(alerts):
    return [a.key for a in alerts]


def feed(engine, reading, start, end, step=5):
    return [(t, key) for t in range(start, end+1, step) for key in keys(engine.observe(reading, t))]


class NotificationTests(unittest.TestCase):
    def test_all_rules_disabled_by_default(self):
        engine = NotificationEngine()
        self.assertEqual(feed(engine, replace(BASE, current=40, battery=2), 0, 1800), [])

    def test_drink_delay_repeat_and_dock_reset(self):
        engine = NotificationEngine({'drink': {'enabled': True, 'minutes': 1, 'repeat': 1}})
        self.assertEqual(feed(engine, BASE, 0, 120), [(60, 'drink'), (120, 'drink')])
        self.assertEqual(feed(engine, replace(BASE, charging=True), 125, 185), [])
        self.assertEqual(feed(engine, BASE, 190, 250), [(250, 'drink')])

    def test_one_reminder_until_empty(self):
        engine = NotificationEngine({'drink': {'enabled': True, 'minutes': 1, 'repeat': 0}})
        self.assertEqual(feed(engine, BASE, 0, 300), [(60, 'drink')])
        engine.observe(replace(BASE, liquid_state=1), 305)
        self.assertEqual(feed(engine, BASE, 310, 370), [(370, 'drink')])

    def test_unknown_liquid_or_charging_never_triggers(self):
        engine = NotificationEngine({'drink': {'enabled': True, 'minutes': 1}})
        self.assertEqual(feed(engine, replace(BASE, liquid_state=None), 0, 120), [])
        self.assertEqual(feed(engine, replace(BASE, charging=None), 125, 245), [])
        self.assertEqual(feed(engine, BASE, 250, 310), [(310, 'drink')])

    def test_disconnected_time_does_not_count_and_reconnect_not_duplicate(self):
        engine = NotificationEngine({'drink': {'enabled': True, 'minutes': 1, 'repeat': 0}})
        self.assertEqual(feed(engine, BASE, 0, 30), [])
        engine.pause()
        self.assertEqual(feed(engine, BASE, 300, 360), [(360, 'drink')])
        engine.pause()
        self.assertEqual(feed(engine, BASE, 800, 900), [])
        engine.observe(replace(BASE, charging=True), 905)
        self.assertEqual(feed(engine, BASE, 910, 970), [(970, 'drink')])

    def test_suspend_gap_does_not_count(self):
        engine = NotificationEngine({'drink': {'enabled': True, 'minutes': 1}})
        self.assertEqual(feed(engine, BASE, 0, 30), [])
        self.assertEqual(feed(engine, BASE, 3600, 3660), [(3660, 'drink')])

    def test_battery_hysteresis_and_rearm_on_charging(self):
        engine = NotificationEngine({'battery': {'enabled': True, 'percent': 25}})
        self.assertEqual(keys(engine.observe(replace(BASE, battery=25), 0)), ['battery'])
        self.assertEqual(keys(engine.observe(replace(BASE, battery=26), 5)), [])
        self.assertEqual(keys(engine.observe(replace(BASE, battery=24), 10)), [])
        self.assertEqual(keys(engine.observe(replace(BASE, battery=None), 15)), [])
        self.assertEqual(keys(engine.observe(replace(BASE, battery=24), 20)), [])
        self.assertEqual(keys(engine.observe(replace(BASE, charging=True, battery=24), 25)), [])
        self.assertEqual(keys(engine.observe(replace(BASE, battery=24), 30)), ['battery'])
        engine.observe(replace(BASE, battery=28), 35)
        self.assertEqual(keys(engine.observe(replace(BASE, battery=25), 40)), ['battery'])

    def test_battery_unknown_charging_no_alert(self):
        engine = NotificationEngine({'battery': {'enabled': True}})
        self.assertEqual(keys(engine.observe(replace(BASE, battery=5, charging=None), 0)), [])
        self.assertEqual(keys(engine.observe(replace(BASE, battery=5, charging=True), 5)), [])

    def test_ready_once_per_target_and_new_drink(self):
        engine = NotificationEngine({'ready': {'enabled': True, 'tolerance': .5}})
        ready = replace(BASE, current=56.7)
        self.assertEqual(keys(engine.observe(ready, 0)), [])
        self.assertEqual(keys(engine.observe(ready, 5)), ['ready'])
        engine.observe(BASE, 10)
        self.assertEqual(feed(engine, ready, 15, 30), [])
        changed = replace(BASE, current=60, target=60)
        self.assertEqual(feed(engine, changed, 35, 40), [(40, 'ready')])
        engine.observe(replace(changed, liquid_state=1), 45)
        self.assertEqual(feed(engine, changed, 50, 55), [(55, 'ready')])

    def test_ready_not_when_heating_disabled_or_empty(self):
        engine = NotificationEngine({'ready': {'enabled': True}})
        self.assertEqual(feed(engine, replace(BASE, current=0, target=0), 0, 30), [])
        self.assertEqual(feed(engine, replace(BASE, current=57, liquid_state=1), 35, 60), [])

    def test_cold_delay_hysteresis_and_rearm(self):
        engine = NotificationEngine({'cold': {'enabled': True, 'temperature': 45, 'minutes': 1}})
        cold = replace(BASE, current=44)
        self.assertEqual(feed(engine, cold, 0, 120), [(60, 'cold')])
        engine.observe(replace(cold, current=46), 125)
        self.assertEqual(feed(engine, cold, 130, 195), [])
        engine.observe(replace(cold, current=48), 200)
        self.assertEqual(feed(engine, cold, 205, 265), [(265, 'cold')])
        self.assertEqual(feed(engine, replace(cold, charging=True), 270, 350), [])

    def test_save_unchanged_preserves_latch_config_change_restarts(self):
        config = {'battery': {'enabled': True, 'percent': 25}}
        engine = NotificationEngine(config)
        low = replace(BASE, battery=15)
        self.assertEqual(keys(engine.observe(low, 0)), ['battery'])
        engine.configure(config)
        self.assertEqual(keys(engine.observe(low, 5)), [])
        engine.configure({'battery': {'enabled': False}})
        self.assertEqual(keys(engine.observe(low, 10)), [])
        engine.configure(config)
        self.assertEqual(keys(engine.observe(low, 15)), ['battery'])

    def test_strict_settings_validation_and_corrupt_json_values(self):
        for invalid in ('NaN', 'inf', '-2', '1.5', True, 'bogus'):
            with self.subTest(invalid=invalid):
                raw = {'drink': {'enabled': True, 'minutes': invalid}}
                with self.assertRaises(ValueError):
                    clean_config(raw, strict=True)
                self.assertEqual(clean_config(raw)['drink']['minutes'], 20)
        self.assertEqual(clean_config({'ready': {'enabled': True, 'tolerance': '0,5'}}, strict=True)['ready']['tolerance'], .5)
        self.assertEqual(clean_config({'drink': []})['drink']['enabled'], False)
        self.assertEqual(clean_config({'drink': {'enabled': 'false'}})['drink']['enabled'], False)

    def test_simultaneous_rules(self):
        engine = NotificationEngine({'drink': {'enabled': True, 'minutes': 1}, 'cold': {'enabled': True, 'temperature': 45, 'minutes': 1}})
        self.assertEqual(feed(engine, replace(BASE, current=40), 0, 60), [(60, 'drink'), (60, 'cold')])


if __name__ == '__main__':
    unittest.main()
