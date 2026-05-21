"""Try Zone sigs with different ID patterns."""
from web3 import Web3
from eth_account import Account

w3 = Web3(Web3.HTTPProvider("https://sepolia.base.org"))
account = Account.from_key("0xaed71bdaabded102fb1b83fd83c4be6d8711c761f053b462bce60dc31cf2fb48")
wallet = account.address

ZONE1 = Web3.to_checksum_address("0x470a3daf8b45996281298cdf63f8e7797bbb8a36")
NFT = Web3.to_checksum_address("0x5a5484080299b4e2eb7b503887c3201e94835a42")
tid = hex(139)[2:].zfill(64)

# Sigs that said "Invalid id"
INVALID_ID_SIGS = ["3a2aff3a", "6389ed91", "8a3e168d", "ab375641", "ef017433"]

# Sigs that said "no data" (need different args)
NO_DATA_SIGS = ["02fe5305", "03a24d07", "156e29f6", "6cdb3d13", "6cfa24cc", "89ed9114", "b67de0af", "f8f6ea89"]

print("=== 'Invalid id' sigs: Try small IDs (1-84, since totalSupply=84) ===")
for sig in INVALID_ID_SIGS:
    for id_val in [1, 10, 50, 83, 84]:
        id_hex = hex(id_val)[2:].zfill(64)
        try:
            gas = w3.eth.estimate_gas({"from": wallet, "to": ZONE1, "data": "0x"+sig+id_hex})
            print(f"  ✅ 0x{sig}(id={id_val}) → gas={gas}")
            break
        except Exception as e:
            err = str(e)[:60]
            if "Invalid id" not in err:
                print(f"  0x{sig}(id={id_val}) → {err}")
                break

print("\n=== 'Invalid id' sigs: Try (id, tokenId) ===")
for sig in INVALID_ID_SIGS[:2]:
    for id_val in [1, 10, 50]:
        id_hex = hex(id_val)[2:].zfill(64)
        try:
            gas = w3.eth.estimate_gas({"from": wallet, "to": ZONE1, "data": "0x"+sig+id_hex+tid})
            print(f"  ✅ 0x{sig}(id={id_val}, tokenId=139) → gas={gas}")
            break
        except Exception as e:
            err = str(e)[:60]
            if "Invalid id" not in err:
                print(f"  0x{sig}(id={id_val}, tokenId=139) → {err}")
                break

print("\n=== 'no data' sigs: Try 2-arg patterns ===")
for sig in NO_DATA_SIGS:
    patterns = [
        (f"139,1", tid + "0"*63 + "1"),
        (f"139,0", tid + "0"*64),
        (f"1,139", "0"*63+"1" + tid),
        (f"139,wallet", tid + wallet[2:].lower().zfill(64)),
    ]
    for label, args in patterns:
        try:
            gas = w3.eth.estimate_gas({"from": wallet, "to": ZONE1, "data": "0x"+sig+args})
            print(f"  ✅ 0x{sig}({label}) → gas={gas}")
            break
        except Exception as e:
            err = str(e)[:80]
            if "revert" in err.lower() and any(k in err.lower() for k in ["energy","cool","not enough","owner"]):
                print(f"  ⚠️ 0x{sig}({label}) → {err}")
                break

print("\n=== Check if game runs through NFT Factory (startPvE-like) ===")
# Maybe NFT factory has a startBattle that references zone
nft_code = w3.eth.get_code(NFT).hex()
nft_sigs = set()
for i in range(0, min(len(nft_code), 5000), 2):
    if nft_code[i:i+2] == "63":
        s = nft_code[i+2:i+10]
        if len(s) == 8:
            nft_sigs.add(s)

zone_padded = ZONE1[2:].lower().zfill(64)
print(f"  NFT sigs: {len(nft_sigs)}")

# Try (tokenId, zoneAddress) pattern on NFT factory
for sig in sorted(nft_sigs):
    # Skip known view functions
    try:
        r = w3.eth.call({"to": NFT, "data": "0x"+sig+tid})
        if r and r != b'\x00'*32:
            continue
    except:
        pass
    # Try write with (tokenId, zone_address)
    try:
        gas = w3.eth.estimate_gas({"from": wallet, "to": NFT, "data": "0x"+sig+tid+zone_padded})
        print(f"  ✅ NFT:0x{sig}(tokenId, zone) → gas={gas}")
    except Exception as e:
        err = str(e)[:80]
        if any(k in err.lower() for k in ["energy","cool","not enough"]):
            print(f"  ⚠️ NFT:0x{sig}(tokenId, zone) → {err}")

# Try (tokenId) on NFT factory for write functions
print("\n=== NFT Factory write with (tokenId, uint) ===")
for sig in sorted(nft_sigs):
    try:
        r = w3.eth.call({"to": NFT, "data": "0x"+sig+tid})
        if r and r != b'\x00'*32:
            continue
    except:
        pass
    for second in ["0"*63+"1", "0"*63+"2", "0"*63+"3"]:
        try:
            gas = w3.eth.estimate_gas({"from": wallet, "to": NFT, "data": "0x"+sig+tid+second})
            print(f"  ✅ NFT:0x{sig}(tokenId, {int(second,16)}) → gas={gas}")
            break
        except Exception as e:
            err = str(e)[:80]
            if any(k in err.lower() for k in ["energy","cool","not enough"]):
                print(f"  ⚠️ NFT:0x{sig}(tokenId, {int(second,16)}) → {err}")
                break

print("\nDone.")
