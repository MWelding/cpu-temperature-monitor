"""Exercise DB failure/replay behavior using stand-ins for external services."""
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'subscriber'))


class DatabaseError(Exception):
    pass


class SubscriberTests(unittest.TestCase):
    def setUp(self):
        connector = MagicMock()
        connector.Error = DatabaseError
        mysql = MagicMock()
        mysql.connector = connector
        modules = {'mysql': mysql, 'mysql.connector': connector,
                   'paho': MagicMock(), 'paho.mqtt': MagicMock(),
                   'paho.mqtt.client': MagicMock()}
        spec = importlib.util.spec_from_file_location('subscriber_under_test', ROOT / 'subscriber/subscriber.py')
        self.module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, modules):
            spec.loader.exec_module(self.module)
        self.client = MagicMock()
        self.message = SimpleNamespace(mid=12, qos=1, payload=json.dumps({
            'timestamp': '2026-12-11T08:00:00Z', 'cpu_temperature': 42, 'source': 'teacher'}).encode())

    def test_ack_after_successful_store(self):
        events = []
        self.client.ack.side_effect = lambda *args: events.append('ack')
        with patch.object(self.module, 'store', side_effect=lambda *args: events.append('store')):
            self.module.on_message(self.client, None, self.message)
        self.assertEqual(events, ['store', 'ack'])

    def test_no_ack_when_database_stays_unavailable(self):
        with patch.object(self.module, 'store', side_effect=DatabaseError('offline')), \
             patch.object(self.module.time, 'sleep'), self.assertLogs(level='ERROR'), \
             self.assertRaises(DatabaseError):
            self.module.on_message(self.client, None, self.message)
        self.client.ack.assert_not_called()

    def test_invalid_message_is_acknowledged_without_database_write(self):
        self.message.payload = b'{}'
        with patch.object(self.module, 'store') as store, self.assertLogs(level='WARNING'):
            self.module.on_message(self.client, None, self.message)
        store.assert_not_called()
        self.client.ack.assert_called_once_with(12, 1)

    def test_store_commits_and_uses_duplicate_safe_parameterized_query(self):
        db = MagicMock()
        measurement = ('2026-12-11 08:00:00', 42, 'teacher')
        with patch.object(self.module, 'connect_db', return_value=db):
            self.module.store(measurement)
        sql, params = db.cursor.return_value.execute.call_args.args
        self.assertIn('ON DUPLICATE KEY UPDATE', sql)
        self.assertEqual(params, measurement)
        db.commit.assert_called_once()
        db.close.assert_called_once()


if __name__ == '__main__':
    unittest.main()
