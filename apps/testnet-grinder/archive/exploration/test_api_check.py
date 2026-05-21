"""Check micro.fun API and decode selectors via openchain."""
import json
import urllib.request

# 1. Decode all unknown selectors via openchain.xyz API
ALL_SIGS = {
    # Zone contract
    "02fe5305": "zone", "03a24d07": "zone", "05540534": "zone",
    "0e462ca6": "zone", "156e29f6": "zone", "3a2aff3a": "zone",
    "4f558e79": "zone", "6389ed91": "zone", "6cdb3d13": "zone",
    "6cfa24cc": "zone", "6f010f02": "zone", "89ed9114": "zone",
    "8a3e168d": "zone", "9d03f930": "zone", "ab375641": "zone",
    "b67de0af": "zone", "ef017433": "zone", "f8f6ea89": "zone",
    "20b58661": "zone",
    # NFT Factory game-specific
    "09b97a4c": "nft", "1ade97f7": "nft", "34a57cb9": "nft",
    "524b089f": "nft", "7e0358a6": "nft", "86481d40": "nft",
    "b2596a67": "nft", "b39dfaab": "nft", "e498922f": "nft",
    "fa197383": "nft", "1fdebc44": "nft", "86fbd430": "nft",
    "a211f28f": "nft", "e2779edf": "nft",
    "051a2664": "nft", "3e534b39": "nft", "4324aa21": "nft",
    "f3b35c39": "nft",
    # Token Launcher
    "18971099": "launcher", "229103a6": "launcher", "34ab6a29": "launcher",
    "4315e723": "launcher", "811f9645": "launcher", "8a77632a": "launcher",
    # Agent token
    "07546172": "agent", "082a8c4e": "agent", "12bbaca9": "agent",
    "14d571c5": "agent", "24c339be": "agent", "704ce43e": "agent",
    "7b103999": "agent", "80c69a6f": "agent", "b98ad255": "agent",
    "d0c93a7c": "agent", "f058580b": "agent",
    # Important zone view
    "108258ec": "zone", "1685758b": "zone", "4dc2f8db": "zone",
    "500d9208": "zone", "74afb19c": "zone", "77645839": "zone",
    "257175d5": "zone",
}

print("=== OPENCHAIN SELECTOR LOOKUP ===")
# Batch lookup via openchain.xyz
sigs_list = list(set(ALL_SIGS.keys()))
# API: GET https://api.openchain.xyz/signature-database/v1/lookup?function=0x{sig}
for i in range(0, len(sigs_list), 5):
    batch = sigs_list[i:i+5]
    hex_sigs = ",".join(f"0x{s}" for s in batch)
    url = f"https://api.openchain.xyz/signature-database/v1/lookup?function={hex_sigs}&filter=true"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read())
            results = data.get("result", {}).get("function", {})
            for sig_hex, matches in results.items():
                if matches:
                    names = [m.get("name", "") for m in matches]
                    source = ALL_SIGS.get(sig_hex[2:], "?")
                    print(f"  {sig_hex} [{source}] → {names[0]}")
    except Exception as e:
        print(f"  Batch error: {e}")
        # Fallback: try individually
        for sig in batch:
            url2 = f"https://api.openchain.xyz/signature-database/v1/lookup?function=0x{sig}&filter=true"
            try:
                req2 = urllib.request.Request(url2, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req2, timeout=5) as resp2:
                    data2 = json.loads(resp2.read())
                    results2 = data2.get("result", {}).get("function", {})
                    for k, v in results2.items():
                        if v:
                            source = ALL_SIGS.get(sig, "?")
                            print(f"  {k} [{source}] → {v[0].get('name','')}")
            except:
                pass

# 2. Check if micro.fun has an API
print("\n=== MICRO.FUN API PROBE ===")
api_paths = [
    "https://www.micro.fun/api",
    "https://www.micro.fun/api/agents",
    "https://www.micro.fun/api/game",
    "https://api.micro.fun",
    "https://www.micro.fun/api/v1/agents",
]

for url in api_paths:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            ct = resp.headers.get("Content-Type", "")
            body = resp.read(500).decode("utf-8", errors="ignore")
            print(f"  {url} → {resp.status} {ct[:30]}")
            if "json" in ct:
                print(f"    {body[:200]}")
    except Exception as e:
        err = str(e)[:60]
        print(f"  {url} → {err}")

print("\nDone.")
