"""Decode ALL Token Launcher selectors — this is the arena contract."""
import json
import urllib.request
from web3 import Web3
from eth_account import Account

w3 = Web3(Web3.HTTPProvider("https://sepolia.base.org"))
account = Account.from_key("0xaed71bdaabded102fb1b83fd83c4be6d8711c761f053b462bce60dc31cf2fb48")
wallet = account.address

TL = Web3.to_checksum_address("0xa1d74a3dc25512852f9b2e7102b8516bb470e0b1")
NFT = Web3.to_checksum_address("0x5a5484080299b4e2eb7b503887c3201e94835a42")
tid = hex(139)[2:].zfill(64)

# Extract ALL selectors from Token Launcher
code = w3.eth.get_code(TL).hex()
sigs = set()
for i in range(0, min(len(code), 6000), 2):
    if code[i:i+2] == "63":
        s = code[i+2:i+10]
        if len(s) == 8:
            sigs.add(s)

print(f"Token Launcher selectors: {len(sigs)}")

# Batch lookup via openchain
all_sigs = sorted(sigs)
print("\n=== OPENCHAIN DECODE ===")
for i in range(0, len(all_sigs), 8):
    batch = all_sigs[i:i+8]
    hex_sigs = ",".join(f"0x{s}" for s in batch)
    url = f"https://api.openchain.xyz/signature-database/v1/lookup?function={hex_sigs}&filter=true"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read())
            results = data.get("result", {}).get("function", {})
            for sig_hex, matches in sorted(results.items()):
                if matches:
                    names = [m.get("name", "") for m in matches[:3]]
                    # Check if it's a view or write
                    r = None
                    try:
                        r = w3.eth.call({"to": TL, "data": sig_hex})
                    except:
                        pass
                    is_view = r is not None and r != b'\x00' * 32
                    tag = "VIEW" if is_view else "WRITE?"
                    print(f"  {sig_hex} [{tag}] → {names[0]}")
                else:
                    # Try eth_call to classify
                    sig = sig_hex[2:]
                    r = None
                    try:
                        r = w3.eth.call({"to": TL, "data": "0x" + sig})
                    except:
                        pass
                    tag = "VIEW" if (r and r != b'\x00' * 32) else "????"
                    print(f"  {sig_hex} [{tag}] → (not in database)")
    except Exception as e:
        print(f"  Batch error: {e}")

# Find write functions and try estimateGas
print("\n=== WRITE FUNCTION CANDIDATES (estimateGas) ===")
write_sigs = []
for sig in sorted(sigs):
    r = None
    try:
        r = w3.eth.call({"to": TL, "data": "0x" + sig})
    except:
        pass
    if not r or r == b'\x00' * 32:
        try:
            r2 = w3.eth.call({"to": TL, "data": "0x" + sig + tid})
        except:
            r2 = None
        if not r2 or r2 == b'\x00' * 32:
            write_sigs.append(sig)

print(f"  Found {len(write_sigs)} potential write sigs")

for sig in write_sigs:
    # Try (tokenId)
    try:
        gas = w3.eth.estimate_gas({"from": wallet, "to": TL, "data": "0x" + sig + tid})
        print(f"  ✅ 0x{sig}(tokenId=139) → gas={gas}")
    except Exception as e:
        err = str(e)[:100]
        if any(k in err.lower() for k in ["energy","cool","not enough","fight","round","already"]):
            print(f"  ⚠️ 0x{sig}(tokenId=139) → {err}")

# Also try (tokenIdA, tokenIdB) for PvP
print("\n=== PVP PATTERN (tokenA=139, tokenB=1) ===")
tid_b = hex(1)[2:].zfill(64)
for sig in write_sigs:
    try:
        gas = w3.eth.estimate_gas({"from": wallet, "to": TL, "data": "0x" + sig + tid + tid_b})
        print(f"  ✅ 0x{sig}(139, 1) → gas={gas}")
    except Exception as e:
        err = str(e)[:100]
        if any(k in err.lower() for k in ["energy","cool","fight","round","match","opponent"]):
            print(f"  ⚠️ 0x{sig}(139, 1) → {err}")

# Summary of agent state
print(f"\n=== AGENT #139 FULL STATE ===")
state_fns = {
    "getLevel": "86481d40",
    "getEnergy": "7e0358a6",
    "totalExp": "b39dfaab",
    "getExp": "e498922f",
    "coreStats": "09b97a4c",
    "personalityStats": "524b089f",
    "getCoreStatsWithEquipment": "fa197383",
    "getPersonality": "1ade97f7",
    "levels": "b2596a67",
}
for name, sig in state_fns.items():
    r = w3.eth.call({"to": NFT, "data": "0x" + sig + tid})
    val = int(r.hex()[:64], 16)
    print(f"  {name}: {val}")

# fights from Token Launcher
fight_fns = {
    "fights": "4315e723",
    "fightRounds": "34ab6a29",
    "totalDamageByTokenA": "811f9645",
    "totalDamageByTokenB": "229103a6",
}
for name, sig in fight_fns.items():
    r = w3.eth.call({"to": TL, "data": "0x" + sig + tid})
    val = int(r.hex()[:64], 16)
    print(f"  {name}: {val}")

print("\nDone.")
