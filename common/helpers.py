"""Common helper functions reused across modules."""
import json, urllib.request


def notify_telegram(bot_token, chat_id, text):
    """Send a Telegram message. Returns True on success."""
    if not bot_token or not chat_id:
        return False
    try:
        data = json.dumps({
            'chat_id': chat_id,
            'text': text,
            'parse_mode': 'Markdown',
            'disable_web_page_preview': True,
        }).encode()
        req = urllib.request.Request(
            f'https://api.telegram.org/bot{bot_token}/sendMessage',
            data=data,
            headers={'Content-Type': 'application/json'},
        )
        urllib.request.urlopen(req, timeout=10).read()
        return True
    except Exception as e:
        print(f'tg notify fail: {e}')
        return False


def humanized_sleep(base_seconds, jitter=0.3):
    """Sleep with random human-like jitter."""
    import random, time
    delta = base_seconds * jitter
    delay = base_seconds + random.uniform(-delta, delta)
    time.sleep(max(0, delay))


def weighted_random_amount(low, high, mid_weight=0.55):
    """Pick a random amount biased toward middle of range (human-like)."""
    import random
    r = random.random()
    if r < mid_weight:
        return random.uniform(low, (low + high) / 2)
    else:
        return random.uniform((low + high) / 2, high)


def load_env(env_path):
    """Load KEY=VALUE pairs from .env file into os.environ."""
    import os
    if not __import__('os').path.exists(env_path):
        return
    with open(env_path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            k, v = line.split('=', 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            os.environ.setdefault(k, v)