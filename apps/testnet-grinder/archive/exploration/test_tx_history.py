"""Check wallet's transaction history to understand XROOT minting flow + find buyable token."""
import json
from web3 import Web3
from eth_account import Account

w3 = Web3(Web3.HTTPProvider("https://sepolia.base.org"))
wallet = "0x71D6820cb2Bfd8A5052AdB7923aD68a1B8E0Ae02"
wallet_low = wallet[2:].lower()

FACTORY = "0x240359025183742f282dc8cbeb7b94cadcebc5b3"
TL = "0xa1d74a3dc25512852f9b2e7102b8516bb470e0b1"
NFT = "0x5a5484080299b4e2eb7b503887c3201e94835a42"

# Check recent blocks for our wallet's transactions
current_block = w3.eth.block_number
print(f"Current block: {current_block}")
nonce = w3.eth.get_transaction_count(wallet)
print(f"Total txs (nonce): {nonce}")

# Get recent transactions using trace_transaction or check by nonce
# Since nonce=41, wallet has sent 41 transactions
# Let's check the last few blocks for Transfer events involving us

# Check NFT Transfer events (topic for Transfer(address,address,uint256))
transfer_topic = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"

# Look for NFT mint events (from=0x0, to=wallet)
print(f"\n=== NFT MINT EVENTS (from=0, to=wallet) ===")
zero_padded = "0x" + "0"*64
wallet_padded = "0x" + wallet_low.zfill(64)

# Check within last 100k blocks
from_block = max(current_block - 100000, 0)
try:
    logs = w3.eth.get_logs({
        "address": Web3.to_checksum_address(NFT),
        "topics": [transfer_topic, zero_padded, wallet_padded],
        "fromBlock": from_block,
        "toBlock": "latest"
    })
    for log in logs:
        token_id = int(log['topics'][3].hex(), 16) if len(log['topics']) > 3 else "?"
        print(f"  Block {log['blockNumber']}: NFT #{token_id} minted to us")
        print(f"    TX: {log['transactionHash'].hex()}")
        
        # Get the full receipt to see all events
        receipt = w3.eth.get_transaction_receipt(log['transactionHash'])
        print(f"    Total logs in tx: {len(receipt['logs'])}")
        for i, rl in enumerate(receipt['logs'][:10]):
            addr = rl['address'][:20]
            topics = [t.hex()[:16] for t in rl['topics']]
            print(f"      [{i}] {addr}... topics={topics}")
            if rl['data'] and len(rl['data']) > 2:
                dh = rl['data'].hex()
                words = [int(dh[k:k+64], 16) for k in range(0, min(len(dh), 256), 64)]
                small = [w for w in words if w < 10**10]
                if small:
                    print(f"          data: {small}")
except Exception as e:
    print(f"  Error: {e}")

# Also check MCF Transfer events TO Factory (buying tokens)
print(f"\n=== MCF TRANSFERS FROM WALLET ===")
try:
    logs = w3.eth.get_logs({
        "address": Web3.to_checksum_address("0x18d1b4dfaf3a7d5ed36b610fa50361d25576afd1"),
        "topics": [transfer_topic, wallet_padded],
        "fromBlock": from_block,
        "toBlock": "latest"
    })
    for log in logs[:10]:
        to_addr = "0x" + log['topics'][2].hex()[24:64]
        amount = int(log['data'].hex(), 16) / 1e18
        print(f"  Block {log['blockNumber']}: {amount:,.2f} MCF → {to_addr[:16]}...")
except Exception as e:
    print(f"  Error: {e}")

# Check the original mint transaction details
print(f"\n=== MINT TX DETAILS ===")
try:
    logs = w3.eth.get_logs({
        "address": Web3.to_checksum_address(NFT),
        "topics": [transfer_topic, zero_padded, wallet_padded],
        "fromBlock": from_block,
        "toBlock": "latest"
    })
    if logs:
        mint_tx = w3.eth.get_transaction(logs[0]['transactionHash'])
        print(f"  From: {mint_tx['from']}")
        print(f"  To: {mint_tx['to']}")
        print(f"  Data (first 200): {mint_tx['input'].hex()[:200]}")
        print(f"  Block: {mint_tx['blockNumber']}")
        
        # Decode the function call
        data = mint_tx['input'].hex()
        sig = data[:8]
        print(f"  Function sig: 0x{sig}")
        
        # Try openchain lookup
        import urllib.request
        url = f"https://api.openchain.xyz/signature-database/v1/lookup?function=0x{sig}&filter=true"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            result = json.loads(resp.read())
            fns = result.get("result", {}).get("function", {})
            for k, v in fns.items():
                if v:
                    print(f"  Function: {v[0].get('name', '')}")
except Exception as e:
    print(f"  Error: {e}")

print("\nDone.")
