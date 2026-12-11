#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
publisher_dir="$(pwd -P)"
# Keep generated cron commands unambiguous. Move the folder if needed.
if [[ ! "$publisher_dir" =~ ^/[a-zA-Z0-9_./-]+$ ]]; then
  echo 'Place the publisher in a path using only letters, numbers, /, _, . and -.' >&2
  exit 1
fi
if [[ "${1:-}" == --remove ]]; then
  current="$(crontab -l 2>/dev/null || true)"
  printf '%s\n' "$current" | sed '/# cpu-monitor-publisher$/d' | crontab -
  echo 'Removed the CPU publisher cron entry; other jobs were preserved.'
  exit 0
fi
# Do not install a recurring job until the real sensor and MQTT path work once.
.venv/bin/python publisher.py
sudo systemctl enable --now cron
current="$(crontab -l 2>/dev/null || true)"
{
  printf '%s\n' "$current" | sed '/# cpu-monitor-publisher$/d'
  printf '*/2 * * * * /usr/bin/flock -n "%s/.publisher.lock" "%s/.venv/bin/python" "%s/publisher.py" >> "%s/publisher.log" 2>&1 # cpu-monitor-publisher\n' "$publisher_dir" "$publisher_dir" "$publisher_dir" "$publisher_dir"
} | crontab -
echo 'Installed one job every two minutes. Verify with crontab -l and tail -f publisher.log.'
