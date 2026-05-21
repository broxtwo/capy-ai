"""Check our agent's bonding curve status and find what's needed."""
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

def read_val(addr, sig, extra=""):
    r = w3.eth.call({"to": Web3.to_checksum_address(addr), "data": "0x" + sig + extra})
    return r

def read_uint(addr, sig, extra=""):
    r = read_val(addr, sig, extra)
    return int(r.hex()[:64], 16) if r else 0

def read_addr(addr, sig, extra=""):
    r = read_val(addr, sig, extra)
    return "0x" + r.hex()[24:64] if r else "0x"

# 1. Get curve info for our token
print("=== CURVE STATUS FOR NFT #139 ===")
curve_addr = read_addr(TL, "9550c1d7", tid)  # curveByNftId(139)
print(f"  curveByNftId(139): {curve_addr}")

if curve_addr != "0x" + "0"*40:
    code = w3.eth.get_code(Web3.to_checksum_address(curve_addr))
    print(f"  Code size: {len(code)} bytes")
    
    if len(code) > 2:
        # Check curveEnded
        ended = read_uint(curve_addr, "f058580b")  # curveEnded()
        initialized = read_uint(curve_addr, "b98ad255")  # poolInitialized()
        seeded = read_uint(curve_addr, "12bbaca9")  # poolSeeded()
        print(f"  curveEnded: {ended}")
        print(f"  poolInitialized: {initialized}")
        print(f"  poolSeeded: {seeded}")
else:
    print(f"  No curve contract!")

# 2. Check queued agents' curve status
print("\n=== QUEUED AGENTS CURVE STATUS ===")
for nft_id in [16, 20]:
    nid = hex(nft_id)[2:].zfill(64)
    curve = read_addr(TL, "9550c1d7", nid)
    if curve != "0x" + "0"*40 and len(w3.eth.get_code(Web3.to_checksum_address(curve))) > 2:
        ended = read_uint(curve, "f058580b")
        print(f"  NFT #{nft_id}: curve={curve[:16]}... ended={ended}")
    else:
        print(f"  NFT #{nft_id}: no curve")

# 3. Check some other agents to find ones with ended curves
print("\n=== SCANNING FOR ENDED CURVES ===")
# Check known agents: MORI is at address 0x893c...
# Let's find its NFT ID by scanning
# Actually let's check recent NFT IDs
ended_agents = []
for nft_id in range(1, 30):
    nid = hex(nft_id)[2:].zfill(64)
    try:
        curve = read_addr(TL, "9550c1d7", nid)
        if curve != "0x" + "0"*40:
            code = w3.eth.get_code(Web3.to_checksum_address(curve))
            if len(code) > 2:
                ended = read_uint(curve, "f058580b")
                if ended == 1:
                    ended_agents.append(nft_id)
                    name_r = read_val(NFT, "051a2664", nid)
                    # Decode name
                    hex_val = name_r.hex()
                    try:
                        offset = int(hex_val[:64], 16)
                        length = int(hex_val[64:128], 16)
                        name = bytes.fromhex(hex_val[128:128+length*2]).decode()
                    except:
                        name = "?"
                    level = read_uint(NFT, "86481d40", nid)
                    print(f"  ✅ NFT #{nft_id}: {name} (Lv{level}) curve ENDED")
    except:
        pass

print(f"\n  Total ended in 1-30: {len(ended_agents)}")

# 4. What does our agent need to end curve?
print("\n=== OUR AGENT CURVE ANALYSIS ===")
if curve_addr == "0x" + "0"*40 or len(w3.eth.get_code(Web3.to_checksum_address(curve_addr))) <= 2:
    # Our agent might not have a token yet
    # Check _seed mapping
    seed = read_addr(TL, "18971099", tid)
    print(f"  _seed(139): {seed}")
    seed_code = w3.eth.get_code(Web3.to_checksum_address(seed)) if seed != "0x"+"0"*40 else b""
    print(f"  seed code size: {len(seed_code)} bytes")
    
    # Check isSaleBlocked
    blocked = read_uint(TL, "8a77632a", tid)
    print(f"  isSaleBlocked(139): {blocked}")
    
    # Our agent name
    name_r = read_val(NFT, "051a2664", tid)
    hex_val = name_r.hex()
    try:
        length = int(hex_val[64:128], 16)
        name = bytes.fromhex(hex_val[128:128+length*2]).decode()
        print(f"  Agent name: {name}")
    except:
        pass
    
    # Class
    class_r = read_val(NFT, "4324aa21", tid)
    hex_val2 = class_r.hex()
    try:
        length2 = int(hex_val2[64:128], 16)
        cls = bytes.fromhex(hex_val2[128:128+length2*2]).decode()
        print(f"  Agent class: {cls}")
    except:
        pass

# 5. Check getNextLevelTraitOptions 
print("\n=== LEVEL UP OPTIONS ===")
trait_r = read_val(NFT, "3e534b39", tid)
hex_val = trait_r.hex()
try:
    offset = int(hex_val[:64], 16)
    length = int(hex_val[64:128], 16)
    traits = [int(hex_val[128+i*64:128+(i+1)*64], 16) for i in range(min(length, 10))]
    print(f"  Next level traits: {traits}")
except:
    print(f"  Traits: (decode error)")

# 6. Equipped traits
eq_r = read_val(NFT, "f3b35c39", tid)
hex_val = eq_r.hex()
try:
    offset = int(hex_val[:64], 16)
    length = int(hex_val[64:128], 16)
    equipped = [int(hex_val[128+i*64:128+(i+1)*64], 16) for i in range(min(length, 10))]
    print(f"  Equipped traits: {equipped}")
except:
    print(f"  Equipped: (decode error)")

print("\nDone.")
