"""Execute Zone1 game functions and observe state changes."""
import json
from web3 import Web3
from eth_account import Account

w3 = Web3(Web3.HTTPProvider("https://sepolia.base.org"))
account = Account.from_key("0xaed71bdaabded102fb1b83fd83c4be6d8711c761f053b462bce60dc31cf2fb48")
wallet = account.address

MCF = Web3.to_checksum_address("0x18d1b4dfaf3a7d5ed36b610fa50361d25576afd1")
NFT = Web3.to_checksum_address("0x5a5484080299b4e2eb7b503887c3201e94835a42")
ZONE1 = Web3.to_checksum_address("0x470a3daf8b45996281298cdf63f8e7797bbb8a36")
tid = hex(139)[2:].zfill(64)

mcf_abi = json.loads('[{"constant":true,"inputs":[{"name":"","type":"address"}],"name":"balanceOf","outputs":[{"name":"","type":"uint256"}],"type":"function"}]')
mcf_c = w3.eth.contract(address=MCF, abi=mcf_abi)

def state():
    mcf_bal = mcf_c.functions.balanceOf(wallet).call() / 10**18
    xp = int(w3.eth.call({"to": NFT, "data": "0xb39dfaab" + tid}).hex()[:64], 16)
    level = int(w3.eth.call({"to": NFT, "data": "0x1ade97f7" + tid}).hex()[:64], 16)
    energy = int(w3.eth.call({"to": NFT, "data": "0xfa197383" + tid}).hex()[:64], 16)
    stress = int(w3.eth.call({"to": NFT, "data": "0x34a57cb9" + tid}).hex()[:64], 16)
    return {"mcf": mcf_bal, "xp": xp, "level": level, "energy_or_arch": energy, "stress": stress}

print(f"Wallet: {wallet}")
nonce = w3.eth.get_transaction_count(wallet)
print(f"Nonce: {nonce}")

pre = state()
print(f"\nPRE:  MCF={pre['mcf']:,.2f}  XP={pre['xp']}  Lv={pre['level']}  E/A={pre['energy_or_arch']}  Stress={pre['stress']}")

# Execute 0xab375641(1) — highest gas candidate
sig = "ab375641"
id_hex = hex(1)[2:].zfill(64)
data = "0x" + sig + id_hex

gas = w3.eth.estimate_gas({"from": wallet, "to": ZONE1, "data": data})
print(f"\nExecuting 0x{sig}(id=1) gas={gas}")

tx = {
    "from": wallet, "to": ZONE1, "data": data,
    "nonce": nonce, "gas": int(gas * 1.5),
    "gasPrice": w3.eth.gas_price, "chainId": 84532,
}
signed = account.sign_transaction(tx)
tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
print(f"TX: {tx_hash.hex()}")

receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=30)
print(f"Status: {'OK' if receipt['status']==1 else 'FAIL'}  Gas: {receipt['gasUsed']}  Logs: {len(receipt['logs'])}")

for i, log in enumerate(receipt['logs'][:10]):
    topics = [t.hex() for t in log['topics']]
    print(f"  Log[{i}] addr={log['address'][:20]}...")
    for j, t in enumerate(topics):
        print(f"    topic[{j}]: {t}")
    if log['data'] and log['data'] != b'':
        dh = log['data'].hex()
        # Decode data as uint256 words
        words = [int(dh[k:k+64], 16) for k in range(0, min(len(dh), 320), 64)]
        print(f"    data: {words[:5]}")

post = state()
print(f"\nPOST: MCF={post['mcf']:,.2f}  XP={post['xp']}  Lv={post['level']}  E/A={post['energy_or_arch']}  Stress={post['stress']}")

# Show diff
for k in pre:
    if pre[k] != post[k]:
        print(f"  CHANGED {k}: {pre[k]} → {post[k]}")

if pre == post:
    print("  No state changes detected.")
