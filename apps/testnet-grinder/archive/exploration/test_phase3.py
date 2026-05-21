"""
Phase 3: Use BaseScan API to find transaction history and contracts.
"""
import json
import urllib.request
import urllib.parse
from web3 import Web3
from eth_account import Account

RPC_URL = "https://sepolia.base.org"
PRIVATE_KEY = "0xaed71bdaabded102fb1b83fd83c4be6d8711c761f053b462bce60dc31cf2fb48"
BASESCAN_API = "https://api-sepolia.basescan.org/api"

AGENTS = {
    "MORI": "0x893cb4b1845f2d8dfe5185fc140b19ae811e5272",
    "maho": "0x1492b848b9ff2718a3822427c104ff514af64dad",
}

ERC20_ABI = json.loads('[{"constant":true,"inputs":[],"name":"name","outputs":[{"name":"","type":"string"}],"type":"function"},{"constant":true,"inputs":[],"name":"symbol","outputs":[{"name":"","type":"string"}],"type":"function"},{"constant":true,"inputs":[],"name":"decimals","outputs":[{"name":"","type":"uint8"}],"type":"function"},{"constant":true,"inputs":[],"name":"totalSupply","outputs":[{"name":"","type":"uint256"}],"type":"function"},{"constant":true,"inputs":[{"name":"account","type":"address"}],"name":"balanceOf","outputs":[{"name":"","type":"uint256"}],"type":"function"}]')


def basescan_get(params):
    """Call BaseScan API."""
    url = BASESCAN_API + "?" + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(url, timeout=15) as resp:
            data = json.loads(resp.read())
            if data.get("status") == "1":
                return data.get("result", [])
            elif data.get("message") == "No transactions found":
                return []
            else:
                print(f"  API error: {data.get('message', 'unknown')}")
                return []
    except Exception as e:
        print(f"  Request error: {e}")
        return []


def main():
    w3 = Web3(Web3.HTTPProvider(RPC_URL))
    wallet = Account.from_key(PRIVATE_KEY).address
    print(f"Wallet: {wallet}")
    print(f"Block: {w3.eth.block_number}")

    # 1. Get our transaction history
    print(f"\n{'='*60}")
    print("OUR TRANSACTION HISTORY (last 50)")
    print(f"{'='*60}")

    txs = basescan_get({
        "module": "account",
        "action": "txlist",
        "address": wallet,
        "startblock": 0,
        "endblock": 99999999,
        "page": 1,
        "offset": 50,
        "sort": "desc",
    })

    if txs:
        print(f"  Found {len(txs)} transactions")
        # Find unique "to" addresses (contracts we interact with)
        targets = {}
        for tx in txs:
            to = tx.get("to", "")
            if to:
                targets[to.lower()] = targets.get(to.lower(), 0) + 1

        print(f"  Unique targets: {len(targets)}")
        for addr, count in sorted(targets.items(), key=lambda x: -x[1])[:15]:
            addr_cs = Web3.to_checksum_address(addr)
            code = w3.eth.get_code(addr_cs)
            is_contract = len(code) > 2
            label = f"CONTRACT ({len(code)}b)" if is_contract else "EOA"
            print(f"    {addr}: {count}x [{label}]")

            # If it's a contract, try to identify it
            if is_contract:
                try:
                    c = w3.eth.contract(address=addr_cs, abi=ERC20_ABI)
                    name = c.functions.name().call()
                    symbol = c.functions.symbol().call()
                    bal = c.functions.balanceOf(wallet).call()
                    dec = c.functions.decimals().call()
                    print(f"      → {name} ({symbol}), bal={bal/(10**dec):,.4f}")
                except:
                    # Try to get function sig from first tx
                    for tx2 in txs:
                        if tx2.get("to", "").lower() == addr.lower():
                            input_data = tx2.get("input", "0x")
                            if len(input_data) >= 10:
                                print(f"      → func sig: {input_data[:10]}")
                            break

        # Show some full tx details
        print(f"\n  Last 10 transactions:")
        for tx in txs[:10]:
            to = tx.get("to", "?")
            value = int(tx.get("value", "0"))
            input_data = tx.get("input", "0x")
            func = input_data[:10] if len(input_data) >= 10 else "0x"
            status = "OK" if tx.get("isError") == "0" else "FAIL"
            print(f"    [{status}] To:{to[:12]}... Value:{Web3.from_wei(value,'ether'):.4f}ETH Func:{func} Block:{tx.get('blockNumber')}")
    else:
        print("  No transactions found")

    # 2. Get token transfers for our wallet
    print(f"\n{'='*60}")
    print("TOKEN TRANSFERS (ERC-20)")
    print(f"{'='*60}")

    token_txs = basescan_get({
        "module": "account",
        "action": "tokentx",
        "address": wallet,
        "startblock": 0,
        "endblock": 99999999,
        "page": 1,
        "offset": 50,
        "sort": "desc",
    })

    if token_txs:
        print(f"  Found {len(token_txs)} token transfers")
        # Group by token
        tokens = {}
        for tx in token_txs:
            contract = tx.get("contractAddress", "")
            name = tx.get("tokenName", "?")
            symbol = tx.get("tokenSymbol", "?")
            key = f"{name} ({symbol})"
            if key not in tokens:
                tokens[key] = {"address": contract, "in": 0, "out": 0}
            if tx.get("to", "").lower() == wallet.lower():
                tokens[key]["in"] += 1
            else:
                tokens[key]["out"] += 1

        for name, info in tokens.items():
            print(f"    {name}: {info['in']} in, {info['out']} out [contract: {info['address'][:16]}...]")
            # Check current balance
            try:
                addr_cs = Web3.to_checksum_address(info["address"])
                c = w3.eth.contract(address=addr_cs, abi=ERC20_ABI)
                bal = c.functions.balanceOf(wallet).call()
                dec = c.functions.decimals().call()
                print(f"      Current balance: {bal/(10**dec):,.6f}")
            except:
                pass
    else:
        print("  No token transfers found")

    # 3. Get internal transactions (for contract creation)
    print(f"\n{'='*60}")
    print("INTERNAL TRANSACTIONS")
    print(f"{'='*60}")

    internal_txs = basescan_get({
        "module": "account",
        "action": "txlistinternal",
        "address": wallet,
        "startblock": 0,
        "endblock": 99999999,
        "page": 1,
        "offset": 20,
        "sort": "desc",
    })

    if internal_txs:
        print(f"  Found {len(internal_txs)} internal transactions")
        for tx in internal_txs[:10]:
            print(f"    From:{tx.get('from','?')[:12]}... To:{tx.get('to','?')[:12]}... Value:{tx.get('value','0')} Type:{tx.get('type','')}")
    else:
        print("  None found")

    # 4. Find the contract creator for MORI agent
    print(f"\n{'='*60}")
    print("MORI CONTRACT CREATION")
    print(f"{'='*60}")

    creation = basescan_get({
        "module": "contract",
        "action": "getcontractcreation",
        "contractaddresses": AGENTS["MORI"],
    })

    if creation:
        for c in creation:
            print(f"  Creator: {c.get('contractCreator')}")
            print(f"  TX Hash: {c.get('txHash')}")
            
            # The creator is likely the factory!
            factory = c.get("contractCreator", "")
            if factory:
                factory_cs = Web3.to_checksum_address(factory)
                code = w3.eth.get_code(factory_cs)
                print(f"  Creator is contract: {len(code) > 2} ({len(code)}b)")
                
                # Try ERC-20
                try:
                    fc = w3.eth.contract(address=factory_cs, abi=ERC20_ABI)
                    fn = fc.functions.name().call()
                    fs = fc.functions.symbol().call()
                    fd = fc.functions.decimals().call()
                    fsupply = fc.functions.totalSupply().call()
                    fbal = fc.functions.balanceOf(wallet).call()
                    print(f"  → Token: {fn} ({fs}), supply={fsupply/(10**fd):,.0f}, our bal={fbal/(10**fd):,.6f}")
                except Exception as e:
                    print(f"  → Not ERC-20: {e}")
                    # Scan storage
                    print(f"  Factory storage (slots 0-25):")
                    for i in range(25):
                        val = w3.eth.get_storage_at(factory_cs, i)
                        hex_val = val.hex()
                        if hex_val != "0x" + "00" * 32:
                            int_val = int(hex_val, 16)
                            if hex_val[:26] == "0x000000000000000000000000" and hex_val[26:] != "0" * 40:
                                potential = "0x" + hex_val[26:]
                                pc = Web3.to_checksum_address(potential)
                                code2 = w3.eth.get_code(pc)
                                lbl = f"contract({len(code2)}b)" if len(code2) > 2 else "EOA"
                                print(f"      Slot {i}: {potential} [{lbl}]")
                                # Try as ERC-20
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
                            elif int_val > 0 and int_val < 10**15:
                                print(f"      Slot {i}: {int_val}")
    else:
        print("  Creation info not available")

    print("\nDone.")


if __name__ == "__main__":
    main()
