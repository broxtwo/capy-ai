"""Scan for NFT mint event in 2000-block chunks."""
import json, urllib.request
from web3 import Web3

w3 = Web3(Web3.HTTPProvider("https://sepolia.base.org"))
wallet = "0x71D6820cb2Bfd8A5052AdB7923aD68a1B8E0Ae02"
NFT = Web3.to_checksum_address("0x5a5484080299b4e2eb7b503887c3201e94835a42")

transfer_topic = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
zero_padded = "0x" + "0"*64
wallet_padded = "0x" + wallet[2:].lower().zfill(64)

current = w3.eth.block_number
print(f"Current block: {current}")

# Scan backwards in 2000-block chunks
found = False
for start in range(current, current - 200000, -2000):
    end = start
    begin = max(start - 1999, 0)
    try:
        logs = w3.eth.get_logs({
            "address": NFT,
            "topics": [transfer_topic, zero_padded, wallet_padded],
            "fromBlock": begin,
            "toBlock": end
        })
        if logs:
            for log in logs:
                token_id = int(log['topics'][3].hex(), 16)
                print(f"\n✅ Found NFT #{token_id} mint at block {log['blockNumber']}")
                print(f"   TX: {log['transactionHash'].hex()}")
                
                # Get full receipt
                receipt = w3.eth.get_transaction_receipt(log['transactionHash'])
                tx = w3.eth.get_transaction(log['transactionHash'])
                print(f"   From: {tx['from']}")
                print(f"   To: {tx['to']}")
                sig = tx['input'].hex()[:8]
                print(f"   Function: 0x{sig}")
                print(f"   Logs: {len(receipt['logs'])}")
                
                for i, rl in enumerate(receipt['logs'][:15]):
                    addr = rl['address']
                    topics = [t.hex()[:20] for t in rl['topics']]
                    data_hex = rl['data'].hex() if rl['data'] else ""
                    words = []
                    if data_hex:
                        words = [int(data_hex[k:k+64], 16) for k in range(0, min(len(data_hex), 320), 64)]
                    print(f"   [{i}] {addr}")
                    for j, t in enumerate(topics):
                        print(f"       topic[{j}]: {t}...")
                    if words:
                        small = [w if w < 10**10 else f"0x{hex(w)[2:][:12]}..." for w in words]
                        print(f"       data: {small[:4]}")
                
                # Lookup function name
                try:
                    url = f"https://api.openchain.xyz/signature-database/v1/lookup?function=0x{sig}&filter=true"
                    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                    with urllib.request.urlopen(req, timeout=5) as resp:
                        data = json.loads(resp.read())
                        fns = data.get("result", {}).get("function", {})
                        for k, v in fns.items():
                            if v:
                                print(f"   Function name: {v[0].get('name', '')}")
                except:
                    pass
                
                found = True
            break
    except:
        pass

if not found:
    print("Mint not found in last 200k blocks. Trying Blockscout API...")
    try:
        url = f"https://base-sepolia.blockscout.com/api/v2/addresses/{wallet}/token-transfers?type=ERC-721"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read())
            print(f"  Got {len(data.get('items', []))} transfers")
            for item in data.get("items", [])[:5]:
                print(f"  Token #{item.get('total', {}).get('token_id', '?')}: {item.get('type', '')}")
    except Exception as e:
        print(f"  Blockscout error: {e}")

print("\nDone.")
