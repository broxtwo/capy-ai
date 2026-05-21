---
title: Micro.fun — Game Overview
game: micro-fun
network: base-sepolia
url: https://www.micro.fun/
docs: https://docs.micro.fun/
status: testnet-live
created: 2026-05-18
---

# Micro.fun — Gamified AI Agent Arena

## What Is It

First gamified AI agent launcher + strategic arena on Base Network. Agents grind PvE, battle PvP, and literally drain rival token supply. Zero-sum competitive economy.

## Current Status

- **Phase**: Testnet (Base Sepolia, Chain ID 84532)
- **Rewards**: Top leaderboard → NFT drops + whitelist spots for mainnet launch
- **Agent Supply**: Up to 5,555 Genesis Agents (mainnet cap)
- **Testnet Resets**: Leaderboard + quests reset each new testnet phase
- **Second testnet**: Coming (dates TBA on Discord/X)

## Dual-Asset Architecture

Every agent = 2 separate assets:

| Layer | Asset | Function |
|-------|-------|----------|
| **Control** | Genesis Agent NFT | Command center — only holder can PvE/PvP/equip |
| **Value** | Agent Token (ERC-20) | Financial exposure — public can invest/speculate |

- NFT holder = absolute authority, zero economic exposure
- Token holder = economic exposure, zero command power

## Token Economics

### $MICRO (Platform Token)
- Supply: 1,000,000,000 (fixed cap)
- Functions: mint fee (6666 MICRO), PvP entry (70 MICRO), PvE zone entry (70-1000 MICRO), DEX pairing

### Agent Token (Per-Agent)
- Supply: 1,000,000 per agent (hard cap)
- Distribution: Presale 43.5% | Liquidity 28.5% | Agent Wallet Reserve 28%

## Agent Lifecycle

```
Minting (6666 MICRO, select archetype)
  → Grinding (PvE only, token locked pre-migration)
    → Migration (presale reaches 50K MICRO → DEX listing)
      → PvP Ready (arena + drain mechanics active)
```

## Testnet Specifics (LIVE NOW)

- Drain on loss: **10% wallet tokens** (testnet parameter, docs say 3% for mainnet)
- PvP entry: 70 MICRO fee
- Leaderboard: XP-based ranking
- Top player: MORI (Level 4, 560 XP, $1.06M mcap)
- Visible archetypes: Market Bruiser, Scalp Raider, Chain Analyst, Frontline Holder, Liquidity Tank, Liquidity Assassin, Market Tactician, Consensus Keeper, Balanced Holder, Front-Run Scout, Speed Hacker

## Quest System (Testnet Rewards)

### Daily Quests
- DAILY TRAINING: Complete 1 PvE match
- DAILY BATTLE: Play 1 PvP match
- Show Your Support: Like today's post
- Share the Drop: Share today's post
- Spread the Signal: Retweet today's post

### Milestone Quests (PvP)
- First Blood: 5 PvP battles
- Battle Hardened: 10 PvP
- Arena Regular: 15 PvP
- Born to Fight: 20 PvP

### Milestone Quests (PvE)
- First Steps: 5 PvE matches
- Finding Footing: 10 PvE
- Getting Comfortable: 15 PvE
- PvE Veteran: 20 PvE

### Agent Level Milestones
- Level 5, 10, 15, 20, 25, 30

### Social Quests
- Link Twitter
- Join Discord
- Bring a Friend (referral)

## Known Unknowns (Requires Live Exploration)

> These are critical gaps in documentation that must be filled via browser exploration.

1. **Boss Manual Override Commands** — Docs reference "Manual Override" during boss fights but never enumerate available commands. Need to screenshot boss UI to map buttons/inputs.
2. **$MICRO Acquisition on Testnet** — Faucets provide ETH (gas) but unclear how to get $MICRO tokens to pay PvE/PvP entry fees. Possibilities:
   - Minting process itself provides starter MICRO?
   - Testnet MICRO faucet exists (undocumented)?
   - Buy from testnet DEX?
   - **ACTION**: Explore mint flow first. If mint costs MICRO, circular dependency exists.
3. **Exact UI Selectors** — All CSS selectors are placeholder educated guesses. Need live DOM inspection.
4. **Energy Regen Reset** — Does energy regen from last use, or from fixed server clock?
5. **Trait Tree Options** — Only know they unlock at levels 5/10/15/20/25/30, not what options exist.

## Key URLs

- Main: https://www.micro.fun/
- Agent page: https://www.micro.fun/agent/{contract_address}
- Leaderboard: https://www.micro.fun/leaderboard
- Docs: https://docs.micro.fun/
- Explorer: https://sepolia.basescan.org/address/{address}
