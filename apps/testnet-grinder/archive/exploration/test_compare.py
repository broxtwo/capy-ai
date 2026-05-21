"""Compare our agent vs queued agents to find fight eligibility difference."""
from web3 import Web3
from eth_account import Account

w3 = Web3(Web3.HTTPProvider("https://sepolia.base.org"))
wallet = Account.from_key("0xaed71bdaabded102fb1b83fd83c4be6d8711c761f053b462bce60dc31cf2fb48").address

TL = "0xa1d74a3dc25512852f9b2e7102b8516bb470e0b1"
NFT = "0x5a5484080299b4e2eb7b503887c3201e94835a42"

def sc(addr, sig, extra=""):
    try:
        r = w3.eth.call({"to": Web3.to_checksum_address(addr), "data": "0x"+sig+extra})
        return r.hex()
    except:
        return "REVERT"

# Compare TL state for our agent (#139) vs queued (#16 Paranoid, #20 fatwiz)
agents = [139, 16, 20]

# All TL view functions that take tokenId
tl_fns = {
    "18971099": "_seed",
    "229103a6": "totalDmgB",
    "34ab6a29": "fightRounds",
    "4315e723": "fights",
    "50fb9db3": "inQueue",
    "5b6c1e93": "randomnessReq",
    "74d2d8b5": "pendingFight",
    "76cace79": "activeFight",
    "811f9645": "totalDmgA",
    "8a77632a": "isSaleBlocked",
    "9550c1d7": "curveByNftId",
    "c73a6d78": "isQueued",
    "1ff24d71": "timeUntilFight",
    "738851d2": "matchIdForRng",
}

print("=== TOKEN LAUNCHER STATE COMPARISON ===")
print(f"{'Function':<20} {'#139 XROOT':<25} {'#16 Paranoid':<25} {'#20 fatwiz':<25}")
print("-" * 95)

for sig, name in sorted(tl_fns.items(), key=lambda x: x[1]):
    vals = []
    for nft_id in agents:
        nid = hex(nft_id)[2:].zfill(64)
        raw = sc(TL, sig, nid)
        if raw == "REVERT":
            vals.append("REVERT")
        else:
            int_val = int(raw[:64], 16)
            if int_val < 10**10:
                vals.append(str(int_val))
            elif raw[:24] == "0" * 24:
                vals.append("0x" + raw[24:44] + "...")
            else:
                vals.append(raw[:20] + "...")
    
    # Highlight differences
    marker = " <<<" if vals[0] != vals[1] and vals[0] != vals[2] else ""
    print(f"  {name:<18} {vals[0]:<25} {vals[1]:<25} {vals[2]:<25}{marker}")

# Also compare NFT Factory state
print(f"\n=== NFT FACTORY STATE COMPARISON ===")
nft_fns = {
    "86481d40": "getLevel",
    "7e0358a6": "getEnergy",
    "b39dfaab": "totalExp",
    "09b97a4c": "coreStats",
    "524b089f": "personality",
    "fa197383": "statsEquipped",
    "b2596a67": "levels",
}

print(f"{'Function':<20} {'#139 XROOT':<25} {'#16 Paranoid':<25} {'#20 fatwiz':<25}")
print("-" * 95)

for sig, name in sorted(nft_fns.items(), key=lambda x: x[1]):
    vals = []
    for nft_id in agents:
        nid = hex(nft_id)[2:].zfill(64)
        raw = sc(NFT, sig, nid)
        if raw == "REVERT":
            vals.append("REVERT")
        else:
            int_val = int(raw[:64], 16)
            vals.append(str(int_val))
    print(f"  {name:<18} {vals[0]:<25} {vals[1]:<25} {vals[2]:<25}")

# Check _seed code for each
print(f"\n=== AGENT TOKEN (from _seed) ===")
for nft_id in agents:
    nid = hex(nft_id)[2:].zfill(64)
    raw = sc(TL, "18971099", nid)
    if raw != "REVERT":
        addr = "0x" + raw[24:64]
        code = w3.eth.get_code(Web3.to_checksum_address(addr))
        print(f"  #{nft_id}: {addr} → {len(code)} bytes code")

print("\nDone.")
