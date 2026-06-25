# Flipper Perps — Solana Devnet

Daily perp trade grind for the [Flipper](https://perps.flipper.io) testnet XP program. Opens + closes a small SOL-PERP position once per day for XP accumulation.

> **Network**: Solana devnet
> **Frequency**: Daily
> **Time**: ~5 minutes per run

## Files

| File | Purpose |
|---|---|
| `flipper_daily.py` | Main: opens + holds + closes SOL-PERP position |
| `flipper_daily_verify.py` | Watchdog: checks trade ran, alerts if missed |
| `.env.example` | Config template |

## Configuration

```bash
cp .env.example .env
nano .env
```

```ini
FLIPPER_WALLET_ADDR=... # base58 Solana address
FLIPPER_WALLET_PK=...   # base58 private key
```

## Requirements

```bash
pip install solders nacl requests base58
```

## ⚠️ Important

You need **devnet SOL** for transaction fees. Get free SOL at https://faucet.solana.com before first run.

## Cron

```bash
30 2 * * * /usr/bin/python3 /root/crypto-airdrop-automation/flipper/flipper_daily.py
45 2 * * * /usr/bin/python3 /root/crypto-airdrop-automation/flipper/flipper_daily_verify.py
```

## License

MIT — see [LICENSE](../LICENSE).