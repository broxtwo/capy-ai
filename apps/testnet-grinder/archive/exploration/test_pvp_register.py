"""Register agent #139 for PvP fight."""
import json
from web3 import Web3
from eth_account import Account

w3 = Web3(Web3.HTTPProvider("https://sepolia.base.org"))
account = Account.from_key("0xaed71bdaabded102fb1b83fd83c4be6d8711c761f053b462bce60dc31cf2fb48")
wallet = account.address

TL = Web3.to_checksum_address("0xa1d74a3dc25512852f9b2e7102b8516bb470e0b1")
NFT = Web3.to_checksum_address("0x5a5484080299b4e2eb7b503887c3201e94835a42")
MCF = Web3.to_checksum_address("0x18d1b4dfaf3a7d5ed36b610fa50361d25576afd1")
tid = hex(139)[2:].zfill(64)

mcf_abi = json.loads('[{"constant":true,"inputs":[{"name":"","type":"address"}],"name":"balanceOf","outputs":[{"name":"","type":"uint256"}],"type":"function"},{"constant":true,"inputs":[{"name":"","type":"address"},{"name":"","type":"address"}],"name":"allowance","outputs":[{"name":"","type":"uint256"}],"type":"function"}]')
mcf_c = w3.eth.contract(address=MCF, abi=mcf_abi)

def read_uint(addr, sig, extra=""):
    r = w3.eth.call({"to": Web3.to_checksum_address(addr), "data": "0x"+sig+extra})
    return int(r.hex()[:64], 16) if r else 0

print(f"Wallet: {wallet}")
nonce = w3.eth.get_transaction_count(wallet)
print(f"Nonce: {nonce}")
print(f"MCF: {mcf_c.functions.balanceOf(wallet).call()/1e18:,.2f}")
print(f"MCF allowance to TL: {mcf_c.functions.allowance(wallet, TL).call()/1e18:,.2f}")

# Pre-fight state
print("\n=== PRE-FIGHT STATE ===")
print(f"  inQueue(139): {read_uint(TL, '50fb9db3', tid)}")
print(f"  isQueued(139): {read_uint(TL, 'c73a6d78', tid)}")
print(f"  activeFightOf(139): {read_uint(TL, '76cace79', tid)}")
print(f"  isTokenInPendingFight(139): {read_uint(TL, '74d2d8b5', tid)}")
print(f"  timeUntilFight(139): {read_uint(TL, '1ff24d71', tid)}")
print(f"  queueLength: {read_uint(TL, 'ab91c7b0')}")
print(f"  nextFightId: {read_uint(TL, 'bb7eb248')}")

# Read queue
try:
    r = w3.eth.call({"to": TL, "data": "0x01fce27e"})
    hex_val = r.hex()
    # Decode dynamic array
    offset = int(hex_val[:64], 16)
    length = int(hex_val[64:128], 16)
    queue_ids = []
    for i in range(min(length, 10)):
        val = int(hex_val[128+i*64:128+(i+1)*64], 16)
        queue_ids.append(val)
    print(f"  queue: {queue_ids}")
except:
    print(f"  queue: (decode error)")

# Try registerForFight
print("\n=== REGISTER FOR FIGHT ===")
sig = "cde056a1"  # registerForFight(uint256)
data = "0x" + sig + tid

try:
    gas = w3.eth.estimate_gas({"from": wallet, "to": TL, "data": data})
    print(f"  estimateGas: {gas} → EXECUTABLE!")
    
    tx = {
        "from": wallet, "to": TL, "data": data,
        "nonce": nonce, "gas": int(gas * 1.5),
        "gasPrice": w3.eth.gas_price, "chainId": 84532,
    }
    signed = account.sign_transaction(tx)
    tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
    print(f"  TX: {tx_hash.hex()}")
    
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=60)
    print(f"  Status: {'SUCCESS' if receipt['status']==1 else 'FAILED'}")
    print(f"  Gas: {receipt['gasUsed']}")
    print(f"  Logs: {len(receipt['logs'])}")
    
    for i, log in enumerate(receipt['logs'][:5]):
        topics = [t.hex()[:16] for t in log['topics']]
        print(f"    Log[{i}]: {log['address'][:20]}... t={topics}")
        if log['data']:
            dh = log['data'].hex()
            words = [int(dh[k:k+64], 16) for k in range(0, min(len(dh), 320), 64)]
            print(f"      data: {words[:5]}")
    
    nonce += 1
    
except Exception as e:
    print(f"  Error: {str(e)[:200]}")

# Post-fight state
print("\n=== POST STATE ===")
print(f"  MCF: {mcf_c.functions.balanceOf(wallet).call()/1e18:,.2f}")
print(f"  inQueue(139): {read_uint(TL, '50fb9db3', tid)}")
print(f"  isQueued(139): {read_uint(TL, 'c73a6d78', tid)}")
print(f"  activeFightOf(139): {read_uint(TL, '76cace79', tid)}")
print(f"  queueLength: {read_uint(TL, 'ab91c7b0')}")
print(f"  XP: {read_uint(NFT, 'b39dfaab', tid)}")
print(f"  Level: {read_uint(NFT, '86481d40', tid)}")
print(f"  Energy: {read_uint(NFT, '7e0358a6', tid)}")
