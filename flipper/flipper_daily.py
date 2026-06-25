#!/usr/bin/env python3
"""Flipper Daily Grind — opens + holds + closes SOL-PERP position for XP.

Required env (see .env.example):
  FLIPPER_WALLET_ADDR - base58 Solana address
  FLIPPER_WALLET_PK   - base58 private key
"""
import base58, base64, json, os, random, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone, timedelta
from nacl.signing import SigningKey
from solders.keypair import Keypair
from solders.transaction import VersionedTransaction

ENV_FILE = os.path.join(os.path.dirname(__file__), '.env')
if os.path.exists(ENV_FILE):
    with open(ENV_FILE) as f:
        for line in f:
            if '=' in line and not line.startswith('#'):
                k, v = line.strip().split('=', 1)
                os.environ.setdefault(k, v.strip().strip('"'))

API = 'https://perps-api-devnet-staging.flpp.io/trpc'
RPC = 'https://api.devnet.solana.com'

WALLET = os.environ['FLIPPER_WALLET_ADDR']
PK = os.environ['FLIPPER_WALLET_PK']

WIB = timezone(timedelta(hours=7))


def rpc_call(method, params, rid=1):
    data = json.dumps({'jsonrpc': '2.0', 'id': rid, 'method': method, 'params': params}).encode()
    req = urllib.request.Request(RPC, data=data, headers={'Content-Type': 'application/json'})
    return json.loads(urllib.request.urlopen(req, timeout=15).read())


def http_post(url, payload, headers=None):
    h = {'Content-Type': 'application/json'}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers=h)
    return json.loads(urllib.request.urlopen(req, timeout=20).read())


def http_get(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {})
    return json.loads(urllib.request.urlopen(req, timeout=15).read())


def auth():
    """Get JWT token via signed challenge."""
    pk = base58.b58decode(PK)
    sk = SigningKey(pk[:32])
    challenge = http_post(f'{API}/auth.challenge?batch=1',
                          {'0': {'json': {'walletAddress': WALLET}}})[0]['result']['data']['json']['nonce']
    sig = base64.b64encode(sk.sign(f'flipper-auth:{challenge}'.encode()).signature).decode()
    return http_post(f'{API}/auth.verify?batch=1',
                     {'0': {'json': {'walletAddress': WALLET, 'nonce': challenge, 'signature': sig}}})[0]['result']['data']['json']['token']


def qget(method, token, params):
    enc = urllib.parse.quote(json.dumps({'0': {'json': params}}))
    return http_get(f'{API}/{method}?batch=1&input={enc}',
                    headers={'Authorization': f'Bearer {token}'})[0]['result']['data']['json']


def main():
    print(f'[{datetime.now(WIB):%Y-%m-%d %H:%M WIB}] Flipper daily grind starting...')
    pk = base58.b58decode(PK)
    kp = Keypair.from_bytes(pk)

    token = auth()

    # 1. Portfolio check
    pf = qget('portfolio.get', token, {'walletAddress': WALLET})
    equity = pf['totalEquity']
    usdc = pf['collateralBalances']['usdc']
    print(f'  Equity: ${equity:.2f}, USDC: ${usdc:.2f}')

    # 2. Refill USDC if low (free testnet faucet)
    if usdc < 30:
        print('  Requesting USDC from faucet...')
        try:
            http_post(f'{API}/faucet.requestTokens?batch=1',
                      {'0': {'json': {'token': 'usdc', 'walletAddress': WALLET}}})
            time.sleep(5)
        except Exception as e:
            print(f'  Faucet failed: {e}')

    # 3. Close any existing position first
    positions = qget('positions.list', token, {'walletAddress': WALLET}).get('positions', [])
    open_pos = [p for p in positions if p['status'] == 'open']
    if open_pos:
        print(f'  Closing existing position: {open_pos[0]["market"]} {open_pos[0]["side"]}')
        close = http_post(f'{API}/positions.close?batch=1',
                          {'0': {'json': {'positionId': open_pos[0]['id'],
                                          'walletAddress': WALLET,
                                          'closePercent': 100,
                                          'maxSlippageBps': 100}}},
                          headers={'Authorization': f'Bearer {token}'})[0]
        if 'result' in close:
            cd = close['result']['data']['json']
            if cd.get('serializedTransaction'):
                tx = VersionedTransaction.from_bytes(base64.b64decode(cd['serializedTransaction']))
                signed = VersionedTransaction(tx.message, [kp])
                r = rpc_call('sendTransaction', [base64.b64encode(bytes(signed)).decode(),
                                                 {'encoding': 'base64', 'skipPreflight': True}])
                if 'result' in r:
                    print(f'  Closed: https://solscan.io/tx/{r["result"]}?cluster=devnet')
                    time.sleep(3)

    # 4. Open new position — alternate side daily
    side = 'long' if datetime.now(WIB).toordinal() % 2 == 0 else 'short'
    SIZE, LEV = 25, 2
    print(f'  Opening {side.upper()} SOL-PERP ${SIZE} lev={LEV}x')

    order = http_post(f'{API}/orders.create?batch=1',
                      {'0': {'json': {'walletAddress': WALLET, 'orderType': 'market',
                                      'market': 'SOL-PERP', 'side': side,
                                      'sizeUsd': SIZE, 'leverage': LEV,
                                      'executionMode': 'smart',
                                      'collateralType': 'usdc',
                                      'maxSlippageBps': 100}}},
                      headers={'Authorization': f'Bearer {token}'})[0]['result']['data']['json']

    if not order.get('serializedTransaction'):
        print(f'  Open failed: {json.dumps(order)[:200]}')
        sys.exit(1)

    tx = VersionedTransaction.from_bytes(base64.b64decode(order['serializedTransaction']))
    signed = VersionedTransaction(tx.message, [kp])
    r = rpc_call('sendTransaction', [base64.b64encode(bytes(signed)).decode(),
                                     {'encoding': 'base64', 'skipPreflight': True}])
    if 'result' not in r:
        print(f'  TX failed: {r}')
        sys.exit(1)

    open_sig = r['result']
    open_price = order['route']['estimatedAvgPrice']
    print(f'  Opened @ ${open_price:.4f}: https://solscan.io/tx/{open_sig}?cluster=devnet')

    # 5. Hold 5 min ± 30s (humanized)
    hold = 300 + random.randint(-30, 30)
    print(f'  Holding {hold//60}m {hold%60}s...')
    time.sleep(hold)

    # 6. Close
    positions = qget('positions.list', token, {'walletAddress': WALLET}).get('positions', [])
    target = None
    for p in positions:
        if p['market'] == 'SOL-PERP' and p['side'] == side and p['status'] == 'open':
            target = p
            break

    if not target:
        print('  Position not found after open — likely auto-closed by server')
        return

    close = http_post(f'{API}/positions.close?batch=1',
                      {'0': {'json': {'positionId': target['id'],
                                      'walletAddress': WALLET,
                                      'closePercent': 100,
                                      'maxSlippageBps': 100}}},
                      headers={'Authorization': f'Bearer {token}'})[0]
    if 'error' in close:
        print(f'  Close failed: {close["error"]}')
        sys.exit(1)

    cd = close['result']['data']['json']
    if cd.get('serializedTransaction'):
        tx = VersionedTransaction.from_bytes(base64.b64decode(cd['serializedTransaction']))
        signed = VersionedTransaction(tx.message, [kp])
        r = rpc_call('sendTransaction', [base64.b64encode(bytes(signed)).decode(),
                                         {'encoding': 'base64', 'skipPreflight': True}])
        if 'result' in r:
            close_price = cd['currentPrice']
            pnl = (close_price - open_price) / open_price * SIZE
            if side == 'short':
                pnl = -pnl
            print(f'  Closed @ ${close_price:.4f}: https://solscan.io/tx/{r["result"]}?cluster=devnet')
            print(f'  PnL: ${pnl:+.4f}')


if __name__ == '__main__':
    main()