# 🤝 Contributing

We welcome PRs! Here are areas where help is most needed:

## High priority

- [ ] **New campaign modules** — Add a new testnet/airdrop project (gram, xeffy, acepyr, etc.) with full implementation
- [ ] **Multi-wallet batch support** — Loop over multiple wallets in single run
- [ ] **Better humanization** — Add randomness that survives statistical detection
- [ ] **Additional chains** — Solana, Tron, Sui, TON support patterns

## Medium priority

- [ ] Better error handling + retry logic
- [ ] Per-module dashboard (read-only web UI)
- [ ] Docker compose setup for easy VPS deployment
- [ ] CI/CD with GitHub Actions (lint + smoke test)

## Module template

Each module folder follows this structure:

```
mymodule/
├── README.md          # What + how
├── *.py               # Main script(s)
├── watch.py           # Watchdog with auto-repair (if applicable)
├── run.sh             # Cron wrapper with flock + timeout (if applicable)
└── .env.example       # Config template
```

## Style guide

- Python 3.11+
- Use `web3.py` for EVM, `solders` for Solana
- Type hints optional but appreciated
- One script = one responsibility
- Always humanize timing + amounts
- Always include auto-repair watchdog for long-running scripts

## Testing

Before submitting a PR:
1. Test on testnet (never mainnet with real funds)
2. Verify `.env.example` is complete
3. Add a brief note to the module README on how to test
4. Check `flake8` if installed

## License

By contributing, you agree your code is MIT-licensed.