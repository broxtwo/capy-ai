"""
Phase 7: Check agent ownership and probe factory mint function.

CONFIRMED ADDRESSES:
  $MICRO (MCF):    0x18d1b4dfaf3a7d5ed36b610fa50361d25576afd1
  NFT Factory:     0x5a5484080299b4e2eb7b503887c3201e94835a42
  Token Launcher:  0xa1d74a3dc25512852f9b2e7102b8516bb470e0b1
  DEX Factory:     0x240359025183742f282dc8cbeb7b94cadcebc5b3
"""
import json
from web3 import Web3
from eth_account import Account

RPC_URL = "https://sepolia.base.org"
PRIVATE_KEY = "0xaed71bdaabded102fb1b83fd83c4be6d8711c761f053b462bce60dc31cf2fb48"

MICRO_TOKEN = "0x18d1b4dfaf3a7d5ed36b610fa50361d25576afd1"
NFT_FACTORY = "0x5a5484080299b4e2eb7b503887c3201e94835a42"
TOKEN_LAUNCHER = "0xa1d74a3dc25512852f9b2e7102b8516bb470e0b1"
DEX_FACTORY = "0x240359025183742f282dc8cbeb7b94cadcebc5b3"

ERC20_ABI = json.loads('[{"constant":true,"inputs":[],"name":"name","outputs":[{"name":"","type":"string"}],"type":"function"},{"constant":true,"inputs":[],"name":"symbol","outputs":[{"name":"","type":"string"}],"type":"function"},{"constant":true,"inputs":[],"name":"decimals","outputs":[{"name":"","type":"uint8"}],"type":"function"},{"constant":true,"inputs":[],"name":"totalSupply","outputs":[{"name":"","type":"uint256"}],"type":"function"},{"constant":true,"inputs":[{"name":"account","type":"address"}],"name":"balanceOf","outputs":[{"name":"","type":"uint256"}],"type":"function"},{"constant":true,"inputs":[{"name":"owner","type":"address"},{"name":"spender","type":"address"}],"name":"allowance","outputs":[{"name":"","type":"uint256"}],"type":"function"}]')

ERC721_ABI = json.loads('[{"constant":true,"inputs":[{"name":"owner","type":"address"}],"name":"balanceOf","outputs":[{"name":"","type":"uint256"}],"type":"function"},{"constant":true,"inputs":[{"name":"tokenId","type":"uint256"}],"name":"ownerOf","outputs":[{"name":"","type":"address"}],"type":"function"},{"constant":true,"inputs":[],"name":"name","outputs":[{"name":"","type":"string"}],"type":"function"},{"constant":true,"inputs":[],"name":"symbol","outputs":[{"name":"","type":"string"}],"type":"function"},{"constant":true,"inputs":[],"name":"totalSupply","outputs":[{"name":"","type":"uint256"}],"type":"function"},{"constant":true,"inputs":[{"name":"tokenId","type":"uint256"}],"name":"tokenURI","outputs":[{"name":"","type":"string"}],"type":"function"},{"constant":true,"inputs":[{"name":"owner","type":"address"},{"name":"index","type":"uint256"}],"name":"tokenOfOwnerByIndex","outputs":[{"name":"","type":"uint256"}],"type":"function"}]')


def try_call(w3, addr, sig_hex, extra_data=""):
    try:
        result = w3.eth.call({"to": Web3.to_checksum_address(addr), "data": "0x" + sig_hex + extra_data})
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
    
    # 1. Check our MCF balance
    print(f"\n{'='*60}")
    print("OUR $MICRO (MCF) BALANCE")
    print(f"{'='*60}")
    
    mcf = w3.eth.contract(address=Web3.to_checksum_address(MICRO_TOKEN), abi=ERC20_ABI)
    bal = mcf.functions.balanceOf(wallet).call()
    decimals = mcf.functions.decimals().call()
    print(f"  Balance: {bal / (10**decimals):,.4f} MCF")
    
    # 2. Check if we own any NFTs
    print(f"\n{'='*60}")
    print("NFT OWNERSHIP CHECK")
    print(f"{'='*60}")
    
    nft_cs = Web3.to_checksum_address(NFT_FACTORY)
    
    # Try standard ERC-721 balanceOf
    try:
        nft = w3.eth.contract(address=nft_cs, abi=ERC721_ABI)
        nft_name = nft.functions.name().call()
        nft_symbol = nft.functions.symbol().call()
        nft_supply = nft.functions.totalSupply().call()
        our_nft_bal = nft.functions.balanceOf(wallet).call()
        print(f"  NFT: {nft_name} ({nft_symbol})")
        print(f"  Total supply: {nft_supply}")
        print(f"  OUR NFT balance: {our_nft_bal}")
        
        if our_nft_bal > 0:
            print(f"  *** WE OWN {our_nft_bal} AGENT(S)! ***")
            # Try to get token ID
            try:
                token_id = nft.functions.tokenOfOwnerByIndex(wallet, 0).call()
                print(f"  Token ID: {token_id}")
                token_uri = nft.functions.tokenURI(token_id).call()
                print(f"  Token URI: {token_uri}")
            except Exception as e:
                print(f"  tokenOfOwnerByIndex error: {e}")
    except Exception as e:
        print(f"  ERC-721 error: {e}")
    
    # 3. Probe NFT Factory function selectors
    print(f"\n{'='*60}")
    print("NFT FACTORY: FUNCTION DISCOVERY")
    print(f"{'='*60}")
    
    # Extract selectors from factory bytecode
    code = w3.eth.get_code(nft_cs)
    code_hex = code.hex()
    
    factory_sigs = set()
    for i in range(0, min(len(code_hex), 4000), 2):
        if code_hex[i:i+2] == "63":
            sig = code_hex[i+2:i+10]
            if len(sig) == 8:
                factory_sigs.add(sig)
    
    print(f"  Found {len(factory_sigs)} PUSH4 selectors")
    
    # Try calling each as no-arg view
    print("  Responding to no-arg calls:")
    for sig in sorted(factory_sigs):
        result = try_call(w3, NFT_FACTORY, sig)
        if result:
            hex_val = result.hex()
            int_val = int(hex_val[:64], 16) if len(hex_val) >= 64 else int(hex_val, 16)
            
            # Interpret
            if hex_val[:24] == "0" * 24 and int_val > 10**15:
                addr = "0x" + hex_val[24:64]
                print(f"    0x{sig} → addr({addr})")
            elif int_val < 10**10:
                print(f"    0x{sig} → {int_val}")
            elif int_val == 0x20:
                # String offset
                if len(hex_val) >= 128:
                    str_len = int(hex_val[64:128], 16)
                    if 0 < str_len < 200:
                        try:
                            s = bytes.fromhex(hex_val[128:128+str_len*2]).decode('utf-8', errors='ignore')
                            print(f"    0x{sig} → str(\"{s}\")")
                        except:
                            print(f"    0x{sig} → str_offset")
                else:
                    print(f"    0x{sig} → str_offset")
    
    # 4. Try calling factory with our wallet as arg
    print(f"\n  Factory calls with our wallet:")
    wallet_padded = wallet[2:].lower().zfill(64)
    
    for sig in sorted(factory_sigs):
        result = try_call(w3, NFT_FACTORY, sig, wallet_padded)
        if result:
            hex_val = result.hex()
            int_val = int(hex_val[:64], 16) if len(hex_val) >= 64 else int(hex_val, 16)
            
            if hex_val[:24] == "0" * 24 and int_val > 10**15:
                addr = "0x" + hex_val[24:64]
                print(f"    0x{sig}(wallet) → addr({addr})")
            elif int_val < 10**10 and int_val > 0:
                print(f"    0x{sig}(wallet) → {int_val}")
    
    # 5. Check MCF allowance to factory
    print(f"\n{'='*60}")
    print("MCF ALLOWANCES")
    print(f"{'='*60}")
    
    for label, spender in [("NFT Factory", NFT_FACTORY), ("Token Launcher", TOKEN_LAUNCHER)]:
        allowance = mcf.functions.allowance(wallet, Web3.to_checksum_address(spender)).call()
        print(f"  {label}: {allowance / (10**decimals):,.4f} MCF")
    
    # 6. Probe Token Launcher
    print(f"\n{'='*60}")
    print("TOKEN LAUNCHER: FUNCTION DISCOVERY")
    print(f"{'='*60}")
    
    tl_code = w3.eth.get_code(Web3.to_checksum_address(TOKEN_LAUNCHER))
    tl_hex = tl_code.hex()
    
    tl_sigs = set()
    for i in range(0, min(len(tl_hex), 4000), 2):
        if tl_hex[i:i+2] == "63":
            sig = tl_hex[i+2:i+10]
            if len(sig) == 8:
                tl_sigs.add(sig)
    
    print(f"  Found {len(tl_sigs)} PUSH4 selectors")
    
    print("  Responding to no-arg calls:")
    for sig in sorted(tl_sigs):
        result = try_call(w3, TOKEN_LAUNCHER, sig)
        if result:
            hex_val = result.hex()
            int_val = int(hex_val[:64], 16) if len(hex_val) >= 64 else int(hex_val, 16)
            
            if hex_val[:24] == "0" * 24 and int_val > 10**15:
                addr = "0x" + hex_val[24:64]
                # Try to identify
                try:
                    tc = w3.eth.contract(address=Web3.to_checksum_address(addr), abi=ERC20_ABI)
                    tn = tc.functions.symbol().call()
                    print(f"    0x{sig} → addr({addr}) [{tn}]")
                except:
                    code2 = w3.eth.get_code(Web3.to_checksum_address(addr))
                    lbl = f"contract({len(code2)}b)" if len(code2) > 2 else "EOA"
                    print(f"    0x{sig} → addr({addr}) [{lbl}]")
            elif int_val < 10**12 and int_val > 0:
                print(f"    0x{sig} → {int_val}")
    
    # Summary
    print(f"\n{'='*60}")
    print("SUMMARY")
    print(f"{'='*60}")
    print(f"  Wallet: {wallet}")
    print(f"  ETH: {Web3.from_wei(w3.eth.get_balance(wallet), 'ether'):.6f}")
    print(f"  MCF: {bal / (10**decimals):,.4f}")
    print(f"  Can mint: {'YES (92K > 6.6K needed)' if bal / (10**decimals) > 6666 else 'NO'}")
    print(f"  Contracts:")
    print(f"    $MICRO (MCF): {MICRO_TOKEN}")
    print(f"    NFT Factory:  {NFT_FACTORY}")
    print(f"    Token Launch:  {TOKEN_LAUNCHER}")
    print(f"    DEX Factory:  {DEX_FACTORY}")


if __name__ == "__main__":
    main()
