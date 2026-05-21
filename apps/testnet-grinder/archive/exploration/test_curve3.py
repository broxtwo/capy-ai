"""Check the actual curve contracts via isSaleBlocked mapping."""
from web3 import Web3
from eth_account import Account

w3 = Web3(Web3.HTTPProvider("https://sepolia.base.org"))
wallet = Account.from_key("0xaed71bdaabded102fb1b83fd83c4be6d8711c761f053b462bce60dc31cf2fb48").address

TL = "0xa1d74a3dc25512852f9b2e7102b8516bb470e0b1"
NFT = "0x5a5484080299b4e2eb7b503887c3201e94835a42"

def sc(addr, sig, extra=""):
    try:
        r = w3.eth.call({"to": Web3.to_checksum_address(addr), "data": "0x"+sig+extra})
        return r
    except:
        return None

# isSaleBlocked(uint256) = 0x8a77632a — actually returns contract addresses
agents = {
    139: "XROOT",
    16: "Paranoid", 
    20: "fatwiz",
    1: "Agent#1",
    5: "Agent#5",
    10: "Agent#10",
}

print("=== CHECKING CURVE CONTRACTS (from 0x8a77632a mapping) ===")
for nft_id, name in agents.items():
    nid = hex(nft_id)[2:].zfill(64)
    r = sc(TL, "8a77632a", nid)
    if not r:
        print(f"  #{nft_id} {name}: REVERT")
        continue
    
    addr = "0x" + r.hex()[24:64]
    addr_cs = Web3.to_checksum_address(addr)
    code = w3.eth.get_code(addr_cs)
    
    if len(code) <= 2:
        print(f"  #{nft_id} {name}: {addr} → EOA/empty")
        continue
    
    print(f"\n  #{nft_id} {name}: {addr} → {len(code)} bytes")
    
    # Try curveEnded, poolInitialized etc
    for sig, fn in [
        ("f058580b", "curveEnded"),
        ("b98ad255", "poolInitialized"),
        ("12bbaca9", "poolSeeded"),
        ("18160ddd", "totalSupply"),
        ("06fdde03", "name"),
        ("95d89b41", "symbol"),
        ("313ce567", "decimals"),
    ]:
        r2 = sc(addr, sig)
        if r2:
            h = r2.hex()
            iv = int(h[:64], 16)
            if iv < 10**10:
                print(f"    {fn}: {iv}")
            elif iv == 0x20 and len(h) >= 128:
                try:
                    l = int(h[64:128], 16)
                    s = bytes.fromhex(h[128:128+l*2]).decode()
                    print(f"    {fn}: {s}")
                except:
                    pass
            else:
                human = iv / 10**18
                if human > 1 and human < 10**15:
                    print(f"    {fn}: {human:,.2f}")

# Check if MORI is one of the known agents
print("\n=== KNOWN MORI ADDRESS CHECK ===")
MORI = "0x893cb4b1845f2d8dfe5185fc140b19ae811e5272"
# Which NFT ID is MORI?
# Check if MORI is the token returned by 0x8a77632a for some NFT ID
for nft_id in range(1, 30):
    nid = hex(nft_id)[2:].zfill(64)
    r = sc(TL, "8a77632a", nid)
    if r:
        addr = "0x" + r.hex()[24:64]
        if addr.lower() == MORI.lower():
            print(f"  MORI is NFT #{nft_id}")
            break

# Also check: MORI curveEnded?
print(f"\n  MORI curveEnded: {int(sc(MORI, 'f058580b').hex()[:64], 16) if sc(MORI, 'f058580b') else 'N/A'}")

# Check XROOT's curve contract
print(f"\n=== XROOT CURVE CONTRACT DEEP DIVE ===")
xroot_curve_r = sc(TL, "8a77632a", hex(139)[2:].zfill(64))
if xroot_curve_r:
    xc = "0x" + xroot_curve_r.hex()[24:64]
    print(f"  Address: {xc}")
    xc_code = w3.eth.get_code(Web3.to_checksum_address(xc))
    print(f"  Code: {len(xc_code)} bytes")
    
    if len(xc_code) > 2:
        # Try to read totalSupply and compare with target
        supply = sc(xc, "18160ddd")
        if supply:
            s = int(supply.hex()[:64], 16)
            print(f"  totalSupply: {s/1e18:,.2f}")
        
        # Read all storage slots
        print(f"  Storage slots:")
        for slot in range(15):
            val = w3.eth.get_storage_at(Web3.to_checksum_address(xc), slot)
            h = val.hex()
            if h != "0x" + "00"*32:
                iv = int(h, 16)
                if h[2:26] == "0"*24 and iv > 10**15:
                    print(f"    [{slot}] addr: 0x{h[26:]}")
                elif iv < 10**10:
                    print(f"    [{slot}] {iv}")
                else:
                    print(f"    [{slot}] {h[:30]}...")

print("\nDone.")
