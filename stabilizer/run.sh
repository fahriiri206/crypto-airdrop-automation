#!/usr/bin/env bash
# Stabilizer farm wrapper — flock lock + 8h hard timeout
# Designed for cron: prevents double-run + runaway processes
set -e

LOCK=/tmp/stabilizer_farm.lock
LOG=/root/stabilizer_farm.log

# Hard timeout 8h (28800s)
(
  flock -n 9 || { echo "Already running (lock held)"; exit 1; }
  timeout --kill-after=60 28800 /usr/bin/python3 -u "$(dirname "$0")/stabilizer_farm.py" >> "$LOG" 2>&1
) 9>"$LOCK"