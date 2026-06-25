# Acepyr (Maintenance Watcher)

Monitors [app.acepyr.com](https://app.acepyr.com) — checks if your daily maintenance actions completed, alerts via Telegram on miss.

## Run

```bash
python3 acepyr_check.py
```

## Cron

```bash
*/30 * * * * /usr/bin/python3 /root/crypto-airdrop-automation/acepyr/acepyr_check.py
```

## Why Cloudflare bypass needed

Acepyr uses Cloudflare protection that blocks plain `curl`. The actual implementation uses `cloakbrowser` or similar stealth browser headers — see production code for details.

License: MIT.