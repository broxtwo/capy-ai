"""
Phase 5: Decode unknown function selectors and probe game state.
Try calling common game functions on the MORI agent contract.
"""
import json
import urllib.request
import time
from web3 import Web3
from eth_account import Account

RPC_URL = "https://sepolia.base.org"
PRIVATE_KEY = "0xaed71bdaabded102fb1b83fd83c4be6d8711c761f053b462bce60dc31cf2fb48"

MORI = "0x893cb4b1845f2d8dfe5185fc140b19ae811e5272"

# Unknown selectors from bytecode analysis
UNKNOWN_SIGS = [
    "03e55a1e", "05c35987", "0739b044", "07546172", "082a8c4e",
    "12bbaca9", "135a9c81", "14d571c5", "24c339be", "25b0e95a",
    "31efc597", "34745ea5", "3610724e", "391434e3", "3ee5aeb5",
    "45c3193d", "45e474e2", "46e1c5c0", "490ff7bf", "4a1406b1",
    "4b637e8f", "5274afe7",
]

# Common game/NFT function signatures to try
COMMON_GAME_SIGS = {
    "8da5cb5b": "owner()",
    "17d70f7c": "maxSupply()",
    "c87b56dd": "tokenURI(uint256)",
    "6352211e": "ownerOf(uint256)",
    "e8a3d485": "contractURI()",
    "01ffc9a7": "supportsInterface(bytes4)",
    "f2fde38b": "transferOwnership(address)",
    "715018a6": "renounceOwnership()",
    "5c975abb": "paused()",
    "40c10f19": "mint(address,uint256)",
    "a0712d68": "mint(uint256)",
    "6a627842": "mint(address)",
    "1249c58b": "mint()",
    "b88d4fde": "safeTransferFrom(address,address,uint256,bytes)",
    "42842e0e": "safeTransferFrom(address,address,uint256)",
    "e985e9c5": "isApprovedForAll(address,address)",
    "a22cb465": "setApprovalForAll(address,bool)",
    "081812fc": "getApproved(uint256)",
    # Game specific guesses
    "0902f1ac": "getReserves()",
    "c45a0155": "factory()",
    "0dfe1681": "token0()",
    "d21220a7": "token1()",
    "36568abe": "renounceRole(bytes32,address)",
    "248a9ca3": "getRoleAdmin(bytes32)",
    "91d14854": "hasRole(bytes32,address)",
    "2f2ff15d": "grantRole(bytes32,address)",
    "d547741f": "revokeRole(bytes32,address)",
    "a217fddf": "DEFAULT_ADMIN_ROLE()",
}


def try_call(w3, addr, sig_hex, decode_type=None):
    """Try calling a function by its 4-byte selector."""
    try:
        result = w3.eth.call({"to": addr, "data": "0x" + sig_hex})
        if result and result != b'\x00' * 32:
            return result
    except Exception:
        pass
    return None


def decode_result(result, hint=""):
    """Try to decode a result as different types."""
    if not result:
        return "null"
    hex_val = result.hex()
    
    # Try as address
    if len(result) >= 32 and hex_val[:24] == "0" * 24:
        addr = "0x" + hex_val[24:64]
        if addr != "0x" + "0" * 40:
            return f"address({addr})"
    
    # Try as uint256
    if len(result) >= 32:
        int_val = int(hex_val[:64], 16)
        if 0 < int_val < 10**18:
            return f"uint256({int_val})"
    
    # Try as string
    if len(result) >= 64:
        try:
            offset = int(hex_val[:64], 16)
            if offset == 32:
                length = int(hex_val[64:128], 16)
                if 0 < length < 200:
                    s = bytes.fromhex(hex_val[128:128+length*2]).decode('utf-8', errors='ignore')
                    if s.isprintable():
                        return f'string("{s}")'
        except:
            pass
    
    # Try as bool
    if len(result) == 32:
        int_val = int(hex_val, 16)
        if int_val == 0:
            return "bool(false) or uint(0)"
        if int_val == 1:
            return "bool(true) or uint(1)"
    
    return f"raw({hex_val[:80]}...)" if len(hex_val) > 80 else f"raw({hex_val})"


def main():
    w3 = Web3(Web3.HTTPProvider(RPC_URL))
    wallet = Account.from_key(PRIVATE_KEY).address
    mori = Web3.to_checksum_address(MORI)
    
    print(f"Wallet: {wallet}")
    print(f"Target: MORI agent @ {MORI}")
    
    # 1. Try common game sigs
    print(f"\n{'='*60}")
    print("PROBING COMMON FUNCTION SIGNATURES")
    print(f"{'='*60}")
    
    for sig, name in COMMON_GAME_SIGS.items():
        result = try_call(w3, mori, sig)
        if result:
            decoded = decode_result(result)
            print(f"  0x{sig} {name} → {decoded}")
    
    # 2. Try unknown sigs with no args
    print(f"\n{'='*60}")
    print("PROBING UNKNOWN SELECTORS (no args)")
    print(f"{'='*60}")
    
    responding = []
    for sig in UNKNOWN_SIGS:
        result = try_call(w3, mori, sig)
        if result:
            decoded = decode_result(result)
            print(f"  0x{sig} → {decoded}")
            responding.append(sig)
    
    if not responding:
        print("  None responded (likely need args or are state-changing)")
    
    # 3. Try 4byte.directory lookup
    print(f"\n{'='*60}")
    print("4BYTE.DIRECTORY LOOKUP")
    print(f"{'='*60}")
    
    all_unknown = UNKNOWN_SIGS + [s for s in COMMON_GAME_SIGS.keys() if try_call(w3, mori, s)]
    for sig in UNKNOWN_SIGS[:15]:
        try:
            url = f"https://www.4byte.directory/api/v1/signatures/?hex_signature=0x{sig}"
            req = urllib.request.Request(url)
            with urllib.request.urlopen(req, timeout=5) as resp:
                data = json.loads(resp.read())
                results = data.get("results", [])
                if results:
                    names = [r.get("text_signature", "") for r in results]
                    print(f"  0x{sig} → {names}")
                else:
                    print(f"  0x{sig} → (not found)")
            time.sleep(0.3)
        except Exception as e:
            print(f"  0x{sig} → error: {e}")
    
    # 4. Try calling with our wallet as argument (balanceOf-like patterns)
    print(f"\n{'='*60}")
    print("PROBING WITH WALLET ARG (address)")
    print(f"{'='*60}")
    
    # Pad wallet for argument
    wallet_padded = wallet[2:].lower().zfill(64)
    
    for sig in UNKNOWN_SIGS:
        calldata = "0x" + sig + wallet_padded
        try:
            result = w3.eth.call({"to": mori, "data": calldata})
            if result and result != b'\x00' * 32:
                decoded = decode_result(result)
                print(f"  0x{sig}(our_wallet) → {decoded}")
        except:
            pass
    
    # 5. Try reading all accessible view functions on the agent
    print(f"\n{'='*60}")
    print("FULL BYTECODE SELECTOR SCAN (brute-force no-arg calls)")
    print(f"{'='*60}")
    
    # Extract ALL 4-byte selectors from bytecode more carefully
    code = w3.eth.get_code(mori)
    code_hex = code.hex()
    
    # Look for PUSH4 (0x63) in the dispatcher section (first ~500 bytes)
    # The dispatcher typically uses DUP1/PUSH4/EQ pattern
    dispatcher_sigs = set()
    for i in range(0, min(len(code_hex), 2000), 2):
        # Look for pattern: 63XXXXXXXX (PUSH4 followed by 4 bytes)
        if code_hex[i:i+2] == "63":
            sig = code_hex[i+2:i+10]
            if len(sig) == 8:
                dispatcher_sigs.add(sig)
    
    print(f"  Found {len(dispatcher_sigs)} PUSH4 values in first 1000 bytes")
    
    # Try calling each as a no-arg view function
    found_views = {}
    for sig in sorted(dispatcher_sigs):
        result = try_call(w3, mori, sig)
        if result and result != b'\x00' * 32:
            decoded = decode_result(result)
            found_views[sig] = decoded
    
    print(f"  {len(found_views)} respond to no-arg calls:")
    for sig, val in sorted(found_views.items()):
        print(f"    0x{sig} → {val}")
    
    # 6. Save results
    results = {
        "wallet": wallet,
        "target": MORI,
        "found_views": found_views,
        "responding_unknown": responding,
    }
    with open("/tmp/microfun_selectors.json", "w") as f:
        json.dump(results, f, indent=2, default=str)
    
    print(f"\nResults saved to /tmp/microfun_selectors.json")


if __name__ == "__main__":
    main()
