"""Debug fight #1058 and try to execute combat."""
from web3 import Web3
from eth_account import Account

w3 = Web3(Web3.HTTPProvider("https://sepolia.base.org"))
account = Account.from_key("0xaed71bdaabded102fb1b83fd83c4be6d8711c761f053b462bce60dc31cf2fb48")
wallet = account.address

TL = Web3.to_checksum_address("0xa1d74a3dc25512852f9b2e7102b8516bb470e0b1")
NFT = Web3.to_checksum_address("0x5a5484080299b4e2eb7b503887c3201e94835a42")
tid = hex(139)[2:].zfill(64)

def su(addr, sig, extra=""):
    try:
        r = w3.eth.call({"to": Web3.to_checksum_address(addr), "data": "0x"+sig+extra})
        return int(r.hex()[:64], 16)
    except Exception as e:
        return str(e)[:60]

nonce = w3.eth.get_transaction_count(wallet)
active = su(TL, "76cace79", tid)
print(f"activeFightOf(139): {active}")
print(f"nextFightId: {su(TL, 'bb7eb248')}")

# Try different fight IDs  
for fid_val in [1058, 1057, 1056, 1055]:
    fid = hex(fid_val)[2:].zfill(64)
    # Try requestFightRandomness
    try:
        gas = w3.eth.estimate_gas({"from": wallet, "to": TL, "data": "0xdfdae96c" + fid})
        print(f"  requestRandomness(#{fid_val}) → gas={gas} ✅")
    except Exception as e:
        err = str(e)[:60]
        print(f"  requestRandomness(#{fid_val}) → {err}")
    
    # Try resolveFight  
    try:
        gas = w3.eth.estimate_gas({"from": wallet, "to": TL, "data": "0xe24f6c86" + fid})
        print(f"  resolveFight(#{fid_val}) → gas={gas} ✅")
    except Exception as e:
        err = str(e)[:60]
        print(f"  resolveFight(#{fid_val}) → {err}")

# Try choosePrimary with different stat formats
print(f"\n=== CHOOSE PRIMARY ===")
stat_options = []
# bytes32 padded strings
for s in ["STR", "AGI", "INT", "VIT", "str", "agi", "int", "vit"]:
    stat_options.append((s, s.encode().ljust(32, b'\x00').hex()))
# keccak hashes
for s in ["STR", "AGI", "INT", "VIT", "strength", "agility", "intelligence", "vitality"]:
    stat_options.append((f"keccak({s})", Web3.keccak(text=s).hex()[2:]))
# simple uint values  
for v in range(10):
    stat_options.append((str(v), hex(v)[2:].zfill(64)))

for name, stat_bytes in stat_options:
    data = "0xfa1af65b" + tid + stat_bytes
    try:
        gas = w3.eth.estimate_gas({"from": wallet, "to": TL, "data": data})
        print(f"  choosePrimary({name}) → gas={gas} ✅")
        
        # Execute!
        tx = {"from": wallet, "to": TL, "data": data, "nonce": nonce,
              "gas": int(gas*1.5), "gasPrice": w3.eth.gas_price, "chainId": 84532}
        signed = account.sign_transaction(tx)
        h = w3.eth.send_raw_transaction(signed.raw_transaction)
        receipt = w3.eth.wait_for_transaction_receipt(h, timeout=60)
        print(f"  TX: {h.hex()} → {'OK' if receipt['status']==1 else 'FAIL'}")
        nonce += 1
        break
    except Exception as e:
        err = str(e)[:60]
        if "already" in err.lower() or "chose" in err.lower():
            print(f"  choosePrimary({name}) → ALREADY CHOSE!")
            break
        if "fight invalid" in err.lower():
            continue  # Try next stat
        if "invalid stat" in err.lower() or "stat" in err.lower():
            print(f"  choosePrimary({name}) → {err}")

# Check if matchmaking triggered — look at fight data
print(f"\n=== FIGHT DATA ===")
# Check randomnessRequestedForFight
for fid_val in [1056, 1057, 1058]:
    fid = hex(fid_val)[2:].zfill(64)
    rng = su(TL, "5b6c1e93", fid)
    match_rng = su(TL, "738851d2", fid)
    print(f"  Fight #{fid_val}: randomnessReq={rng}, matchIdForRng={match_rng}")

# Check if we're still in queue or fight
print(f"\n=== CURRENT STATUS ===")
print(f"  inQueue: {su(TL, '50fb9db3', tid)}")
print(f"  activeFight: {su(TL, '76cace79', tid)}")
print(f"  pending: {su(TL, '74d2d8b5', tid)}")
print(f"  isQueued: {su(TL, 'c73a6d78', tid)}")
print(f"  fights: {su(TL, '4315e723', tid)}")
print(f"  XP: {su(NFT, 'b39dfaab', tid)}")

print("\nDone.")
