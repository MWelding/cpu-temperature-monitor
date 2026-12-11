#!/usr/bin/env bash
# Run on the Ubuntu receiver, not the teacher's machine.
set -euo pipefail
. /etc/os-release
if [[ "${ID:-}" != ubuntu ]]; then
  echo 'This installer targets Ubuntu. Install Docker Engine, Compose v2 and Python 3 for your distribution instead.' >&2
  exit 1
fi
sudo apt-get update
for package in docker.io docker-compose-v2 docker-buildx python3 git; do
  candidate="$(LC_ALL=C apt-cache policy "$package" | awk '/Candidate:/ {print $2}')"
  if [[ -z "$candidate" || "$candidate" == '(none)' ]]; then
    echo "No installation candidate for $package. Check that Ubuntu's universe repository is enabled." >&2
    exit 1
  fi
done
sudo apt-get install -y docker.io docker-compose-v2 docker-buildx python3 git
sudo systemctl enable --now docker
sudo docker compose version
echo 'Ready. Run: sudo python3 scripts/setup-receiver.py --ip YOUR_RECEIVER_IP'
