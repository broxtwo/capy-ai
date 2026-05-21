---
name: testnet-discovery
version: 1.0.0
agent: phantom
triggers: [weekly_scan, manual_request, new_testnet_alert]
tools: [browser-harness, social-bot]
autonomy: confirm
---

# Testnet Discovery Skill

## Purpose

Discover new testnet opportunities, evaluate their reward potential, and onboard if approved. Extensibility layer — allows PHANTOM to grow beyond Micro.fun.

## Capabilities

- `scan_twitter()` — Monitor crypto Twitter for testnet announcements
- `evaluate_testnet(url)` — Assess reward/time/risk ratio
- `onboard(game_id)` — Set up new game (wallet, faucet, first actions)
- `generate_knowledge(url)` — Create knowledge-base entry from template

## Evaluation Criteria

```python
EVALUATION_MATRIX = {
    "reward_potential": {
        "nft_airdrop": 5,        # Direct NFT reward
        "token_airdrop": 4,      # Token allocation
        "whitelist": 3,          # Priority access
        "points_unclear": 2,     # Points with unknown value
        "nothing_confirmed": 1,  # No clear reward
    },
    "time_investment": {
        "minutes_per_day": 5,    # < 10 min/day
        "low": 4,               # 10-30 min/day
        "medium": 3,            # 30-60 min/day
        "high": 2,              # 1-2 hours/day
        "extreme": 1,           # 2+ hours/day
    },
    "competition": {
        "very_early": 5,        # < 100 participants
        "early": 4,             # 100-1000
        "growing": 3,           # 1000-10000
        "crowded": 2,           # 10000-100000
        "saturated": 1,         # 100000+
    },
    "automation_feasibility": {
        "fully_automatable": 5,  # Browser automation easy
        "mostly": 4,            # Some manual steps
        "partial": 3,           # Significant manual work
        "minimal": 2,           # Mostly manual
        "impossible": 1,        # Captcha/verification heavy
    },
}

def evaluate(testnet_data: dict) -> dict:
    """Score a testnet opportunity."""
    scores = {}
    for category, options in EVALUATION_MATRIX.items():
        value = testnet_data.get(category)
        scores[category] = options.get(value, 3)
    
    total = sum(scores.values())
    max_possible = len(scores) * 5
    normalized = total / max_possible
    
    verdict = "PURSUE" if normalized > 0.65 else "MONITOR" if normalized > 0.45 else "SKIP"
    
    return {
        "scores": scores,
        "total": total,
        "normalized": normalized,
        "verdict": verdict,
    }
```

## Discovery Sources

### Twitter Monitoring
```python
TWITTER_SEARCHES = [
    "testnet launch reward",
    "testnet airdrop NFT whitelist",
    "new testnet Base network",
    "GameFi testnet early access",
    "DeFi testnet points",
]

TWITTER_ACCOUNTS = [
    # Airdrop/testnet aggregators
    "AirdropStudio",
    "TestnetAlerts",
    # Chain-specific
    "BuildOnBase",
    "base",
]
```

### Evaluation Checklist
Before recommending a new testnet:
1. Is the team verified/doxxed?
2. Is there funding/backing?
3. Is the reward structure clear?
4. Is the testnet actively maintained?
5. Can we automate the key actions?
6. What's the time commitment?
7. Is there a clear end date / reward distribution?

## Onboarding Flow

```python
async def onboard_new_testnet(self, game_data: dict):
    """Set up everything needed for a new testnet."""
    game_id = game_data["id"]
    
    # 1. Create knowledge-base entry from template
    await self._create_game_knowledge(game_id, game_data)
    
    # 2. Set up wallet for the network
    network = game_data["network"]
    if not await self.wallet.has_network(network):
        await self.wallet.add_network(network)
    
    # 3. Claim faucet for the network
    if game_data.get("faucet_url"):
        await self.wallet.claim_faucet(game_data["faucet_url"])
    
    # 4. Navigate to game and connect wallet
    await self.browser.navigate(game_data["url"])
    await self.wallet.connect()
    
    # 5. Complete initial setup (game-specific)
    # ... varies per game
    
    # 6. Update registry with new game
    return {"status": "onboarded", "game": game_id}
```

## Output

When discovery finds a promising testnet, it produces:
1. Knowledge-base page (from template)
2. Evaluation score card
3. Recommendation (PURSUE / MONITOR / SKIP)
4. If PURSUE: onboarding steps for human approval

## Current Focus

- **Active**: Micro.fun (Base Sepolia)
- **Monitoring**: Future testnet announcements from Micro.fun
- **Scanning**: Weekly for new opportunities

## Requires Human Confirmation

This skill ALWAYS requires human approval before:
- Joining a new testnet
- Creating wallet on new network
- Spending time on new platform
- Any financial action on unfamiliar contracts
