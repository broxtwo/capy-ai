"""Fill the XROOT bonding curve by buying remaining tokens."""
import json
from web3 import Web3
from eth_account import Account

w3 = Web3(Web3.HTTPProvider("https://sepolia.base.org"))
account = Account.from_key("0xaed71bdaabded102fb1b83fd83c4be6d8711c761f053b462bce60dc31cf2fb48")
wallet = account.address

TOKEN = Web3.to_checksum_address("0xb82CEaFBBcED1cB740cE5Fc60298388F3A37b9b3")
MCF = Web3.to_checksum_address("0x18d1b4dfaf3a7d5ed36b610fa50361d25576afd1")
NFT = Web3.to_checksum_address("0x5a5484080299b4e2eb7b503887c3201e94835a42")
TL = Web3.to_checksum_address("0xa1d74a3dc25512852f9b2e7102b8516bb470e0b1")
tid = hex(139)[2:].zfill(64)

mcf_abi = json.loads('[{"constant":true,"inputs":[{"name":"","type":"address"}],"name":"balanceOf","outputs":[{"name":"","type":"uint256"}],"type":"function"},{"constant":false,"inputs":[{"name":"","type":"address"},{"name":"","type":"uint256"}],"name":"approve","outputs":[{"name":"","type":"bool"}],"type":"function"},{"constant":true,"inputs":[{"name":"","type":"address"},{"name":"","type":"address"}],"name":"allowance","outputs":[{"name":"","type":"uint256"}],"type":"function"}]')
mcf_c = w3.eth.contract(address=MCF, abi=mcf_abi)

def sc_uint(addr, sig, extra=""):
    try:
        r = w3.eth.call({"to": Web3.to_checksum_address(addr), "data": "0x"+sig+extra})
        return int(r.hex()[:64], 16)
    except:
        return -1

nonce = w3.eth.get_transaction_count(wallet)
print(f"Wallet: {wallet}")
print(f"Nonce: {nonce}")
print(f"MCF balance: {mcf_c.functions.balanceOf(wallet).call()/1e18:,.2f}")

# Check curve status
print("\n=== CURVE STATUS ===")
curve_reserve = sc_uint(TOKEN, "34745ea5")  # getCurveReserve
target_reserve = sc_uint(TOKEN, "45e474e2")  # CURVE_RESERVE 
remaining = sc_uint(TOKEN, "6187fce5")       # remainingCurveTokens
minted = sc_uint(TOKEN, "6685e7b2")          # curveMintedUnits
supply = sc_uint(TOKEN, "18160ddd")          # totalSupply
base_price = sc_uint(TOKEN, "c7876ea4")      # basePrice
market_cap = sc_uint(TOKEN, "bab96a8c")      # getCurrentMarketCap
pool_reserve = sc_uint(TOKEN, "f57f4c2a")    # POOL_RESERVE
agent_reserve = sc_uint(TOKEN, "6df1936f")   # AGENT_RESERVE
ended = sc_uint(TOKEN, "f058580b")           # curveEnded
dev_buy = sc_uint(TOKEN, "f1778c0e")         # devBuyAmount

print(f"  curveEnded: {ended}")
print(f"  totalSupply: {supply/1e18:,.2f}")
print(f"  curveReserve (MCF in curve): {curve_reserve/1e18:,.4f}")
print(f"  CURVE_RESERVE (target): {target_reserve/1e18:,.2f}")
print(f"  remainingCurveTokens: {remaining/1e18:,.2f}")
print(f"  curveMintedUnits: {minted/1e18:,.2f}")
print(f"  POOL_RESERVE: {pool_reserve/1e18:,.2f}")
print(f"  AGENT_RESERVE: {agent_reserve/1e18:,.2f}")
print(f"  basePrice: {base_price/1e18:,.8f}")
print(f"  marketCap: {market_cap/1e18:,.4f}")
print(f"  devBuyAmount: {dev_buy/1e18:,.2f}")

# Calculate cost for remaining tokens
print(f"\n=== COST TO FILL CURVE ===")
remaining_tokens = remaining / 1e18 if remaining > 0 else 0
print(f"  Remaining tokens: {remaining_tokens:,.2f}")

# Try different buy amounts
for pct in [10, 50, 100]:
    amount = int(remaining * pct / 100) if remaining > 0 else int(1000 * 1e18)
    if amount <= 0:
        continue
    amt_hex = hex(amount)[2:].zfill(64)
    cost = sc_uint(TOKEN, "135a9c81", amt_hex)  # calculateBuyCost
    if cost >= 0:
        print(f"  Buy {amount/1e18:,.0f} tokens ({pct}%): costs {cost/1e18:,.4f} MCF")

# Approve MCF to Token contract
allowance = mcf_c.functions.allowance(wallet, TOKEN).call()
if allowance < 10**30:
    print(f"\n  Approving MCF to Token...")
    tx = mcf_c.functions.approve(TOKEN, 2**256-1).build_transaction({
        "from": wallet, "nonce": nonce, "gas": 60000,
        "gasPrice": w3.eth.gas_price, "chainId": 84532
    })
    signed = account.sign_transaction(tx)
    h = w3.eth.send_raw_transaction(signed.raw_transaction)
    r = w3.eth.wait_for_transaction_receipt(h, timeout=30)
    print(f"  Approved: {'OK' if r['status']==1 else 'FAIL'}")
    nonce += 1

# Buy ALL remaining tokens!
if remaining > 0:
    print(f"\n=== BUYING {remaining/1e18:,.0f} TOKENS ===")
    amt_hex = hex(remaining)[2:].zfill(64)
    data = "0x3610724e" + amt_hex  # buyTokens(uint256) on Token
    
    try:
        gas = w3.eth.estimate_gas({"from": wallet, "to": TOKEN, "data": data})
        print(f"  estimateGas: {gas}")
        
        tx = {
            "from": wallet, "to": TOKEN, "data": data,
            "nonce": nonce, "gas": int(gas * 1.3),
            "gasPrice": w3.eth.gas_price, "chainId": 84532,
        }
        signed = account.sign_transaction(tx)
        h = w3.eth.send_raw_transaction(signed.raw_transaction)
        print(f"  TX: {h.hex()}")
        
        receipt = w3.eth.wait_for_transaction_receipt(h, timeout=60)
        print(f"  Status: {'SUCCESS' if receipt['status']==1 else 'FAILED'}")
        print(f"  Gas: {receipt['gasUsed']}")
        print(f"  Logs: {len(receipt['logs'])}")
        nonce += 1
        
    except Exception as e:
        print(f"  Error: {str(e)[:200]}")
        # Try buying in smaller chunks
        print(f"\n  Trying 50% of remaining...")
        half = remaining // 2
        amt_hex2 = hex(half)[2:].zfill(64)
        data2 = "0x3610724e" + amt_hex2
        try:
            gas2 = w3.eth.estimate_gas({"from": wallet, "to": TOKEN, "data": data2})
            print(f"  estimateGas(50%): {gas2}")
            tx2 = {
                "from": wallet, "to": TOKEN, "data": data2,
                "nonce": nonce, "gas": int(gas2 * 1.3),
                "gasPrice": w3.eth.gas_price, "chainId": 84532,
            }
            signed2 = account.sign_transaction(tx2)
            h2 = w3.eth.send_raw_transaction(signed2.raw_transaction)
            print(f"  TX: {h2.hex()}")
            receipt2 = w3.eth.wait_for_transaction_receipt(h2, timeout=60)
            print(f"  Status: {'OK' if receipt2['status']==1 else 'FAIL'}")
            nonce += 1
        except Exception as e2:
            print(f"  Error: {str(e2)[:200]}")

# Post-buy state
print(f"\n=== POST-BUY STATE ===")
print(f"  MCF: {mcf_c.functions.balanceOf(wallet).call()/1e18:,.2f}")
print(f"  XRT balance: {sc_uint(TOKEN, '70a08231', wallet[2:].lower().zfill(64))/1e18:,.2f}")
print(f"  curveEnded: {sc_uint(TOKEN, 'f058580b')}")
print(f"  remainingCurveTokens: {sc_uint(TOKEN, '6187fce5')/1e18:,.2f}")
print(f"  poolSeeded: {sc_uint(TOKEN, '12bbaca9')}")

# Try to register for fight now!
if sc_uint(TOKEN, "f058580b") == 1:
    print(f"\n=== CURVE ENDED! TRY REGISTER FOR FIGHT ===")
    try:
        gas = w3.eth.estimate_gas({
            "from": wallet, "to": TL,
            "data": "0xcde056a1" + tid
        })
        print(f"  registerForFight(139) → gas={gas} ✅")
    except Exception as e:
        print(f"  registerForFight(139) → {str(e)[:100]}")

print("\nDone.")
