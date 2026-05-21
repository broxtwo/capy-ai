"""
PHANTOM Explorer — Map Micro.fun UI selectors interactively.
Run this first to capture screenshots and discover DOM structure.

Usage:
    python explore.py                    # Full exploration
    python explore.py --page pve         # Explore specific page
    python explore.py --screenshot-all   # Just screenshot every page
"""

import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.core import Config
from src.browser.harness import BrowserHarness


PAGES_TO_EXPLORE = {
    "home": "https://www.micro.fun/",
    "leaderboard": "https://www.micro.fun/leaderboard",
    "pve": None,  # Navigate from home → PvE button
    "pvp": None,  # Navigate from home → PvP button
    "quests": None,  # Navigate from home → Quests
    "profile": None,  # Navigate from home → Profile/Agent
}


class Explorer:
    """Interactive UI exploration tool."""

    def __init__(self, config: Config):
        self.config = config
        self.browser = BrowserHarness(config)
        self.findings = {}

    async def run(self, target_page: str = None):
        """Run exploration."""
        print("=== PHANTOM Explorer ===\n")
        print("This tool captures screenshots and DOM info for selector mapping.\n")

        await self.browser.launch()

        try:
            if target_page:
                await self._explore_page(target_page)
            else:
                await self._explore_all()

            # Save findings
            self._save_findings()

        finally:
            await self.browser.close()

    async def _explore_all(self):
        """Explore all pages."""
        for page_name, url in PAGES_TO_EXPLORE.items():
            print(f"\n--- Exploring: {page_name} ---")
            await self._explore_page(page_name, url)

    async def _explore_page(self, name: str, url: str = None):
        """Explore a single page — screenshot + dump key DOM info."""
        if url:
            await self.browser.navigate(url)
        else:
            # Need to navigate from home
            await self.browser.navigate("https://www.micro.fun/")
            await asyncio.sleep(3)

            # Try to find navigation to the page
            nav_map = {
                "pve": ["PvE", "Play", "Grind"],
                "pvp": ["PvP", "Arena", "Battle"],
                "quests": ["Quest", "Quests", "Tasks"],
                "profile": ["Profile", "Agent", "My Agent"],
            }
            for text in nav_map.get(name, []):
                clicked = await self.browser.safe_click(f'*:has-text("{text}")', timeout=3000)
                if clicked:
                    break

        await asyncio.sleep(3)

        # Screenshot
        path = await self.browser.screenshot(f"explore_{name}")
        print(f"  Screenshot: {path}")

        # Capture page info
        page_info = await self._capture_page_info(name)
        self.findings[name] = page_info

        print(f"  URL: {page_info['url']}")
        print(f"  Title: {page_info['title']}")
        print(f"  Buttons: {len(page_info['buttons'])}")
        print(f"  Links: {len(page_info['links'])}")
        print(f"  Inputs: {len(page_info['inputs'])}")

    async def _capture_page_info(self, name: str) -> dict:
        """Capture key DOM elements from current page."""
        info = {
            "name": name,
            "url": self.browser.page.url,
            "title": await self.browser.page.title(),
            "timestamp": datetime.utcnow().isoformat(),
            "buttons": [],
            "links": [],
            "inputs": [],
            "data_testids": [],
            "text_content_sample": "",
        }

        # Buttons
        buttons = await self.browser.page.query_selector_all("button")
        for btn in buttons[:20]:
            text = await btn.text_content()
            if text and text.strip():
                attrs = await self.browser.page.evaluate(
                    '(el) => ({id: el.id, class: el.className, testid: el.dataset?.testid})', btn
                )
                info["buttons"].append({
                    "text": text.strip()[:50],
                    "id": attrs.get("id", ""),
                    "class": attrs.get("class", "")[:50],
                    "testid": attrs.get("testid", ""),
                })

        # Links
        links = await self.browser.page.query_selector_all("a[href]")
        for link in links[:20]:
            text = await link.text_content()
            href = await link.get_attribute("href")
            if text and href:
                info["links"].append({"text": text.strip()[:50], "href": href[:100]})

        # Inputs
        inputs = await self.browser.page.query_selector_all("input")
        for inp in inputs[:10]:
            attrs = await self.browser.page.evaluate(
                '(el) => ({type: el.type, name: el.name, placeholder: el.placeholder, id: el.id})', inp
            )
            info["inputs"].append(attrs)

        # data-testid attributes
        testids = await self.browser.page.evaluate("""
            () => Array.from(document.querySelectorAll('[data-testid]')).map(
                el => ({tag: el.tagName, testid: el.dataset.testid, text: el.textContent?.slice(0,30)})
            ).slice(0, 30)
        """)
        info["data_testids"] = testids

        # Sample text (first 500 chars)
        body_text = await self.browser.get_page_text()
        info["text_content_sample"] = body_text[:500] if body_text else ""

        return info

    def _save_findings(self):
        """Save exploration findings to JSON."""
        output_path = Path("data/exploration_results.json")
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, "w") as f:
            json.dump(self.findings, f, indent=2, ensure_ascii=False)

        print(f"\n=== Findings saved to {output_path} ===")
        print("Use these results to update selectors in src/game/ modules.")


async def main():
    import argparse

    parser = argparse.ArgumentParser(description="PHANTOM UI Explorer")
    parser.add_argument("--page", help="Explore specific page only")
    parser.add_argument("--screenshot-all", action="store_true", help="Just screenshot all pages")
    parser.add_argument("--config", default="config/config.yaml", help="Config path")
    args = parser.parse_args()

    # Force headful for exploration
    config = Config(config_path=args.config)
    config._data.setdefault("browser", {})["headless"] = False

    explorer = Explorer(config)
    await explorer.run(target_page=args.page)


if __name__ == "__main__":
    asyncio.run(main())
