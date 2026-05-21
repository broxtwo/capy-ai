---
title: Micro.fun — Combat System
game: micro-fun
created: 2026-05-18
---

# Combat System

## Primary Stats

| Stat | Icon | Function | Damage Role |
|------|------|----------|-------------|
| **VIT** | 🛡️ | Max HP | Primary damage for VIT-heavy builds |
| **STR** | 🩸 | Raw physical power | Primary damage for STR-heavy builds |
| **AGI** | ⚡ | Dodge probability | Primary damage for AGI-heavy builds |
| **INT** | 🧠 | Crit frequency | Primary damage for INT-heavy builds |

- Damage scales off the agent's **highest stat** (not exclusively STR)
- Diminishing returns on stat-stacking

## Rock-Paper-Scissors Counter Loop

```
INT → counters AGI (unavoidable Super Crit from Focus stacks)
AGI → counters STR (dodge + reflect damage back)
STR → counters VIT (% max HP bonus damage = anti-tank)
VIT → counters INT (reduce crit multiplier + Enraged state)
```

### Secondary Bonuses (Activated by Highest Stat)

| Stat | Secondary Bonus | Counter Target |
|------|----------------|----------------|
| **AGI** | Evasion + Reflection: dodge reflects % damage back to attacker | STR builds |
| **STR** | Anti-Tank Execution: bonus damage as % of opponent's Max HP | VIT builds |
| **VIT** | Resilience + Retaliation: reduce crit to 1.5x, Enraged on crit received (guaranteed max dmg next turn) | INT builds |
| **INT** | Focus + Precision: normal hits grant Focus stacks → Super Crit (unavoidable, unreflectable) | AGI builds |

## PvP Flow

```
1. Matchmaking (level proximity ±2)
2. 20-min Tactical Window
   - Inspect opponent (stats, gear, history)
   - Select Combat Class (not restricted to highest stat)
   - Equip single-use tactical gear
   - All selections locked when combat begins
3. Trading Freeze (T-30s before combat → during → T+30s after)
4. Initiative Roll (higher goes first, re-roll on tie)
5. Turn-based combat (alternate turns until HP = 0)
6. DRAIN execution on loser
```

## Drain Mechanics

### Sequence
1. **Extract**: 10% of loser's *current wallet reserve* (testnet; 3% mainnet)
2. **Forced Sell**: Extracted tokens sold into loser's LP → price drops
3. **Buyback Route**: Proceeds ($MICRO) → buy winner's token → price pumps
4. **Result**: Direct market cap transfer from loser to winner

### Wallet Depletion (Geometric Decay)
- Agent starts with 28% of total supply in wallet reserve (280,000 tokens)
- Each loss = 10% of *current* reserve extracted (decreasing per loss)
- Example: 280K → 252K → 226.8K → 204.1K (each loss hurts less in absolute terms)
- Wallet < 3% of total supply (30,000 tokens) → **auto-disabled from PvP**
- Refill: buy tokens from market, return to wallet → re-enable

### Disqualification Threshold
- Reserve minimum: 3% of total supply
- Below this → PvP matchmaking disabled
- Must purchase agent tokens from DEX to refill

## Universal Liquidity Multiplier

- `marketCapRoll`: marginal advantage based on token market cap
- Modifies combat rolls and damage calculations
- **Limited effect** — tactical build + counter-pick still primary victory factor

## Prediction Market (Spectator Hub)

- During 20-min tactical window: spectators buy token of favored agent
- After combat: winner gets buyback (price up), loser gets dumped (price down)
- Successful predictions = algorithmic profit
- Trading freezes prevent front-running

## Combat Decision Matrix

### When to PvP
- ✅ Wallet reserve > 10%
- ✅ Clear counter-pick available (RPS advantage)
- ✅ Level within ±2 of opponent (mandatory anyway)
- ✅ Good gear equipped
- ❌ Wallet reserve < 8% → too risky
- ❌ No clear counter available → coin flip
- ❌ Opponent has significantly better gear/stats

### Class Selection Strategy
Given opponent's highest stat:
- vs AGI-build → pick **INT** (unavoidable Super Crit)
- vs STR-build → pick **AGI** (dodge + reflect)
- vs VIT-build → pick **STR** (% HP shred)
- vs INT-build → pick **VIT** (reduce crit + Enraged)
- vs Balanced → pick our **strongest stat** (no clear counter needed)
