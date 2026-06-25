# Gram (TON)

Auto-claim energy + daily rewards for Gram (TON-based testnet project).

## Run

```bash
python3 gram_claim.py
```

## Cron

```bash
5 */4 * * * /usr/bin/python3 /root/crypto-airdrop-automation/gram/gram_claim.py
```

## Files

- `gram_claim.py` — main claim loop
- `.env.example` — config template

See source for details. License: MIT.