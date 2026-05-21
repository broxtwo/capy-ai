"""GrinderAgent — PvE zone runner. Fully autonomous."""

from __future__ import annotations

import asyncio
import re
from typing import Any

from src.agents.base import BaseAgent
from src.utils.types import AgentName


class GrinderAgent(BaseAgent):
    """Executes PvE runs: navigate → zone → scenarios → boss → rewards."""

    agent_name = AgentName.GRINDER

    GAME_URL = "https://www.micro.fun/"

    SELECTORS = {
        "pve_button": '[data-testid="pve-button"], a:has-text("PvE"), button:has-text("PvE")',
        "zone_item": ".zone-item, .zone-card, [data-testid='zone']",
        "enter_zone": 'button:has-text("Enter"), button:has-text("Start"), button:has-text("Play")',
        "boss_fight": ".boss-fight, .combat-screen, [data-testid='combat']",
        "boss_command": 'button:has-text("Attack"), button:has-text("Defend"), button:has-text("Special")',
        "result_screen": ".result, .combat-result, [data-testid='result']",
        "result_text": ".result-text, .xp-gained, [data-testid='xp']",
        "loot_item": ".loot-item, .reward-item, [data-testid='loot']",
        "continue_button": 'button:has-text("Continue"), button:has-text("OK"), button:has-text("Done")',
        "energy_display": ".energy, [data-testid='energy'], .energy-count",
    }

    ZONE_NAMES = {
        "airdrop": "Airdrop", "pending-transaction": "Pending",
        "rugville": "Rugville", "snipebot": "SnipeBot",
        "ponzi": "Ponzi", "failed-launchpad": "Failed",
    }

    async def _execute(self, **kwargs) -> dict[str, Any]:
        """Run one PvE cycle."""
        zone = kwargs.get("zone")

        # Auto-select zone if not specified
        if not zone:
            wallet_state = await self.memory.get_latest_wallet_state() or {}
            zone = self.strategy.select_zone(wallet_state)

        self.log.info("PvE run → zone=%s", zone)

        # Navigate to game → PvE
        await self.browser.navigate(self.GAME_URL)
        await asyncio.sleep(2)

        if not await self.browser.safe_click(self.SELECTORS["pve_button"]):
            await self.browser.screenshot("pve_button_missing")
            return {"notes": "PvE button not found"}

        await asyncio.sleep(2)

        # Select zone
        display = self.ZONE_NAMES.get(zone, zone)
        clicked = await self.browser.safe_click(f'*:has-text("{display}")')
        if not clicked:
            return {"notes": f"Zone '{zone}' not found"}
        await asyncio.sleep(2)

        # Confirm entry (may trigger MetaMask)
        await self.browser.safe_click(self.SELECTORS["enter_zone"])
        await asyncio.sleep(3)
        await self._handle_metamask_if_present()

        # Handle scenarios + boss
        for _ in range(3):
            await asyncio.sleep(4)
            await self.browser.safe_click(self.SELECTORS["continue_button"], timeout=3000)

        await self.browser.wait_for_selector(self.SELECTORS["boss_fight"], timeout=15000)
        for _ in range(10):
            if await self.browser.page.query_selector(self.SELECTORS["result_screen"]):
                break
            await self.browser.safe_click(self.SELECTORS["boss_command"], timeout=3000)
            await asyncio.sleep(2)

        # Collect results
        await self.browser.wait_for_selector(self.SELECTORS["result_screen"], timeout=10000)
        await asyncio.sleep(2)
        await self.browser.screenshot(f"pve_result_{zone}")

        xp = 0
        xp_text = await self.browser.extract_text(self.SELECTORS["result_text"])
        if xp_text:
            nums = re.findall(r"\d+", xp_text)
            if nums:
                xp = int(nums[0])

        full_text = await self.browser.get_page_text()
        result = "loss" if any(w in full_text.lower() for w in ["defeat", "failed", "lost"]) else "win"

        await self.browser.safe_click(self.SELECTORS["continue_button"])

        # Record
        await self.memory.record_match(match_type="pve", result=result, zone=zone, xp_gained=xp)
        self._actions += 1

        return {"notes": f"PvE {zone}: {result}, +{xp}XP"}

    async def check_energy(self) -> int:
        """Read current energy from UI."""
        text = await self.browser.extract_text(self.SELECTORS["energy_display"])
        if text:
            try:
                return int(text.split("/")[0].strip()) if "/" in text else int(text.strip())
            except ValueError:
                pass
        return 0

    async def _handle_metamask_if_present(self):
        for page in self.browser.context.pages:
            if "chrome-extension://" in page.url and "notification" in page.url:
                await self.wallet_manager.approve_transaction()
                break
