"""FaucetClaimer — auto-claim testnet ETH from faucet providers."""

from __future__ import annotations

import asyncio
import random
from datetime import datetime, timedelta
from typing import Any

from src.utils.config import load_config
from src.utils.logger import get_logger

log = get_logger("tools.faucet")


class FaucetClaimer:
    """Automates faucet claiming with cooldown management."""

    def __init__(self, browser):
        self._browser = browser
        cfg = load_config()
        network = cfg.get("agent", {}).get("active_network", "base-sepolia")
        self._faucets = cfg.get("networks", {}).get(network, {}).get("faucets", [])
        self._last_claim: dict[str, datetime] = {}

    async def claim_best_available(self) -> str | None:
        """Try to claim from the first available faucet."""
        for faucet in self._faucets:
            name = faucet["name"]
            cooldown_hours = faucet.get("cooldown_hours", 24)

            # Check cooldown
            last = self._last_claim.get(name)
            if last and datetime.utcnow() - last < timedelta(hours=cooldown_hours):
                continue

            if await self._claim(faucet):
                self._last_claim[name] = datetime.utcnow()
                return name

        log.warning("No faucets available")
        return None

    async def _claim(self, faucet: dict) -> bool:
        """Attempt to claim from a specific faucet."""
        name = faucet["name"]
        url = faucet["url"]
        log.info("Claiming faucet: %s", name)

        try:
            await self._browser.navigate(url)
            await asyncio.sleep(3 + random.random() * 3)

            # Generic faucet interaction (varies per provider)
            claimed = await self._browser.safe_click(
                'button:has-text("Claim"), button:has-text("Request"), button:has-text("Drip")', timeout=5000
            )
            if claimed:
                await asyncio.sleep(5)
                log.info("Faucet claimed: %s", name)
                return True

        except Exception as e:
            log.error("Faucet %s failed: %s", name, e)

        return False
