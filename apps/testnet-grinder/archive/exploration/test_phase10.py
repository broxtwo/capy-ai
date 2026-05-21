"""
Phase 10: Find and attempt PvE execution.

CONFIRMED GAME STATE:
  Agent NFT #139, Level 5, XP 146, MaxEnergy 12, Archetype 3, Active
  Agent token NOT deployed (pre-migration phase)

PvE ZONE CONTRACTS (all ~11900b, similar bytecode):
  Zone1: 0x470a3daf8b45996281298cdf63f8e7797bbb8a36 (84 runs)
  Zone2: 0x186589e2e9b386c1ab9d66aa77368b4bfa2fc4ed (78 runs)
  Zone3: 0xce04faf3450fa9e3c9d09361b49c128f6a4e6dfd (78 runs)
  Zone4: 0x041c38b25190a9464e391dba60e61f8f55463373 (81 runs)
  
  Shared values: 
    0x108258ec → 912 (NFT supply reference)
    0x1685758b → 2500 (reward or fee)
    0x4dc2f8db → 10000 (cap)
    0x74afb19c → 1 (active)

GEAR CONTRACT (ERC-1155):
  0xc29c1514517f9a6e8d5f490a9b265d3ab065a51b (totalSupply=1,920,000)

Strategy: Find state-changing function on zone contract that takes tokenId.
Need to determine: which is the "play" function and what args it needs.
"""
import json
from web3 import Web3
from eth_account import Account

RPC_URL = "https://sepolia.base.org"
PRIVATE_KEY = "0xaed71bdaabded102fb1b83fd83c4be6d8711c761f053b462bce60dc31cf2fb48"

MICRO_TOKEN = "0x18d1b4dfaf3a7d5ed36b610fa50361d25576afd1"
NFT_FACTORY = "0x5a5484080299b4e2eb7b503887c3201e94835a42"
TOKEN_LAUNCHER = "0xa1d74a3dc25512852f9b2e7102b8516bb470e0b1"
ZONE1 = "0x470a3daf8b45996281298cdf63f8e7797bbb8a36"
ZONE2 = "0x186589e2e9b386c1ab9d66aa77368b4bfa2fc4ed"
OUR_TOKEN_ID = 139

ERC20_ABI = json.loads('[{"constant":true,"inputs":[],"name":"name","outputs":[{"name":"","type":"string"}],"type":"function"},{"constant":true,"inputs":[],"name":"symbol","outputs":[{"name":"","type":"string"}],"type":"function"},{"constant":true,"inputs":[],"name":"decimals","outputs":[{"name":"","type":"uint8"}],"type":"function"},{"constant":true,"inputs":[],"name":"totalSupply","outputs":[{"name":"","type":"uint256"}],"type":"function"},{"constant":true,"inputs":[{"name":"account","type":"address"}],"name":"balanceOf","outputs":[{"name":"","type":"uint256"}],"type":"function"},{"constant":true,"inputs":[{"name":"owner","type":"address"},{"name":"spender","type":"address"}],"name":"allowance","outputs":[{"name":"","type":"uint256"}],"type":"function"}]')


def try_call(w3, addr, data_hex):
    try:
        result = w3.eth.call({"to": Web3.to_checksum_address(addr), "data": "0x" + data_hex})
        return result
    except Exception as e:
        return None


def try_call_with_error(w3, addr, data_hex):
    """Same but returns error message on failure."""
    try:
        result = w3.eth.call({"to": Web3.to_checksum_address(addr), "data": "0x" + data_hex})
        return ("ok", result)
    except Exception as e:
        return ("error", str(e))


def main():
    w3 = Web3(Web3.HTTPProvider(RPC_URL))
    account = Account.from_key(PRIVATE_KEY)
    wallet = account.address
    
    print(f"Wallet: {wallet}")
    print(f"Block: {w3.eth.block_number}")
    
    # 1. Get all selectors from Zone1
    print(f"\n{'='*60}")
    print("ZONE1 FULL SELECTOR ANALYSIS")
    print(f"{'='*60}")
    
    zone1_cs = Web3.to_checksum_address(ZONE1)
    code = w3.eth.get_code(zone1_cs)
    code_hex = code.hex()
    
    sigs = set()
    for i in range(0, min(len(code_hex), 5000), 2):
        if code_hex[i:i+2] == "63":
            sig = code_hex[i+2:i+10]
            if len(sig) == 8:
                sigs.add(sig)
    
    print(f"  Total selectors: {len(sigs)}")
    
    tid = hex(OUR_TOKEN_ID)[2:].zfill(64)
    wallet_padded = wallet[2:].lower().zfill(64)
    
    # Categorize selectors
    no_arg_views = {}
    tokenid_views = {}
    wallet_views = {}
    non_responding = []
    
    for sig in sorted(sigs):
        # Try no-arg
        r = try_call(w3, ZONE1, sig)
        if r and r != b'\x00' * 32:
            no_arg_views[sig] = r
            continue
        
        # Try with tokenId
        r = try_call(w3, ZONE1, sig + tid)
        if r and r != b'\x00' * 32:
            tokenid_views[sig] = r
            continue
        
        # Try with wallet address
        r = try_call(w3, ZONE1, sig + wallet_padded)
        if r and r != b'\x00' * 32:
            wallet_views[sig] = r
            continue
        
        non_responding.append(sig)
    
    print(f"\n  No-arg views: {len(no_arg_views)}")
    for sig, r in sorted(no_arg_views.items()):
        int_val = int(r.hex()[:64], 16)
        if int_val < 10**10:
            print(f"    0x{sig} → {int_val}")
        elif r.hex()[:24] == "0" * 24:
            print(f"    0x{sig} → addr(0x{r.hex()[24:64]})")
    
    print(f"\n  TokenId views: {len(tokenid_views)}")
    for sig, r in sorted(tokenid_views.items()):
        hex_val = r.hex()
        int_val = int(hex_val[:64], 16)
        if int_val < 10**10:
            print(f"    0x{sig}(tokenId=139) → {int_val}")
        elif hex_val[:24] == "0" * 24 and int_val > 10**15:
            print(f"    0x{sig}(tokenId=139) → addr(0x{hex_val[24:64]})")
        elif len(hex_val) > 64:
            # Could be a struct/tuple
            words = [int(hex_val[i:i+64], 16) for i in range(0, min(len(hex_val), 320), 64)]
            small_words = [w for w in words if w < 10**10]
            if small_words:
                print(f"    0x{sig}(tokenId=139) → tuple{small_words[:6]}")
    
    print(f"\n  Wallet views: {len(wallet_views)}")
    for sig, r in sorted(wallet_views.items()):
        int_val = int(r.hex()[:64], 16)
        if int_val < 10**10:
            print(f"    0x{sig}(wallet) → {int_val}")
    
    print(f"\n  Non-responding (likely write functions): {len(non_responding)}")
    for sig in non_responding:
        print(f"    0x{sig}")
    
    # 2. Try to estimate gas for non-responding selectors (write functions)
    print(f"\n{'='*60}")
    print("TESTING WRITE FUNCTIONS (estimateGas)")
    print(f"{'='*60}")
    
    for sig in non_responding:
        # Try with just tokenId
        data = "0x" + sig + tid
        status, result = try_call_with_error(w3, ZONE1, data)
        if status == "error" and "revert" in result.lower():
            # This MIGHT be a valid function that reverts due to conditions
            error_msg = result[:200]
            print(f"  0x{sig}(tokenId) → REVERT: {error_msg}")
        
        # Try with wallet + tokenId
        data2 = "0x" + sig + wallet_padded + tid
        status2, result2 = try_call_with_error(w3, ZONE1, data2)
        if status2 == "error" and "revert" in result2.lower() and result2 != result:
            error_msg2 = result2[:200]
            print(f"  0x{sig}(wallet, tokenId) → REVERT: {error_msg2}")
    
    # 3. Check current energy state
    print(f"\n{'='*60}")
    print("CURRENT ENERGY STATE")
    print(f"{'='*60}")
    
    # 0xfa197383(tokenId) returned 3 — check if this is current energy
    # 0x7e0358a6(tokenId) returned 12 — max energy
    # Let's try the NFT factory for more energy-related data
    
    nft_cs = Web3.to_checksum_address(NFT_FACTORY)
    nft_code = w3.eth.get_code(nft_cs)
    nft_hex = nft_code.hex()
    
    nft_sigs = set()
    for i in range(0, min(len(nft_hex), 5000), 2):
        if nft_hex[i:i+2] == "63":
            s = nft_hex[i+2:i+10]
            if len(s) == 8:
                nft_sigs.add(s)
    
    # Try NFT factory with tokenId - find energy-related functions
    print("  NFT Factory energy-related calls (tokenId=139):")
    energy_related = {}
    for sig in sorted(nft_sigs):
        r = try_call(w3, NFT_FACTORY, sig + tid)
        if r and r != b'\x00' * 32:
            int_val = int(r.hex()[:64], 16)
            if 0 < int_val <= 12:  # Energy-range values
                energy_related[sig] = int_val
    
    for sig, val in sorted(energy_related.items()):
        print(f"    0x{sig} → {val}")
    
    # 4. Check MCF allowance and try to approve if needed
    print(f"\n{'='*60}")
    print("MCF APPROVAL STATUS")
    print(f"{'='*60}")
    
    mcf = w3.eth.contract(address=Web3.to_checksum_address(MICRO_TOKEN), abi=ERC20_ABI)
    
    # Check allowance to all game contracts
    for label, addr in [
        ("NFT Factory", NFT_FACTORY),
        ("Token Launcher", TOKEN_LAUNCHER),
        ("Zone1", ZONE1),
        ("Zone2", ZONE2),
    ]:
        allowance = mcf.functions.allowance(wallet, Web3.to_checksum_address(addr)).call()
        decimals = 18
        print(f"  {label}: {allowance/(10**decimals):,.4f} MCF")
    
    # 5. Try a simulated PvE call
    print(f"\n{'='*60}")
    print("SIMULATED PvE CALL (eth_call from our wallet)")
    print(f"{'='*60}")
    
    # The write functions that reverted are candidates
    # Try calling from our wallet address (which owns the NFT)
    for sig in non_responding[:5]:
        for args in [tid, wallet_padded + tid, tid + "0" * 64]:
            data = "0x" + sig + args
            try:
                result = w3.eth.call({
                    "from": wallet,
                    "to": zone1_cs,
                    "data": data,
                })
                if result:
                    print(f"  ✅ 0x{sig}({len(args)//64} args) → SUCCESS! {result.hex()[:40]}")
            except Exception as e:
                err = str(e)
                if "revert" in err.lower() or "execution reverted" in err.lower():
                    # Extract revert reason
                    if "0x" in err:
                        # Try to decode the error
                        short_err = err[:150]
                        if "insufficient" in err.lower() or "energy" in err.lower() or "allowance" in err.lower():
                            print(f"  ⚠️ 0x{sig}({len(args)//64} args) → {short_err}")
                        elif len(non_responding) < 10:
                            print(f"  ❌ 0x{sig}({len(args)//64} args) → {short_err}")

    print("\nDone.")


if __name__ == "__main__":
    main()
