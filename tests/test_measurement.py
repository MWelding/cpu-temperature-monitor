import json
from pathlib import Path
import sys
import unittest
from datetime import datetime
from decimal import Decimal

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'subscriber'))
from measurement import parse_measurement


class MeasurementTests(unittest.TestCase):
    def payload(self, **changes):
        value = {'timestamp': '2026-12-11T10:00:00+02:00',
                 'cpu_temperature': 43.125, 'source': 'teacher-vm'}
        value.update(changes)
        return json.dumps(value).encode()

    def test_timezone_conversion_and_decimal_storage(self):
        timestamp, temperature, source = parse_measurement(self.payload())
        self.assertEqual(timestamp, datetime(2026, 12, 11, 8))
        self.assertEqual(temperature, Decimal('43.12'))
        self.assertEqual(source, 'teacher-vm')

    def test_rejects_bad_temperatures(self):
        for value in [True, '43.5', None, float('nan'), float('inf'), -51, 151]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_measurement(self.payload(cpu_temperature=value))

    def test_rejects_naive_time_and_bad_sources(self):
        for changes in [{'timestamp': '2026-12-11T08:00:00'}, {'source': ''},
                        {'source': ' '}, {'source': 'a' * 101}, {'source': 42}]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                parse_measurement(self.payload(**changes))

    def test_rejects_malformed_and_oversized_messages(self):
        for payload in [b'[]', b'null', b'not-json', b'{}', b' ' * 4097]:
            with self.subTest(payload=payload[:20]), self.assertRaises((ValueError, KeyError)):
                parse_measurement(payload)


if __name__ == '__main__':
    unittest.main()
