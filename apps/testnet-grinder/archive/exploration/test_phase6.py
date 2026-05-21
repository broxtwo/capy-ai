"""
Phase 6: Analyze discovered addresses from agent contract storage.
Key addresses found:
  0x07546172 → 0x10bddd... (MORI wallet reserve EOA)
  0x082a8c4e → 0xa1d74a3dc25512852f9b2e7102b8516bb470e0b1
  0x31efc597 → 0x18d1b4dfaf3a7d5ed36b610fa50361d25576afd1
  0x7b103999 → 0xf7a65a5e40d501837f4e434357fe7ba0df6fc2b1
  0x80c69a6f → 0x5a5484080299b4e2eb7b503887c3201e94835a42
  
  Numbers:
  0x704ce43e → 3000 (30% in bps?)
  0xd0c93a7c → 60 (seconds?)
  0x24c339be → 41,680,422 (block number?)
"""
import json
from web3 import Web3
from eth_account import Account

RPC_URL = "https://sepolia.base.org"
PRIVATE_KEY = "0xaed71bdaabded102fb1b83fd83c4be6d8711c761f053b462bce60dc31cf2fb48"

MORI_AGENT = "0x893cb4b1845f2d8dfe5185fc140b19ae811e5272"

# Discovered addresses to analyze
DISCOVERED = {
    "from_0x082a8c4e": "0xa1d74a3dc25512852f9b2e7102b8516bb470e0b1",
    "from_0x31efc597": "0x18d1b4dfaf3a7d5ed36b610fa50361d25576afd1",
    "from_0x7b103999": "0xf7a65a5e40d501837f4e434357fe7ba0df6fc2b1",
    "from_0x80c69a6f": "0x5a5484080299b4e2eb7b503887c3201e94835a42",
    "from_0xf23008d2": "0x18d1b4dfaf3a7d5ed36b610fa50361d25576afd1",  # same as 31efc597
}

ERC20_ABI = json.loads('[{"constant":true,"inputs":[],"name":"name","outputs":[{"name":"","type":"string"}],"type":"function"},{"constant":true,"inputs":[],"name":"symbol","outputs":[{"name":"","type":"string"}],"type":"function"},{"constant":true,"inputs":[],"name":"decimals","outputs":[{"name":"","type":"uint8"}],"type":"function"},{"constant":true,"inputs":[],"name":"totalSupply","outputs":[{"name":"","type":"uint256"}],"type":"function"},{"constant":true,"inputs":[{"name":"account","type":"address"}],"name":"balanceOf","outputs":[{"name":"","type":"uint256"}],"type":"function"}]')


def try_call(w3, addr, sig_hex):
    try:
        result = w3.eth.call({"to": Web3.to_checksum_address(addr), "data": "0x" + sig_hex})
        if result and result != b'\x00' * 32:
            return result
    except:
        pass
    return None


def main():
    w3 = Web3(Web3.HTTPProvider(RPC_URL))
    wallet = Account.from_key(PRIVATE_KEY).address
    
    print(f"Wallet: {wallet}")
    print(f"Block: {w3.eth.block_number}")
    
    # Analyze each discovered address
    print(f"\n{'='*60}")
    print("ANALYZING DISCOVERED ADDRESSES")
    print(f"{'='*60}")
    
    unique_addrs = list(set(DISCOVERED.values()))
    
    for addr in unique_addrs:
        addr_cs = Web3.to_checksum_address(addr)
        code = w3.eth.get_code(addr_cs)
        eth_bal = w3.eth.get_balance(addr_cs)
        
        print(f"\n  [{addr}]")
        print(f"    Code size: {len(code)} bytes")
        print(f"    ETH balance: {Web3.from_wei(eth_bal, 'ether'):.6f}")
        
        if len(code) <= 2:
            print(f"    TYPE: EOA")
            continue
        
        # Try ERC-20
        try:
            c = w3.eth.contract(address=addr_cs, abi=ERC20_ABI)
            name = c.functions.name().call()
            symbol = c.functions.symbol().call()
            decimals = c.functions.decimals().call()
            supply = c.functions.totalSupply().call()
            our_bal = c.functions.balanceOf(wallet).call()
            mori_bal = c.functions.balanceOf(Web3.to_checksum_address(MORI_AGENT)).call()
            
            print(f"    TYPE: ERC-20 TOKEN")
            print(f"    Name: {name}")
            print(f"    Symbol: {symbol}")
            print(f"    Decimals: {decimals}")
            print(f"    Total Supply: {supply / (10**decimals):,.2f}")
            print(f"    OUR balance: {our_bal / (10**decimals):,.6f}")
            print(f"    MORI balance: {mori_bal / (10**decimals):,.6f}")
            
            # Check MORI wallet reserve balance too
            mori_wallet = "0x10bddd673252c45c38d1f874209ff8282db44351"
            mw_bal = c.functions.balanceOf(Web3.to_checksum_address(mori_wallet)).call()
            print(f"    MORI_wallet balance: {mw_bal / (10**decimals):,.6f}")
            
            if symbol == "MICRO" or "micro" in name.lower():
                print(f"    *** THIS IS $MICRO TOKEN! ***")
            
            continue
        except Exception as e:
            pass
        
        # Try as Uniswap V2 Pair
        uniswap_sigs = {
            "0dfe1681": "token0()",
            "d21220a7": "token1()",
            "0902f1ac": "getReserves()",
            "c45a0155": "factory()",
        }
        
        is_pair = False
        for sig, name in uniswap_sigs.items():
            result = try_call(w3, addr, sig)
            if result:
                hex_val = result.hex()
                if "0dfe1681" == sig or "d21220a7" == sig:
                    token_addr = "0x" + hex_val[24:64]
                    print(f"    {name} → {token_addr}")
                    is_pair = True
                    # Try to read token name
                    try:
                        tc = w3.eth.contract(address=Web3.to_checksum_address(token_addr), abi=ERC20_ABI)
                        tn = tc.functions.symbol().call()
                        print(f"      → {tn}")
                    except:
                        pass
                elif "0902f1ac" == sig:
                    # getReserves returns (uint112, uint112, uint32)
                    r0 = int(hex_val[:64], 16)
                    r1 = int(hex_val[64:128], 16)
                    print(f"    {name} → reserve0={r0}, reserve1={r1}")
                    is_pair = True
                elif "c45a0155" == sig:
                    factory_addr = "0x" + hex_val[24:64]
                    print(f"    {name} → {factory_addr}")
                    is_pair = True
        
        if is_pair:
            print(f"    TYPE: DEX PAIR (Uniswap V2 style)")
            continue
        
        # Try common factory/router patterns
        factory_sigs = {
            "8da5cb5b": "owner()",
            "c45a0155": "factory()",
            "ad5c4648": "WETH()",
            "1694505e": "allPairsLength()",
            "e6a43905": "getPair(address,address)",
        }
        
        for sig, name in factory_sigs.items():
            result = try_call(w3, addr, sig)
            if result:
                hex_val = result.hex()
                int_val = int(hex_val, 16)
                if hex_val[:24] == "0" * 24 and int_val > 10**15:
                    addr_found = "0x" + hex_val[24:64]
                    print(f"    {name} → {addr_found}")
                elif int_val < 10**10:
                    print(f"    {name} → {int_val}")
        
        # Scan storage
        print(f"    Storage (first 10 slots):")
        for i in range(10):
            val = w3.eth.get_storage_at(addr_cs, i)
            hex_val = val.hex()
            if hex_val != "0x" + "00" * 32:
                int_val = int(hex_val, 16)
                if hex_val[:26] == "0x000000000000000000000000" and hex_val[26:] != "0" * 40:
                    potential = "0x" + hex_val[26:]
                    print(f"      Slot {i}: ADDR → {potential}")
                elif int_val > 0 and int_val < 10**18:
                    print(f"      Slot {i}: {int_val}")
                else:
                    print(f"      Slot {i}: {hex_val[:30]}...")
        
        # Try some game-specific patterns
        game_sigs = {
            "e21f37ce": "getAgent(address)",  # guess
            "5aa6e675": "router()",
            "38d52e0f": "baseToken()",
            "fc0c546a": "token()",
            "0e89341c": "uri(uint256)",
            "a6f2ae3a": "buy(uint256)",
        }
        for sig, name in game_sigs.items():
            result = try_call(w3, addr, sig)
            if result and result != b'\x00' * 32:
                hex_val = result.hex()
                print(f"    {name} → {hex_val[:40]}...")
    
    # Now verify numbers from MORI contract
    print(f"\n{'='*60}")
    print("INTERPRETING MORI NUMERIC VALUES")
    print(f"{'='*60}")
    
    mori_cs = Web3.to_checksum_address(MORI_AGENT)
    
    # 0x704ce43e → 3000 — likely tradingFee in basis points (30%)
    # 0xd0c93a7c → 60 — likely some time parameter
    # 0x24c339be → 41,680,422 — likely block number of creation
    # 0x12bbaca9 → 1 — likely tradingEnabled or migrated flag
    # 0xb98ad255 → 1 — another boolean flag
    
    selectors_meaning = {
        "0x704ce43e": ("3000", "Likely: tradingFee (30% = 3000 bps)"),
        "0xd0c93a7c": ("60", "Likely: cooldown period (60 seconds)"),
        "0x24c339be": ("41680422", "Likely: creation block or deploy timestamp"),
        "0x12bbaca9": ("1", "Likely: migrated/tradingEnabled flag (true)"),
        "0xb98ad255": ("1", "Likely: another boolean flag (true)"),
        "0xf058580b": ("1", "Likely: another boolean flag (true)"),
    }
    
    print("  Interpretations:")
    for sig, (val, meaning) in selectors_meaning.items():
        print(f"    {sig} = {val} → {meaning}")
    
    # Large number interpretations (with 18 decimals)
    print("\n  Token amounts (assuming 18 decimals):")
    large_vals = {
        "0x34745ea5": int("5c1d65b2473949e00000", 16),
        "0x45e474e2": int("5c1d65b2473949e00000", 16),
        "0x618b9464": int("3c59e1867548d8200000", 16),
        "0x6685e7b2": int("5c1d65b2473949e00000", 16),
        "0xf1778c0e": int("5c1d65b2473949e00000", 16),
        "0xf57f4c2a": int("3c59e1867548d8200000", 16),
        "0x46e1c5c0": int("511ac1bb25011d66efc1", 16),
        "0x6df1936f": int("511ac1bb25011d66efc1", 16),
        "0x902d55a5": int("d3c21bcecceda1000000", 16),  # This is totalSupply
        "0xbab96a8c": int("3eab42c667f3f4be9a180", 16),
    }
    
    for sig, val in large_vals.items():
        human = val / 10**18
        print(f"    {sig} = {human:,.2f} tokens")
    
    # Check block 41680422 (potential creation block)
    print(f"\n{'='*60}")
    print("CHECKING CREATION BLOCK (41680422)")
    print(f"{'='*60}")
    try:
        block = w3.eth.get_block(41680422)
        print(f"  Timestamp: {block['timestamp']}")
        import datetime
        dt = datetime.datetime.fromtimestamp(block['timestamp'])
        print(f"  Date: {dt}")
        print(f"  TX count: {len(block['transactions'])}")
    except Exception as e:
        print(f"  Error: {e}")

    print("\nDone.")


if __name__ == "__main__":
    main()
