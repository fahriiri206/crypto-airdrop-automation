#!/usr/bin/env python3
"""
Stabilizer Finance — Daily Swap Farm

Loops randomized stable-to-stable swaps on Sepolia testnet to accumulate ZPoints
until the daily cap is reached. Self-funds via the Stabilizer faucet contract.

Run via cron (see run.sh wrapper) or manually.

Environment variables (set in .env):
  MAIN_WALLET       - 0x... wallet address
  MAIN_PK           - 0x... private key (chmod 600!)
  TELEGRAM_BOT_TOKEN- For notifications
  TELEGRAM_CHAT_ID  - Your chat ID
  DAILY_SP          - Daily SP target (default 20000)
"""
import json, os, random, sys, time, urllib.request
from datetime import datetime, timezone, timedelta
from eth_account import Account
from web3 import Web3

# Load .env if present
ENV_FILE = os.path.join(os.path.dirname(__file__), '.env')
if os.path.exists(ENV_FILE):
    with open(ENV_FILE) as f:
        for line in f:
            if '=' in line and not line.startswith('#'):
                k, v = line.strip().split('=', 1)
                os.environ.setdefault(k, v.strip().strip('"'))

# Config
WALLET = os.environ['MAIN_WALLET']
PK = os.environ['MAIN_PK']
BOT = os.environ.get('TELEGRAM_BOT_TOKEN', '')
CHAT = os.environ.get('TELEGRAM_CHAT_ID', '')
DAILY_SP = int(os.environ.get('DAILY_SP', '20000'))

# RPCs (Sepolia)
RPCS = [
    'https://ethereum-sepolia-rpc.publicnode.com',
    'https://rpc.ankr.com/eth_sepolia',
    'https://rpc.drpc.org/sep',
    'https://ethereum-sepolia-publicnode.com',
]

# Stabilizer contracts (Sepolia)
ROUTER = Web3.to_checksum_address('0xFa6419a3d3503a016dF3A59F690734862CA2A78D')
FAUCET = Web3.to_checksum_address('0xd7ecBc8Bf36BAD24B7a921dc399C7a6cCEcD132f')

# Tokens
TOKENS = {
    'USDT': Web3.to_checksum_address('0xee7428dFb95f4e7b12132a4D67f8E7e8F2D6bE89'),
    'USDC': Web3.to_checksum_address('0x77eBFf2b45C0EA88f8A8B6B0eBFbBB3D2e9a493ddA1'),
    'USDS': Web3.to_checksum_address('0xF859e2Dc8b76c6148B966FfdE1B4cf35CEF3bb3D'),
    'PYUSD': Web3.to_checksum_address('0xF11C9766d742f3a4c89E0B6f126f83fE12dFCD53e'),
}

# ERC20 minimal ABI
ERC20_ABI = [
    {'constant': True, 'inputs': [{'name': '_owner', 'type': 'address'}],
     'name': 'balanceOf', 'outputs': [{'name': 'balance', 'type': 'uint256'}],
     'type': 'function'},
    {'constant': True, 'inputs': [], 'name': 'decimals',
     'outputs': [{'name': '', 'type': 'uint8'}], 'type': 'function'},
    {'constant': True, 'inputs': [
        {'name': '_spender', 'type': 'address'},
        {'name': '_value', 'type': 'uint256'}],
     'name': 'approve', 'outputs': [{'name': 'success', 'type': 'bool'}],
     'type': 'function'},
    {'constant': True, 'inputs': [
        {'name': '_owner', 'type': 'address'},
        {'name': '_spender', 'type': 'address'}],
     'name': 'allowance', 'outputs': [{'name': 'remaining', 'type': 'uint256'}],
     'type': 'function'},
]

# Router ABI (simplified)
ROUTER_ABI = [
    {'inputs': [
        {'name': 'tokenIn', 'type': 'address'},
        {'name': 'tokenOut', 'type': 'address'},
        {'name': 'amountIn', 'type': 'uint256'},
        {'name': 'minAmountOut', 'type': 'uint256'}],
     'name': 'swap', 'outputs': [{'name': 'amountOut', 'type': 'uint256'}],
     'stateMutability': 'nonpayable', 'type': 'function'},
]

WIB = timezone(timedelta(hours=7))


def log(msg):
    ts = datetime.now(WIB).strftime('%Y-%m-%d %H:%M:%S')
    print(f'{ts} {msg}', flush=True)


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
        log(f'tg notify fail: {e}')


def get_w3():
    for rpc in RPCS:
        try:
            w3 = Web3(Web3.HTTPProvider(rpc, request_kwargs={'timeout': 10}))
            if w3.eth.block_number > 0:
                return w3
        except Exception:
            continue
    raise RuntimeError('All RPCs failed')


def get_sp_balance(addr):
    """Query Stabilizer API for current ZPoints."""
    try:
        url = f'https://app.stabilizer.finance/api/zpoints/user/{addr}'
        with urllib.request.urlopen(url, timeout=10) as r:
            data = json.loads(r.read())
        return float(data.get('totalPoints', 0))
    except Exception as e:
        log(f'SP query fail: {e}')
        return 0


def get_token_balance(w3, addr, token_addr):
    try:
        c = w3.eth.contract(address=token_addr, abi=ERC20_ABI)
        bal = c.functions.balanceOf(addr).call()
        dec = c.functions.decimals().call()
        return bal / (10 ** dec)
    except Exception:
        return 0


def claim_faucet(w3, addr, pk):
    """Call claimAll() on Stabilizer faucet if any token below threshold."""
    balances = {sym: get_token_balance(w3, addr, TOKENS[sym]) for sym in TOKENS}
    log(f'Balances: ' + ' '.join(f'{k}=${v:.0f}' for k, v in balances.items()))
    if balances['USDT'] >= 2000 and balances['USDC'] >= 2000:
        return False

    log('Faucet claim triggered (USDT or USDC < $2000)')
    faucet_abi = [{'inputs': [], 'name': 'claimAll', 'outputs': [], 'stateMutability': 'nonpayable', 'type': 'function'}]
    try:
        c = w3.eth.contract(address=FAUCET, abi=faucet_abi)
        tx = c.functions.claimAll().build_transaction({
            'from': addr,
            'nonce': w3.eth.get_transaction_count(addr),
            'gas': 200000,
            'gasPrice': w3.to_wei('3', 'gwei'),
        })
        signed = Account.sign_transaction(tx, pk)
        h = w3.eth.send_raw_transaction(signed.raw_transaction)
        w3.eth.wait_for_transaction_receipt(h, timeout=120)
        log(f'Faucet claimed: 0x{h.hex()[:10]}...')
        time.sleep(30)
        return True
    except Exception as e:
        log(f'Faucet claim failed: {e}')
        return False


def ensure_allowance(w3, addr, pk, token_addr, amount):
    """Approve router to spend token if needed."""
    c = w3.eth.contract(address=token_addr, abi=ERC20_ABI)
    current = c.functions.allowance(addr, ROUTER).call()
    if current >= amount:
        return True
    log(f'Approving router...')
    tx = c.functions.approve(ROUTER, 2**256 - 1).build_transaction({
        'from': addr,
        'nonce': w3.eth.get_transaction_count(addr),
        'gas': 100000,
        'gasPrice': w3.to_wei('3', 'gwei'),
    })
    signed = Account.sign_transaction(tx, pk)
    h = w3.eth.send_raw_transaction(signed.raw_transaction)
    w3.eth.wait_for_transaction_receipt(h, timeout=120)
    return True


def do_swap(w3, addr, pk, symbol_in, symbol_out):
    """Perform one swap with humanized amount."""
    token_in = TOKENS[symbol_in]
    token_out = TOKENS[symbol_out]

    # Random amount $2k-$4.5k, weighted toward $2-3k
    r = random.random()
    if r < 0.55:
        usd = random.uniform(2000, 3000)
    elif r < 0.85:
        usd = random.uniform(3000, 4000)
    else:
        usd = random.uniform(4000, 4500)
    amount_usd = round(usd, 2)
    amount_in = int(usd * 1e6)  # assume 6 decimals for stables

    c_in = w3.eth.contract(address=token_in, abi=ERC20_ABI)
    bal = c_in.functions.balanceOf(addr).call()
    if bal < amount_in:
        log(f'Insufficient {symbol_in} balance: {bal/1e6:.2f} < {usd:.2f}')
        return False

    ensure_allowance(w3, addr, pk, token_in, amount_in)

    router = w3.eth.contract(address=ROUTER, abi=ROUTER_ABI)
    min_out = int(amount_in * 0.95)  # 5% slippage

    tx = router.functions.swap(token_in, token_out, amount_in, min_out).build_transaction({
        'from': addr,
        'nonce': w3.eth.get_transaction_count(addr),
        'gas': 500000,
        'gasPrice': w3.to_wei(str(random.choice([2, 3, 4, 5])), 'gwei'),
    })
    signed = Account.sign_transaction(tx, pk)
    h = w3.eth.send_raw_transaction(signed.raw_transaction)
    rcpt = w3.eth.wait_for_transaction_receipt(h, timeout=120)
    gas = rcpt.gasUsed
    log(f'Swap ${amount_usd:.0f} {symbol_in}→{symbol_out} | gas={gas}')
    return True


def main():
    log(f'=== Stabilizer Farm starting (daily cap {DAILY_SP} SP) ===')
    notify(f'🟢 Stabilizer farm started (target {DAILY_SP} SP)')

    starting_sp = get_sp_balance(WALLET)
    log(f'Starting SP: {starting_sp:.0f}')

    if starting_sp >= DAILY_SP:
        log('Daily cap already reached — exiting')
        notify(f'✅ Daily cap already met ({starting_sp:.0f} SP). Farm skipped.')
        return

    w3 = get_w3()
    swaps = 0

    while True:
        try:
            current_sp = get_sp_balance(WALLET)
            if current_sp >= DAILY_SP:
                log(f'Target reached: {current_sp:.0f} SP after {swaps} swaps')
                notify(f'🎯 Stabilizer daily target reached: {current_sp:.0f} SP ({swaps} swaps)')
                return

            # Faucet if low
            claim_faucet(w3, WALLET, PK)

            # Random swap
            pair = random.choice(list(TOKENS.keys()))
            while True:
                pair_out = random.choice(list(TOKENS.keys()))
                if pair_out != pair:
                    break

            if do_swap(w3, WALLET, PK, pair, pair_out):
                swaps += 1

            # Humanized delay 5-15s
            time.sleep(5 + random.random() * 10)

        except KeyboardInterrupt:
            log('Interrupted')
            return
        except Exception as e:
            log(f'Error: {e}')
            time.sleep(30)
            w3 = get_w3()  # re-init on error


if __name__ == '__main__':
    main()