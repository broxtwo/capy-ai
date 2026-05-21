"""SocializerAgent — Twitter social quest automation."""

from __future__ import annotations

import asyncio
import random
from typing import Any

from src.agents.base import BaseAgent
from src.utils.types import AgentName


class SocializerAgent(BaseAgent):
    """Completes social quests: like, RT, share on Twitter/X."""

    agent_name = AgentName.SOCIALIZER

    TWITTER_URL = "https://x.com"
    MICROFUN_HANDLE = "microdotfun"

    SELECTORS = {
        "like_button": '[data-testid="like"]',
        "liked_button": '[data-testid="unlike"]',
        "retweet_button": '[data-testid="retweet"]',
        "retweet_confirm": '[data-testid="retweetConfirm"]',
        "share_button": '[aria-label="Share post"]',
        "copy_link": 'text="Copy link"',
        "tweet_article": 'article[data-testid="tweet"]',
    }

    async def _execute(self, **kwargs) -> dict[str, Any]:
        """Complete all social quests."""
        results = {}

        url = f"{self.TWITTER_URL}/{self.MICROFUN_HANDLE}"
        await self.browser.navigate(url)
        await asyncio.sleep(3)

        # Check login status
        page_text = await self.browser.get_page_text()
        if "Log in" in page_text and "Sign up" in page_text:
            return {"notes": "Twitter not logged in"}

        articles = await self.browser.page.query_selector_all(self.SELECTORS["tweet_article"])
        if not articles:
            return {"notes": "No tweets found"}

        # Like
        for article in articles[:3]:
            liked = await article.query_selector(self.SELECTORS["liked_button"])
            if liked:
                continue
            like_btn = await article.query_selector(self.SELECTORS["like_button"])
            if like_btn:
                await self._delay()
                await like_btn.click()
                results["like"] = True
                self._actions += 1
                break

        await self._delay(3, 8)

        # Retweet
        for article in articles[:3]:
            rt_btn = await article.query_selector(self.SELECTORS["retweet_button"])
            if rt_btn:
                await self._delay()
                await rt_btn.click()
                await asyncio.sleep(1)
                confirm = await self.browser.page.wait_for_selector(
                    self.SELECTORS["retweet_confirm"], timeout=5000
                )
                if confirm:
                    await confirm.click()
                    results["retweet"] = True
                    self._actions += 1
                break

        await self._delay(3, 8)

        # Share (copy link)
        if articles:
            share_btn = await articles[0].query_selector(self.SELECTORS["share_button"])
            if share_btn:
                await self._delay()
                await share_btn.click()
                await asyncio.sleep(1)
                copy = await self.browser.page.wait_for_selector(
                    self.SELECTORS["copy_link"], timeout=3000
                )
                if copy:
                    await copy.click()
                    results["share"] = True
                    self._actions += 1

        return {"notes": f"Social: {results}"}

    async def _delay(self, min_s: float = 1.0, max_s: float = 3.0):
        await asyncio.sleep(min_s + random.random() * (max_s - min_s))
