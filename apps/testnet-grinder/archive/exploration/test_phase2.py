"""
Phase 2: Find $MICRO token and game factory on Base Sepolia.
Strategy: 
  - Scan recent blocks for contract creation
  - Look at transactions TO/FROM known agent contracts
  - Find the common factory that deploys all agents
"""
from web3 import Web3
import json

RPC_URL = "https://sepolia.base.org"
PRIVATE_KEY = "0xaed71bdaabded102fb1b83fd83c4be6d8711c761f053b462bce60dc31cf2fb48"

# Agent addresses are ERC-20 tokens (confirmed)
AGENTS = {
    "MORI": "0x893cb4b1845f2d8dfe5185fc140b19ae811e5272",
    "maho": "0x1492b848b9ff2718a3822427c104ff514af64dad",
    "Paranoid": "0x36ae4402c65aea72ad6e12beb76a637db500e7a9",
}

# Agent Wallet Reserves (EOAs)
WALLETS = {
    "MORI_wallet": "0x10bddd673252c45c38d1f874209ff8282db44351",
    "maho_wallet": "0x7cd56fae0457f217fe052fc06640e8da8ec9a404",
}

ERC20_ABI = json.loads('[{"constant":true,"inputs":[],"name":"name","outputs":[{"name":"","type":"string"}],"type":"function"},{"constant":true,"inputs":[],"name":"symbol","outputs":[{"name":"","type":"string"}],"type":"function"},{"constant":true,"inputs":[],"name":"decimals","outputs":[{"name":"","type":"uint8"}],"type":"function"},{"constant":true,"inputs":[],"name":"totalSupply","outputs":[{"name":"","type":"uint256"}],"type":"function"},{"constant":true,"inputs":[{"name":"account","type":"address"}],"name":"balanceOf","outputs":[{"name":"","type":"uint256"}],"type":"function"}]')


def main():
    w3 = Web3(Web3.HTTPProvider(RPC_URL))
    from eth_account import Account
    wallet = Account.from_key(PRIVATE_KEY).address
    current_block = w3.eth.block_number
    
    print(f"Wallet: {wallet}")
    print(f"Block: {current_block}")
    
    # Strategy 1: Look at recent transactions FROM our wallet
    # We have nonce=36, so we've sent 36 transactions
    print(f"\n{'='*60}")
    print("STRATEGY 1: Our recent transactions (by receipt)")
    print(f"{'='*60}")
    
    # Can't easily get past txs without indexer, but we can check
    # if any KNOWN agent tokens have our wallet in their Transfer events
    # within a recent block range
    
    # Strategy 2: Find Transfer events on MORI token in recent blocks
    print(f"\n{'='*60}")
    print("STRATEGY 2: Recent Transfer events on MORI token")
    print(f"{'='*60}")
    
    transfer_topic = w3.keccak(text="Transfer(address,address,uint256)").hex()
    mori = Web3.to_checksum_address(AGENTS["MORI"])
    
    # Scan last 2000 blocks (max range)
    from_block = current_block - 1999
    try:
        logs = w3.eth.get_logs({
            "address": mori,
            "topics": [transfer_topic],
            "fromBlock": from_block,
            "toBlock": "latest",
        })
        print(f"  Found {len(logs)} Transfer events in last 2000 blocks")
        
        # Analyze: find unique addresses involved
        senders = set()
        receivers = set()
        for log in logs[:50]:
            if len(log["topics"]) >= 3:
                sender = "0x" + log["topics"][1].hex()[26:]
                receiver = "0x" + log["topics"][2].hex()[26:]
                senders.add(sender)
                receivers.add(receiver)
        
        if senders or receivers:
            print(f"  Unique senders: {len(senders)}")
            print(f"  Unique receivers: {len(receivers)}")
            # The factory/game contract likely appears as sender (for minting/distribution)
            all_addrs = senders | receivers
            for addr in list(all_addrs)[:10]:
                addr_cs = Web3.to_checksum_address(addr)
                code = w3.eth.get_code(addr_cs)
                if len(code) > 2:
                    print(f"    CONTRACT: {addr} (code: {len(code)}b)")
    except Exception as e:
        print(f"  Error: {e}")
    
    # Strategy 3: Look at who created the MORI contract
    # Check the very first block range for MORI deployment
    print(f"\n{'='*60}")
    print("STRATEGY 3: Find MORI creation TX (scan earliest blocks)")  
    print(f"{'='*60}")
    
    # Alternative approach: look at internal transactions or just check 
    # several older block ranges
    # Let's try different ranges
    ranges_to_try = [
        (current_block - 50000, current_block - 48000),
        (current_block - 100000, current_block - 98000),
        (current_block - 200000, current_block - 198000),
        (current_block - 500000, current_block - 498000),
    ]
    
    for start, end in ranges_to_try:
        if start < 0:
            continue
        try:
            logs = w3.eth.get_logs({
                "address": mori,
                "topics": [transfer_topic],
                "fromBlock": start,
                "toBlock": end,
            })
            if logs:
                print(f"  Found events in range {start}-{end}: {len(logs)} logs")
                first = logs[0]
                tx = w3.eth.get_transaction(first["transactionHash"])
                print(f"    TX: {first['transactionHash'].hex()}")
                print(f"    From: {tx['from']}")
                print(f"    To: {tx['to']}")
                print(f"    Block: {first['blockNumber']}")
                
                # The "to" address in the TX that triggered the first Transfer
                # is likely the factory/game contract
                factory = tx["to"]
                if factory:
                    factory_cs = Web3.to_checksum_address(factory)
                    code = w3.eth.get_code(factory_cs)
                    print(f"    Factory code size: {len(code)}b")
                    
                    # Try to read ERC-20 from factory (maybe it's MICRO?)
                    try:
                        c = w3.eth.contract(address=factory_cs, abi=ERC20_ABI)
                        name = c.functions.name().call()
                        symbol = c.functions.symbol().call()
                        print(f"    Factory is token: {name} ({symbol})")
                        
                        # Check our balance
                        bal = c.functions.balanceOf(wallet).call()
                        decimals = c.functions.decimals().call()
                        print(f"    Our balance: {bal/(10**decimals):,.6f} {symbol}")
                    except:
                        print(f"    Factory is NOT an ERC-20 (probably game contract)")
                        
                        # Scan its storage
                        print(f"    Factory storage (first 20 slots):")
                        for i in range(20):
                            val = w3.eth.get_storage_at(factory_cs, i)
                            hex_val = val.hex()
                            if hex_val != "0x" + "00" * 32:
                                int_val = int(hex_val, 16)
                                if hex_val[:26] == "0x000000000000000000000000":
                                    potential = "0x" + hex_val[26:]
                                    print(f"      Slot {i}: ADDR → {potential}")
                                    # Check if this is MICRO
                                    try:
                                        pc = Web3.to_checksum_address(potential)
                                        tc = w3.eth.contract(address=pc, abi=ERC20_ABI)
                                        tn = tc.functions.name().call()
                                        ts = tc.functions.symbol().call()
                                        print(f"        → Token: {tn} ({ts})")
                                        tb = tc.functions.balanceOf(wallet).call()
                                        td = tc.functions.decimals().call()
                                        print(f"        → Our balance: {tb/(10**td):,.6f}")
                                    except:
                                        pass
                                elif int_val < 10**15:
                                    print(f"      Slot {i}: {int_val}")
                                else:
                                    print(f"      Slot {i}: {hex_val[:20]}...")
                break
        except Exception as e:
            pass
    
    # Strategy 4: Check our wallet's token holdings on known patterns
    # Maybe we already created an agent before
    print(f"\n{'='*60}")
    print("STRATEGY 4: Check if we own any agent (check nonce > 0)")
    print(f"{'='*60}")
    
    # Look at recent blocks for any Transfer TO our wallet
    try:
        # Pad our wallet address for topic filter
        wallet_padded = "0x" + "0" * 24 + wallet[2:].lower()
        logs = w3.eth.get_logs({
            "topics": [transfer_topic, None, wallet_padded],
            "fromBlock": current_block - 1999,
            "toBlock": "latest",
        })
        print(f"  Transfers TO us in last 2000 blocks: {len(logs)}")
        for log in logs[:10]:
            addr = log["address"]
            try:
                c = w3.eth.contract(address=Web3.to_checksum_address(addr), abi=ERC20_ABI)
                name = c.functions.name().call()
                symbol = c.functions.symbol().call()
                bal = c.functions.balanceOf(wallet).call()
                decimals = c.functions.decimals().call()
                print(f"    {name} ({symbol}) at {addr}: balance={bal/(10**decimals):,.6f}")
            except:
                print(f"    Unknown token at {addr}")
    except Exception as e:
        print(f"  Error: {e}")
    
    # Strategy 5: Try common token names
    print(f"\n{'='*60}")
    print("STRATEGY 5: Direct contract call attempts")
    print(f"{'='*60}")
    
    # Try to find MICRO by checking if the agent contracts reference it
    # The agent ERC-20 at 11713 bytes likely has a reference to the game/factory
    # Let's read more storage slots on MORI (up to 30)
    print("  Extended MORI storage scan (slots 0-30):")
    for i in range(30):
        val = w3.eth.get_storage_at(mori, i)
        hex_val = val.hex()
        if hex_val != "0x" + "00" * 32:
            int_val = int(hex_val, 16)
            if hex_val[:26] == "0x000000000000000000000000" and hex_val[26:] != "0" * 40:
                potential = "0x" + hex_val[26:]
                code = w3.eth.get_code(Web3.to_checksum_address(potential))
                label = f"(contract {len(code)}b)" if len(code) > 2 else "(EOA)"
                print(f"    Slot {i}: {potential} {label}")
                
                # Try as ERC-20
                if len(code) > 2:
                    try:
                        pc = Web3.to_checksum_address(potential)
                        tc = w3.eth.contract(address=pc, abi=ERC20_ABI)
                        tn = tc.functions.name().call()
                        ts = tc.functions.symbol().call()
                        td = tc.functions.decimals().call()
                        tbal = tc.functions.balanceOf(wallet).call()
                        print(f"           → {tn} ({ts}), our balance: {tbal/(10**td):,.6f}")
                    except:
                        print(f"           → Not ERC-20")
            elif int_val > 0 and int_val < 10**12:
                print(f"    Slot {i}: {int_val}")
    
    print("\nDone.")


if __name__ == "__main__":
    main()
