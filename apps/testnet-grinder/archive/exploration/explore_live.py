"""
Live DOM Explorer for Micro.fun
================================
Run this with a browser that has MetaMask connected to Base Sepolia.
It will:
1. Navigate to micro.fun
2. Attempt wallet connection
3. Dump all interactive elements at each state
4. Log all network requests (API discovery)
5. Screenshot each state transition
6. Output a selector map for the automation agent

Usage:
  python explore_live.py --wallet-connected   # If wallet already connected
  python explore_live.py --discover-all       # Full discovery mode
  python explore_live.py --agent 0x1234...    # Navigate to specific agent

Requirements:
  pip install playwright asyncio
  playwright install chromium
"""

import asyncio
import json
import sys
import os
from datetime import datetime
from pathlib import Path
from typing import Optional

# Try to import playwright
try:
    from playwright.async_api import async_playwright, Page, BrowserContext
except ImportError:
    print("ERROR: pip install playwright && playwright install chromium")
    sys.exit(1)


# --- Configuration ---
BASE_URL = "https://www.micro.fun"
CHAIN_ID = 84532  # Base Sepolia
OUTPUT_DIR = Path("data/exploration")
SCREENSHOTS_DIR = OUTPUT_DIR / "screenshots"
METAMASK_PATH = os.environ.get("METAMASK_PATH", "")  # Path to MetaMask extension


class MicroFunExplorer:
    """Explores the Micro.fun UI and maps all interactive elements."""

    def __init__(self, page: Page, agent_address: Optional[str] = None):
        self.page = page
        self.agent_address = agent_address
        self.network_log: list[dict] = []
        self.selector_map: dict = {}
        self.state_dumps: list[dict] = []
        self.tx_log: list[dict] = []

    async def setup_interceptors(self):
        """Install network and ethereum request interceptors."""
        # Log all fetch/XHR requests
        self.page.on("request", self._on_request)
        self.page.on("response", self._on_response)

        # Inject ethereum request logger
        await self.page.evaluate('''
            () => {
                if (window.ethereum) {
                    const orig = window.ethereum.request.bind(window.ethereum);
                    window.__ethLogs = [];
                    window.ethereum.request = async (args) => {
                        const entry = {
                            method: args.method,
                            params: args.params,
                            timestamp: Date.now()
                        };
                        window.__ethLogs.push(entry);
                        console.log('[ETH]', JSON.stringify(entry));
                        return orig(args);
                    };
                    console.log('[Explorer] Ethereum interceptor installed');
                } else {
                    console.log('[Explorer] No ethereum provider found yet');
                }
            }
        ''')

    def _on_request(self, request):
        """Log outgoing requests."""
        url = request.url
        if any(skip in url for skip in ['.js', '.css', '.png', '.jpg', '.svg', '.woff', 'favicon']):
            return
        self.network_log.append({
            "type": "request",
            "method": request.method,
            "url": url,
            "headers": dict(request.headers) if 'api' in url or 'graph' in url else {},
            "post_data": request.post_data[:500] if request.post_data else None,
            "timestamp": datetime.now().isoformat()
        })

    def _on_response(self, response):
        """Log API responses."""
        url = response.url
        if any(skip in url for skip in ['.js', '.css', '.png', '.jpg', '.svg', '.woff', 'favicon']):
            return
        if response.status >= 200 and 'api' in url or 'graph' in url or 'rpc' in url:
            self.network_log.append({
                "type": "response",
                "url": url,
                "status": response.status,
                "timestamp": datetime.now().isoformat()
            })

    async def dump_interactive_elements(self, state_name: str) -> dict:
        """Dump ALL interactive elements currently visible on page."""
        dump = await self.page.evaluate('''
            () => {
                const results = {
                    buttons: [],
                    links: [],
                    inputs: [],
                    modals: [],
                    clickable: [],
                    walletUI: [],
                    gameUI: [],
                };

                // All buttons
                document.querySelectorAll('button').forEach(el => {
                    const rect = el.getBoundingClientRect();
                    if (rect.width > 0 && rect.height > 0) {
                        results.buttons.push({
                            text: el.textContent.trim().substring(0, 100),
                            class: el.className.substring(0, 200),
                            id: el.id,
                            disabled: el.disabled,
                            ariaLabel: el.getAttribute('aria-label'),
                            dataTestId: el.getAttribute('data-testid'),
                            dataAttrs: Object.fromEntries(
                                Array.from(el.attributes)
                                    .filter(a => a.name.startsWith('data-'))
                                    .map(a => [a.name, a.value])
                            ),
                            rect: {x: rect.x, y: rect.y, w: rect.width, h: rect.height},
                            visible: rect.width > 0 && rect.height > 0,
                            selector: generateSelector(el),
                        });
                    }
                });

                // All links
                document.querySelectorAll('a[href]').forEach(el => {
                    const rect = el.getBoundingClientRect();
                    if (rect.width > 0 && rect.height > 0) {
                        results.links.push({
                            text: el.textContent.trim().substring(0, 100),
                            href: el.href,
                            class: el.className.substring(0, 200),
                            selector: generateSelector(el),
                        });
                    }
                });

                // All inputs
                document.querySelectorAll('input, select, textarea').forEach(el => {
                    results.inputs.push({
                        type: el.type,
                        name: el.name,
                        placeholder: el.placeholder,
                        id: el.id,
                        class: el.className.substring(0, 200),
                        selector: generateSelector(el),
                    });
                });

                // Modals/dialogs
                document.querySelectorAll('[role="dialog"], [class*="modal"], [class*="Modal"], [class*="overlay"], [class*="Overlay"]').forEach(el => {
                    results.modals.push({
                        class: el.className.substring(0, 200),
                        text: el.textContent.trim().substring(0, 500),
                        visible: el.offsetParent !== null,
                    });
                });

                // Elements with onClick or cursor pointer
                document.querySelectorAll('[onclick], [role="button"]').forEach(el => {
                    const rect = el.getBoundingClientRect();
                    if (rect.width > 0) {
                        results.clickable.push({
                            tag: el.tagName,
                            text: el.textContent.trim().substring(0, 100),
                            class: el.className.substring(0, 200),
                            selector: generateSelector(el),
                        });
                    }
                });

                // Wallet-related UI
                document.querySelectorAll('[class*="wallet"], [class*="Wallet"], [class*="connect"], [class*="Connect"], [data-testid*="connect"]').forEach(el => {
                    results.walletUI.push({
                        tag: el.tagName,
                        text: el.textContent.trim().substring(0, 200),
                        class: el.className.substring(0, 200),
                        selector: generateSelector(el),
                    });
                });

                // Game-related UI (PvE, PvP, Arena, Energy, Stats, etc.)
                const gameKeywords = ['pve', 'pvp', 'arena', 'energy', 'stat', 'combat', 'zone', 'train', 'grind', 'battle', 'fight', 'quest', 'level', 'xp'];
                document.querySelectorAll('*').forEach(el => {
                    const text = (el.textContent || '').toLowerCase();
                    const cls = (el.className || '').toLowerCase();
                    const id = (el.id || '').toLowerCase();
                    if (gameKeywords.some(kw => text.includes(kw) || cls.includes(kw) || id.includes(kw))) {
                        if (el.children.length < 3 && el.textContent.trim().length < 100) {
                            const rect = el.getBoundingClientRect();
                            if (rect.width > 0 && rect.height > 0) {
                                results.gameUI.push({
                                    tag: el.tagName,
                                    text: el.textContent.trim().substring(0, 100),
                                    class: el.className ? el.className.substring(0, 200) : '',
                                    id: el.id,
                                    selector: generateSelector(el),
                                    rect: {x: rect.x, y: rect.y, w: rect.width, h: rect.height},
                                });
                            }
                        }
                    }
                });

                // Helper to generate CSS selector
                function generateSelector(el) {
                    if (el.id) return '#' + el.id;
                    if (el.getAttribute('data-testid')) return `[data-testid="${el.getAttribute('data-testid')}"]`;
                    
                    let path = '';
                    let current = el;
                    for (let i = 0; i < 3 && current && current !== document.body; i++) {
                        let segment = current.tagName.toLowerCase();
                        if (current.id) {
                            segment = '#' + current.id;
                            path = segment + (path ? ' > ' + path : '');
                            break;
                        }
                        if (current.className && typeof current.className === 'string') {
                            const classes = current.className.trim().split(/\s+/).slice(0, 2).join('.');
                            if (classes) segment += '.' + classes;
                        }
                        path = segment + (path ? ' > ' + path : '');
                        current = current.parentElement;
                    }
                    return path;
                }

                return results;
            }
        ''')

        # Screenshot
        ss_path = SCREENSHOTS_DIR / f"{state_name}_{datetime.now().strftime('%H%M%S')}.png"
        await self.page.screenshot(path=str(ss_path), full_page=True)

        state_entry = {
            "state": state_name,
            "url": self.page.url,
            "timestamp": datetime.now().isoformat(),
            "elements": dump,
            "screenshot": str(ss_path),
        }
        self.state_dumps.append(state_entry)

        # Summary print
        print(f"\n{'='*60}")
        print(f"STATE: {state_name}")
        print(f"URL: {self.page.url}")
        print(f"  Buttons: {len(dump['buttons'])}")
        print(f"  Links: {len(dump['links'])}")
        print(f"  Inputs: {len(dump['inputs'])}")
        print(f"  Modals: {len(dump['modals'])}")
        print(f"  Wallet UI: {len(dump['walletUI'])}")
        print(f"  Game UI: {len(dump['gameUI'])}")
        print(f"{'='*60}")

        # Print game-relevant buttons
        for btn in dump['buttons']:
            text = btn['text']
            if any(kw in text.lower() for kw in ['connect', 'pve', 'pvp', 'train', 'arena', 'battle', 'create', 'deploy', 'mint', 'play', 'enter', 'start']):
                print(f"  🎯 BUTTON: '{text}' → {btn['selector']}")

        for el in dump['gameUI'][:20]:
            print(f"  🎮 GAME: [{el['tag']}] '{el['text']}' → {el['selector']}")

        return dump

    async def collect_eth_logs(self) -> list:
        """Retrieve ethereum request logs from the injected interceptor."""
        try:
            logs = await self.page.evaluate('() => window.__ethLogs || []')
            self.tx_log.extend(logs)
            return logs
        except:
            return []

    async def explore_homepage(self):
        """Explore the homepage state."""
        print("\n[1/6] Navigating to homepage...")
        await self.page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
        await asyncio.sleep(3)
        await self.dump_interactive_elements("homepage_initial")

    async def explore_wallet_connect(self):
        """Try to find and trigger wallet connection."""
        print("\n[2/6] Looking for wallet connect...")

        # Common patterns for connect wallet button
        connect_selectors = [
            'button:has-text("Connect")',
            'button:has-text("Connect Wallet")',
            'button:has-text("Login")',
            'button:has-text("Sign In")',
            '[data-testid="connect-wallet"]',
            '[data-testid="rk-connect-button"]',  # RainbowKit
            'w3m-button',  # Web3Modal
            'button[class*="connect" i]',
            'button[class*="wallet" i]',
        ]

        for sel in connect_selectors:
            try:
                el = await self.page.query_selector(sel)
                if el and await el.is_visible():
                    print(f"  ✅ Found connect button: {sel}")
                    print(f"     Text: {await el.text_content()}")

                    # Click it
                    await el.click()
                    await asyncio.sleep(2)

                    # Dump modal state
                    await self.dump_interactive_elements("wallet_modal_open")
                    return True
            except:
                continue

        print("  ⚠️  No standard connect button found")
        await self.dump_interactive_elements("no_connect_button")
        return False

    async def explore_agent_page(self, address: str):
        """Navigate to a specific agent page and dump UI."""
        print(f"\n[3/6] Navigating to agent: {address[:10]}...")
        await self.page.goto(f"{BASE_URL}/agent/{address}?tab=overview", wait_until="networkidle", timeout=30000)
        await asyncio.sleep(3)
        await self.dump_interactive_elements("agent_overview")

        # Check token tab too
        await self.page.goto(f"{BASE_URL}/agent/{address}?tab=token", wait_until="networkidle", timeout=30000)
        await asyncio.sleep(2)
        await self.dump_interactive_elements("agent_token_tab")

    async def explore_leaderboard(self):
        """Navigate to leaderboard and dump quest UI."""
        print("\n[4/6] Navigating to leaderboard...")
        await self.page.goto(f"{BASE_URL}/leaderboard", wait_until="networkidle", timeout=30000)
        await asyncio.sleep(3)
        await self.dump_interactive_elements("leaderboard")

    async def explore_after_connect(self):
        """Dump state after wallet is connected (if applicable)."""
        print("\n[5/6] Post-connection state...")
        await self.page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
        await asyncio.sleep(3)
        await self.dump_interactive_elements("homepage_connected")

        # Check if "Create Agent" or similar appears
        create_selectors = [
            'button:has-text("Create")',
            'button:has-text("Deploy")',
            'button:has-text("Mint")',
            'button:has-text("Launch")',
            'a:has-text("Create")',
            'a:has-text("Deploy")',
        ]
        for sel in create_selectors:
            try:
                el = await self.page.query_selector(sel)
                if el and await el.is_visible():
                    print(f"  🎯 CREATE BUTTON FOUND: {sel} → '{await el.text_content()}'")
            except:
                continue

    async def discover_api_endpoints(self):
        """Summarize all discovered API endpoints from network log."""
        print("\n[6/6] API Discovery...")
        api_calls = [
            r for r in self.network_log
            if r['type'] == 'request' and not any(
                skip in r['url'] for skip in
                ['google', 'analytics', 'sentry', 'hotjar', 'segment', 'cdn']
            )
        ]

        unique_endpoints = {}
        for call in api_calls:
            base = call['url'].split('?')[0]
            if base not in unique_endpoints:
                unique_endpoints[base] = {
                    "method": call['method'],
                    "url": base,
                    "has_body": call['post_data'] is not None,
                    "count": 0
                }
            unique_endpoints[base]["count"] += 1

        print(f"\n  Discovered {len(unique_endpoints)} unique API endpoints:")
        for ep in sorted(unique_endpoints.values(), key=lambda x: -x['count']):
            print(f"    [{ep['method']}] {ep['url']} (×{ep['count']})")

        return unique_endpoints

    async def save_results(self):
        """Save all exploration data to files."""
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

        # State dumps
        with open(OUTPUT_DIR / "state_dumps.json", "w") as f:
            json.dump(self.state_dumps, f, indent=2, default=str)

        # Network log
        with open(OUTPUT_DIR / "network_log.json", "w") as f:
            json.dump(self.network_log, f, indent=2, default=str)

        # Ethereum tx log
        eth_logs = await self.collect_eth_logs()
        with open(OUTPUT_DIR / "eth_requests.json", "w") as f:
            json.dump(eth_logs, f, indent=2, default=str)

        # Selector map (extracted from state dumps)
        selector_map = self._build_selector_map()
        with open(OUTPUT_DIR / "selector_map.json", "w") as f:
            json.dump(selector_map, f, indent=2)

        print(f"\n{'='*60}")
        print(f"Results saved to: {OUTPUT_DIR}/")
        print(f"  - state_dumps.json ({len(self.state_dumps)} states)")
        print(f"  - network_log.json ({len(self.network_log)} entries)")
        print(f"  - eth_requests.json ({len(eth_logs)} calls)")
        print(f"  - selector_map.json")
        print(f"  - screenshots/ ({len(list(SCREENSHOTS_DIR.glob('*.png')))} images)")
        print(f"{'='*60}")

    def _build_selector_map(self) -> dict:
        """Build a usable selector map from all discovered elements."""
        smap = {
            "wallet_connect": [],
            "create_agent": [],
            "pve_entry": [],
            "pvp_entry": [],
            "zone_select": [],
            "combat_actions": [],
            "quest_buttons": [],
            "navigation": [],
            "modals": [],
        }

        for state in self.state_dumps:
            elements = state.get("elements", {})

            for btn in elements.get("buttons", []):
                text = btn.get("text", "").lower()
                sel = btn.get("selector", "")

                if any(kw in text for kw in ["connect", "wallet"]):
                    smap["wallet_connect"].append({"text": btn["text"], "selector": sel, "state": state["state"]})
                elif any(kw in text for kw in ["create", "deploy", "mint", "launch"]):
                    smap["create_agent"].append({"text": btn["text"], "selector": sel, "state": state["state"]})
                elif any(kw in text for kw in ["pve", "train", "grind", "simulate"]):
                    smap["pve_entry"].append({"text": btn["text"], "selector": sel, "state": state["state"]})
                elif any(kw in text for kw in ["pvp", "arena", "battle", "fight", "queue"]):
                    smap["pvp_entry"].append({"text": btn["text"], "selector": sel, "state": state["state"]})
                elif any(kw in text for kw in ["zone", "airdrop", "pending", "rugville", "snipebot", "ponzi", "failed"]):
                    smap["zone_select"].append({"text": btn["text"], "selector": sel, "state": state["state"]})
                elif any(kw in text for kw in ["attack", "defend", "special", "confirm", "lock"]):
                    smap["combat_actions"].append({"text": btn["text"], "selector": sel, "state": state["state"]})

            for el in elements.get("gameUI", []):
                text = el.get("text", "").lower()
                sel = el.get("selector", "")
                if any(kw in text for kw in ["quest", "daily"]):
                    smap["quest_buttons"].append({"text": el["text"], "selector": sel, "state": state["state"]})

        return smap


async def run_exploration(agent_address: Optional[str] = None, wallet_connected: bool = False):
    """Main exploration flow."""
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)

    async with async_playwright() as p:
        # Launch with persistent context (for wallet state)
        # If MetaMask extension path is available, load it
        launch_args = [
            "--disable-blink-features=AutomationControlled",
            "--no-sandbox",
        ]

        if METAMASK_PATH and os.path.isdir(METAMASK_PATH):
            launch_args.append(f"--disable-extensions-except={METAMASK_PATH}")
            launch_args.append(f"--load-extension={METAMASK_PATH}")

        browser = await p.chromium.launch(
            headless=False,  # MUST be headed for wallet interaction
            args=launch_args,
        )

        context = await browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
        )

        page = await context.new_page()
        explorer = MicroFunExplorer(page, agent_address)

        # Setup interceptors
        await explorer.setup_interceptors()

        # Run exploration sequence
        await explorer.explore_homepage()

        if not wallet_connected:
            await explorer.explore_wallet_connect()

        await explorer.explore_after_connect()

        if agent_address:
            await explorer.explore_agent_page(agent_address)

        await explorer.explore_leaderboard()
        await explorer.discover_api_endpoints()

        # Save all results
        await explorer.save_results()

        # Keep browser open for manual inspection
        print("\n🔍 Browser remains open for manual inspection.")
        print("   Press Ctrl+C to close and save final state.")
        try:
            while True:
                await asyncio.sleep(1)
        except KeyboardInterrupt:
            pass

        await browser.close()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Micro.fun Live DOM Explorer")
    parser.add_argument("--agent", type=str, help="Agent contract address to explore")
    parser.add_argument("--wallet-connected", action="store_true", help="Skip wallet connection step")
    parser.add_argument("--discover-all", action="store_true", help="Full discovery mode")
    args = parser.parse_args()

    agent_addr = args.agent
    if not agent_addr and args.discover_all:
        # Use the top leaderboard agent for reference
        agent_addr = "0x893cb4b1845f2d8dfe5185fc140b19ae811e5272"

    asyncio.run(run_exploration(
        agent_address=agent_addr,
        wallet_connected=args.wallet_connected,
    ))
