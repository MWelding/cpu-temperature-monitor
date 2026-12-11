import importlib.util
import io
import json
from contextlib import redirect_stdout
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch


class ConfigureTests(unittest.TestCase):
    def test_simulation_configuration_bypasses_missing_sensors(self):
        spec = importlib.util.spec_from_file_location('configure_under_test',
                    Path(__file__).resolve().parents[1] / 'publisher/configure.py')
        module = importlib.util.module_from_spec(spec)
        sensors = MagicMock()
        sensors.sensors_temperatures.side_effect = AssertionError('Sensors must not be queried')
        with patch.dict(sys.modules, {'psutil': sensors}):
            spec.loader.exec_module(module)
        with TemporaryDirectory() as directory:
            with patch.object(module, '__file__', str(Path(directory) / 'configure.py')), \
                 patch.object(sys, 'argv', ['configure.py', '--broker', '10.152.33.191', '--simulate']), \
                 patch('builtins.input', side_effect=['', '', 'ak12isst']), \
                 patch.object(module.getpass, 'getpass', return_value='test-password'), \
                 redirect_stdout(io.StringIO()):
                module.main()
            config = json.loads((Path(directory) / 'publisher-config.json').read_text())
        self.assertEqual(config['mode'], 'simulated')
        self.assertEqual(config['source'], 'ak12isst-simulated')
        self.assertEqual(config['broker_ip'], '10.152.33.191')
        self.assertEqual(config['password'], 'test-password')
        sensors.sensors_temperatures.assert_not_called()
