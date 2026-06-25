# 🪙 Crypto Airdrop Automation Toolkit

A collection of production-ready automation scripts for crypto testnet/mainnet airdrop farming. Designed to run unattended on a VPS via cron jobs, with Telegram notifications, humanized timing, and auto-repair watchdogs.

> **Built by**: [@fahriiri206](https://github.com/fahriiri206) — airdrop hunter, Indonesia 🇮🇩

## 🎯 What this toolkit does

Automates daily grind across multiple airdrop/testnet campaigns so you can farm in parallel without babysitting each one. Every script follows these principles:

- ✅ **Unattended** — designed for cron, no human intervention
- ✅ **Resilient** — auto-repair on failure, single-retry, watchdog monitoring
- ✅ **Humanized** — randomized delays, amounts, gas prices (looks organic on-chain)
- ✅ **Self-funding** — built-in faucet claims when balances drop
- ✅ **Observable** — Telegram notifications on state changes (not spam)

## 📦 Modules

| Module | Network | What it does | Daily effort |
|---|---|---|---|
| [`stabilizer/`](stabilizer/) | Sepolia (EVM) | Daily swap farming (USD-stable pairs) for SP rewards | 6-8 hours |
| [`flipper/`](flipper/) | Solana devnet | Daily perp trade grind for XP farming | 5 min |
| [`gram/`](gram/) | TON | Auto-claim energy + daily rewards | every 4h |
| [`xeffy/`](xeffy/) | Web | Daily check-in + quiz answer | 1 min |
| [`acepyr/`](acepyr/) | EVM | Maintenance watcher | every 30 min |

All modules are independent — pick what you need.

## 🚀 Quick start

### 1. Clone & setup

```bash
git clone https://github.com/fahriiri206/crypto-airdrop-automation.git
cd crypto-airdrop-automation
chmod +x */run.sh
```

### 2. Configure each module

Each module has a `.env.example` showing required variables:

```bash
cp stabilizer/.env.example stabilizer/.env
nano stabilizer/.env
```

Minimum config per module:
- **wallet** — private key or seed phrase (chmod 600!)
- **telegram bot token** — for notifications
- **telegram chat id** — your personal chat
- **rpc endpoints** — public RPCs work but private is faster

### 3. Test each module manually

```bash
python3 stabilizer/stabilizer_farm.py
```

Watch the log output — should show swaps happening, balance decreasing, SP accumulating.

### 4. Schedule with cron

Every script has a corresponding `*.sh` wrapper designed for cron. Example for daily farm:

```bash
# Run daily at 07:05 WIB
5 7 * * * /root/crypto-airdrop-automation/stabilizer/run.sh >> /var/log/stabilizer.log 2>&1
```

Watchdog (every 10 min):

```bash
*/10 * * * * /usr/bin/python3 /root/crypto-airdrop-automation/stabilizer/watch.py
```

## 🛡️ Security notes

⚠️ **Never commit `.env` files or private keys.** This repo's `.gitignore` excludes them.

Best practices:
- Use a **dedicated burner wallet** for each campaign (not your main)
- Keep private keys `chmod 600`
- Use **separate Telegram bot** per project so notifications don't mix
- Set RPC API keys as env vars, not in code
- Review scripts before running — automation = trust

## 🏗️ Architecture

Every module follows the same shape:

```
module/
├── run.sh              # Bash wrapper with flock + timeout (for cron)
├── *.py                # Main script
├── watch.py            # Watchdog with auto-repair + Telegram alerts
├── .env.example        # Config template
└── README.md           # Module-specific docs
```

Why this shape:
- `run.sh` prevents double-run via `flock` and auto-kills stuck processes
- `watch.py` catches silent failures (process died, RPC down, balance stuck)
- Telegram notifications only fire on **state changes** (no spam)

## 📊 Humanization principles

Crypto airdrop farms get flagged when behavior looks automated. Every script includes:

- **Random delays** between actions (5-60s, weighted)
- **Random amounts** in human-realistic ranges ($2k-$5k for swaps, etc.)
- **Random pair/shuffle order** so on-chain pattern isn't predictable
- **Random gas prices** within reasonable bounds
- **Off-hours activity** (some scripts avoid 00:00-06:00 UTC)
- **Realistic holding periods** (don't instantly open/close positions)

## 🤝 Contributing

PRs welcome — especially for:
- New campaign modules
- Better humanization heuristics
- Additional EVM/Solana/Tron chains
- Multi-wallet batch support

## 📜 License

MIT — do whatever you want, no warranty.

## ⚠️ Disclaimer

Use at your own risk. Airdrop farming carries no guarantees of rewards. Some campaigns may consider automation a ToS violation — check each project's terms before running scripts. This toolkit is for educational purposes.

---

🌟 **Star this repo if it helped you farm more airdrops** — that's how EvoMap counts contributors for the API grant program.