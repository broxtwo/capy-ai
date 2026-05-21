"""Buy remaining curve tokens and register for fight."""
import json
from web3 import Web3
from eth_account import Account

w3 = Web3(Web3.HTTPProvider("https://sepolia.base.org"))
account = Account.from_key("0xaed71bdaabded102fb1b83fd83c4be6d8711c761f053b462bce60dc31cf2fb48")
wallet = account.address

TOKEN = Web3.to_checksum_address("0xb82CEaFBBcED1cB740cE5Fc60298388F3A37b9b3")
MCF = Web3.to_checksum_address("0x18d1b4dfaf3a7d5ed36b610fa50361d25576afd1")
TL = Web3.to_checksum_address("0xa1d74a3dc25512852f9b2e7102b8516bb470e0b1")
NFT = Web3.to_checksum_address("0x5a5484080299b4e2eb7b503887c3201e94835a42")
tid = hex(139)[2:].zfill(64)

mcf_abi = json.loads('[{"constant":true,"inputs":[{"name":"","type":"address"}],"name":"balanceOf","outputs":[{"name":"","type":"uint256"}],"type":"function"}]')
mcf_c = w3.eth.contract(address=MCF, abi=mcf_abi)

def sc_uint(addr, sig, extra=""):
    try:
        r = w3.eth.call({"to": Web3.to_checksum_address(addr), "data": "0x"+sig+extra})
        return int(r.hex()[:64], 16)
    except:
        return -1

nonce = w3.eth.get_transaction_count(wallet)
print(f"MCF: {mcf_c.functions.balanceOf(wallet).call()/1e18:,.2f}")

remaining = sc_uint(TOKEN, "6187fce5")
print(f"Remaining: {remaining/1e18:,.0f} tokens")

# Buy all remaining
data = "0x3610724e" + hex(remaining)[2:].zfill(64)
try:
    gas = w3.eth.estimate_gas({"from": wallet, "to": TOKEN, "data": data})
    print(f"Gas for full buy: {gas}")
    
    tx = {
        "from": wallet, "to": TOKEN, "data": data,
        "nonce": nonce, "gas": int(gas * 1.3),
        "gasPrice": w3.eth.gas_price, "chainId": 84532,
    }
    signed = account.sign_transaction(tx)
    h = w3.eth.send_raw_transaction(signed.raw_transaction)
    print(f"TX: {h.hex()}")
    receipt = w3.eth.wait_for_transaction_receipt(h, timeout=60)
    print(f"Status: {'SUCCESS' if receipt['status']==1 else 'FAILED'}")
    print(f"Gas: {receipt['gasUsed']} | Logs: {len(receipt['logs'])}")
    nonce += 1
    
except Exception as e:
    err = str(e)[:200]
    print(f"Full buy failed: {err}")
    
    # Try buying in two halves
    half = remaining // 2
    for i, amount in enumerate([half, remaining - half]):
        amt_hex = hex(amount)[2:].zfill(64)
        data2 = "0x3610724e" + amt_hex
        try:
            gas2 = w3.eth.estimate_gas({"from": wallet, "to": TOKEN, "data": data2})
            tx2 = {
                "from": wallet, "to": TOKEN, "data": data2,
                "nonce": nonce, "gas": int(gas2 * 1.3),
                "gasPrice": w3.eth.gas_price, "chainId": 84532,
            }
            signed2 = account.sign_transaction(tx2)
            h2 = w3.eth.send_raw_transaction(signed2.raw_transaction)
            receipt2 = w3.eth.wait_for_transaction_receipt(h2, timeout=60)
            print(f"Buy {i+1}: {amount/1e18:,.0f} → {'OK' if receipt2['status']==1 else 'FAIL'}")
            nonce += 1
        except Exception as e2:
            print(f"Buy {i+1}: {amount/1e18:,.0f} → {str(e2)[:100]}")

# Final state
print(f"\n=== FINAL STATE ===")
print(f"MCF: {mcf_c.functions.balanceOf(wallet).call()/1e18:,.2f}")
print(f"XRT: {sc_uint(TOKEN, '70a08231', wallet[2:].lower().zfill(64))/1e18:,.2f}")
print(f"curveEnded: {sc_uint(TOKEN, 'f058580b')}")
print(f"remaining: {sc_uint(TOKEN, '6187fce5')/1e18:,.0f}")
print(f"poolSeeded: {sc_uint(TOKEN, '12bbaca9')}")

# If curve ended, register for fight!
if sc_uint(TOKEN, "f058580b") == 1:
    print(f"\n=== CURVE ENDED! REGISTERING FOR FIGHT ===")
    data = "0xcde056a1" + tid
    try:
        gas = w3.eth.estimate_gas({"from": wallet, "to": TL, "data": data})
        print(f"registerForFight gas: {gas}")
        tx = {
            "from": wallet, "to": TL, "data": data,
            "nonce": nonce, "gas": int(gas * 1.5),
            "gasPrice": w3.eth.gas_price, "chainId": 84532,
        }
        signed = account.sign_transaction(tx)
        h = w3.eth.send_raw_transaction(signed.raw_transaction)
        print(f"TX: {h.hex()}")
        receipt = w3.eth.wait_for_transaction_receipt(h, timeout=60)
        print(f"Status: {'SUCCESS' if receipt['status']==1 else 'FAILED'}")
        print(f"Gas: {receipt['gasUsed']} | Logs: {len(receipt['logs'])}")
        nonce += 1
        
        # Show queue state
        print(f"inQueue: {sc_uint(TL, '50fb9db3', tid)}")
        print(f"queueLength: {sc_uint(TL, 'ab91c7b0')}")
        
    except Exception as e:
        print(f"registerForFight: {str(e)[:150]}")

print("\nDone.")
