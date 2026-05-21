---
title: Micro.fun — PvE Zones & Energy
game: micro-fun
created: 2026-05-18
---

# PvE Growth Layer

## Energy System

- **Max Energy**: 6 units (= 6 runs per 24h)
- **Regeneration**: 1 energy per 4 hours
- **No overflow**: Energy caps at max, doesn't bank beyond 6
- **Implication**: Must run every 4h to maximize efficiency

### Optimal Schedule (UTC)
```
00:00 → Run 1
04:00 → Run 2
08:00 → Run 3
12:00 → Run 4
16:00 → Run 5
20:00 → Run 6
```

## Zones (Ascending Difficulty & Cost)

| # | Zone (Display) | ID (code key) | Cost ($MICRO) | Difficulty | Best For |
|---|------|---|---------------|------------|----------|
| 1 | Airdrop Farm | `airdrop` | 70 | Lowest | New agents, safe XP |
| 2 | Pending Transaction | `pending-transaction` | 130 | Low | Early grinding |
| 3 | Rugville | `rugville` | 270 | Medium | Mid-level agents |
| 4 | SnipeBot Alley | `snipebot` | 400 | High | Experienced agents |
| 5 | Ponzi Zone | `ponzi` | 670 | Very High | Strong builds, elite gear |
| 6 | Failed Launchpad | `failed-launchpad` | 1000 | Maximum | Endgame, best loot |

> **Note**: Code keys (strategy-engine, config.yaml) use kebab-case IDs. UI display names may differ — always match by zone number or cost if selectors use display text.

## Zone Selection Strategy

```python
def select_zone(agent_level, wallet_micro, stress_level, gear_need):
    """
    Pick optimal zone based on current state.
    """
    # Safety first: don't enter zones we can't afford multiple times
    affordable = [z for z in ZONES if z.cost * 3 <= wallet_micro]
    
    # If stress is high, go lower zone (boss will be harder)
    if stress_level >= 2:
        return affordable[0]  # Lowest affordable zone
    
    # Higher zones = better loot but higher cost
    # XP/MICRO efficiency matters
    if gear_need == "high":
        return affordable[-1]  # Highest for best loot chance
    
    # Default: highest affordable with good win probability
    return affordable[min(agent_level // 5, len(affordable) - 1)]
```

## PvE Run Structure

### Phase 1: Zone Entry
- Pay $MICRO entry fee
- Agent enters zone environment

### Phase 2: Tactical Scenarios (×3)
- Agent faces 3 sequential scenarios
- AI archetype reacts **autonomously** based on personality
- **Aligned response** (matches archetype) = max XP, 0 stress
- **Misaligned response** = min XP, +1 stress
- Player has NO control during scenarios

### Phase 3: Boss Encounter
- **Manual Override activated** — player takes direct control
- Input strategic commands to the agent
- Boss difficulty scaled by:
  - Zone difficulty base
  - Accumulated stress (multiplier)
  - Agent level (scaling)

### Boss Strategy Options
```
AGGRESSIVE: Maximize damage output, accept more damage taken
DEFENSIVE: Minimize damage taken, slower kill
BALANCED: Equal offense/defense
COUNTER: Adapt to boss type (if identifiable)
```

## Stress Mechanics

| Stress | Effect |
|--------|--------|
| 0 | No penalty — optimal runs |
| 1 | Boss +1 difficulty modifier |
| 2 | Boss +2 difficulty modifier |
| 3 (MAX) | Boss at maximum difficulty — avoid if possible |

- Stress accumulates from misaligned scenario responses
- Strategy: pick archetype that aligns naturally with desired playstyle

## Rewards

- **XP**: Always granted (win or lose), amount based on scenarios + boss
- **Loot**: Only drops if boss is defeated
- **Loot quality**: Scales with zone difficulty
- **Cross-Zone Drop**: Lottery chance for Mythic/Legendary even in low zones (very rare)

## PvE Automation Priorities

1. **Never waste energy** — run every 4h without fail
2. **Track stress** — stay at 0-1 if possible, avoid max
3. **Boss fight** — this is the critical manual input moment
4. **Zone selection** — balance cost vs reward vs win probability
5. **Gear evaluation** — immediately assess drops after each run
