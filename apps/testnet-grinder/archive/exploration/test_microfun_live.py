"""
Live interaction test with Micro.fun on Base Sepolia.
Discovers contracts, checks balances, and attempts to find game state.
"""
from web3 import Web3
from eth_account import Account
import json
import sys

# --- Config ---
RPC_URL = "https://sepolia.base.org"
PRIVATE_KEY = "0xaed71bdaabded102fb1b83fd83c4be6d8711c761f053b462bce60dc31cf2fb48"

# Known addresses from micro.fun
KNOWN = {
    "MORI_agent": "0x893cb4b1845f2d8dfe5185fc140b19ae811e5272",
    "MORI_token": "0x10bddd673252c45c38d1f874209ff8282db44351",
    "maho_agent": "0x1492b848b9ff2718a3822427c104ff514af64dad",
    "maho_token": "0x7cd56fae0457f217fe052fc06640e8da8ec9a404",
    "Paranoid_agent": "0x36ae4402c65aea72ad6e12beb76a637db500e7a9",
    "Neptuneos_agent": "0x6842b75419320e6c3ac91dcf5cfbb5ac37141b80",
}

# Minimal ABIs
ERC20_ABI = json.loads('[{"constant":true,"inputs":[],"name":"name","outputs":[{"name":"","type":"string"}],"type":"function"},{"constant":true,"inputs":[],"name":"symbol","outputs":[{"name":"","type":"string"}],"type":"function"},{"constant":true,"inputs":[],"name":"decimals","outputs":[{"name":"","type":"uint8"}],"type":"function"},{"constant":true,"inputs":[],"name":"totalSupply","outputs":[{"name":"","type":"uint256"}],"type":"function"},{"constant":true,"inputs":[{"name":"account","type":"address"}],"name":"balanceOf","outputs":[{"name":"","type":"uint256"}],"type":"function"},{"constant":true,"inputs":[{"name":"owner","type":"address"},{"name":"spender","type":"address"}],"name":"allowance","outputs":[{"name":"","type":"uint256"}],"type":"function"}]')

ERC721_ABI = json.loads('[{"constant":true,"inputs":[{"name":"tokenId","type":"uint256"}],"name":"ownerOf","outputs":[{"name":"","type":"address"}],"type":"function"},{"constant":true,"inputs":[{"name":"owner","type":"address"}],"name":"balanceOf","outputs":[{"name":"","type":"uint256"}],"type":"function"},{"constant":true,"inputs":[],"name":"name","outputs":[{"name":"","type":"string"}],"type":"function"},{"constant":true,"inputs":[],"name":"symbol","outputs":[{"name":"","type":"string"}],"type":"function"},{"constant":true,"inputs":[],"name":"totalSupply","outputs":[{"name":"","type":"uint256"}],"type":"function"},{"constant":true,"inputs":[{"name":"tokenId","type":"uint256"}],"name":"tokenURI","outputs":[{"name":"","type":"string"}],"type":"function"}]')


def decode_eth(w3, wei):
    return float(Web3.from_wei(wei, "ether"))


def try_read_contract(w3, addr, abi, func_name, *args):
    """Try to call a contract function, return None on failure."""
    try:
        contract = w3.eth.contract(address=Web3.to_checksum_address(addr), abi=abi)
        fn = getattr(contract.functions, func_name)
        return fn(*args).call()
    except Exception as e:
        return None


def analyze_contract(w3, addr, label):
    """Determine what kind of contract this is."""
    addr = Web3.to_checksum_address(addr)
    code = w3.eth.get_code(addr)
    if len(code) <= 2:
        print(f"  [{label}] {addr} — NOT a contract (EOA)")
        return None

    info = {"address": addr, "label": label, "code_size": len(code)}

    # Try ERC-20
    name = try_read_contract(w3, addr, ERC20_ABI, "name")
    symbol = try_read_contract(w3, addr, ERC20_ABI, "symbol")
    decimals = try_read_contract(w3, addr, ERC20_ABI, "decimals")
    supply = try_read_contract(w3, addr, ERC20_ABI, "totalSupply")

    if name and symbol:
        info["type"] = "ERC-20"
        info["name"] = name
        info["symbol"] = symbol
        info["decimals"] = decimals or 18
        info["totalSupply"] = supply
        print(f"  [{label}] ERC-20: {name} ({symbol}), supply={supply/(10**(decimals or 18)):,.0f}, code={len(code)}b")
        return info

    # Try ERC-721
    nft_name = try_read_contract(w3, addr, ERC721_ABI, "name")
    nft_symbol = try_read_contract(w3, addr, ERC721_ABI, "symbol")
    nft_supply = try_read_contract(w3, addr, ERC721_ABI, "totalSupply")

    if nft_name and nft_symbol:
        info["type"] = "ERC-721"
        info["name"] = nft_name
        info["symbol"] = nft_symbol
        info["totalSupply"] = nft_supply
        print(f"  [{label}] ERC-721: {nft_name} ({nft_symbol}), supply={nft_supply}, code={len(code)}b")
        return info

    # Unknown contract
    info["type"] = "unknown"
    print(f"  [{label}] Unknown contract, code={len(code)}b")
    return info


def check_balances(w3, wallet, contracts_info):
    """Check our balance on all discovered tokens."""
    print(f"\n{'='*60}")
    print(f"OUR BALANCES (wallet: {wallet})")
    print(f"{'='*60}")

    for info in contracts_info:
        if not info:
            continue
        addr = info["address"]
        if info.get("type") == "ERC-20":
            bal = try_read_contract(w3, addr, ERC20_ABI, "balanceOf", wallet)
            if bal is not None:
                decimals = info.get("decimals", 18)
                human_bal = bal / (10 ** decimals)
                if human_bal > 0:
                    print(f"  {info['symbol']}: {human_bal:,.6f}")
                else:
                    print(f"  {info['symbol']}: 0")
        elif info.get("type") == "ERC-721":
            bal = try_read_contract(w3, addr, ERC721_ABI, "balanceOf", wallet)
            if bal is not None and bal > 0:
                print(f"  {info['name']} NFT: {bal} owned")
            else:
                print(f"  {info['name']} NFT: 0 owned")


def find_factory_via_logs(w3, agent_addr):
    """Try to find the factory that created an agent by checking creation events."""
    addr = Web3.to_checksum_address(agent_addr)

    # Check the deployer (creator) of the contract
    # We need the creation tx — try getting oldest tx via nonce 0
    # Alternative: check Transfer events (ERC-721 mint = Transfer from 0x0)
    try:
        # Look for Transfer events from address(0) — mint event
        transfer_topic = Web3.keccak(text="Transfer(address,address,uint256)")
        zero_addr = "0x" + "0" * 64

        logs = w3.eth.get_logs({
            "address": addr,
            "topics": [transfer_topic.hex(), zero_addr],
            "fromBlock": 0,
            "toBlock": "latest",
        })
        if logs:
            first_mint = logs[0]
            print(f"  First mint TX: {first_mint['transactionHash'].hex()}")
            tx = w3.eth.get_transaction(first_mint["transactionHash"])
            print(f"  Minter: {tx['from']}")
            print(f"  To (factory?): {tx['to']}")
            return tx["to"]
    except Exception as e:
        print(f"  Log scan error: {e}")

    return None


def scan_storage_slots(w3, addr, slots=10):
    """Read first N storage slots to find linked addresses."""
    addr = Web3.to_checksum_address(addr)
    print(f"\n  Storage slots for {addr}:")
    found = []
    for i in range(slots):
        val = w3.eth.get_storage_at(addr, i)
        hex_val = val.hex()
        if hex_val != "0x" + "00" * 32:
            # Check if it looks like an address (last 20 bytes)
            if hex_val[:26] == "0x000000000000000000000000" and hex_val[26:] != "0" * 40:
                potential_addr = "0x" + hex_val[26:]
                print(f"    Slot {i}: ADDRESS → {potential_addr}")
                found.append(potential_addr)
            else:
                # Might be a number
                int_val = int(hex_val, 16)
                if int_val < 10**20:
                    print(f"    Slot {i}: {int_val}")
                else:
                    print(f"    Slot {i}: {hex_val[:20]}...")
    return found


def main():
    w3 = Web3(Web3.HTTPProvider(RPC_URL))
    account = Account.from_key(PRIVATE_KEY)
    wallet = account.address

    print("=" * 60)
    print("MICRO.FUN LIVE INTERACTION TEST")
    print("=" * 60)
    print(f"RPC: {RPC_URL}")
    print(f"Chain ID: {w3.eth.chain_id}")
    print(f"Block: {w3.eth.block_number}")
    print(f"Wallet: {wallet}")
    print(f"ETH Balance: {decode_eth(w3, w3.eth.get_balance(wallet)):.6f} ETH")
    print(f"TX Count (nonce): {w3.eth.get_transaction_count(wallet)}")

    # Phase 1: Analyze known contracts
    print(f"\n{'='*60}")
    print("PHASE 1: CONTRACT ANALYSIS")
    print(f"{'='*60}")

    contracts_info = []
    for label, addr in KNOWN.items():
        info = analyze_contract(w3, addr, label)
        contracts_info.append(info)

    # Phase 2: Check our balances
    check_balances(w3, wallet, contracts_info)

    # Phase 3: Find factory/game contracts via storage slots
    print(f"\n{'='*60}")
    print("PHASE 3: STORAGE SLOT ANALYSIS (find linked contracts)")
    print(f"{'='*60}")

    # Scan MORI agent contract storage (first 15 slots)
    mori_addr = KNOWN["MORI_agent"]
    linked_addrs = scan_storage_slots(w3, mori_addr, 15)

    # Also scan MORI token
    mori_token = KNOWN["MORI_token"]
    linked_addrs += scan_storage_slots(w3, mori_token, 15)

    # Phase 4: Analyze discovered addresses
    if linked_addrs:
        print(f"\n{'='*60}")
        print("PHASE 4: ANALYZING DISCOVERED ADDRESSES")
        print(f"{'='*60}")
        seen = set()
        for addr in linked_addrs:
            if addr in seen or addr.lower() in [a.lower() for a in KNOWN.values()]:
                continue
            seen.add(addr)
            info = analyze_contract(w3, addr, f"discovered_{addr[:10]}")
            if info:
                contracts_info.append(info)
                # If it's ERC-20 and might be MICRO token
                if info.get("type") == "ERC-20":
                    bal = try_read_contract(w3, addr, ERC20_ABI, "balanceOf", wallet)
                    if bal is not None:
                        decimals = info.get("decimals", 18)
                        print(f"    Our balance: {bal/(10**decimals):,.6f} {info.get('symbol', '?')}")

    # Phase 5: Try to find factory via mint logs
    print(f"\n{'='*60}")
    print("PHASE 5: FACTORY DISCOVERY (via mint events)")
    print(f"{'='*60}")
    factory = find_factory_via_logs(w3, KNOWN["MORI_agent"])
    if factory:
        print(f"\n  Potential factory: {factory}")
        factory_info = analyze_contract(w3, factory, "FACTORY")
        if factory_info:
            # Scan factory storage for more addresses
            factory_links = scan_storage_slots(w3, factory, 20)
            for addr in factory_links:
                if addr.lower() not in [a.lower() for a in KNOWN.values()] and addr not in seen:
                    seen.add(addr)
                    finfo = analyze_contract(w3, addr, f"factory_linked_{addr[:10]}")
                    if finfo and finfo.get("type") == "ERC-20":
                        bal = try_read_contract(w3, addr, ERC20_ABI, "balanceOf", wallet)
                        if bal:
                            print(f"    Our balance: {bal/(10**finfo.get('decimals',18)):,.6f} {finfo.get('symbol','?')}")

    # Final summary
    print(f"\n{'='*60}")
    print("SUMMARY")
    print(f"{'='*60}")
    print(f"Wallet: {wallet}")
    print(f"ETH: {decode_eth(w3, w3.eth.get_balance(wallet)):.6f}")
    print(f"Contracts analyzed: {len([c for c in contracts_info if c])}")
    print(f"Linked addresses found: {len(linked_addrs)}")

    # Save results
    results = {
        "wallet": wallet,
        "eth_balance": decode_eth(w3, w3.eth.get_balance(wallet)),
        "contracts": [c for c in contracts_info if c],
        "linked_addresses": linked_addrs,
        "factory": factory,
    }
    with open("/tmp/microfun_discovery.json", "w") as f:
        json.dump(results, f, indent=2, default=str)
    print(f"\nResults saved to /tmp/microfun_discovery.json")


if __name__ == "__main__":
    main()
