"""
Phase 12: Find actual PvE battle function.
The real battle function should consume MCF + energy and produce XP.

Strategy: Try all game sigs with multiple arg patterns,
use estimateGas to find executable ones.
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
ZONE3 = "0xce04faf3450fa9e3c9d09361b49c128f6a4e6dfd"
ZONE4 = "0x041c38b25190a9464e391dba60e61f8f55463373"
OUR_TOKEN_ID = 139

# Remaining game sigs (exclude 4f558e79 which was a no-op)
GAME_SIGS = [
    "02fe5305", "03a24d07", "05540534", "0e462ca6", "156e29f6",
    "3a2aff3a", "6389ed91", "6cdb3d13", "6cfa24cc",
    "6f010f02", "89ed9114", "8a3e168d", "9d03f930", "ab375641",
    "b67de0af", "ef017433", "f8f6ea89",
]


def main():
    w3 = Web3(Web3.HTTPProvider(RPC_URL))
    account = Account.from_key(PRIVATE_KEY)
    wallet = account.address
    nonce = w3.eth.get_transaction_count(wallet)
    
    print(f"Wallet: {wallet}")
    print(f"Nonce: {nonce}")
    
    zone1_cs = Web3.to_checksum_address(ZONE1)
    tid = hex(OUR_TOKEN_ID)[2:].zfill(64)
    
    # Extended argument patterns
    arg_patterns = [
        # Single args
        ("uint256(tokenId)", tid),
        ("uint256(0)", "0" * 64),
        ("uint256(1)", "0" * 63 + "1"),
        # Two args
        ("tokenId, 0", tid + "0" * 64),
        ("tokenId, 1", tid + "0" * 63 + "1"),
        ("tokenId, 2", tid + "0" * 63 + "2"),
        ("tokenId, 3", tid + "0" * 63 + "3"),
        ("0, tokenId", "0" * 64 + tid),
        ("1, tokenId", "0" * 63 + "1" + tid),
        # Three args
        ("tokenId, 0, 0", tid + "0" * 128),
        ("tokenId, 1, 0", tid + "0" * 63 + "1" + "0" * 64),
        ("tokenId, 0, 1", tid + "0" * 64 + "0" * 63 + "1"),
        # Dynamic bytes (offset + length + data)
        ("tokenId, bytes_empty", tid + "0" * 63 + "40" + "0" * 64),  # offset=64, length=0
    ]
    
    print(f"\n{'='*60}")
    print("ESTIMATING GAS FOR ALL GAME SIGS (Zone1)")
    print(f"{'='*60}")
    
    executable = []
    
    for sig in GAME_SIGS:
        for arg_label, args in arg_patterns:
            data = "0x" + sig + args
            try:
                gas = w3.eth.estimate_gas({
                    "from": wallet,
                    "to": zone1_cs,
                    "data": data,
                })
                print(f"  ✅ 0x{sig}({arg_label}) → gas={gas}")
                executable.append((sig, arg_label, args, gas))
                break  # Found working pattern, move to next sig
            except Exception as e:
                err = str(e)
                # Check for interesting errors
                if any(kw in err.lower() for kw in ["energy", "cooldown", "not enough", "insufficient"]):
                    print(f"  ⚠️ 0x{sig}({arg_label}) → {err[:120]}")
                    executable.append((sig, arg_label, args, -1))
                    break
    
    # Also try NFT Factory directly for game actions
    print(f"\n{'='*60}")
    print("ESTIMATING GAS ON NFT FACTORY (game actions)")
    print(f"{'='*60}")
    
    nft_cs = Web3.to_checksum_address(NFT_FACTORY)
    nft_code = w3.eth.get_code(nft_cs).hex()
    
    nft_sigs = set()
    for i in range(0, min(len(nft_code), 5000), 2):
        if nft_code[i:i+2] == "63":
            s = nft_code[i+2:i+10]
            if len(s) == 8:
                nft_sigs.add(s)
    
    # Find sigs that DON'T respond to view calls (state-changing)
    nft_write_sigs = []
    for sig in sorted(nft_sigs):
        r = None
        try:
            r = w3.eth.call({"to": nft_cs, "data": "0x" + sig + tid})
        except:
            pass
        if not r or r == b'\x00' * 32:
            # Also check if it responds without args
            try:
                r2 = w3.eth.call({"to": nft_cs, "data": "0x" + sig})
            except:
                r2 = None
            if not r2 or r2 == b'\x00' * 32:
                nft_write_sigs.append(sig)
    
    print(f"  Non-view NFT Factory sigs: {len(nft_write_sigs)}")
    
    for sig in nft_write_sigs:
        for arg_label, args in arg_patterns[:8]:
            data = "0x" + sig + args
            try:
                gas = w3.eth.estimate_gas({
                    "from": wallet,
                    "to": nft_cs,
                    "data": data,
                })
                print(f"  ✅ 0x{sig}({arg_label}) → gas={gas}")
                executable.append(("NFT:" + sig, arg_label, args, gas))
                break
            except Exception as e:
                err = str(e)
                if any(kw in err.lower() for kw in ["energy", "cooldown", "not enough"]):
                    print(f"  ⚠️ 0x{sig}({arg_label}) → {err[:120]}")
                    executable.append(("NFT:" + sig, arg_label, args, -1))
                    break
    
    # Execute all found executables with gas > 50000 (likely state-changing)
    print(f"\n{'='*60}")
    print("EXECUTING HIGH-GAS CANDIDATES")
    print(f"{'='*60}")
    
    high_gas = [(s, l, a, g) for s, l, a, g in executable if g > 50000]
    
    if high_gas:
        for sig, arg_label, args, gas in high_gas[:3]:
            target = nft_cs if sig.startswith("NFT:") else zone1_cs
            clean_sig = sig.replace("NFT:", "")
            data = "0x" + clean_sig + args
            
            print(f"\n  Executing 0x{clean_sig}({arg_label}) gas={gas}")
            tx = {
                "from": wallet,
                "to": target,
                "data": data,
                "nonce": nonce,
                "gas": int(gas * 1.5),
                "gasPrice": w3.eth.gas_price,
                "chainId": 84532,
            }
            signed = account.sign_transaction(tx)
            tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
            print(f"    TX: {tx_hash.hex()}")
            
            receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=30)
            status = "SUCCESS" if receipt["status"] == 1 else "FAILED"
            print(f"    Status: {status}")
            print(f"    Gas used: {receipt['gasUsed']}")
            print(f"    Logs: {len(receipt['logs'])} events")
            
            for i, log in enumerate(receipt["logs"][:5]):
                topics = [t.hex() for t in log["topics"]]
                print(f"    Log[{i}]: {log['address'][:16]}... topics[0]={topics[0][:16] if topics else 'none'}...")
            
            nonce += 1
            
            # Check state after
            r = w3.eth.call({"to": nft_cs, "data": "0xb39dfaab" + tid})
            xp = int(r.hex()[:64], 16)
            r2 = w3.eth.call({"to": nft_cs, "data": "0x1ade97f7" + tid})
            level = int(r2.hex()[:64], 16)
            print(f"    Post-state: XP={xp}, Level={level}")
            
            if receipt["status"] == 1 and receipt["gasUsed"] > 50000:
                print(f"\n  *** GAME ACTION CONFIRMED! ***")
    else:
        print("  No high-gas candidates found. Trying all executables...")
        for sig, arg_label, args, gas in executable:
            if gas > 0:
                target = nft_cs if sig.startswith("NFT:") else zone1_cs
                clean_sig = sig.replace("NFT:", "")
                data = "0x" + clean_sig + args
                print(f"  0x{clean_sig}({arg_label}) gas={gas}")
    
    # Final summary
    print(f"\n{'='*60}")
    print("FINAL STATE")
    print(f"{'='*60}")
    
    mcf = w3.eth.contract(address=Web3.to_checksum_address(MICRO_TOKEN), abi=[{"constant":True,"inputs":[{"name":"","type":"address"}],"name":"balanceOf","outputs":[{"name":"","type":"uint256"}],"type":"function"}])
    bal = mcf.functions.balanceOf(wallet).call()
    print(f"  MCF: {bal/(10**18):,.4f}")
    
    r = w3.eth.call({"to": nft_cs, "data": "0xb39dfaab" + tid})
    xp = int(r.hex()[:64], 16)
    r2 = w3.eth.call({"to": nft_cs, "data": "0x1ade97f7" + tid})
    level = int(r2.hex()[:64], 16)
    print(f"  XP: {xp}")
    print(f"  Level: {level}")
    print(f"  Nonce: {w3.eth.get_transaction_count(wallet)}")


if __name__ == "__main__":
    main()
