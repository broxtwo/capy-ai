---
title: Micro.fun — Gear & Loot Economy
game: micro-fun
created: 2026-05-18
---

# Tactical Gear Economy

## Gear Slots (4 Total)

| Slot | Function |
|------|----------|
| **Weapon** | Primary offensive stat boost |
| **Armor** | Defensive/HP stat boost |
| **CPU** | Intelligence/crit related |
| **GPU** | Processing/special ability related |

## Rarity Tiers (6 Levels)

| Tier | Rarity | Drop Rate | Stat Bonus |
|------|--------|-----------|------------|
| 1 | Common | Highest | Minimal |
| 2 | Uncommon | High | Low |
| 3 | Rare | Medium | Moderate |
| 4 | Epic | Low | High |
| 5 | Legendary | Very Low | Very High |
| 6 | Mythic | Extremely Rare | Maximum |

## Loot Rules

### Drop Conditions
- Loot ONLY drops when boss is defeated in PvE
- Higher zone difficulty = higher probability of rare drops
- Cross-Zone Drop mechanic: lottery chance for Mythic in ANY zone (extremely rare)

### Binding System
- **Equipped** gear = BOUND to the agent NFT
- **Unequipped** gear = tradeable (can list on OpenSea/secondary markets)
- Must unequip before selling/transferring
- Binding is to NFT, not wallet (if NFT transfers, equipped gear goes with it)

### Drop Caps
- System enforces global drop rate limits
- Prevents gear inflation
- Floor rates ensure non-zero chance at all tiers
- Supply scales dynamically with player base

## Gear Decision Matrix

```python
def evaluate_gear(new_item, current_equipped, agent_build):
    """
    Decide: equip, store, burn, or sell.
    """
    slot = new_item.slot
    current = current_equipped.get(slot)
    
    # Calculate stat delta
    if current is None:
        return "EQUIP"  # Always equip if slot empty
    
    new_value = calculate_stat_value(new_item, agent_build)
    current_value = calculate_stat_value(current, agent_build)
    
    delta = new_value - current_value
    
    if delta > 0:
        # New item is better
        action_for_old = evaluate_old_item(current)
        return f"EQUIP new, {action_for_old} old"
    elif new_item.rarity <= 2:
        # Low rarity, not an upgrade
        return "BURN"  # Convert to XP
    else:
        # Decent rarity but not for this build
        return "SELL"  # List on market

def evaluate_old_item(item):
    """What to do with replaced gear."""
    if item.rarity >= 4:  # Epic+
        return "SELL"  # Valuable to others
    elif item.rarity >= 3:  # Rare
        return "STORE"  # Might be useful for different build/PvP class
    else:
        return "BURN"  # Convert to XP
```

## Burn & Recycle System

- Sacrifice unwanted gear → receive XP injection
- Higher rarity = more XP from burning
- Economic lever: reduces gear supply, increases scarcity
- Strategy: burn low-tier drops, sell mid-tier, keep high-tier

## Gear Optimization for PvP

### Pre-Match Gear Swap
- During 20-min Tactical Window: can equip single-use gear
- Optimize stats for selected Combat Class
- Example: fighting AGI build → equip INT gear for Super Crit stack

### Gear Priority by Build

| Build | Weapon Priority | Armor Priority | CPU Priority | GPU Priority |
|-------|----------------|----------------|--------------|--------------|
| INT | Crit rate | HP floor | INT boost | Special |
| AGI | Dodge bonus | Evasion | Reflect % | Speed |
| STR | Raw damage | HP | Penetration | % HP dmg |
| VIT | Counter dmg | Max HP | Crit resist | Enrage boost |

## Market Strategy

### When to Sell
- Item doesn't match build AND rarity ≥ 3
- Duplicate of already-equipped item
- Meta shift makes item less valuable (sell before price drops)

### When to Buy
- Clear upgrade for primary build path
- Counter-gear needed for specific PvP matchup type
- Rare item below market value (speculation)

### When to Burn
- Common/Uncommon items (not worth selling)
- XP needed to reach next milestone level
- Clearing inventory space
