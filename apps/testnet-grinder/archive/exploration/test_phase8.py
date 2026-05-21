"""
Phase 8: Read our agent's game state.
We own NFT #139 on MicroFunAgents.
Now find: stats, energy, level, XP, archetype, agent token address.
"""
import json
import urllib.request
from web3 import Web3
from eth_account import Account

RPC_URL = "https://sepolia.base.org"
PRIVATE_KEY = "0xaed71bdaabded102fb1b83fd83c4be6d8711c761f053b462bce60dc31cf2fb48"

MICRO_TOKEN = "0x18d1b4dfaf3a7d5ed36b610fa50361d25576afd1"
NFT_FACTORY = "0x5a5484080299b4e2eb7b503887c3201e94835a42"
TOKEN_LAUNCHER = "0xa1d74a3dc25512852f9b2e7102b8516bb470e0b1"
OUR_TOKEN_ID = 139

ERC20_ABI = json.loads('[{"constant":true,"inputs":[],"name":"name","outputs":[{"name":"","type":"string"}],"type":"function"},{"constant":true,"inputs":[],"name":"symbol","outputs":[{"name":"","type":"string"}],"type":"function"},{"constant":true,"inputs":[],"name":"decimals","outputs":[{"name":"","type":"uint8"}],"type":"function"},{"constant":true,"inputs":[],"name":"totalSupply","outputs":[{"name":"","type":"uint256"}],"type":"function"},{"constant":true,"inputs":[{"name":"account","type":"address"}],"name":"balanceOf","outputs":[{"name":"","type":"uint256"}],"type":"function"}]')


def try_call(w3, addr, sig_hex, extra_data=""):
    try:
        result = w3.eth.call({"to": Web3.to_checksum_address(addr), "data": "0x" + sig_hex + extra_data})
        return result
    except:
        return None


def decode_any(result):
    """Try multiple decodings."""
    if not result or result == b'\x00' * 32:
        return "0/null"
    
    hex_val = result.hex()
    
    # Check for address
    if len(hex_val) >= 64 and hex_val[:24] == "0" * 24:
        addr = "0x" + hex_val[24:64]
        int_check = int(hex_val[:64], 16)
        if int_check > 10**15 and addr != "0x" + "0" * 40:
            return f"addr({addr})"
    
    # Check for small number
    if len(hex_val) >= 64:
        int_val = int(hex_val[:64], 16)
        if int_val < 10**10:
            return str(int_val)
    
    # Check for string
    if len(hex_val) >= 128:
        try:
            first_word = int(hex_val[:64], 16)
            if first_word == 0x20:
                str_len = int(hex_val[64:128], 16)
                if 0 < str_len < 500:
                    s = bytes.fromhex(hex_val[128:128+str_len*2]).decode('utf-8', errors='ignore')
                    if s.isprintable():
                        return f'"{s}"'
        except:
            pass
    
    # Check for tuple/struct (multiple 32-byte words)
    if len(hex_val) > 64:
        words = [hex_val[i:i+64] for i in range(0, len(hex_val), 64)]
        decoded_words = []
        for w in words[:8]:
            iv = int(w, 16)
            if iv == 0:
                decoded_words.append("0")
            elif iv < 10**10:
                decoded_words.append(str(iv))
            elif w[:24] == "0" * 24 and iv > 10**15:
                decoded_words.append(f"addr(0x{w[24:]})")
            else:
                decoded_words.append(f"0x{w[:16]}...")
        return f"tuple({', '.join(decoded_words)})"
    
    return hex_val[:40]


def main():
    w3 = Web3(Web3.HTTPProvider(RPC_URL))
    wallet = Account.from_key(PRIVATE_KEY).address
    
    print(f"Wallet: {wallet}")
    print(f"Agent NFT #: {OUR_TOKEN_ID}")
    
    # 1. Read token metadata
    print(f"\n{'='*60}")
    print("AGENT METADATA")
    print(f"{'='*60}")
    
    try:
        url = "https://agentsimages.sfo3.digitaloceanspaces.com/metadata/9.json"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            metadata = json.loads(resp.read())
            print(f"  Name: {metadata.get('name')}")
            print(f"  Description: {metadata.get('description', '')[:100]}")
            print(f"  Image: {metadata.get('image')}")
            attrs = metadata.get('attributes', [])
            for attr in attrs:
                print(f"  {attr.get('trait_type')}: {attr.get('value')}")
    except Exception as e:
        print(f"  Error: {e}")
    
    # 2. Probe factory with tokenId
    print(f"\n{'='*60}")
    print(f"NFT FACTORY: Functions with tokenId={OUR_TOKEN_ID}")
    print(f"{'='*60}")
    
    nft_cs = Web3.to_checksum_address(NFT_FACTORY)
    token_id_hex = hex(OUR_TOKEN_ID)[2:].zfill(64)
    
    # Extract all selectors
    code = w3.eth.get_code(nft_cs)
    code_hex = code.hex()
    sigs = set()
    for i in range(0, min(len(code_hex), 4000), 2):
        if code_hex[i:i+2] == "63":
            sig = code_hex[i+2:i+10]
            if len(sig) == 8:
                sigs.add(sig)
    
    print(f"  Trying {len(sigs)} selectors with tokenId={OUR_TOKEN_ID}...")
    
    responding = {}
    for sig in sorted(sigs):
        result = try_call(w3, NFT_FACTORY, sig, token_id_hex)
        if result and result != b'\x00' * 32:
            decoded = decode_any(result)
            # Skip ones that return same value regardless of input
            # (i.e., they don't use the tokenId parameter)
            responding[sig] = decoded
    
    # Also try with a different tokenId to filter out constant functions
    token_id_0 = "0" * 64
    constant_results = {}
    for sig in responding:
        result0 = try_call(w3, NFT_FACTORY, sig, token_id_0)
        if result0:
            decoded0 = decode_any(result0)
            constant_results[sig] = decoded0
    
    print(f"\n  Token-specific functions (different result for tokenId=0 vs {OUR_TOKEN_ID}):")
    for sig, val in sorted(responding.items()):
        val0 = constant_results.get(sig, "")
        if val != val0:
            print(f"    0x{sig}({OUR_TOKEN_ID}) → {val}")
            if val0:
                print(f"    0x{sig}(0)   → {val0}")
    
    print(f"\n  Constant functions (same result regardless of tokenId):")
    for sig, val in sorted(responding.items()):
        val0 = constant_results.get(sig, "")
        if val == val0:
            print(f"    0x{sig} → {val}")
    
    # 3. Probe Token Launcher with tokenId
    print(f"\n{'='*60}")
    print(f"TOKEN LAUNCHER: Functions with tokenId={OUR_TOKEN_ID}")
    print(f"{'='*60}")
    
    tl_cs = Web3.to_checksum_address(TOKEN_LAUNCHER)
    tl_code = w3.eth.get_code(tl_cs)
    tl_hex = tl_code.hex()
    
    tl_sigs = set()
    for i in range(0, min(len(tl_hex), 4000), 2):
        if tl_hex[i:i+2] == "63":
            sig = tl_hex[i+2:i+10]
            if len(sig) == 8:
                tl_sigs.add(sig)
    
    print(f"  Trying {len(tl_sigs)} selectors...")
    
    tl_responding = {}
    for sig in sorted(tl_sigs):
        result = try_call(w3, TOKEN_LAUNCHER, sig, token_id_hex)
        if result and result != b'\x00' * 32:
            decoded = decode_any(result)
            tl_responding[sig] = decoded
    
    # Filter constant vs token-specific
    tl_constant = {}
    for sig in tl_responding:
        result0 = try_call(w3, TOKEN_LAUNCHER, sig, token_id_0)
        if result0:
            tl_constant[sig] = decode_any(result0)
    
    print(f"\n  Token-specific functions:")
    for sig, val in sorted(tl_responding.items()):
        val0 = tl_constant.get(sig, "")
        if val != val0:
            print(f"    0x{sig}({OUR_TOKEN_ID}) → {val}")
    
    # 4. Find our agent's ERC-20 token address
    print(f"\n{'='*60}")
    print("FINDING OUR AGENT'S TOKEN ADDRESS")
    print(f"{'='*60}")
    
    # The factory should have a mapping: tokenId → agentTokenAddress
    # Look for functions that return an address for our tokenId
    for sig, val in responding.items():
        if val.startswith("addr("):
            addr = val[5:-1]
            # Check if this is an agent token (ERC-20 with 1M supply)
            try:
                tc = w3.eth.contract(address=Web3.to_checksum_address(addr), abi=ERC20_ABI)
                tn = tc.functions.name().call()
                ts = tc.functions.symbol().call()
                supply = tc.functions.totalSupply().call()
                dec = tc.functions.decimals().call()
                supply_human = supply / (10**dec)
                if abs(supply_human - 1000000) < 1:
                    print(f"  *** FOUND OUR AGENT TOKEN ***")
                    print(f"  Address: {addr}")
                    print(f"  Name: {tn} ({ts})")
                    print(f"  Supply: {supply_human:,.0f}")
                    
                    # Check our balance
                    our_bal = tc.functions.balanceOf(wallet).call()
                    print(f"  Our balance: {our_bal/(10**dec):,.4f}")
                    
                    # Check the agent's wallet selector on the token
                    wallet_result = try_call(w3, addr, "07546172")  # wallet function
                    if wallet_result:
                        agent_wallet = "0x" + wallet_result.hex()[24:64]
                        print(f"  Agent wallet: {agent_wallet}")
                        # Balance in wallet
                        wb = tc.functions.balanceOf(Web3.to_checksum_address(agent_wallet)).call()
                        print(f"  Wallet balance: {wb/(10**dec):,.4f}")
                else:
                    code_len = len(w3.eth.get_code(Web3.to_checksum_address(addr)))
                    if code_len > 100:
                        print(f"  0x{sig} → {tn} ({ts}), supply={supply_human:,.0f}, code={code_len}b")
            except:
                pass
    
    # Also check Token Launcher responses
    for sig, val in tl_responding.items():
        if val.startswith("addr("):
            val0 = tl_constant.get(sig, "")
            if val != val0:
                addr = val[5:-1]
                try:
                    tc = w3.eth.contract(address=Web3.to_checksum_address(addr), abi=ERC20_ABI)
                    tn = tc.functions.name().call()
                    ts = tc.functions.symbol().call()
                    supply = tc.functions.totalSupply().call()
                    dec = tc.functions.decimals().call()
                    supply_human = supply / (10**dec)
                    if abs(supply_human - 1000000) < 1:
                        print(f"  *** AGENT TOKEN (from launcher) ***")
                        print(f"  0x{sig}({OUR_TOKEN_ID}) → {addr}")
                        print(f"  Name: {tn} ({ts}), supply={supply_human:,.0f}")
                except:
                    pass

    print("\nDone.")


if __name__ == "__main__":
    main()
