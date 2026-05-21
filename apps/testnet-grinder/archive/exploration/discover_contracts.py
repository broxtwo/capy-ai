"""
Contract Discovery for Micro.fun (Base Sepolia)
================================================
Discovers contract addresses, ABIs, and interaction patterns
by analyzing on-chain transactions from known agents.

This is the FALLBACK approach — if browser automation is too fragile,
we can interact directly with smart contracts via web3.py.

Usage:
  python discover_contracts.py --agent 0x893cb4b1845f2d8dfe5185fc140b19ae811e5272
  python discover_contracts.py --scan-all

Requirements:
  pip install web3 aiohttp
"""

import asyncio
import json
import sys
from pathlib import Path
from typing import Optional

try:
    from web3 import Web3, AsyncWeb3
    from web3.providers import AsyncHTTPProvider
except ImportError:
    print("ERROR: pip install web3")
    sys.exit(1)

try:
    import aiohttp
except ImportError:
    print("ERROR: pip install aiohttp")
    sys.exit(1)


# --- Configuration ---
BASE_SEPOLIA_RPC = "https://sepolia.base.org"
BASESCAN_API = "https://api-sepolia.basescan.org/api"
BASESCAN_API_KEY = ""  # Optional — works without key (rate limited)

OUTPUT_DIR = Path("data/contracts")

# Known addresses from the website
KNOWN_AGENTS = {
    "MORI": "0x893cb4b1845f2d8dfe5185fc140b19ae811e5272",
    "Paranoid": "0x36ae4402c65aea72ad6e12beb76a637db500e7a9",
    "Neptuneos": "0x6842b75419320e6c3ac91dcf5cfbb5ac37141b80",
    "maho": "0x1492b848b9ff2718a3822427c104ff514af64dad",
}

# Known token addresses (from agent detail pages)
KNOWN_TOKENS = {
    "MORI_token": "0x10bddd673252c45c38d1f874209ff8282db44351",
    "maho_token": "0x7cd56fae0457f217fe052fc06640e8da8ec9a404",
}


class ContractDiscovery:
    """Discovers Micro.fun contract infrastructure on Base Sepolia."""

    def __init__(self):
        self.w3 = Web3(Web3.HTTPProvider(BASE_SEPOLIA_RPC))
        self.discoveries = {
            "rpc": BASE_SEPOLIA_RPC,
            "chain_id": 84532,
            "contracts": {},
            "function_sigs": {},
            "token_info": {},
            "agent_info": {},
        }

    async def discover_from_agent(self, agent_address: str, name: str = "unknown"):
        """Analyze an agent address to find related contracts."""
        print(f"\n{'='*60}")
        print(f"Analyzing agent: {name} ({agent_address})")
        print(f"{'='*60}")

        agent_address = Web3.to_checksum_address(agent_address)

        # 1. Check if it's a contract
        code = self.w3.eth.get_code(agent_address)
        is_contract = len(code) > 0
        print(f"  Is contract: {is_contract} (code size: {len(code)} bytes)")

        # 2. Get transaction count
        tx_count = self.w3.eth.get_transaction_count(agent_address)
        print(f"  TX count: {tx_count}")

        # 3. Get ETH balance
        balance = self.w3.eth.get_balance(agent_address)
        print(f"  ETH balance: {Web3.from_wei(balance, 'ether')} ETH")

        # 4. Try to read as ERC-721 (NFT)
        erc721_info = await self._try_erc721(agent_address)
        if erc721_info:
            print(f"  ERC-721: name={erc721_info.get('name')}, symbol={erc721_info.get('symbol')}")
            self.discoveries["agent_info"][name] = erc721_info

        # 5. Try to find associated token
        # From the website, each agent has a token address shown
        # We can try standard storage slots or events

        # 6. Get recent transactions via BaseScan API
        txs = await self._get_transactions(agent_address)
        if txs:
            print(f"  Recent TXs: {len(txs)}")
            # Analyze transaction targets to find game contracts
            targets = {}
            for tx in txs:
                to = tx.get("to", "")
                if to and to.lower() != agent_address.lower():
                    targets[to] = targets.get(to, 0) + 1

            print(f"  Unique targets: {len(targets)}")
            for addr, count in sorted(targets.items(), key=lambda x: -x[1])[:10]:
                print(f"    {addr}: {count} txs")
                self.discoveries["contracts"][addr] = {
                    "interaction_count": count,
                    "discovered_from": name,
                }

        # 7. Analyze function signatures from transactions
        for tx in (txs or [])[:20]:
            input_data = tx.get("input", "")
            if input_data and len(input_data) >= 10:
                sig = input_data[:10]
                if sig not in self.discoveries["function_sigs"]:
                    self.discoveries["function_sigs"][sig] = {
                        "to": tx.get("to"),
                        "from_agent": name,
                        "count": 0
                    }
                self.discoveries["function_sigs"][sig]["count"] += 1

        return self.discoveries

    async def discover_token(self, token_address: str, name: str = "unknown"):
        """Analyze an ERC-20 token address."""
        print(f"\n  Analyzing token: {name} ({token_address})")
        token_address = Web3.to_checksum_address(token_address)

        info = await self._try_erc20(token_address)
        if info:
            print(f"    ERC-20: name={info.get('name')}, symbol={info.get('symbol')}, supply={info.get('totalSupply')}")
            self.discoveries["token_info"][name] = info

        return info

    async def _try_erc721(self, address: str) -> Optional[dict]:
        """Try reading ERC-721 standard functions."""
        # name()
        name_sig = "0x06fdde03"
        # symbol()
        symbol_sig = "0x95d89b41"
        # totalSupply()
        supply_sig = "0x18160ddd"
        # ownerOf(uint256)
        owner_sig = "0x6352211e"

        info = {}
        try:
            result = self.w3.eth.call({"to": address, "data": name_sig})
            if result:
                info["name"] = self._decode_string(result)
        except:
            pass

        try:
            result = self.w3.eth.call({"to": address, "data": symbol_sig})
            if result:
                info["symbol"] = self._decode_string(result)
        except:
            pass

        try:
            result = self.w3.eth.call({"to": address, "data": supply_sig})
            if result:
                info["totalSupply"] = int(result.hex(), 16)
        except:
            pass

        return info if info else None

    async def _try_erc20(self, address: str) -> Optional[dict]:
        """Try reading ERC-20 standard functions."""
        info = {}

        # name()
        try:
            result = self.w3.eth.call({"to": address, "data": "0x06fdde03"})
            if result:
                info["name"] = self._decode_string(result)
        except:
            pass

        # symbol()
        try:
            result = self.w3.eth.call({"to": address, "data": "0x95d89b41"})
            if result:
                info["symbol"] = self._decode_string(result)
        except:
            pass

        # totalSupply()
        try:
            result = self.w3.eth.call({"to": address, "data": "0x18160ddd"})
            if result:
                info["totalSupply"] = int(result.hex(), 16)
        except:
            pass

        # decimals()
        try:
            result = self.w3.eth.call({"to": address, "data": "0x313ce567"})
            if result:
                info["decimals"] = int(result.hex(), 16)
        except:
            pass

        return info if info else None

    async def _get_transactions(self, address: str) -> Optional[list]:
        """Get transactions from BaseScan API."""
        params = {
            "module": "account",
            "action": "txlist",
            "address": address,
            "startblock": 0,
            "endblock": 99999999,
            "page": 1,
            "offset": 50,
            "sort": "desc",
        }
        if BASESCAN_API_KEY:
            params["apikey"] = BASESCAN_API_KEY

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(BASESCAN_API, params=params) as resp:
                    data = await resp.json()
                    if data.get("status") == "1":
                        return data.get("result", [])
        except Exception as e:
            print(f"    BaseScan API error: {e}")
        return None

    def _decode_string(self, data: bytes) -> str:
        """Decode ABI-encoded string."""
        try:
            # Skip offset (32 bytes) + length (32 bytes), read string
            if len(data) >= 64:
                offset = int(data[:32].hex(), 16)
                length = int(data[32:64].hex(), 16)
                if length > 0 and length < 256:
                    return data[64:64+length].decode('utf-8', errors='ignore').strip('\x00')
            # Fallback: try direct decode
            return data.decode('utf-8', errors='ignore').strip('\x00').strip()
        except:
            return ""

    async def find_micro_token(self):
        """Try to find the $MICRO token contract address."""
        print("\n[*] Searching for $MICRO token...")

        # Strategy: Look at token transfers to/from known agents
        # The MICRO token is used for:
        #   - Minting (6666 MICRO)
        #   - PvE zone fees (70-1000 MICRO)
        #   - PvP entry (70 MICRO)

        # Check known token addresses
        for name, addr in KNOWN_TOKENS.items():
            info = await self.discover_token(addr, name)
            if info and info.get("symbol") == "MICRO":
                print(f"  ✅ Found $MICRO at {addr}")
                self.discoveries["contracts"]["MICRO_TOKEN"] = addr
                return addr

        # Try ERC-20 transfer events from agents
        # Transfer topic: 0xddf252ad...
        print("  ⚠️  $MICRO not found in known addresses")
        return None

    async def run_full_discovery(self):
        """Run complete contract discovery."""
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

        print("=" * 60)
        print("MICRO.FUN CONTRACT DISCOVERY")
        print(f"Chain: Base Sepolia ({BASE_SEPOLIA_RPC})")
        print("=" * 60)

        # Check connectivity
        try:
            block = self.w3.eth.block_number
            print(f"Connected! Current block: {block}")
        except Exception as e:
            print(f"ERROR: Cannot connect to RPC: {e}")
            return

        # Discover from known agents
        for name, addr in KNOWN_AGENTS.items():
            await self.discover_from_agent(addr, name)
            await asyncio.sleep(0.5)  # Rate limit

        # Discover known tokens
        for name, addr in KNOWN_TOKENS.items():
            await self.discover_token(addr, name)
            await asyncio.sleep(0.5)

        # Try to find MICRO token
        await self.find_micro_token()

        # Decode function signatures
        await self._decode_function_sigs()

        # Save results
        with open(OUTPUT_DIR / "discovery_results.json", "w") as f:
            json.dump(self.discoveries, f, indent=2, default=str)

        # Print summary
        self._print_summary()

    async def _decode_function_sigs(self):
        """Try to decode function signatures using 4byte.directory."""
        print("\n[*] Decoding function signatures...")
        for sig, info in list(self.discoveries["function_sigs"].items()):
            try:
                async with aiohttp.ClientSession() as session:
                    url = f"https://www.4byte.directory/api/v1/signatures/?hex_signature={sig}"
                    async with session.get(url) as resp:
                        data = await resp.json()
                        results = data.get("results", [])
                        if results:
                            info["decoded"] = results[0].get("text_signature", "")
                            print(f"    {sig} → {info['decoded']}")
            except:
                pass
            await asyncio.sleep(0.3)

    def _print_summary(self):
        """Print discovery summary."""
        print(f"\n{'='*60}")
        print("DISCOVERY SUMMARY")
        print(f"{'='*60}")
        print(f"  Contracts found: {len(self.discoveries['contracts'])}")
        print(f"  Function sigs: {len(self.discoveries['function_sigs'])}")
        print(f"  Token info: {len(self.discoveries['token_info'])}")
        print(f"  Agent info: {len(self.discoveries['agent_info'])}")

        print("\n  Contracts:")
        for addr, info in self.discoveries["contracts"].items():
            print(f"    {addr}: {info}")

        print("\n  Function Signatures:")
        for sig, info in self.discoveries["function_sigs"].items():
            decoded = info.get("decoded", "unknown")
            print(f"    {sig} → {decoded} (to: {info.get('to', '?')}, ×{info.get('count', 0)})")

        print(f"\n  Results saved to: {OUTPUT_DIR}/discovery_results.json")


async def main():
    import argparse

    parser = argparse.ArgumentParser(description="Micro.fun Contract Discovery")
    parser.add_argument("--agent", type=str, help="Specific agent address to analyze")
    parser.add_argument("--scan-all", action="store_true", help="Scan all known agents")
    parser.add_argument("--basescan-key", type=str, help="BaseScan API key (optional)")
    args = parser.parse_args()

    global BASESCAN_API_KEY
    if args.basescan_key:
        BASESCAN_API_KEY = args.basescan_key

    discovery = ContractDiscovery()

    if args.agent:
        await discovery.discover_from_agent(args.agent, "custom")
    else:
        await discovery.run_full_discovery()


if __name__ == "__main__":
    asyncio.run(main())
