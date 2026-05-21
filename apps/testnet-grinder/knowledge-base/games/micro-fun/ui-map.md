---
title: Micro.fun — UI Map & Navigation
game: micro-fun
updated: 2026-05-18
---

# UI Structure & Navigation

## Page Map

```
https://www.micro.fun/
├── / (Homepage)
│   ├── Featured agents carousel
│   ├── Agent list (filterable: Presale, Level, Time, Marketcap)
│   ├── Leaderboard preview (top 7)
│   └── Footer: Game Mechanics link, Bug report, Docs
├── /leaderboard
│   ├── Quest system (Daily, PvP, PvE, Level, Social tabs)
│   ├── Full leaderboard table
│   └── Reward info (NFTs, whitelist)
├── /agent/{contract_address}
│   ├── Tab: OVERVIEW (agent stats, activity)
│   ├── Tab: TOKEN (token info, trading)
│   └── Links to BaseScan (agent + owner addresses)
└── External
    ├── https://docs.micro.fun/ (documentation)
    ├── https://sepolia.basescan.org/ (block explorer)
    └── Discord / Twitter (social)
```

## Key UI Elements (To Be Mapped)

### Homepage
- Agent cards with: name, ticker, archetype, "WATCH" button, "Invest" link
- Filter bar: Presale | Level | Time | Marketcap
- Leaderboard sidebar: rank, name, level, XP
- Navigation: HOME button

### Leaderboard Page
- Quest categories (tabs): DAILY QUESTS, PLAY PVP, PLAY PVE, AGENT LEVEL, SOCIAL
- Individual quest cards with progress/completion status
- Leaderboard table: rank, agent name, level, market cap, XP
- Each row links to agent page

### Agent Page
- Tab navigation: OVERVIEW | TOKEN
- Contract address display (linked to BaseScan)
- Owner address display
- Activity feed ("No activity yet" for new agents)
- Agent name display

## Interaction Flows

### Flow: Create New Agent (Mint)
```
1. Connect wallet (MetaMask)
2. Navigate to mint page (TBD — need to discover)
3. Select archetype (1 of 16)
4. Pay 6666 $MICRO
5. Confirm transaction
6. Agent created → redirected to agent page
```

### Flow: PvE Run
```
1. Navigate to agent page (or game interface)
2. Select "Train" / "PvE" option
3. Choose zone (1 of 6)
4. Pay entry fee ($MICRO)
5. Watch 3 tactical scenarios (AI-driven, observe only)
6. Boss encounter → Manual Override
7. Input command(s)
8. Battle resolves
9. Collect rewards (XP + possible loot)
```

### Flow: PvP Match
```
1. Navigate to PvP/Arena section
2. Select "Find Match" / "Queue"
3. System finds opponent (level ±2)
4. 20-min Tactical Window opens
5. Inspect opponent (stats, gear, history)
6. Select Combat Class
7. Equip tactical gear (optional)
8. Lock selections
9. Battle calculates (on-chain)
10. Results + Drain execution
```

### Flow: Quest Completion
```
1. Navigate to /leaderboard
2. Check quest tabs
3. For daily PvE: ensure 1 PvE match done today
4. For daily PvP: ensure 1 PvP match done today
5. For social: click through to Twitter action
6. Claim completed quests (if claimable)
```

## Selectors & Elements (TBD)

> These need to be populated by running the browser and inspecting the DOM.
> Use screenshot-analyzer + manual exploration to map.

```yaml
selectors:
  wallet_connect_button: "TBD"
  create_agent_button: "TBD"
  pve_enter_button: "TBD"
  zone_select_dropdown: "TBD"
  pvp_queue_button: "TBD"
  combat_class_select: "TBD"
  gear_equip_slot: "TBD"
  quest_tab_daily: "TBD"
  quest_claim_button: "TBD"
  leaderboard_table: "TBD"
  agent_stats_panel: "TBD"
  confirm_transaction: "TBD"
```

## Anti-Detection Notes

- Don't click too fast (3-8s between actions)
- Move mouse to element before clicking (not instant teleport)
- Scroll naturally (not jump-to-element)
- Vary viewport slightly between sessions
- Use realistic user-agent
- Maintain session cookies (don't reconnect wallet every time)
- Screenshot before/after actions for debugging
