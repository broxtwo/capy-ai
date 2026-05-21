"""Debug fight flow - print ALL errors."""
import json, urllib.request
from web3 import Web3
from eth_account import Account

w3 = Web3(Web3.HTTPProvider("https://sepolia.base.org"))
account = Account.from_key("0xaed71bdaabded102fb1b83fd83c4be6d8711c761f053b462bce60dc31cf2fb48")
wallet = account.address

TL = Web3.to_checksum_address("0xa1d74a3dc25512852f9b2e7102b8516bb470e0b1")
NFT = Web3.to_checksum_address("0x5a5484080299b4e2eb7b503887c3201e94835a42")
tid = hex(139)[2:].zfill(64)

nonce = w3.eth.get_transaction_count(wallet)

# Decode custom errors
url = "https://api.openchain.xyz/signature-database/v1/lookup?function=0xd01dd6ed,0x031a3005&filter=true"
try:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=5) as resp:
        data = json.loads(resp.read())
        print("Custom errors:")
        for k, v in data.get("result", {}).get("function", {}).items():
            if v: print(f"  {k} → {v[0].get('name', '')}")
except:
    pass

# Try choosePrimary with VERBOSE errors
print(f"\n=== choosePrimary VERBOSE ===")
for v in range(10):
    stat = hex(v)[2:].zfill(64)
    data = "0xfa1af65b" + tid + stat
    try:
        gas = w3.eth.estimate_gas({"from": wallet, "to": TL, "data": data})
        print(f"  stat={v}: gas={gas} ✅")
        break
    except Exception as e:
        print(f"  stat={v}: {str(e)[:100]}")

# Try padded string stats
for s in ["STR", "AGI", "INT", "VIT"]:
    stat = s.encode().hex().ljust(64, '0')
    data = "0xfa1af65b" + tid + stat
    try:
        gas = w3.eth.estimate_gas({"from": wallet, "to": TL, "data": data})
        print(f"  stat='{s}': gas={gas} ✅")
        break
    except Exception as e:
        print(f"  stat='{s}': {str(e)[:100]}")

# Maybe choosePrimary is actually called differently
# Let me try: choosePrimary(fightId, stat) instead of (tokenId, stat)
fid = hex(1058)[2:].zfill(64)
print(f"\n=== choosePrimary(fightId, stat) ===")
for v in range(4):
    stat = hex(v)[2:].zfill(64)
    data = "0xfa1af65b" + fid + stat
    try:
        gas = w3.eth.estimate_gas({"from": wallet, "to": TL, "data": data})
        print(f"  fight=1058,stat={v}: gas={gas} ✅")
        break
    except Exception as e:
        print(f"  fight=1058,stat={v}: {str(e)[:60]}")

# Try requestFightRandomness directly
print(f"\n=== requestRandomness VERBOSE ===")
data_rng = "0xdfdae96c" + fid
try:
    # Use eth_call instead of estimateGas to see return value
    r = w3.eth.call({"from": wallet, "to": TL, "data": data_rng})
    print(f"  eth_call result: {r.hex()}")
except Exception as e:
    print(f"  eth_call error: {str(e)[:200]}")

# Check fights mapping — maybe there's a function to get fight details
print(f"\n=== FIGHT DETAILS ===")
# fights(uint256) returns something when called with fightId
for fid_val in [1058, 1057]:
    fid_hex = hex(fid_val)[2:].zfill(64)
    r = None
    try:
        r = w3.eth.call({"to": TL, "data": "0x4315e723" + fid_hex})
        val = int(r.hex()[:64], 16)
        print(f"  fights(#{fid_val}): {val}")
    except:
        print(f"  fights(#{fid_val}): REVERT")

# Maybe the fight already resolved automatically?
# Check if XP/level changed recently
print(f"\n=== STATE ===")

def su(addr, sig, extra=""):
    try:
        r = w3.eth.call({"to": Web3.to_checksum_address(addr), "data": "0x"+sig+extra})
        return int(r.hex()[:64], 16)
    except:
        return -1

print(f"  activeFight: {su(TL, '76cace79', tid)}")
print(f"  fights: {su(TL, '4315e723', tid)}")
print(f"  fightRounds: {su(TL, '34ab6a29', tid)}")
print(f"  totalDmgA: {su(TL, '811f9645', tid)}")
print(f"  totalDmgB: {su(TL, '229103a6', tid)}")
print(f"  XP: {su(NFT, 'b39dfaab', tid)}")
print(f"  Level: {su(NFT, '86481d40', tid)}")
print(f"  Energy: {su(NFT, '7e0358a6', tid)}")

# Try to leaveQueue since we're already matched
# Or try registerForFight again
print(f"\n=== CAN WE RE-REGISTER? ===")
try:
    gas = w3.eth.estimate_gas({"from": wallet, "to": TL, "data": "0xcde056a1" + tid})
    print(f"  registerForFight: gas={gas}")
except Exception as e:
    print(f"  registerForFight: {str(e)[:80]}")

try:
    gas = w3.eth.estimate_gas({"from": wallet, "to": TL, "data": "0xae796ab3" + tid})
    print(f"  leaveQueue: gas={gas}")
except Exception as e:
    print(f"  leaveQueue: {str(e)[:80]}")

print("\nDone.")
