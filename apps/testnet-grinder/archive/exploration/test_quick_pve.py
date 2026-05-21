"""Quick PvE discovery - minimal RPC calls."""
import json
from web3 import Web3
from eth_account import Account

w3 = Web3(Web3.HTTPProvider("https://sepolia.base.org"))
account = Account.from_key("0xaed71bdaabded102fb1b83fd83c4be6d8711c761f053b462bce60dc31cf2fb48")
wallet = account.address

ZONE1 = Web3.to_checksum_address("0x470a3daf8b45996281298cdf63f8e7797bbb8a36")
NFT = Web3.to_checksum_address("0x5a5484080299b4e2eb7b503887c3201e94835a42")
tid = hex(139)[2:].zfill(64)

# Game sigs (non-ERC1155, non-ownership)
SIGS = ["02fe5305","03a24d07","05540534","0e462ca6","156e29f6",
        "3a2aff3a","6389ed91","6cdb3d13","6cfa24cc","6f010f02",
        "89ed9114","8a3e168d","9d03f930","ab375641","b67de0af",
        "ef017433","f8f6ea89"]

print(f"Block: {w3.eth.block_number}, Nonce: {w3.eth.get_transaction_count(wallet)}")

# Try estimateGas with tokenId only
print("\n=== Zone1: estimateGas(tokenId) ===")
for sig in SIGS:
    try:
        gas = w3.eth.estimate_gas({"from": wallet, "to": ZONE1, "data": "0x"+sig+tid})
        print(f"  ✅ 0x{sig} → gas={gas}")
    except Exception as e:
        err = str(e)[:80]
        if "revert" in err.lower():
            print(f"  ❌ 0x{sig} → {err}")

# Try on NFT Factory too
print("\n=== NFT Factory: estimateGas(tokenId) ===")
nft_code = w3.eth.get_code(NFT).hex()
nft_sigs = set()
for i in range(0, min(len(nft_code), 5000), 2):
    if nft_code[i:i+2] == "63":
        s = nft_code[i+2:i+10]
        if len(s) == 8:
            nft_sigs.add(s)

# Only test sigs that don't respond to eth_call
for sig in sorted(nft_sigs):
    try:
        w3.eth.call({"to": NFT, "data": "0x"+sig+tid})
        continue  # View function, skip
    except:
        pass
    try:
        w3.eth.call({"to": NFT, "data": "0x"+sig})
        continue
    except:
        pass
    # This sig doesn't respond to views - try estimateGas
    try:
        gas = w3.eth.estimate_gas({"from": wallet, "to": NFT, "data": "0x"+sig+tid})
        print(f"  ✅ 0x{sig} → gas={gas}")
    except Exception as e:
        err = str(e)[:80]
        if "revert" in err.lower() and ("energy" in err.lower() or "cool" in err.lower()):
            print(f"  ⚠️ 0x{sig} → {err}")

print("\nDone.")
