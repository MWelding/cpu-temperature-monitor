#!/usr/bin/env bash
# Run as the teacher's normal Linux user, in the copied publisher folder.
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
sudo apt-get update
sudo apt-get install -y python3-venv lm-sensors cron
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
if [[ ! -f publisher-config.json ]]; then
  cp publisher-config.example.json publisher-config.json
fi
chmod 600 publisher-config.json
.venv/bin/python publisher.py --list-sensors
echo 'Check broker_ip, password, sensor_group and sensor_label in publisher-config.json.'
echo 'Then test: .venv/bin/python publisher.py'
echo 'Finally schedule: bash install-cron.sh'
