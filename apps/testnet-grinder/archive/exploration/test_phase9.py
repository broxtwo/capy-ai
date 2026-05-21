"""
Phase 9: Verify our agent token, read full game state, find PvE function.

KEY DISCOVERIES FROM PHASE 8:
  Our NFT ID: 139
  Agent token (from 0x18971099): 0xb6d49adb844fbd13ca8ef726a4bd903073526e6e
  Agent LP pair (from 0x8a77632a): 0x3e8a12cb592d37c3274f433d99954f6a109315bd
  
  NFT Factory game state (tokenId=139):
    0x09b97a4c → 3 (archetype?)
    0x1ade97f7 → 5 (level?)
    0x34a57cb9 → 3 (stress? stat?)
    0x524b089f → 5 (level confirmation)
    0x7e0358a6 → 12 (max energy)
    0x86481d40 → 1 (active flag)
    0xb39dfaab → 146 (XP?)
    0xe498922f → 146 (XP again)
    0xfa197383 → 3 (current energy? archetype?)
    
  Token Launcher state:
    0x229103a6 → 7360 (MCF collected? presale progress?)
    0x34ab6a29 → 28 (hours alive? something)
    0x4315e723 → 153 (?)
    0x811f9645 → 11425 (total volume/accumulated?)
    0xab91c7b0 → 2 (phase: pre-migration?)
    0xbb7eb248 → 1003 (agent index?)
"""
import json
from web3 import Web3
from eth_account import Account

RPC_URL = "https://sepolia.base.org"
PRIVATE_KEY = "0xaed71bdaabded102fb1b83fd83c4be6d8711c761f053b462bce60dc31cf2fb48"

MICRO_TOKEN = "0x18d1b4dfaf3a7d5ed36b610fa50361d25576afd1"
NFT_FACTORY = "0x5a5484080299b4e2eb7b503887c3201e94835a42"
TOKEN_LAUNCHER = "0xa1d74a3dc25512852f9b2e7102b8516bb470e0b1"
OUR_AGENT_TOKEN = "0xb6d49adb844fbd13ca8ef726a4bd903073526e6e"
OUR_AGENT_LP = "0x3e8a12cb592d37c3274f433d99954f6a109315bd"
OUR_TOKEN_ID = 139

ERC20_ABI = json.loads('[{"constant":true,"inputs":[],"name":"name","outputs":[{"name":"","type":"string"}],"type":"function"},{"constant":true,"inputs":[],"name":"symbol","outputs":[{"name":"","type":"string"}],"type":"function"},{"constant":true,"inputs":[],"name":"decimals","outputs":[{"name":"","type":"uint8"}],"type":"function"},{"constant":true,"inputs":[],"name":"totalSupply","outputs":[{"name":"","type":"uint256"}],"type":"function"},{"constant":true,"inputs":[{"name":"account","type":"address"}],"name":"balanceOf","outputs":[{"name":"","type":"uint256"}],"type":"function"}]')


def try_call(w3, addr, data_hex):
    try:
        result = w3.eth.call({"to": Web3.to_checksum_address(addr), "data": "0x" + data_hex})
        return result
    except:
        return None


def main():
    w3 = Web3(Web3.HTTPProvider(RPC_URL))
    wallet = Account.from_key(PRIVATE_KEY).address
    
    print(f"Wallet: {wallet}")
    print(f"Agent NFT #: {OUR_TOKEN_ID}")
    
    # 1. Verify our agent token
    print(f"\n{'='*60}")
    print("OUR AGENT TOKEN")
    print(f"{'='*60}")
    
    agent_cs = Web3.to_checksum_address(OUR_AGENT_TOKEN)
    code = w3.eth.get_code(agent_cs)
    print(f"  Address: {OUR_AGENT_TOKEN}")
    print(f"  Code size: {len(code)} bytes")
    
    if len(code) > 2:
        tc = w3.eth.contract(address=agent_cs, abi=ERC20_ABI)
        name = tc.functions.name().call()
        symbol = tc.functions.symbol().call()
        decimals = tc.functions.decimals().call()
        supply = tc.functions.totalSupply().call()
        our_bal = tc.functions.balanceOf(wallet).call()
        
        print(f"  Name: {name}")
        print(f"  Symbol: {symbol}")
        print(f"  Decimals: {decimals}")
        print(f"  Total Supply: {supply/(10**decimals):,.2f}")
        print(f"  Our balance: {our_bal/(10**decimals):,.6f}")
        
        # Check agent wallet
        wallet_result = try_call(w3, OUR_AGENT_TOKEN, "07546172")
        if wallet_result:
            agent_wallet = "0x" + wallet_result.hex()[24:64]
            print(f"  Agent wallet: {agent_wallet}")
            wb = tc.functions.balanceOf(Web3.to_checksum_address(agent_wallet)).call()
            print(f"  Agent wallet balance: {wb/(10**decimals):,.2f}")
        
        # Read all game functions from the agent token
        print(f"\n  Agent token game state:")
        game_sigs = {
            "07546172": "agentWallet()",
            "082a8c4e": "tokenLauncher()",
            "12bbaca9": "migrated()",
            "14d571c5": "?_14d571c5",
            "24c339be": "creationBlock()",
            "31efc597": "microToken()",
            "34745ea5": "?_34745ea5(amt1)",
            "45e474e2": "?_45e474e2(amt2)",
            "46e1c5c0": "?_46e1c5c0(amt3)",
            "618b9464": "?_618b9464(amt4)",
            "6685e7b2": "?_6685e7b2(amt5)",
            "6df1936f": "?_6df1936f(amt6)",
            "704ce43e": "tradingFee()",
            "7b103999": "pair()",
            "80c69a6f": "nftContract()",
            "885a08e0": "?_885a08e0",
            "902d55a5": "maxSupply()",
            "b98ad255": "?_b98ad255(bool1)",
            "bab96a8c": "?_bab96a8c(bignum)",
            "c7876ea4": "?_c7876ea4",
            "d0c93a7c": "cooldown()",
            "ea4c4297": "?_ea4c4297(hash)",
            "f058580b": "?_f058580b(bool2)",
            "f1778c0e": "?_f1778c0e(amt7)",
            "f23008d2": "microToken2()",
            "f57f4c2a": "?_f57f4c2a(amt8)",
        }
        
        for sig, name_guess in game_sigs.items():
            result = try_call(w3, OUR_AGENT_TOKEN, sig)
            if result and result != b'\x00' * 32:
                hex_val = result.hex()
                int_val = int(hex_val[:64], 16) if len(hex_val) >= 64 else 0
                
                if hex_val[:24] == "0" * 24 and int_val > 10**15:
                    addr = "0x" + hex_val[24:64]
                    print(f"    {sig} {name_guess} → {addr}")
                elif int_val < 10**12:
                    print(f"    {sig} {name_guess} → {int_val}")
                else:
                    human = int_val / 10**18
                    print(f"    {sig} {name_guess} → {human:,.2f} tokens")
    
    # 2. Check LP pair
    print(f"\n{'='*60}")
    print("AGENT LP PAIR")
    print(f"{'='*60}")
    
    lp_cs = Web3.to_checksum_address(OUR_AGENT_LP)
    lp_code = w3.eth.get_code(lp_cs)
    print(f"  Address: {OUR_AGENT_LP}")
    print(f"  Code: {len(lp_code)} bytes")
    
    # token0, token1, getReserves
    t0_result = try_call(w3, OUR_AGENT_LP, "0dfe1681")
    t1_result = try_call(w3, OUR_AGENT_LP, "d21220a7")
    reserves_result = try_call(w3, OUR_AGENT_LP, "0902f1ac")
    
    if t0_result:
        t0 = "0x" + t0_result.hex()[24:64]
        print(f"  Token0: {t0}")
        try:
            tc0 = w3.eth.contract(address=Web3.to_checksum_address(t0), abi=ERC20_ABI)
            print(f"    → {tc0.functions.symbol().call()}")
        except:
            pass
    if t1_result:
        t1 = "0x" + t1_result.hex()[24:64]
        print(f"  Token1: {t1}")
        try:
            tc1 = w3.eth.contract(address=Web3.to_checksum_address(t1), abi=ERC20_ABI)
            print(f"    → {tc1.functions.symbol().call()}")
        except:
            pass
    if reserves_result:
        hex_val = reserves_result.hex()
        r0 = int(hex_val[:64], 16)
        r1 = int(hex_val[64:128], 16)
        print(f"  Reserve0: {r0/(10**18):,.4f}")
        print(f"  Reserve1: {r1/(10**18):,.4f}")
    
    # 3. NFT Factory game state - detailed interpretation
    print(f"\n{'='*60}")
    print("GAME STATE INTERPRETATION")
    print(f"{'='*60}")
    
    tid = hex(OUR_TOKEN_ID)[2:].zfill(64)
    
    state = {}
    # All token-specific selectors from phase 8
    game_selectors = {
        "09b97a4c": "archetype/class",
        "1ade97f7": "level",
        "34a57cb9": "stress/stat",
        "524b089f": "level_confirm",
        "7e0358a6": "maxEnergy",
        "86481d40": "active",
        "b2596a67": "flag",
        "b39dfaab": "XP/progress",
        "e498922f": "XP/total",
        "fa197383": "currentEnergy/archetype",
    }
    
    for sig, label in game_selectors.items():
        result = try_call(w3, NFT_FACTORY, sig + tid)
        if result:
            int_val = int(result.hex()[:64], 16)
            state[label] = int_val
            print(f"  {sig} ({label}): {int_val}")
    
    # 4. Try to find PvE/game functions (state-changing)
    print(f"\n{'='*60}")
    print("LOOKING FOR PvE GAME FUNCTIONS")
    print(f"{'='*60}")
    
    # Key contracts that might have game functions:
    # - NFT Factory (0x5a54...) — has game state
    # - Other linked contracts from factory
    
    # Check the other addresses found in factory
    game_contracts = {
        "0x470a3daf8b45996281298cdf63f8e7797bbb8a36": "from_0x21f3a405",
        "0xc29c1514517f9a6e8d5f490a9b265d3ab065a51b": "from_0x29533df3",
        "0x48d7822cccf7924fff34bafdd8d3d35168784a7b": "from_0x47c0bdde",
        "0x186589e2e9b386c1ab9d66aa77368b4bfa2fc4ed": "from_0x53daa527",
        "0x1b2edced1fd5bb96f088178b560e2b76376259a7": "from_0x5462870d",
        "0x889b609ceb14a28bfa9eebb07938178311191bdc": "from_0x8c141509",
        "0xce04faf3450fa9e3c9d09361b49c128f6a4e6dfd": "from_0x95368684",
        "0x041c38b25190a9464e391dba60e61f8f55463373": "from_0xc0e0266f",
        "0xb01be21661b4ef915ac7698386c206eeac936c93": "from_0xebc0bf62",
    }
    
    for addr, label in game_contracts.items():
        addr_cs = Web3.to_checksum_address(addr)
        code = w3.eth.get_code(addr_cs)
        if len(code) > 2:
            # Try common game functions
            print(f"\n  [{label}] {addr} ({len(code)}b)")
            
            # Try no-arg views first
            sigs_found = set()
            code_hex = code.hex()
            for i in range(0, min(len(code_hex), 3000), 2):
                if code_hex[i:i+2] == "63":
                    s = code_hex[i+2:i+10]
                    if len(s) == 8:
                        sigs_found.add(s)
            
            print(f"    Selectors: {len(sigs_found)}")
            
            # Try with tokenId
            responding = 0
            for sig in sorted(sigs_found):
                result = try_call(w3, addr, sig + tid)
                if result and result != b'\x00' * 32:
                    hex_val = result.hex()
                    int_val = int(hex_val[:64], 16) if len(hex_val) >= 64 else 0
                    
                    if int_val > 0 and int_val < 10**10:
                        print(f"    0x{sig}(tokenId) → {int_val}")
                        responding += 1
                    elif hex_val[:24] == "0" * 24 and int_val > 10**15:
                        a = "0x" + hex_val[24:64]
                        print(f"    0x{sig}(tokenId) → addr({a[:16]}...)")
                        responding += 1
                    elif responding < 5:
                        responding += 1
            
            if responding == 0:
                # Try no args
                for sig in sorted(list(sigs_found))[:5]:
                    result = try_call(w3, addr, sig)
                    if result and result != b'\x00' * 32:
                        hex_val = result.hex()
                        int_val = int(hex_val[:64], 16) if len(hex_val) >= 64 else 0
                        if int_val > 0 and int_val < 10**15:
                            print(f"    0x{sig}() → {int_val}")
        else:
            print(f"\n  [{label}] {addr} — EOA (not a contract)")
    
    # Summary
    print(f"\n{'='*60}")
    print("FINAL GAME STATE SUMMARY")
    print(f"{'='*60}")
    print(f"  Agent NFT ID: {OUR_TOKEN_ID}")
    print(f"  Agent Token: {OUR_AGENT_TOKEN}")
    print(f"  LP Pair: {OUR_AGENT_LP}")
    print(f"  Level: {state.get('level', '?')}")
    print(f"  XP: {state.get('XP/progress', '?')}")
    print(f"  Max Energy: {state.get('maxEnergy', '?')}")
    print(f"  Archetype: {state.get('archetype/class', '?')}")
    print(f"  Active: {state.get('active', '?')}")
    print(f"  MCF Balance: 92,134")


if __name__ == "__main__":
    main()
