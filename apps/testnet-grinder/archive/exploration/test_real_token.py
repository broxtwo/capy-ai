"""Check our REAL agent token and curve status."""
import json
from web3 import Web3
from eth_account import Account

w3 = Web3(Web3.HTTPProvider("https://sepolia.base.org"))
account = Account.from_key("0xaed71bdaabded102fb1b83fd83c4be6d8711c761f053b462bce60dc31cf2fb48")
wallet = account.address

# REAL agent token from mint TX logs!
REAL_TOKEN = Web3.to_checksum_address("0xb82CEaFBBcED1cB740cE5Fc60298388F3A37b9b3")
POOL = Web3.to_checksum_address("0x05E73354cFDd6745C338b50BcFDfA3Aa6fA03408")
EXTRA_TL = Web3.to_checksum_address("0xf7a65A5E40D501837F4e434357fE7bA0df6Fc2B1")
FACTORY = Web3.to_checksum_address("0x240359025183742f282dc8cbeb7b94cadcebc5b3")
TL = Web3.to_checksum_address("0xa1d74a3dc25512852f9b2e7102b8516bb470e0b1")
NFT = Web3.to_checksum_address("0x5a5484080299b4e2eb7b503887c3201e94835a42")
MCF = Web3.to_checksum_address("0x18d1b4dfaf3a7d5ed36b610fa50361d25576afd1")
tid = hex(139)[2:].zfill(64)

def sc(addr, sig, extra=""):
    try:
        r = w3.eth.call({"to": Web3.to_checksum_address(addr), "data": "0x"+sig+extra})
        return r.hex()
    except:
        return None

def sc_uint(addr, sig, extra=""):
    r = sc(addr, sig, extra)
    return int(r[:64], 16) if r else -1

def sc_str(addr, sig, extra=""):
    r = sc(addr, sig, extra)
    if not r: return "REVERT"
    try:
        l = int(r[64:128], 16)
        return bytes.fromhex(r[128:128+l*2]).decode()
    except:
        return r[:40]

def sc_addr(addr, sig, extra=""):
    r = sc(addr, sig, extra)
    return "0x" + r[24:64] if r else "REVERT"

print("=== REAL AGENT TOKEN ===")
print(f"  Address: {REAL_TOKEN}")
code = w3.eth.get_code(REAL_TOKEN)
print(f"  Code: {len(code)} bytes")
print(f"  name: {sc_str(REAL_TOKEN, '06fdde03')}")
print(f"  symbol: {sc_str(REAL_TOKEN, '95d89b41')}")
print(f"  decimals: {sc_uint(REAL_TOKEN, '313ce567')}")
print(f"  totalSupply: {sc_uint(REAL_TOKEN, '18160ddd')/1e18:,.2f}")
print(f"  our balance: {sc_uint(REAL_TOKEN, '70a08231', wallet[2:].lower().zfill(64))/1e18:,.2f}")
print(f"  curveEnded: {sc_uint(REAL_TOKEN, 'f058580b')}")
print(f"  poolSeeded: {sc_uint(REAL_TOKEN, '12bbaca9')}")
print(f"  poolInitialized: {sc_uint(REAL_TOKEN, 'b98ad255')}")
print(f"  agentContractAddress: {sc_addr(REAL_TOKEN, '80c69a6f')}")
print(f"  arenaContract: {sc_addr(REAL_TOKEN, '082a8c4e')}")
print(f"  minter: {sc_addr(REAL_TOKEN, '07546172')}")
print(f"  registry: {sc_addr(REAL_TOKEN, '7b103999')}")

# Check extra Token Launcher
print(f"\n=== EXTRA TOKEN LAUNCHER ===")
print(f"  Address: {EXTRA_TL}")
code2 = w3.eth.get_code(EXTRA_TL)
print(f"  Code: {len(code2)} bytes")

# Check if this is the one that manages fights
print(f"  fights(139): {sc_uint(EXTRA_TL, '4315e723', tid)}")
print(f"  inQueue(139): {sc_uint(EXTRA_TL, '50fb9db3', tid)}")
print(f"  isQueued(139): {sc_uint(EXTRA_TL, 'c73a6d78', tid)}")

# Try registerForFight on this contract
nonce = w3.eth.get_transaction_count(wallet)
try:
    gas = w3.eth.estimate_gas({
        "from": wallet, "to": EXTRA_TL,
        "data": "0xcde056a1" + tid
    })
    print(f"  registerForFight(139) → gas={gas} ✅")
except Exception as e:
    print(f"  registerForFight(139) → {str(e)[:100]}")

# Also try on original TL with the correct token
# Maybe we need to buy tokens first to end the curve
print(f"\n=== CURVE ANALYSIS ===")
# Check how many tokens need to be sold for curve to end
# The Factory's buyTokens function
# buyTokens(uint256 amount, address token)
token_padded = REAL_TOKEN[2:].lower().zfill(64)

# Try calculateBuyCost
for amount in [1, 10, 100, 1000, 10000]:
    amt_hex = hex(int(amount * 1e18))[2:].zfill(64)
    r = sc(FACTORY, "135a9c81", amt_hex)
    if r:
        cost = int(r[:64], 16)
        print(f"  calculateBuyCost({amount} tokens): {cost/1e18:,.4f} MCF")

# Try buyTokens 
print(f"\n=== TRY BUY TOKENS ===")
for amount_raw in [1]:
    amt_hex = hex(int(amount_raw * 1e18))[2:].zfill(64)
    data = "0xc625e9b1" + amt_hex + token_padded
    try:
        gas = w3.eth.estimate_gas({"from": wallet, "to": FACTORY, "data": data})
        print(f"  ✅ buyTokens({amount_raw}, XROOT) → gas={gas}")
        
        # Execute it!
        tx = {
            "from": wallet, "to": FACTORY, "data": data,
            "nonce": nonce, "gas": int(gas * 1.5),
            "gasPrice": w3.eth.gas_price, "chainId": 84532,
        }
        signed = account.sign_transaction(tx)
        h = w3.eth.send_raw_transaction(signed.raw_transaction)
        print(f"  TX: {h.hex()}")
        receipt = w3.eth.wait_for_transaction_receipt(h, timeout=60)
        print(f"  Status: {'OK' if receipt['status']==1 else 'FAIL'}")
        print(f"  Gas: {receipt['gasUsed']}")
        nonce += 1
        
        # Check curve status after
        print(f"  curveEnded after: {sc_uint(REAL_TOKEN, 'f058580b')}")
        print(f"  our balance after: {sc_uint(REAL_TOKEN, '70a08231', wallet[2:].lower().zfill(64))/1e18:,.2f}")
        
    except Exception as e:
        print(f"  ❌ buyTokens({amount_raw}, XROOT) → {str(e)[:200]}")

print("\nDone.")
