#!/usr/bin/env bash
# Read-only evidence views. Does not publish samples or modify the database.
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
if [[ ! -f .env ]]; then
  echo 'Run on the configured receiver VM from the project directory.' >&2
  exit 1
fi
printf 'Receiver: %s\n' "$(hostname)"
date -u '+Capture time: %Y-%m-%d %H:%M:%S UTC'
case "${1:-help}" in
  services)
    docker --version
    docker compose version
    docker compose ps
    ;;
  mqtt)
    echo 'MQTT topic view; simulation flag and source identify generated data. Ctrl+C exits.'
    docker compose exec -T subscriber python -u check.py watch
    ;;
  rows|intervals|schema)
    case "$1" in
      rows) query=mysql/verification/latest.sql ;;
      intervals) query=mysql/verification/intervals.sql ;;
      schema) query=mysql/verification/schema.sql ;;
    esac
    echo 'Source suffix -simulated identifies generated values, not physical measurements.'
    docker compose exec -T mysql sh -c \
      'MYSQL_PWD="$MYSQL_PASSWORD" exec mysql --table -u "$MYSQL_USER" "$MYSQL_DATABASE"' < "$query"
    ;;
  *)
    echo 'Usage: sudo bash scripts/evidence.sh {services|mqtt|rows|intervals|schema}'
    exit 1
    ;;
esac
