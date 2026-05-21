"""QuesterAgent — Quest detection, routing, and claiming."""

from __future__ import annotations

import asyncio
from typing import Any

from src.agents.base import BaseAgent
from src.utils.types import AgentName


class QuesterAgent(BaseAgent):
    """Checks all quests, claims claimable ones, logs incomplete for routing."""

    agent_name = AgentName.QUESTER

    GAME_URL = "https://www.micro.fun/"

    SELECTORS = {
        "quests_button": 'a:has-text("Quest"), button:has-text("Quest"), [data-testid="quests"]',
        "quest_item": ".quest-item, .quest-card, [data-testid='quest']",
        "quest_title": ".quest-title, .quest-name",
        "quest_claim": 'button:has-text("Claim"), button:has-text("Complete")',
    }

    async def _execute(self, **kwargs) -> dict[str, Any]:
        """Check and complete all available quests."""
        await self.browser.navigate(self.GAME_URL)
        await asyncio.sleep(2)

        if not await self.browser.safe_click(self.SELECTORS["quests_button"]):
            return {"notes": "Quests button not found"}
        await asyncio.sleep(2)

        await self.browser.screenshot("quests_overview")

        # Parse quest list
        quests = await self._read_quests()
        self.log.info("Found %d quests", len(quests))

        claimed = []
        for q in self._prioritize(quests):
            if q["status"] == "claimable":
                if await self._claim(q):
                    claimed.append(q["title"])
                    await self.memory.record_quest("daily", q["title"], "claimed")
                    self._actions += 1

        return {"notes": f"Claimed {len(claimed)} quests: {claimed}"}

    async def _read_quests(self) -> list:
        quests = []
        items = await self.browser.page.query_selector_all(self.SELECTORS["quest_item"])
        for item in items:
            quest = {"title": "", "status": "unknown", "type": "unknown", "element": item}

            title_el = await item.query_selector(self.SELECTORS["quest_title"])
            if title_el:
                quest["title"] = (await title_el.text_content() or "").strip()

            text = (await item.text_content() or "").lower()
            if "claim" in text or "ready" in text:
                quest["status"] = "claimable"
            elif "completed" in text or "done" in text:
                quest["status"] = "completed"
            else:
                quest["status"] = "incomplete"

            title_lower = quest["title"].lower()
            if any(w in title_lower for w in ["pve", "training"]):
                quest["type"] = "pve"
            elif any(w in title_lower for w in ["pvp", "battle"]):
                quest["type"] = "pvp"
            elif any(w in title_lower for w in ["like", "share", "retweet", "twitter"]):
                quest["type"] = "social"
            else:
                quest["type"] = "misc"

            quests.append(quest)
        return quests

    def _prioritize(self, quests: list) -> list:
        priority = {"claimable": 0, "incomplete": 1, "completed": 2, "unknown": 3}
        return sorted(quests, key=lambda q: priority.get(q["status"], 9))

    async def _claim(self, quest: dict) -> bool:
        try:
            el = quest.get("element")
            if el:
                btn = await el.query_selector(self.SELECTORS["quest_claim"])
                if btn:
                    await btn.click()
                    await asyncio.sleep(2)
                    return True
        except Exception:
            pass
        return False
