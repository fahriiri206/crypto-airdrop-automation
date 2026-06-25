# Stabilizer Farm — Sepolia Testnet

Daily swap farming for the [Stabilizer Finance](https://app.stabilizer.finance/) Phase 1 rewards program. Earns **ZPoints (SP)** via randomized stable-to-stable swaps on Ethereum Sepolia.

> **Network**: Ethereum Sepolia (testnet, free ETH from faucet)
> **Daily cap**: ~20,000 SP per day
> **Earning rate**: ~4,400 SP/hr at ~680 swaps/day

## How it works

1. Checks daily SP progress via [Stabilizer API](https://app.stabilizer.finance/api/zpoints/user/{wallet})
2. Loops randomized stable-to-stable swaps (USDT/USDC/USDS/PYUSD) until daily cap reached
3. Humanized: random pair, random amount ($2k-$4.5k), random delay (5-15s)
4. Auto-claims faucet (Sepolia ETH/USDT/USDC) when balance drops below threshold
5. Logs progress + sends Telegram notification when target reached

## Files

| File | Purpose |
|---|---|
| `stabilizer_farm.py` | Main swap loop — runs daily via cron |
| `watch.py` | Watchdog — checks liveness, sends alerts, auto-restarts on failure |
| `run.sh` | Cron wrapper — `flock` lock + 8h hard timeout |
| `.env.example` | Config template |

## Configuration

Copy and edit `.env.example` → `.env`:

```bash
cp .env.example .env
nano .env
```

Required:

```ini
MAIN_WALLET=0x...
MAIN_PK=0x... # chmod 600!
TELEGRAM_BOT_TOKEN=123456:ABC...
TELEGRAM_CHAT_ID=123456789
```

Optional:

```ini
DAILY_SP=20000          # Daily cap (default 20000)
RPC_URL=https://...      # Custom RPC (default public node)
LOG_LEVEL=INFO
```

## Run

Manual:

```bash
python3 stabilizer_farm.py
```

Background (for testing):

```bash
nohup python3 -u stabilizer_farm.py > stabilizer.log 2>&1 &
tail -f stabilizer.log
```

Cron (daily 07:05):

```bash
5 7 * * * /root/crypto-airdrop-automation/stabilizer/run.sh
```

Watchdog (every 10 min):

```bash
*/10 * * * * /usr/bin/python3 /root/crypto-airdrop-automation/stabilizer/watch.py
```

## Architecture decisions

- **No browser** — script uses `web3.py` directly, bypasses CF protections
- **Multi-RPC fallback** — 4 endpoints (ankr, drpc, publicnode, ethpandaops), auto-rotate on failure
- **Faucet self-claim** — calls `claimAll()` on the Stabilizer faucet contract when USDC/USDT drops below $2000
- **Auto-repair** — watchdog detects dead process and restarts once before alerting
- **Anti-spam Telegram** — state flags in `/tmp/` prevent repeated alerts every 10 min

## Known limits

- Requires Sepolia ETH for gas (~0.5 ETH/day at current rates)
- Public RPCs occasionally rate-limit — script auto-rotates but can stall during Sepolia congestion
- Daily cap is hardcoded by Stabilizer's API (20k SP/day)

## License

MIT — see [LICENSE](../LICENSE).