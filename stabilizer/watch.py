#!/usr/bin/env python3
"""
Stabilizer Watchdog — monitors the running farm and auto-repairs.

Runs every 10 min via cron. Checks:
1. Is the farm process alive?
2. What is current SP progress?
3. Should we alert?

State flags in /tmp/ prevent Telegram spam.
"""
import json, os, subprocess, sys, time, urllib.request
from datetime import datetime, timezone, timedelta

ENV_FILE = os.path.join(os.path.dirname(__file__), '.env')
if os.path.exists(ENV_FILE):
    with open(ENV_FILE) as f:
        for line in f:
            if '=' in line and not line.startswith('#'):
                k, v = line.strip().split('=', 1)
                os.environ.setdefault(k, v.strip().strip('"'))

WALLET = os.environ['MAIN_WALLET']
BOT = os.environ.get('TELEGRAM_BOT_TOKEN', '')
CHAT = os.environ.get('TELEGRAM_CHAT_ID', '')
DAILY_SP = int(os.environ.get('DAILY_SP', '20000'))

DONE_FLAG = '/tmp/stabilizer_farm_done'
DEAD_FLAG = '/tmp/stabilizer_farm_dead'

WIB = timezone(timedelta(hours=7))


def log(msg):
    ts = datetime.now(WIB).strftime('%H:%M:%S')
    print(f'[{ts}] {msg}', flush=True)


def notify(text):
    if not BOT or not CHAT:
        return
    try:
        data = json.dumps({'chat_id': CHAT, 'text': text, 'parse_mode': 'Markdown'}).encode()
        req = urllib.request.Request(
            f'https://api.telegram.org/bot{BOT}/sendMessage',
            data=data,
            headers={'Content-Type': 'application/json'},
        )
        urllib.request.urlopen(req, timeout=10).read()
    except Exception as e:
        log(f'notify fail: {e}')


def is_running():
    r = subprocess.run(['pgrep', '-f', 'stabilizer_farm.py'],
                       capture_output=True, text=True)
    return bool(r.stdout.strip())


def get_sp():
    try:
        url = f'https://app.stabilizer.finance/api/zpoints/user/{WALLET}'
        with urllib.request.urlopen(url, timeout=10) as r:
            return float(json.loads(r.read()).get('totalPoints', 0))
    except Exception:
        return None


def get_trade_count():
    """Read from current log if available."""
    log_file = '/root/stabilizer_farm.log'
    try:
        with open(log_file) as f:
            content = f.read()
        # Find last "Progress: N/MM SP | T trades"
        import re
        m = re.search(r'Progress: (\d+)/(\d+) SP \| (\d+) trades', content)
        if m:
            return int(m.group(3))
    except Exception:
        pass
    return None


def try_restart():
    """Try to restart the farm via wrapper."""
    run_sh = os.path.join(os.path.dirname(__file__), 'run.sh')
    if not os.path.exists(run_sh):
        return False, 'run.sh not found'
    try:
        subprocess.Popen(['bash', run_sh],
                         stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL,
                         start_new_session=True)
        return True, 'restarted'
    except Exception as e:
        return False, str(e)


def main():
    sp = get_sp()
    running = is_running()

    # Target reached?
    if sp is not None and sp >= DAILY_SP:
        if not os.path.exists(DONE_FLAG):
            os.system(f'touch {DONE_FLAG}')
            notify(f'🎯 *Stabilizer SELESAI*\n`{sp:.0f} / {DAILY_SP} SP`')
        return

    # Process dead?
    if not running:
        if not os.path.exists(DEAD_FLAG):
            os.system(f'touch {DEAD_FLAG}')
            log('Process dead — attempting auto-repair...')
            ok, msg = try_restart()
            if ok:
                notify(f'🔧 *Stabilizer auto-repair OK*\nProcess was down, restarted.')
                os.system(f'rm -f {DEAD_FLAG}')
            else:
                notify(f'🚨 *Stabilizer GAGAL diperbaiki*\n`{msg}`')
        return
    else:
        # Process alive — clear dead flag if present
        if os.path.exists(DEAD_FLAG):
            os.system(f'rm -f {DEAD_FLAG}')

    # Quiet periodic check (no Telegram)
    trades = get_trade_count()
    log(f'OK | SP={sp:.0f}/{DAILY_SP} | trades={trades}')


if __name__ == '__main__':
    main()