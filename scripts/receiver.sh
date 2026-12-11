#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
if [[ ! -f .env || ! -f mosquitto/passwords ]]; then
  echo 'First run: sudo python3 scripts/setup-receiver.py --ip YOUR_RECEIVER_IP' >&2
  exit 1
fi
case "${1:-help}" in
  start)
    docker compose config --quiet
    docker compose up -d --build --wait --wait-timeout 240
    docker compose ps
    ;;
  status) docker compose ps ;;
  logs) docker compose logs --tail 100 -f "${2:-subscriber}" ;;
  test) docker compose exec -T subscriber python check.py smoke ;;
  rows) docker compose exec -T subscriber python check.py rows ;;
  watch) docker compose exec -T subscriber python -u check.py watch ;;
  stop) docker compose down ;;
  *) echo 'Usage: sudo bash scripts/receiver.sh {start|status|logs [service]|test|rows|watch|stop}' ;;
esac
