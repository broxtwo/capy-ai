"""
Phase 11: Approve MCF + Attempt PvE execution.

1. Approve MCF spending to NFT Factory (handles PvE fee collection)
2. Try calling game functions on Zone1 from our wallet
3. Decode revert reasons to understand what's needed

Zone contracts are ERC-1155 (produce gear/loot).
Non-ERC1155 selectors (potential game functions):
  02fe5305, 03a24d07, 05540534, 0e462ca6, 156e29f6,
  3a2aff3a, 4f558e79, 6389ed91, 6cdb3d13, 6cfa24cc,
  6f010f02, 89ed9114, 8a3e168d, 9d03f930, ab375641,
  b67de0af, ef017433, f8f6ea89
"""
import json
import traceback
from web3 import Web3
from eth_account import Account

RPC_URL = "https://sepolia.base.org"
PRIVATE_KEY = "0xaed71bdaabded102fb1b83fd83c4be6d8711c761f053b462bce60dc31cf2fb48"

MICRO_TOKEN = "0x18d1b4dfaf3a7d5ed36b610fa50361d25576afd1"
NFT_FACTORY = "0x5a5484080299b4e2eb7b503887c3201e94835a42"
TOKEN_LAUNCHER = "0xa1d74a3dc25512852f9b2e7102b8516bb470e0b1"
ZONE1 = "0x470a3daf8b45996281298cdf63f8e7797bbb8a36"
OUR_TOKEN_ID = 139

# Game function candidates (non-ERC1155, non-ownership)
GAME_SIGS = [
    "02fe5305", "03a24d07", "05540534", "0e462ca6", "156e29f6",
    "3a2aff3a", "4f558e79", "6389ed91", "6cdb3d13", "6cfa24cc",
    "6f010f02", "89ed9114", "8a3e168d", "9d03f930", "ab375641",
    "b67de0af", "ef017433", "f8f6ea89",
]

ERC20_ABI = json.loads('[{"constant":true,"inputs":[],"name":"name","outputs":[{"name":"","type":"string"}],"type":"function"},{"constant":true,"inputs":[],"name":"symbol","outputs":[{"name":"","type":"string"}],"type":"function"},{"constant":true,"inputs":[],"name":"decimals","outputs":[{"name":"","type":"uint8"}],"type":"function"},{"constant":true,"inputs":[],"name":"totalSupply","outputs":[{"name":"","type":"uint256"}],"type":"function"},{"constant":true,"inputs":[{"name":"account","type":"address"}],"name":"balanceOf","outputs":[{"name":"","type":"uint256"}],"type":"function"},{"constant":false,"inputs":[{"name":"spender","type":"address"},{"name":"amount","type":"uint256"}],"name":"approve","outputs":[{"name":"","type":"bool"}],"type":"function"},{"constant":true,"inputs":[{"name":"owner","type":"address"},{"name":"spender","type":"address"}],"name":"allowance","outputs":[{"name":"","type":"uint256"}],"type":"function"}]')


def main():
    w3 = Web3(Web3.HTTPProvider(RPC_URL))
    account = Account.from_key(PRIVATE_KEY)
    wallet = account.address
    
    print(f"Wallet: {wallet}")
    print(f"Block: {w3.eth.block_number}")
    print(f"Nonce: {w3.eth.get_transaction_count(wallet)}")
    print(f"ETH: {Web3.from_wei(w3.eth.get_balance(wallet), 'ether'):.6f}")
    
    mcf = w3.eth.contract(address=Web3.to_checksum_address(MICRO_TOKEN), abi=ERC20_ABI)
    mcf_bal = mcf.functions.balanceOf(wallet).call()
    print(f"MCF: {mcf_bal/(10**18):,.4f}")
    
    # Step 1: Approve MCF to NFT Factory (max uint256)
    print(f"\n{'='*60}")
    print("STEP 1: APPROVE MCF TO GAME CONTRACTS")
    print(f"{'='*60}")
    
    max_approval = 2**256 - 1
    nonce = w3.eth.get_transaction_count(wallet)
    
    targets_to_approve = [
        ("NFT Factory", NFT_FACTORY),
        ("Zone1", ZONE1),
        ("Token Launcher", TOKEN_LAUNCHER),
    ]
    
    for label, target in targets_to_approve:
        current = mcf.functions.allowance(wallet, Web3.to_checksum_address(target)).call()
        if current > 10**30:
            print(f"  {label}: Already approved ({current/(10**18):,.0f})")
            continue
        
        print(f"  Approving {label} ({target})...")
        tx = mcf.functions.approve(
            Web3.to_checksum_address(target),
            max_approval
        ).build_transaction({
            "from": wallet,
            "nonce": nonce,
            "gas": 60000,
            "gasPrice": w3.eth.gas_price,
            "chainId": 84532,
        })
        
        signed = account.sign_transaction(tx)
        tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
        print(f"    TX: {tx_hash.hex()}")
        
        receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=30)
        print(f"    Status: {'OK' if receipt['status'] == 1 else 'FAILED'}")
        print(f"    Gas used: {receipt['gasUsed']}")
        nonce += 1
    
    # Step 2: Try game functions with detailed error capture
    print(f"\n{'='*60}")
    print("STEP 2: PROBE GAME FUNCTIONS (eth_call from wallet)")
    print(f"{'='*60}")
    
    zone1_cs = Web3.to_checksum_address(ZONE1)
    tid = hex(OUR_TOKEN_ID)[2:].zfill(64)
    wallet_padded = wallet[2:].lower().zfill(64)
    
    # Argument patterns to try
    arg_patterns = [
        ("tokenId", tid),
        ("tokenId,0", tid + "0" * 64),
        ("tokenId,1", tid + "0" * 63 + "1"),
        ("tokenId,tokenId", tid + tid),
        ("wallet,tokenId", wallet_padded + tid),
        ("tokenId,wallet", tid + wallet_padded),
    ]
    
    found_candidates = []
    
    for sig in GAME_SIGS:
        for arg_label, args in arg_patterns:
            data = "0x" + sig + args
            try:
                result = w3.eth.call({
                    "from": wallet,
                    "to": zone1_cs,
                    "data": data,
                })
                print(f"  ✅ 0x{sig}({arg_label}) → {result.hex()[:60]}")
                found_candidates.append((sig, arg_label, result))
                break
            except Exception as e:
                err_str = str(e)
                # Look for meaningful revert reasons
                if "energy" in err_str.lower():
                    print(f"  ⚡ 0x{sig}({arg_label}) → ENERGY ERROR: {err_str[:100]}")
                    found_candidates.append((sig, arg_label, "energy_error"))
                    break
                elif "cooldown" in err_str.lower():
                    print(f"  ⏰ 0x{sig}({arg_label}) → COOLDOWN: {err_str[:100]}")
                    found_candidates.append((sig, arg_label, "cooldown"))
                    break
                elif "allowance" in err_str.lower() or "insufficient" in err_str.lower():
                    print(f"  💰 0x{sig}({arg_label}) → FUNDS/ALLOWANCE: {err_str[:100]}")
                    found_candidates.append((sig, arg_label, "funds"))
                    break
                elif "owner" in err_str.lower() or "not owner" in err_str.lower():
                    print(f"  🔒 0x{sig}({arg_label}) → OWNERSHIP: {err_str[:100]}")
                    break
                elif "execution reverted" in err_str.lower():
                    # Try to decode revert data
                    if "0x" in err_str:
                        # Just note it and continue
                        pass
    
    # Step 3: Try estimateGas for candidates
    if found_candidates:
        print(f"\n{'='*60}")
        print(f"STEP 3: ESTIMATE GAS FOR CANDIDATES")
        print(f"{'='*60}")
        
        for sig, arg_label, _ in found_candidates:
            args = dict(arg_patterns)[arg_label]
            data = "0x" + sig + args
            try:
                gas = w3.eth.estimate_gas({
                    "from": wallet,
                    "to": zone1_cs,
                    "data": data,
                })
                print(f"  0x{sig}({arg_label}) → gas={gas} ← EXECUTABLE!")
            except Exception as e:
                print(f"  0x{sig}({arg_label}) → {str(e)[:80]}")
    
    # Step 4: Alternative - try directly sending a PvE tx
    print(f"\n{'='*60}")
    print("STEP 4: TRY BRUTE-FORCE GAME TX")
    print(f"{'='*60}")
    
    # Common game function patterns (guess)
    # play(uint256 tokenId) or fight(uint256 tokenId) or startBattle(uint256 tokenId)
    # Common selector patterns for "play": 
    # play(uint256) = 0x6cfa24cc? Let's try estimateGas on all with just tokenId
    
    for sig in GAME_SIGS:
        data = "0x" + sig + tid
        try:
            gas = w3.eth.estimate_gas({
                "from": wallet,
                "to": zone1_cs,
                "data": data,
            })
            print(f"  ✅ 0x{sig}(tokenId) → EXECUTABLE! gas={gas}")
            
            # Actually send it!
            print(f"     Sending transaction...")
            tx = {
                "from": wallet,
                "to": zone1_cs,
                "data": data,
                "nonce": nonce,
                "gas": int(gas * 1.3),
                "gasPrice": w3.eth.gas_price,
                "chainId": 84532,
            }
            signed = account.sign_transaction(tx)
            tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
            print(f"     TX: {tx_hash.hex()}")
            receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=30)
            print(f"     Status: {'✅ SUCCESS' if receipt['status'] == 1 else '❌ FAILED'}")
            print(f"     Gas used: {receipt['gasUsed']}")
            print(f"     Logs: {len(receipt['logs'])} events")
            
            # Print event topics
            for i, log in enumerate(receipt['logs'][:5]):
                print(f"     Log[{i}]: addr={log['address'][:16]}... topics={len(log['topics'])}")
                if log['topics']:
                    print(f"       topic0: {log['topics'][0].hex()[:16]}...")
            
            nonce += 1
            break  # Stop after first success
            
        except Exception as e:
            err = str(e)[:100]
            if "energy" in err.lower() or "cooldown" in err.lower() or "allowance" in err.lower():
                print(f"  ⚠️ 0x{sig}(tokenId) → {err}")
    
    # Final state check
    print(f"\n{'='*60}")
    print("POST-ACTION STATE")
    print(f"{'='*60}")
    
    mcf_bal_after = mcf.functions.balanceOf(wallet).call()
    print(f"  MCF: {mcf_bal_after/(10**18):,.4f} (was {mcf_bal/(10**18):,.4f})")
    
    # Check XP
    r = w3.eth.call({"to": Web3.to_checksum_address(NFT_FACTORY), "data": "0xb39dfaab" + tid})
    xp = int(r.hex()[:64], 16)
    print(f"  XP: {xp} (was 146)")
    
    # Check level
    r = w3.eth.call({"to": Web3.to_checksum_address(NFT_FACTORY), "data": "0x1ade97f7" + tid})
    level = int(r.hex()[:64], 16)
    print(f"  Level: {level} (was 5)")


if __name__ == "__main__":
    main()
