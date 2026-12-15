"""Localization coverage for preferences, rule messages and numeric rendering."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from dataclasses import replace
from string import Formatter

from emberdesk import settings
from emberdesk.backend import Reading
from emberdesk.i18n import DUTCH, get_language, normalize_language, number, set_language, tr
from emberdesk.notifications import NotificationEngine, clean_config


class LocalizationTests(unittest.TestCase):
    def setUp(self):
        set_language('en')
        self.addCleanup(set_language, 'en')

    def test_missing_and_invalid_preferences_default_to_english(self):
        for value in (None, '', 'fr', 42, [], {}, True):
            self.assertEqual(normalize_language(value), 'en')
        self.assertEqual(normalize_language('nl'), 'nl')
        self.assertEqual(set_language(None), 'en')
        self.assertEqual(get_language(), 'en')
        self.assertEqual(tr('Settings'), 'Settings')

    def test_catalog_named_arguments_match(self):
        def fields(s):
            return {field for _, field, _, _ in Formatter().parse(s) if field}
        for english, dutch in DUTCH.items():
            with self.subTest(message=english):
                self.assertTrue(dutch)
                self.assertEqual(fields(english), fields(dutch))

    def test_numeric_display(self):
        self.assertEqual(number(56.5, 1), '56.5')
        set_language('nl')
        self.assertEqual(number(56.5, 1), '56,5')
        self.assertEqual(tr('Active: {temperature} °C', temperature=number(57.5)), 'Actief: 57,5 °C')

    def test_validation_in_both_languages(self):
        raw = {'ready': {'enabled': True, 'tolerance': 0.1}}
        for lang, expected in [('en', 'At temperature: temperature tolerance must be between 0.2 and 3.'),
                               ('nl', 'Op temperatuur: temperatuurmarge moet tussen 0,2 en 3 liggen.')]:
            with self.subTest(lang=lang):
                set_language(lang)
                with self.assertRaises(ValueError) as err:
                    clean_config(raw, strict=True)
                self.assertEqual(str(err.exception), expected)

    def test_all_notification_types_in_both_languages(self):
        cfg = {'drink': {'enabled': True, 'minutes': 1}, 'battery': {'enabled': True},
               'ready': {'enabled': True}, 'cold': {'enabled': True, 'minutes': 1}}
        base = Reading(44.5, 57, 20, False, 5)
        for lang, titles in [('en', {'drink': "Don't forget your coffee", 'battery': 'Low battery', 'ready': 'Your drink is at temperature', 'cold': 'Your drink is getting cold'}),
                             ('nl', {'drink': 'Vergeet je koffie niet', 'battery': 'Batterij bijna leeg', 'ready': 'Je drankje is op temperatuur', 'cold': 'Je drankje wordt koud'})]:
            set_language(lang)
            engine = NotificationEngine(cfg)
            alerts = [alert for now in range(0, 61, 5) for alert in engine.observe(base, now)]
            alerts += engine.observe(replace(base, current=56.7), 65)
            alerts += engine.observe(replace(base, current=56.7), 70)
            self.assertEqual({a.key: a.title for a in alerts}, titles)
            self.assertTrue(all(a.message for a in alerts))
            ready = next(a.message for a in alerts if a.key == 'ready')
            self.assertIn('56,7' if lang == 'nl' else '56.7', ready)

    def test_language_preference_survives_reload(self):
        with TemporaryDirectory() as directory:
            data = Path(directory)
            with patch.object(settings, 'DATA', data), patch.object(settings, 'SETTINGS', data / 'settings.json'):
                cfg = {'address': 'AA', 'name': 'Ember Mug', 'notifications': {'drink': {'enabled': True}}}
                settings.save(cfg)
                self.assertEqual(normalize_language(settings.load().get('language')), 'en')
                for lang in ('nl', 'en'):
                    cfg['language'] = lang
                    settings.save(cfg)
                    self.assertEqual(settings.load(), cfg)
                    self.assertEqual(set_language(settings.load().get('language')), lang)
