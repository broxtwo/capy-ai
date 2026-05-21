"""Buy our agent tokens to end the bonding curve and enable fighting."""
import json
from web3 import Web3
from eth_account import Account

w3 = Web3(Web3.HTTPProvider("https://sepolia.base.org"))
account = Account.from_key("0xaed71bdaabded102fb1b83fd83c4be6d8711c761f053b462bce60dc31cf2fb48")
wallet = account.address

FACTORY = Web3.to_checksum_address("0x240359025183742f282dc8cbeb7b94cadcebc5b3")
TL = Web3.to_checksum_address("0xa1d74a3dc25512852f9b2e7102b8516bb470e0b1")
NFT = Web3.to_checksum_address("0x5a5484080299b4e2eb7b503887c3201e94835a42")
MCF = Web3.to_checksum_address("0x18d1b4dfaf3a7d5ed36b610fa50361d25576afd1")

# Our agent's pre-computed token address from _seed(139)
OUR_TOKEN_SEED = Web3.to_checksum_address("0xa4bd903073526e6ec8621a0370a86fca48d447a9")
# Also the address we found earlier
OUR_TOKEN_ALT = Web3.to_checksum_address("0xb6d49adb844fbd13ca8ef726a4bd903073526e6e")
tid = hex(139)[2:].zfill(64)

mcf_abi = json.loads('[{"constant":true,"inputs":[{"name":"","type":"address"}],"name":"balanceOf","outputs":[{"name":"","type":"uint256"}],"type":"function"},{"constant":false,"inputs":[{"name":"","type":"address"},{"name":"","type":"uint256"}],"name":"approve","outputs":[{"name":"","type":"bool"}],"type":"function"},{"constant":true,"inputs":[{"name":"","type":"address"},{"name":"","type":"address"}],"name":"allowance","outputs":[{"name":"","type":"uint256"}],"type":"function"}]')
mcf_c = w3.eth.contract(address=MCF, abi=mcf_abi)

def sc(addr, sig, extra=""):
    try:
        r = w3.eth.call({"to": Web3.to_checksum_address(addr), "data": "0x"+sig+extra})
        return r.hex()
    except:
        return None

print(f"Wallet: {wallet}")
print(f"MCF: {mcf_c.functions.balanceOf(wallet).call()/1e18:,.2f}")
nonce = w3.eth.get_transaction_count(wallet)

# Step 1: Check MCF allowance to Factory
allowance = mcf_c.functions.allowance(wallet, FACTORY).call()
print(f"MCF allowance to Factory: {allowance/1e18:,.2f}")

if allowance < 10**30:
    print("Approving MCF to Factory...")
    tx = mcf_c.functions.approve(FACTORY, 2**256-1).build_transaction({
        "from": wallet, "nonce": nonce, "gas": 60000,
        "gasPrice": w3.eth.gas_price, "chainId": 84532
    })
    signed = account.sign_transaction(tx)
    h = w3.eth.send_raw_transaction(signed.raw_transaction)
    r = w3.eth.wait_for_transaction_receipt(h, timeout=30)
    print(f"  Approved: {'OK' if r['status']==1 else 'FAIL'}")
    nonce += 1

# Step 2: Check factory state
print(f"\n=== FACTORY STATE ===")
print(f"  curveBasePrice: {sc(FACTORY, '53c1036d')}")
print(f"  mintFee: {sc(FACTORY, '13966db5')}")
print(f"  lpFee: {int(sc(FACTORY, '704ce43e')[:64], 16)}")

# Step 3: Try calculateBuyCost  
# calculateBuyCost(uint256) = 0x135a9c81
# Might need (amount) or (tokenId)
for val in [1, 10, 100, 1000]:
    v = hex(val)[2:].zfill(64)
    r = sc(FACTORY, "135a9c81", v)
    if r:
        cost = int(r[:64], 16)
        print(f"  calculateBuyCost({val}): {cost/1e18:,.6f} MCF")

# Step 4: Try buyTokens with different token addresses
print(f"\n=== TRYING buyTokens ===")
# buyTokens(uint256 amount, address tokenAddress)
# sig = c625e9b1

# Try with seed address
for token_addr, label in [(OUR_TOKEN_SEED, "seed"), (OUR_TOKEN_ALT, "alt")]:
    addr_padded = token_addr[2:].lower().zfill(64)
    for amount in [1]:
        amount_hex = hex(amount)[2:].zfill(64)
        data = "0xc625e9b1" + amount_hex + addr_padded
        try:
            gas = w3.eth.estimate_gas({"from": wallet, "to": FACTORY, "data": data})
            print(f"  ✅ buyTokens({amount}, {label}) → gas={gas}")
        except Exception as e:
            err = str(e)[:150]
            print(f"  ❌ buyTokens({amount}, {label}) → {err}")

# Try with NFT ID instead of address
for amount in [1, 139]:
    amount_hex = hex(amount)[2:].zfill(64)
    # Maybe buyTokens(tokenId, amount)?
    data = "0xc625e9b1" + tid + amount_hex
    try:
        gas = w3.eth.estimate_gas({"from": wallet, "to": FACTORY, "data": data})
        print(f"  ✅ buyTokens(tokenId=139, amount={amount}) → gas={gas}")
    except Exception as e:
        err = str(e)[:100]
        if "revert" in err.lower():
            print(f"  ❌ buyTokens(tokenId=139, amount={amount}) → {err}")

# Step 5: Check queued agents' factory relationship
print(f"\n=== HOW DO QUEUED AGENTS FIGHT? ===")
for nft_id, name in [(16, "Paranoid"), (20, "fatwiz")]:
    nid = hex(nft_id)[2:].zfill(64)
    # Try registerForFight to see if they get different error
    try:
        gas = w3.eth.estimate_gas({
            "from": wallet, "to": TL, 
            "data": "0xcde056a1" + nid
        })
        print(f"  registerForFight(#{nft_id} {name}): gas={gas}")
    except Exception as e:
        err = str(e)[:100]
        print(f"  registerForFight(#{nft_id} {name}): {err}")

print("\nDone.")
