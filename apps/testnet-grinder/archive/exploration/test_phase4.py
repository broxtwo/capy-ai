"""
Phase 4: Find factory via bytecode comparison + Blockscout API.
Also try to decode the agent contract's function selectors.
"""
import json
import urllib.request
from web3 import Web3
from eth_account import Account

RPC_URL = "https://sepolia.base.org"
PRIVATE_KEY = "0xaed71bdaabded102fb1b83fd83c4be6d8711c761f053b462bce60dc31cf2fb48"

# Blockscout for Base Sepolia
BLOCKSCOUT_API = "https://base-sepolia.blockscout.com/api/v2"

AGENTS = {
    "MORI": "0x893cb4b1845f2d8dfe5185fc140b19ae811e5272",
    "maho": "0x1492b848b9ff2718a3822427c104ff514af64dad",
    "Paranoid": "0x36ae4402c65aea72ad6e12beb76a637db500e7a9",
}

ERC20_ABI = json.loads('[{"constant":true,"inputs":[],"name":"name","outputs":[{"name":"","type":"string"}],"type":"function"},{"constant":true,"inputs":[],"name":"symbol","outputs":[{"name":"","type":"string"}],"type":"function"},{"constant":true,"inputs":[],"name":"decimals","outputs":[{"name":"","type":"uint8"}],"type":"function"},{"constant":true,"inputs":[],"name":"totalSupply","outputs":[{"name":"","type":"uint256"}],"type":"function"},{"constant":true,"inputs":[{"name":"account","type":"address"}],"name":"balanceOf","outputs":[{"name":"","type":"uint256"}],"type":"function"}]')


def blockscout_get(path):
    """Call Blockscout API."""
    url = BLOCKSCOUT_API + path
    try:
        req = urllib.request.Request(url, headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read())
    except Exception as e:
        print(f"  Blockscout error: {e}")
        return None


def main():
    w3 = Web3(Web3.HTTPProvider(RPC_URL))
    wallet = Account.from_key(PRIVATE_KEY).address
    print(f"Wallet: {wallet}")
    print(f"Block: {w3.eth.block_number}")

    # 1. Compare agent bytecodes
    print(f"\n{'='*60}")
    print("BYTECODE COMPARISON")
    print(f"{'='*60}")

    codes = {}
    for name, addr in AGENTS.items():
        code = w3.eth.get_code(Web3.to_checksum_address(addr))
        codes[name] = code.hex()
        print(f"  {name}: {len(code)} bytes, starts with: {code[:20].hex()}")

    # Check if all agents share the same bytecode
    unique_codes = set(codes.values())
    print(f"  Unique bytecodes: {len(unique_codes)}")
    if len(unique_codes) == 1:
        print("  ✅ ALL agents have IDENTICAL bytecode (clone/minimal proxy pattern)")
    else:
        # Check if they share a common prefix (implementation differs in constructor args)
        prefixes = [c[:100] for c in codes.values()]
        if len(set(prefixes)) == 1:
            print("  ✅ Same prefix — likely same factory with different constructor args")
        else:
            print("  ⚠️ Different bytecodes — might be different implementations")

    # Check for EIP-1167 minimal proxy pattern (0x363d3d373d3d3d363d73...)
    first_code = list(codes.values())[0]
    if first_code.startswith("363d3d373d3d3d363d73"):
        impl_addr = "0x" + first_code[20:60]
        print(f"  EIP-1167 PROXY detected! Implementation: {impl_addr}")
    elif "363d3d373d3d3d363d73" in first_code[:100]:
        idx = first_code.index("363d3d373d3d3d363d73")
        impl_addr = "0x" + first_code[idx+20:idx+60]
        print(f"  EIP-1167 PROXY (offset {idx}): Implementation: {impl_addr}")

    # 2. Extract function selectors from bytecode
    print(f"\n{'='*60}")
    print("FUNCTION SELECTORS IN AGENT CONTRACT")
    print(f"{'='*60}")

    # The PUSH4 opcode (0x63) followed by 4 bytes is a function selector
    code_bytes = bytes.fromhex(first_code[2:] if first_code.startswith("0x") else first_code)
    selectors = set()
    for i in range(len(code_bytes) - 4):
        if code_bytes[i] == 0x63:  # PUSH4
            sel = code_bytes[i+1:i+5].hex()
            selectors.add(sel)

    print(f"  Found {len(selectors)} potential function selectors")

    # Known selectors
    known_sigs = {
        "06fdde03": "name()",
        "95d89b41": "symbol()",
        "18160ddd": "totalSupply()",
        "70a08231": "balanceOf(address)",
        "dd62ed3e": "allowance(address,address)",
        "a9059cbb": "transfer(address,uint256)",
        "23b872dd": "transferFrom(address,address,uint256)",
        "095ea7b3": "approve(address,uint256)",
        "313ce567": "decimals()",
        "8da5cb5b": "owner()",
        "f2fde38b": "transferOwnership(address)",
        "715018a6": "renounceOwnership()",
        "40c10f19": "mint(address,uint256)",
        "42966c68": "burn(uint256)",
        "a457c2d7": "decreaseAllowance(address,uint256)",
        "39509351": "increaseAllowance(address,uint256)",
        "5c975abb": "paused()",
        "8456cb59": "pause()",
        "3f4ba83a": "unpause()",
        "01ffc9a7": "supportsInterface(bytes4)",
        "79cc6790": "burnFrom(address,uint256)",
        "d5abeb01": "maxSupply()",
        "a0712d68": "mint(uint256)",
        "6a627842": "mint(address)",
    }

    print("  Known selectors found:")
    for sel in sorted(selectors):
        if sel in known_sigs:
            print(f"    0x{sel} → {known_sigs[sel]}")

    print("  Unknown selectors:")
    unknown = [sel for sel in sorted(selectors) if sel not in known_sigs]
    for sel in unknown[:30]:
        print(f"    0x{sel}")

    # 3. Try Blockscout API for contract info
    print(f"\n{'='*60}")
    print("BLOCKSCOUT: Contract Info")
    print(f"{'='*60}")

    # Get MORI contract info
    data = blockscout_get(f"/addresses/{AGENTS['MORI']}")
    if data:
        print(f"  Name: {data.get('name')}")
        print(f"  Type: {data.get('type')}")
        print(f"  Creator: {data.get('creator_address_hash')}")
        print(f"  Creation TX: {data.get('creation_tx_hash')}")
        print(f"  Is Contract: {data.get('is_contract')}")
        print(f"  Is Verified: {data.get('is_verified')}")
        print(f"  Token: {data.get('token', {})}")

        creator = data.get("creator_address_hash")
        if creator:
            print(f"\n  Analyzing creator: {creator}")
            creator_cs = Web3.to_checksum_address(creator)
            code = w3.eth.get_code(creator_cs)
            print(f"    Is contract: {len(code) > 2} ({len(code)}b)")

            if len(code) > 2:
                # This is the FACTORY!
                try:
                    fc = w3.eth.contract(address=creator_cs, abi=ERC20_ABI)
                    fn = fc.functions.name().call()
                    fs = fc.functions.symbol().call()
                    fd = fc.functions.decimals().call()
                    ft = fc.functions.totalSupply().call()
                    fb = fc.functions.balanceOf(wallet).call()
                    print(f"    → ERC-20: {fn} ({fs})")
                    print(f"    → Supply: {ft/(10**fd):,.0f}")
                    print(f"    → Our balance: {fb/(10**fd):,.6f}")
                except Exception as e:
                    print(f"    → Not ERC-20: {e}")

                # Scan factory storage for linked addresses
                print(f"    Factory storage scan:")
                for i in range(30):
                    val = w3.eth.get_storage_at(creator_cs, i)
                    hex_val = val.hex()
                    if hex_val != "0x" + "00" * 32:
                        int_val = int(hex_val, 16)
                        if hex_val[:26] == "0x000000000000000000000000" and hex_val[26:] != "0" * 40:
                            potential = "0x" + hex_val[26:]
                            pc = Web3.to_checksum_address(potential)
                            code2 = w3.eth.get_code(pc)
                            lbl = f"contract({len(code2)}b)" if len(code2) > 2 else "EOA"
                            print(f"      Slot {i}: {potential} [{lbl}]")
                            if len(code2) > 2:
                                try:
                                    tc = w3.eth.contract(address=pc, abi=ERC20_ABI)
                                    tn = tc.functions.name().call()
                                    ts = tc.functions.symbol().call()
                                    td = tc.functions.decimals().call()
                                    tb = tc.functions.balanceOf(wallet).call()
                                    print(f"             → {tn} ({ts}), our bal: {tb/(10**td):,.6f}")
                                except:
                                    pass
                        elif int_val > 0 and int_val < 10**18:
                            print(f"      Slot {i}: {int_val}")

    # 4. Check our wallet on Blockscout
    print(f"\n{'='*60}")
    print("BLOCKSCOUT: Our wallet tokens")
    print(f"{'='*60}")

    data = blockscout_get(f"/addresses/{wallet}/token-balances")
    if data:
        print(f"  Token balances: {len(data)} tokens")
        for token in data[:20]:
            t = token.get("token", {})
            val = token.get("value", "0")
            decimals = int(t.get("decimals", "18") or "18")
            bal = int(val) / (10**decimals) if val else 0
            print(f"    {t.get('name','?')} ({t.get('symbol','?')}): {bal:,.6f} @ {t.get('address','?')[:16]}...")
    else:
        # Try alternative endpoint
        data = blockscout_get(f"/addresses/{wallet}/tokens")
        if data and isinstance(data, dict):
            items = data.get("items", [])
            print(f"  Tokens (alt): {len(items)}")
            for item in items[:20]:
                t = item.get("token", {})
                val = item.get("value", "0")
                decimals = int(t.get("decimals", "18") or "18")
                bal = int(val) / (10**decimals) if val else 0
                print(f"    {t.get('name','?')} ({t.get('symbol','?')}): {bal:,.6f} @ {t.get('address_hash','?')[:16]}...")

    # 5. Our wallet transactions on Blockscout
    print(f"\n{'='*60}")
    print("BLOCKSCOUT: Our recent transactions")
    print(f"{'='*60}")

    data = blockscout_get(f"/addresses/{wallet}/transactions")
    if data:
        items = data.get("items", data) if isinstance(data, dict) else data
        if isinstance(items, list):
            print(f"  Transactions: {len(items)}")
            for tx in items[:15]:
                to = tx.get("to", {})
                to_addr = to.get("hash", "?") if isinstance(to, dict) else str(to)
                method = tx.get("method", "?")
                value = tx.get("value", "0")
                status = tx.get("status", "?")
                decoded = tx.get("decoded_input", {})
                method_name = decoded.get("method_call", method) if decoded else method
                print(f"    [{status}] To:{to_addr[:14]}... Method:{method_name} Val:{value}")

    print("\nDone.")


if __name__ == "__main__":
    main()
