# 📊 Changelog

All notable changes to this project documented here. Format based on [Keep a Changelog](https://keepachangelog.com/).

## [Unreleased]

### Added
- `common/helpers.py` — shared utility functions
- `stabilizer/` — full Sepolia testnet farm module
- `flipper/` — Solana devnet perp trade module
- `gram/`, `xeffy/`, `acepyr/` — placeholder modules with same structure
- Watchdog pattern: auto-repair + Telegram state-flag anti-spam
- Bash wrapper pattern: flock + hard timeout for cron

### Security
- `.gitignore` excludes all `.env` files, private keys, wallet files

## [1.0.0] - 2026-06-25

### Added
- Initial public release
- Stabilizer farm full implementation (EVM swap loop, faucet auto-claim)
- Flipper daily grind (Solana perp open/close)
- Documentation: README, CONTRIBUTING, per-module READMEs

[Unreleased]: https://github.com/fahriiri206/crypto-airdrop-automation/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/fahriiri206/crypto-airdrop-automation/releases/tag/v1.0.0