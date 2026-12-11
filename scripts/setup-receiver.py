"""Run once on the Linux receiver: create secrets and Mosquitto authentication."""
import argparse
import ipaddress
import json
import os
from pathlib import Path
import secrets
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def password_file_from_output(output):
    # mosquitto_passwd can print permission warnings to stdout before the hash.
    # Store only the expected account entry, never diagnostic text.
    entries = [line.strip() for line in output.splitlines()
               if line.strip().startswith('classroom:$')]
    if len(entries) != 1:
        raise RuntimeError('Mosquitto did not generate exactly one expected password hash')
    return entries[0] + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ip', required=True, help='Receiver IPv4 on the classroom network')
    args = parser.parse_args()
    ip = ipaddress.IPv4Address(args.ip)
    if ip.is_unspecified or ip.is_loopback or ip.is_multicast:
        parser.error('Use the receiver classroom interface IP, not a loopback or wildcard')
    targets = [ROOT / '.env', ROOT / 'mosquitto/passwords', ROOT / 'publisher/publisher-config.json']
    if any(path.exists() for path in targets):
        parser.error('Configuration already exists; edit it manually. Existing secrets will not be overwritten.')
    subprocess.run(['docker', 'info'], check=True, stdout=subprocess.DEVNULL)
    password = secrets.token_hex(24)
    # Pass the generated secret through stdin rather than the host command line.
    result = subprocess.run(
        ['docker', 'run', '--rm', '-i', '--entrypoint', 'sh', 'eclipse-mosquitto:2',
         '-c', 'read -r password; mosquitto_passwd -b -c /tmp/passwords classroom "$password" >&2 && cat /tmp/passwords'],
        input=password + '\n', text=True, capture_output=True, check=True)
    password_file = password_file_from_output(result.stdout)
    os.umask(0o077)
    targets[1].write_text(password_file)
    targets[1].chmod(0o644)  # Hash must be readable by the broker container UID.
    targets[0].write_text(
        f'VM_IP={ip}\nMYSQL_ROOT_PASSWORD={secrets.token_hex(24)}\n'
        'MYSQL_DATABASE=monitoring\nMYSQL_USER=monitor\n'
        f'MYSQL_PASSWORD={secrets.token_hex(24)}\nMQTT_USER=classroom\n'
        f'MQTT_PASSWORD={password}\nMQTT_TOPIC=classroom/cpu/temperature\n')
    config = json.loads((ROOT / 'publisher/publisher-config.example.json').read_text())
    config.update(broker_ip=str(ip), password=password)
    targets[2].write_text(json.dumps(config, indent=2) + '\n')
    print('Created .env, broker password hash and publisher/publisher-config.json.')
    print('Transfer the publisher folder privately to the teacher machine; check its sensor settings there.')
    print('Start here with: sudo bash scripts/receiver.sh start')


if __name__ == '__main__':
    main()
