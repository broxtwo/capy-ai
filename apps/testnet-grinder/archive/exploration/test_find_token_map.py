"""Find the NFT→Token mapping by checking MORI's NFT ID."""
from web3 import Web3

w3 = Web3(Web3.HTTPProvider("https://sepolia.base.org"))

TL = "0xa1d74a3dc25512852f9b2e7102b8516bb470e0b1"
NFT = "0x5a5484080299b4e2eb7b503887c3201e94835a42"
MORI = "0x893cb4b1845f2d8dfe5185fc140b19ae811e5272"
MORI_LOW = MORI[2:].lower()

def sc(addr, sig, extra=""):
    try:
        r = w3.eth.call({"to": Web3.to_checksum_address(addr), "data": "0x"+sig+extra})
        return r.hex()
    except:
        return None

# 1. Find MORI's NFT ID — search through NFT Factory's tokenOfOwnerByIndex
# or by scanning nameOf for "MORI"
print("=== FINDING MORI'S NFT ID ===")
for nft_id in range(1, 50):
    nid = hex(nft_id)[2:].zfill(64)
    # Check name
    r = sc(NFT, "051a2664", nid)
    if r:
        try:
            l = int(r[64:128], 16)
            name = bytes.fromhex(r[128:128+l*2]).decode()
            if "MORI" in name.upper() or "mori" in name.lower():
                print(f"  Found MORI at NFT #{nft_id}: {name}")
                
                # Now check ALL Token Launcher sigs with this NFT ID
                print(f"\n  Token Launcher state for NFT #{nft_id}:")
                tl_code = w3.eth.get_code(Web3.to_checksum_address(TL)).hex()
                tl_sigs = set()
                for i in range(0, min(len(tl_code), 6000), 2):
                    if tl_code[i:i+2] == "63":
                        s = tl_code[i+2:i+10]
                        if len(s) == 8:
                            tl_sigs.add(s)
                
                for sig in sorted(tl_sigs):
                    r2 = sc(TL, sig, nid)
                    if r2 and r2 != "00"*32:
                        iv = int(r2[:64], 16)
                        if r2[:24] == "0"*24 and iv > 10**15:
                            addr = "0x" + r2[24:64]
                            label = " *** MORI TOKEN ***" if addr.lower() == MORI_LOW else ""
                            if label or addr.lower() != "0x"+"0"*40:
                                print(f"    0x{sig} → addr({addr[:16]}...){label}")
                        elif iv < 10**10 and iv > 0:
                            print(f"    0x{sig} → {iv}")
                break
        except:
            pass

# 2. Also check NFT Factory sigs that return MORI address
print(f"\n=== NFT FACTORY: SEARCH FOR TOKEN ADDRESS MAPPING ===")
nft_code = w3.eth.get_code(Web3.to_checksum_address(NFT)).hex()
nft_sigs = set()
for i in range(0, min(len(nft_code), 6000), 2):
    if nft_code[i:i+2] == "63":
        s = nft_code[i+2:i+10]
        if len(s) == 8:
            nft_sigs.add(s)

# Check with MORI's NFT ID once found
# Meanwhile check for any function that returns MORI address for ANY tokenId
print(f"  Scanning NFT #{1}-10 for functions returning deployed tokens...")
for nft_id in [1, 2, 3, 4, 5]:
    nid = hex(nft_id)[2:].zfill(64)
    for sig in sorted(nft_sigs):
        r = sc(NFT, sig, nid)
        if r and r[:24] == "0"*24:
            addr = "0x" + r[24:64]
            if addr.lower() != "0x"+"0"*40:
                code = w3.eth.get_code(Web3.to_checksum_address(addr))
                if len(code) > 1000:  # Substantial contract
                    print(f"    NFT #{nft_id} 0x{sig} → {addr[:16]}... ({len(code)}b)")

print("\nDone.")
