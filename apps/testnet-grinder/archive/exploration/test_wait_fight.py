"""Wait for match and fight."""
import time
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
    except:
        return -1

nonce = w3.eth.get_transaction_count(wallet)

# Poll for match
for i in range(15):
    active = su(TL, "76cace79", tid)
    inq = su(TL, "50fb9db3", tid)
    pending = su(TL, "74d2d8b5", tid)
    t = su(TL, "1ff24d71", tid)
    print(f"  [{i*10}s] active={active} inQueue={inq} pending={pending} timeUntil={t}")
    
    if active > 0:
        fid = hex(active)[2:].zfill(64)
        print(f"\n=== MATCHED! Fight #{active} ===")
        
        # choosePrimary — try all stat options
        for stat_val in range(4):
            stat_hex = hex(stat_val)[2:].zfill(64)
            data = "0xfa1af65b" + tid + stat_hex
            try:
                gas = w3.eth.estimate_gas({"from": wallet, "to": TL, "data": data})
                print(f"  choosePrimary({stat_val}) → gas={gas}")
                tx = {
                    "from": wallet, "to": TL, "data": data,
                    "nonce": nonce, "gas": int(gas * 1.5),
                    "gasPrice": w3.eth.gas_price, "chainId": 84532,
                }
                signed = account.sign_transaction(tx)
                h = w3.eth.send_raw_transaction(signed.raw_transaction)
                receipt = w3.eth.wait_for_transaction_receipt(h, timeout=60)
                print(f"  TX: {h.hex()} → {'OK' if receipt['status']==1 else 'FAIL'}")
                nonce += 1
                break
            except Exception as e:
                err = str(e)[:60]
                if "already" in err.lower():
                    print(f"  Already chose primary")
                    break
        
        # requestFightRandomness
        data_rng = "0xdfdae96c" + fid
        try:
            gas = w3.eth.estimate_gas({"from": wallet, "to": TL, "data": data_rng})
            print(f"  requestRandomness → gas={gas}")
            tx = {"from": wallet, "to": TL, "data": data_rng, "nonce": nonce,
                  "gas": int(gas*1.5), "gasPrice": w3.eth.gas_price, "chainId": 84532}
            signed = account.sign_transaction(tx)
            h = w3.eth.send_raw_transaction(signed.raw_transaction)
            receipt = w3.eth.wait_for_transaction_receipt(h, timeout=60)
            print(f"  TX: {h.hex()} → {'OK' if receipt['status']==1 else 'FAIL'}")
            nonce += 1
        except Exception as e:
            print(f"  requestRandomness: {str(e)[:80]}")
        
        # Wait for VRF callback
        print("  Waiting for VRF...")
        time.sleep(15)
        
        # resolveFight
        data_res = "0xe24f6c86" + fid
        try:
            gas = w3.eth.estimate_gas({"from": wallet, "to": TL, "data": data_res})
            print(f"  resolveFight → gas={gas}")
            tx = {"from": wallet, "to": TL, "data": data_res, "nonce": nonce,
                  "gas": int(gas*1.5), "gasPrice": w3.eth.gas_price, "chainId": 84532}
            signed = account.sign_transaction(tx)
            h = w3.eth.send_raw_transaction(signed.raw_transaction)
            receipt = w3.eth.wait_for_transaction_receipt(h, timeout=60)
            print(f"  TX: {h.hex()} → {'OK' if receipt['status']==1 else 'FAIL'}")
            print(f"  Gas: {receipt['gasUsed']} | Logs: {len(receipt['logs'])}")
            for j, log in enumerate(receipt['logs'][:5]):
                topics = [t.hex()[:16] for t in log['topics']]
                print(f"    Log[{j}] {log['address'][:16]}... t0={topics[0] if topics else 'none'}...")
            nonce += 1
        except Exception as e:
            print(f"  resolveFight: {str(e)[:100]}")
        
        # Post-fight state
        print(f"\n  Post-fight XP: {su(NFT, 'b39dfaab', tid)}")
        print(f"  Post-fight Level: {su(NFT, '86481d40', tid)}")
        print(f"  Fights: {su(TL, '4315e723', tid)}")
        break
    
    if inq == 0:
        print("  Not in queue anymore! Check if fight already happened.")
        break
    
    time.sleep(10)

print("\nDone.")
