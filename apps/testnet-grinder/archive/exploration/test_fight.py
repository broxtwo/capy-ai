"""Check fight status and execute combat if matched."""
import time, json
from web3 import Web3
from eth_account import Account

w3 = Web3(Web3.HTTPProvider("https://sepolia.base.org"))
account = Account.from_key("0xaed71bdaabded102fb1b83fd83c4be6d8711c761f053b462bce60dc31cf2fb48")
wallet = account.address

TL = Web3.to_checksum_address("0xa1d74a3dc25512852f9b2e7102b8516bb470e0b1")
NFT = Web3.to_checksum_address("0x5a5484080299b4e2eb7b503887c3201e94835a42")
MCF = Web3.to_checksum_address("0x18d1b4dfaf3a7d5ed36b610fa50361d25576afd1")
TOKEN = Web3.to_checksum_address("0xb82CEaFBBcED1cB740cE5Fc60298388F3A37b9b3")
tid = hex(139)[2:].zfill(64)

def sc_uint(addr, sig, extra=""):
    try:
        r = w3.eth.call({"to": Web3.to_checksum_address(addr), "data": "0x"+sig+extra})
        return int(r.hex()[:64], 16)
    except:
        return -1

nonce = w3.eth.get_transaction_count(wallet)

print("=== FIGHT STATUS ===")
print(f"  inQueue(139): {sc_uint(TL, '50fb9db3', tid)}")
print(f"  isQueued(139): {sc_uint(TL, 'c73a6d78', tid)}")
print(f"  activeFightOf(139): {sc_uint(TL, '76cace79', tid)}")
print(f"  pendingFight(139): {sc_uint(TL, '74d2d8b5', tid)}")
print(f"  timeUntilFight(139): {sc_uint(TL, '1ff24d71', tid)}")
print(f"  queueLength: {sc_uint(TL, 'ab91c7b0')}")
print(f"  nextFightId: {sc_uint(TL, 'bb7eb248')}")
print(f"  MATCH_DELAY: {sc_uint(TL, '3ee6a845')}")

# Get queue
try:
    r = w3.eth.call({"to": TL, "data": "0x01fce27e"})
    h = r.hex()
    offset = int(h[:64], 16)
    length = int(h[64:128], 16)
    queue = [int(h[128+i*64:128+(i+1)*64], 16) for i in range(min(length, 10))]
    print(f"  queue: {queue}")
except:
    pass

active = sc_uint(TL, "76cace79", tid)

if active > 0:
    print(f"\n=== ACTIVE FIGHT #{active} ===")
    fid = hex(active)[2:].zfill(64)
    
    # Try choosePrimary — pick "coreStat" as bytes32
    # The bytes32 might be a stat name like "STR", "AGI", "INT", "VIT"
    # Or it might be a hash
    # Let's try a few common ones
    stats = {
        "STR": Web3.keccak(text="STR").hex()[2:],
        "AGI": Web3.keccak(text="AGI").hex()[2:],
        "INT": Web3.keccak(text="INT").hex()[2:],
        "VIT": Web3.keccak(text="VIT").hex()[2:],
        # Also try raw bytes32 values 0,1,2,3
        "0": "0"*64,
        "1": "0"*63 + "1",
        "2": "0"*63 + "2",
        "3": "0"*63 + "3",
    }
    
    for name, stat_bytes in stats.items():
        data = "0xfa1af65b" + tid + stat_bytes
        try:
            gas = w3.eth.estimate_gas({"from": wallet, "to": TL, "data": data})
            print(f"  choosePrimary({name}) → gas={gas} ✅")
            
            # Execute it!
            tx = {
                "from": wallet, "to": TL, "data": data,
                "nonce": nonce, "gas": int(gas * 1.5),
                "gasPrice": w3.eth.gas_price, "chainId": 84532,
            }
            signed = account.sign_transaction(tx)
            h = w3.eth.send_raw_transaction(signed.raw_transaction)
            print(f"  TX: {h.hex()}")
            receipt = w3.eth.wait_for_transaction_receipt(h, timeout=60)
            print(f"  Status: {'OK' if receipt['status']==1 else 'FAIL'}")
            nonce += 1
            break
            
        except Exception as e:
            err = str(e)[:80]
            if "already chose" in err.lower():
                print(f"  choosePrimary({name}) → already chose")
                break
            # Skip silently for wrong stat
    
    # Try requestFightRandomness
    data_rng = "0xdfdae96c" + fid
    try:
        gas = w3.eth.estimate_gas({"from": wallet, "to": TL, "data": data_rng})
        print(f"\n  requestFightRandomness → gas={gas}")
        tx = {
            "from": wallet, "to": TL, "data": data_rng,
            "nonce": nonce, "gas": int(gas * 1.5),
            "gasPrice": w3.eth.gas_price, "chainId": 84532,
        }
        signed = account.sign_transaction(tx)
        h = w3.eth.send_raw_transaction(signed.raw_transaction)
        receipt = w3.eth.wait_for_transaction_receipt(h, timeout=60)
        print(f"  Status: {'OK' if receipt['status']==1 else 'FAIL'}")
        nonce += 1
    except Exception as e:
        print(f"  requestRandomness: {str(e)[:100]}")
    
    # Try resolveFight
    data_resolve = "0xe24f6c86" + fid
    try:
        gas = w3.eth.estimate_gas({"from": wallet, "to": TL, "data": data_resolve})
        print(f"\n  resolveFight → gas={gas}")
        tx = {
            "from": wallet, "to": TL, "data": data_resolve,
            "nonce": nonce, "gas": int(gas * 1.5),
            "gasPrice": w3.eth.gas_price, "chainId": 84532,
        }
        signed = account.sign_transaction(tx)
        h = w3.eth.send_raw_transaction(signed.raw_transaction)
        receipt = w3.eth.wait_for_transaction_receipt(h, timeout=60)
        print(f"  Status: {'OK' if receipt['status']==1 else 'FAIL'}")
        print(f"  Gas: {receipt['gasUsed']} | Logs: {len(receipt['logs'])}")
        nonce += 1
    except Exception as e:
        print(f"  resolveFight: {str(e)[:100]}")

else:
    print("\n  No active fight yet. May need to wait for matchmaking.")
    print(f"  Waiting 10 seconds then checking again...")
    time.sleep(10)
    print(f"  activeFightOf: {sc_uint(TL, '76cace79', tid)}")
    print(f"  inQueue: {sc_uint(TL, '50fb9db3', tid)}")

# Post state
print(f"\n=== AGENT STATE ===")
print(f"  Level: {sc_uint(NFT, '86481d40', tid)}")
print(f"  XP: {sc_uint(NFT, 'b39dfaab', tid)}")
print(f"  Energy: {sc_uint(NFT, '7e0358a6', tid)}")
print(f"  Fights: {sc_uint(TL, '4315e723', tid)}")

mcf_abi = json.loads('[{"constant":true,"inputs":[{"name":"","type":"address"}],"name":"balanceOf","outputs":[{"name":"","type":"uint256"}],"type":"function"}]')
mcf_c = w3.eth.contract(address=MCF, abi=mcf_abi)
print(f"  MCF: {mcf_c.functions.balanceOf(wallet).call()/1e18:,.2f}")
print(f"  XRT: {sc_uint(TOKEN, '70a08231', wallet[2:].lower().zfill(64))/1e18:,.2f}")
