import importlib.util
import io
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from contextlib import redirect_stdout
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch


class PublisherTests(unittest.TestCase):
    def setUp(self):
        self.psutil = MagicMock()
        spec = importlib.util.spec_from_file_location('publisher_under_test',
                    Path(__file__).resolve().parents[1] / 'publisher/publisher.py')
        self.module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {'psutil': self.psutil, 'paho': MagicMock(),
                                     'paho.mqtt': MagicMock(), 'paho.mqtt.client': MagicMock()}):
            spec.loader.exec_module(self.module)
        self.config = {'sensor_group': 'coretemp', 'sensor_label': 'Package id 0'}

    def test_selects_configured_cpu_sensor(self):
        self.psutil.sensors_temperatures.return_value = {
            'coretemp': [SimpleNamespace(label='Package id 0', current=43.25),
                         SimpleNamespace(label='Core 0', current=60)],
            'acpitz': [SimpleNamespace(label='', current=90)]}
        self.assertEqual(self.module.read_temperature(self.config), 43.25)

    def test_missing_sensor_fails_instead_of_fabricating_reading(self):
        self.psutil.sensors_temperatures.return_value = {}
        with self.assertRaisesRegex(RuntimeError, 'unavailable'):
            self.module.read_temperature(self.config)

    def test_invalid_sensor_reading_fails(self):
        for value in [float('nan'), float('inf'), None, 151]:
            self.psutil.sensors_temperatures.return_value = {
                'coretemp': [SimpleNamespace(label='Package id 0', current=value)]}
            with self.subTest(value=value), self.assertRaises(RuntimeError):
                self.module.read_temperature(self.config)

    def test_publish_requires_broker_acknowledgment(self):
        client = self.module.mqtt.Client.return_value
        client.publish.return_value.is_published.return_value = False
        with self.assertRaisesRegex(RuntimeError, 'not acknowledged'):
            self.module.publish({'username': 'classroom', 'password': 'test', 'broker_ip': '192.0.2.1'}, {})
        client.disconnect.assert_called_once()
        client.loop_stop.assert_called_once()

    def test_read_only_collects_real_value_without_network(self):
        with TemporaryDirectory() as directory:
            config = Path(directory) / 'config.json'
            config.write_text(json.dumps({**self.config, 'source': 'teacher-host'}))
            output = io.StringIO()
            with patch.object(sys, 'argv', ['publisher.py', '--config', str(config), '--read-only']), \
                 patch.object(self.module, 'read_temperature', return_value=43.25), \
                 patch.object(self.module, 'publish') as publish, redirect_stdout(output):
                self.module.main()
            value = json.loads(output.getvalue())
            self.assertEqual(value['cpu_temperature'], 43.25)
            self.assertEqual(value['source'], 'teacher-host')
            self.assertIn('+00:00', value['timestamp'])
            publish.assert_not_called()

    def test_simulation_needs_no_sensor_and_labels_message(self):
        with patch.object(self.module, 'read_temperature') as sensor, \
             patch.object(self.module.random, 'uniform', return_value=67.123) as uniform:
            value = self.module.collect_measurement({'mode': 'simulated', 'source': 'ak12isst'})
        sensor.assert_not_called()
        uniform.assert_called_once_with(45.0, 99.0)
        self.assertEqual(value['cpu_temperature'], 67.12)
        self.assertEqual(value['source'], 'ak12isst-simulated')
        self.assertTrue(value['simulated'])
        self.assertIn('+00:00', value['timestamp'])

    def test_simulated_values_stay_in_requested_range(self):
        for _ in range(500):
            value = self.module.collect_measurement({'mode': 'simulated', 'source': 'host-simulated'})
            self.assertGreaterEqual(value['cpu_temperature'], 45)
            self.assertLessEqual(value['cpu_temperature'], 99)
            self.assertEqual(value['source'], 'host-simulated')

    def test_unknown_mode_is_rejected(self):
        with self.assertRaises(ValueError):
            self.module.collect_measurement({'mode': 'unknown'})


if __name__ == '__main__':
    unittest.main()
