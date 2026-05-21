"""Find actual buy function and fill XROOT bonding curve."""
import json, urllib.request
from web3 import Web3
from eth_account import Account

w3 = Web3(Web3.HTTPProvider("https://sepolia.base.org"))
account = Account.from_key("0xaed71bdaabded102fb1b83fd83c4be6d8711c761f053b462bce60dc31cf2fb48")
wallet = account.address

FACTORY = Web3.to_checksum_address("0x240359025183742f282dc8cbeb7b94cadcebc5b3")
REAL_TOKEN = Web3.to_checksum_address("0xb82CEaFBBcED1cB740cE5Fc60298388F3A37b9b3")
MCF = Web3.to_checksum_address("0x18d1b4dfaf3a7d5ed36b610fa50361d25576afd1")
TL = Web3.to_checksum_address("0xa1d74a3dc25512852f9b2e7102b8516bb470e0b1")
NFT = Web3.to_checksum_address("0x5a5484080299b4e2eb7b503887c3201e94835a42")

tid = hex(139)[2:].zfill(64)
token_padded = REAL_TOKEN[2:].lower().zfill(64)

def sc(addr, sig, extra=""):
    try:
        r = w3.eth.call({"to": Web3.to_checksum_address(addr), "data": "0x"+sig+extra})
        return r.hex()
    except:
        return None

# 1. Decode mint function + find buy function
print("=== DECODE FUNCTIONS ===")
url = "https://api.openchain.xyz/signature-database/v1/lookup?function=0xa54c6e69,0xc625e9b1,0x135a9c81&filter=true"
try:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        data = json.loads(resp.read())
        for k, v in data.get("result", {}).get("function", {}).items():
            if v:
                print(f"  {k} → {v[0].get('name', '')}")
except Exception as e:
    print(f"  Error: {e}")

# 2. The token itself might have a buy function
print("\n=== TOKEN BUY FUNCTIONS ===")
token_code = w3.eth.get_code(REAL_TOKEN).hex()
token_sigs = set()
for i in range(0, min(len(token_code), 6000), 2):
    if token_code[i:i+2] == "63":
        s = token_code[i+2:i+10]
        if len(s) == 8:
            token_sigs.add(s)

print(f"  Token selectors: {len(token_sigs)}")

# Decode all
all_sigs = sorted(token_sigs)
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
                    if any(kw in name.lower() for kw in ["buy","sell","swap","curve","trade","mint","claim","redeem"]):
                        print(f"  {k} → {name} *** INTERESTING ***")
                    elif "transfer" not in name.lower() and "approve" not in name.lower() and "balance" not in name.lower() and "allowance" not in name.lower():
                        print(f"  {k} → {name}")
    except:
        pass

# 3. Try estimateGas for buy-related functions on token
print(f"\n=== TOKEN WRITE FUNCTIONS ===")
for sig in sorted(token_sigs):
    r = sc(REAL_TOKEN, sig)
    r2 = sc(REAL_TOKEN, sig, tid)
    if (r and r != "00"*32) or (r2 and r2 != "00"*32):
        continue
    
    # Try with MCF amount
    mcf_amount = hex(int(100 * 1e18))[2:].zfill(64)
    for label, args in [
        ("100 MCF", mcf_amount),
        ("tokenId", tid),
        ("100 MCF, tokenAddr", mcf_amount + token_padded),
    ]:
        data = "0x" + sig + args
        try:
            gas = w3.eth.estimate_gas({"from": wallet, "to": REAL_TOKEN, "data": data})
            print(f"  ✅ 0x{sig}({label}) → gas={gas}")
            break
        except Exception as e:
            err = str(e)[:80]
            if any(k in err.lower() for k in ["curve","ended","amount","insufficient"]):
                print(f"  ⚠️ 0x{sig}({label}) → {err}")
                break

# 4. Try buyTokens on Factory with MCF amount as first param
print(f"\n=== FACTORY buyTokens (MCF amount as param) ===")
for mcf_val in [100, 1000, 10000]:
    mcf_hex = hex(int(mcf_val * 1e18))[2:].zfill(64)
    data = "0xc625e9b1" + mcf_hex + token_padded
    try:
        gas = w3.eth.estimate_gas({"from": wallet, "to": FACTORY, "data": data})
        print(f"  ✅ buyTokens({mcf_val} MCF, XROOT) → gas={gas}")
    except Exception as e:
        print(f"  ❌ buyTokens({mcf_val} MCF, XROOT) → {str(e)[:100]}")

# 5. Check the token for a buyPresale or similar
print(f"\n=== CHECK REGISTRY ===")
REGISTRY = Web3.to_checksum_address("0xf7a65A5E40D501837F4e434357fE7bA0df6Fc2B1")
reg_code = w3.eth.get_code(REGISTRY).hex()
reg_sigs = set()
for i in range(0, min(len(reg_code), 4000), 2):
    if reg_code[i:i+2] == "63":
        s = reg_code[i+2:i+10]
        if len(s) == 8:
            reg_sigs.add(s)

print(f"  Registry selectors: {len(reg_sigs)}")
for i in range(0, len(sorted(reg_sigs)), 10):
    batch = sorted(reg_sigs)[i:i+10]
    hex_sigs = ",".join(f"0x{s}" for s in batch)
    url = f"https://api.openchain.xyz/signature-database/v1/lookup?function={hex_sigs}&filter=true"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read())
            results = data.get("result", {}).get("function", {})
            for k, v in sorted(results.items()):
                if v:
                    print(f"    {k} → {v[0].get('name', '')}")
    except:
        pass

print("\nDone.")
