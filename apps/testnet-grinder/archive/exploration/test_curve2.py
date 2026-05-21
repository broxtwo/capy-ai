"""Check curve status — handle reverts."""
from web3 import Web3
from eth_account import Account

w3 = Web3(Web3.HTTPProvider("https://sepolia.base.org"))
wallet = Account.from_key("0xaed71bdaabded102fb1b83fd83c4be6d8711c761f053b462bce60dc31cf2fb48").address

TL = "0xa1d74a3dc25512852f9b2e7102b8516bb470e0b1"
NFT = "0x5a5484080299b4e2eb7b503887c3201e94835a42"
tid139 = hex(139)[2:].zfill(64)

def safe_call(addr, sig, extra=""):
    try:
        r = w3.eth.call({"to": Web3.to_checksum_address(addr), "data": "0x"+sig+extra})
        return r
    except:
        return None

def safe_uint(addr, sig, extra=""):
    r = safe_call(addr, sig, extra)
    return int(r.hex()[:64], 16) if r else -1

def safe_addr(addr, sig, extra=""):
    r = safe_call(addr, sig, extra)
    return "0x" + r.hex()[24:64] if r else "REVERTED"

def safe_str(addr, sig, extra=""):
    r = safe_call(addr, sig, extra)
    if not r: return "REVERTED"
    h = r.hex()
    try:
        l = int(h[64:128], 16)
        return bytes.fromhex(h[128:128+l*2]).decode()
    except:
        return h[:40]

# Our agent
print("=== NFT #139 ===")
print(f"  name: {safe_str(NFT, '051a2664', tid139)}")
print(f"  class: {safe_str(NFT, '4324aa21', tid139)}")
print(f"  level: {safe_uint(NFT, '86481d40', tid139)}")
print(f"  energy: {safe_uint(NFT, '7e0358a6', tid139)}")
print(f"  XP: {safe_uint(NFT, 'b39dfaab', tid139)}")
print(f"  curveByNftId: {safe_addr(TL, '9550c1d7', tid139)}")
print(f"  _seed: {safe_addr(TL, '18971099', tid139)}")

# Check agents that ARE in the queue (they can fight)
print("\n=== QUEUED AGENTS (can fight) ===")
for nft_id in [16, 20]:
    nid = hex(nft_id)[2:].zfill(64)
    print(f"\n  NFT #{nft_id}:")
    print(f"    name: {safe_str(NFT, '051a2664', nid)}")
    print(f"    level: {safe_uint(NFT, '86481d40', nid)}")
    print(f"    curve: {safe_addr(TL, '9550c1d7', nid)}")
    curve = safe_addr(TL, "9550c1d7", nid)
    if curve != "REVERTED" and curve != "0x"+"0"*40:
        print(f"    curveEnded: {safe_uint(curve, 'f058580b')}")

# Scan wider range for ended curves
print("\n=== SCAN NFT 1-20: CURVE STATUS ===")
for nft_id in range(1, 21):
    nid = hex(nft_id)[2:].zfill(64)
    curve = safe_addr(TL, "9550c1d7", nid)
    if curve == "REVERTED":
        continue
    name = safe_str(NFT, "051a2664", nid)
    if curve != "0x"+"0"*40:
        ended = safe_uint(curve, "f058580b")
        level = safe_uint(NFT, "86481d40", nid)
        print(f"  #{nft_id} {name}: Lv{level} curve={'ENDED' if ended==1 else 'ACTIVE'}")

# Check if our agent was minted for free (no curve)
print(f"\n=== WHY CAN'T #139 FIGHT? ===")
print(f"  _seed(139): {safe_addr(TL, '18971099', tid139)}")
# The _seed might be the token address, but it has 0 bytes code
seed = safe_addr(TL, "18971099", tid139)
if seed != "REVERTED":
    code = w3.eth.get_code(Web3.to_checksum_address(seed))
    print(f"  seed code: {len(code)} bytes")

# Maybe we need to CREATE the token first (launch the bonding curve)
# Check if there's a launchToken function
print(f"\n=== TOKEN LAUNCHER WRITE FUNCTIONS FOR CREATING TOKENS ===")
tl_code = w3.eth.get_code(Web3.to_checksum_address(TL)).hex()
tl_sigs = set()
for i in range(0, min(len(tl_code), 6000), 2):
    if tl_code[i:i+2] == "63":
        s = tl_code[i+2:i+10]
        if len(s) == 8:
            tl_sigs.add(s)

# The NFT factory might have the createToken function instead
nft_code = w3.eth.get_code(Web3.to_checksum_address(NFT)).hex()
nft_sigs = set()
for i in range(0, min(len(nft_code), 6000), 2):
    if nft_code[i:i+2] == "63":
        s = nft_code[i+2:i+10]
        if len(s) == 8:
            nft_sigs.add(s)

# Try create/launch/mint patterns on NFT Factory
import urllib.request, json
all_sigs = sorted(nft_sigs | tl_sigs)
# Lookup all at once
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
                    if any(kw in name.lower() for kw in ["create","launch","deploy","mint","spawn","buy","sell","trade"]):
                        print(f"  {k} → {name}")
    except:
        pass

print("\nDone.")
