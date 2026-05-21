"""Explore the main game engine contract (21321b) + find token mapping."""
import json, urllib.request
from web3 import Web3
from eth_account import Account

w3 = Web3(Web3.HTTPProvider("https://sepolia.base.org"))
wallet = Account.from_key("0xaed71bdaabded102fb1b83fd83c4be6d8711c761f053b462bce60dc31cf2fb48").address

NFT = "0x5a5484080299b4e2eb7b503887c3201e94835a42"
TL = "0xa1d74a3dc25512852f9b2e7102b8516bb470e0b1"
tid = hex(139)[2:].zfill(64)

# Get the game engine address
def sc(addr, sig, extra=""):
    try:
        r = w3.eth.call({"to": Web3.to_checksum_address(addr), "data": "0x"+sig+extra})
        return r.hex()
    except:
        return None

ge_raw = sc(NFT, "de11c94a", tid)
GAME_ENGINE = "0x" + ge_raw[24:64]
print(f"Game Engine: {GAME_ENGINE}")
ge_code = w3.eth.get_code(Web3.to_checksum_address(GAME_ENGINE))
print(f"Code: {len(ge_code)} bytes")

# Extract selectors
ge_hex = ge_code.hex()
sigs = set()
for i in range(0, min(len(ge_hex), 8000), 2):
    if ge_hex[i:i+2] == "63":
        s = ge_hex[i+2:i+10]
        if len(s) == 8:
            sigs.add(s)

print(f"Selectors: {len(sigs)}")

# Decode via openchain
print("\n=== DECODED FUNCTIONS ===")
all_sigs = sorted(sigs)
decoded = {}

for i in range(0, len(all_sigs), 10):
    batch = all_sigs[i:i+10]
    hex_sigs = ",".join(f"0x{s}" for s in batch)
    url = f"https://api.openchain.xyz/signature-database/v1/lookup?function={hex_sigs}&filter=true"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read())
            results = data.get("result", {}).get("function", {})
            for k, v in sorted(results.items()):
                if v:
                    name = v[0].get("name", "")
                    decoded[k[2:]] = name
                    # Check if view or write
                    r = sc(GAME_ENGINE, k[2:])
                    r2 = sc(GAME_ENGINE, k[2:], tid)
                    if r and r != "00"*32:
                        iv = int(r[:64], 16)
                        val = f"→ {iv}" if iv < 10**10 else f"→ addr"
                        print(f"  {k} VIEW {name} {val}")
                    elif r2 and r2 != "00"*32:
                        iv = int(r2[:64], 16)
                        val = f"→ {iv}" if iv < 10**10 else f"→ addr/data"
                        print(f"  {k} VIEW(tokenId) {name} {val}")
                    else:
                        print(f"  {k} WRITE {name}")
    except Exception as e:
        print(f"  Batch error: {e}")

# Find write functions and try estimateGas
print("\n=== GAME ENGINE WRITE FUNCTIONS (estimateGas) ===")
ge_cs = Web3.to_checksum_address(GAME_ENGINE)
for sig in sorted(sigs):
    # Skip known views
    r = sc(GAME_ENGINE, sig)
    r2 = sc(GAME_ENGINE, sig, tid)
    if (r and r != "00"*32) or (r2 and r2 != "00"*32):
        continue
    
    # Try estimateGas
    try:
        gas = w3.eth.estimate_gas({"from": wallet, "to": ge_cs, "data": "0x"+sig+tid})
        name = decoded.get(sig, "unknown")
        print(f"  ✅ 0x{sig}(tokenId) → gas={gas} [{name}]")
    except Exception as e:
        err = str(e)[:100]
        if any(k in err.lower() for k in ["energy","cool","curve","fight","level","active"]):
            name = decoded.get(sig, "unknown")
            print(f"  ⚠️ 0x{sig}(tokenId) → {err} [{name}]")

print("\nDone.")
