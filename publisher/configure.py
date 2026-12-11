"""Configure sensor or simulation mode and the MQTT destination interactively."""
import argparse
import getpass
import json
import os
from pathlib import Path
import socket

import psutil


def prompt(label, default):
    return input(f'{label} [{default}]: ').strip() or default


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--broker', required=True)
    parser.add_argument('--simulate', action='store_true',
                        help='Generate explicitly simulated values between 45 and 99 C')
    args = parser.parse_args()
    config_path = Path(__file__).with_name('publisher-config.json')
    config = json.loads(config_path.read_text()) if config_path.exists() else {}
    if args.simulate:
        config['mode'] = 'simulated'
        print('SIMULATION MODE: random values from 45 to 99 C; no physical sensor is used.')
    else:
        configure_sensor(config, parser)
    config.update(
        broker_ip=prompt('Receiver IP', args.broker),
        broker_port=1883,
        username=prompt('MQTT username', config.get('username', 'classroom')),
        topic='classroom/cpu/temperature',
        source=prompt('Source name', config.get('source', socket.gethostname())),
    )
    if args.simulate and not config['source'].endswith('-simulated'):
        config['source'] += '-simulated'
    if not 1 <= len(config['source']) <= 100:
        parser.error('Source name must contain 1 to 100 characters including any -simulated suffix')
    while True:
        password = getpass.getpass('MQTT password (Enter keeps existing, if configured): ')
        if password:
            config['password'] = password
        if config.get('password') and config['password'] != 'CHANGE_ME':
            break
        print('Enter the MQTT password generated on the receiver.')
    os.umask(0o077)
    temporary = config_path.with_suffix('.json.tmp')
    temporary.write_text(json.dumps(config, indent=2) + '\n')
    temporary.chmod(0o600)
    temporary.replace(config_path)
    print(f'Saved protected configuration to {config_path}')


def configure_sensor(config, parser):
    if not hasattr(psutil, 'sensors_temperatures'):
        parser.exit(1, 'This host does not expose a supported temperature sensor API.\n')
    sensors = psutil.sensors_temperatures()
    choices = [(group, reading) for group, readings in sensors.items() for reading in readings]
    if not choices:
        parser.exit(1, 'No temperature sensors found. Ask the teacher for the physical host sensor source; '
                       'VMs may expose none. No scheduled publisher was installed.\n')
    print('Available sensors (select a CPU sensor, not a disk or motherboard sensor):')
    default = 1
    cpu_groups = {'coretemp', 'k10temp', 'cpu_thermal', 'x86_pkg_temp'}
    for index, (group, reading) in enumerate(choices, 1):
        print(f'{index}: {group} / {reading.label or "(no label)"}: {reading.current} C')
    for index, (group, reading) in enumerate(choices, 1):
        if group in cpu_groups:
            default = index
            break
    for index, (group, reading) in enumerate(choices, 1):
        if (group, reading.label) == (config.get('sensor_group'), config.get('sensor_label')):
            default = index
            break
    while True:
        try:
            selected = int(prompt('CPU sensor number', str(default)))
            if 1 <= selected <= len(choices):
                break
        except ValueError:
            pass
        print(f'Enter a number from 1 to {len(choices)}.')
    group, reading = choices[selected - 1]
    config.update(mode='sensor', sensor_group=group, sensor_label=reading.label)


if __name__ == '__main__':
    main()
