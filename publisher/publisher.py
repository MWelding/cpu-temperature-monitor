"""One real or explicitly simulated reading; cron invokes this every two minutes."""
import argparse
import json
import math
import random
import socket
import sys
from datetime import datetime, timezone
from pathlib import Path

import paho.mqtt.client as mqtt
import psutil


def read_temperature(config):
    if not hasattr(psutil, 'sensors_temperatures'):
        raise RuntimeError('This OS does not provide psutil temperature sensors')
    readings = psutil.sensors_temperatures().get(config['sensor_group'], [])
    label = config.get('sensor_label')
    if label:
        readings = [r for r in readings if r.label == label]
    if not readings:
        raise RuntimeError('Configured CPU sensor unavailable. Run --list-sensors; '
                           'ask the teacher about a host sensor if the VM exposes none.')
    values = [r.current for r in readings]
    if any(v is None or not math.isfinite(v) or not -50 <= v <= 150 for v in values):
        raise RuntimeError('CPU sensor returned an invalid reading')
    return round(max(values), 2)


def collect_measurement(config):
    mode = config.get('mode', 'sensor')
    if mode not in ('sensor', 'simulated'):
        raise ValueError('mode must be sensor or simulated')
    simulated = mode == 'simulated'
    source = config.get('source', socket.gethostname())
    if not isinstance(source, str):
        raise ValueError('source must be a string')
    if simulated and not source.endswith('-simulated'):
        source += '-simulated'
    if not isinstance(source, str) or not source.strip() or len(source) > 100:
        raise ValueError('source must contain 1 to 100 characters including any -simulated suffix')
    temperature = round(random.uniform(45.0, 99.0), 2) if simulated else read_temperature(config)
    return {'timestamp': datetime.now(timezone.utc).isoformat(),
            'cpu_temperature': temperature, 'source': source, 'simulated': simulated}


def publish(config, payload):
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.username_pw_set(config['username'], config['password'])
    client.connect_timeout = 10
    client.connect(config['broker_ip'], int(config.get('broker_port', 1883)), 30)
    client.loop_start()
    try:
        info = client.publish(config.get('topic', 'classroom/cpu/temperature'),
                              json.dumps(payload), qos=1, retain=False)
        info.wait_for_publish(timeout=20)
        if not info.is_published():
            raise RuntimeError('MQTT publish was not acknowledged within 20 seconds')
    finally:
        client.disconnect()
        client.loop_stop()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, default=Path(__file__).with_name('publisher-config.json'))
    parser.add_argument('--list-sensors', action='store_true')
    parser.add_argument('--read-only', action='store_true',
                        help='Print one measurement without connecting to MQTT')
    args = parser.parse_args()
    if args.list_sensors:
        if not hasattr(psutil, 'sensors_temperatures'):
            raise RuntimeError('Temperature sensors are not supported on this OS')
        sensors = psutil.sensors_temperatures()
        print(json.dumps({key: [r._asdict() for r in values] for key, values in sensors.items()}, indent=2))
        if not sensors:
            raise RuntimeError('No sensors available; ask the teacher for the actual sensor source')
        return
    config = json.loads(args.config.read_text())
    payload = collect_measurement(config)
    if args.read_only:
        print(json.dumps(payload), flush=True)
        return
    publish(config, payload)
    print('Published: ' + json.dumps(payload), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, RuntimeError, KeyError) as error:
        print(f'{datetime.now(timezone.utc).isoformat()} ERROR: {error}', file=sys.stderr)
        sys.exit(1)
