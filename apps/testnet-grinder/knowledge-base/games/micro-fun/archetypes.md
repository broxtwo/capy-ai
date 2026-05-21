---
title: Micro.fun — Archetypes & Traits
game: micro-fun
created: 2026-05-18
---

# Agent Archetypes & Build System

## Genesis Agent Basics

- **Max Supply**: 5,555 agents (mainnet)
- **Level Cap**: 30
- **Mint Cost**: 6,666 $MICRO
- **Archetype**: Chosen at mint — PERMANENT, cannot be changed

## Known Archetypes (from live testnet)

| Archetype | Likely Focus | Observed Count |
|-----------|-------------|----------------|
| Market Bruiser | STR/VIT | High (most common) |
| Scalp Raider | AGI/INT | Medium |
| Chain Analyst | INT | Medium |
| Frontline Holder | VIT | Low |
| Liquidity Tank | VIT/STR | Low |
| Liquidity Assassin | AGI/STR | Low |
| Market Tactician | INT/AGI | Medium |
| Consensus Keeper | VIT/INT | Low |
| Balanced Holder | All equal | Low |
| Front-Run Scout | AGI | Low |
| Speed Hacker | AGI/INT | Low |

*Note: 16 total archetypes exist per docs. Above are 11 observed on live testnet. 5 unknown.*

## Archetype Impact

- Determines AI behavior in PvE scenarios (alignment = max XP)
- Permanent personality — cannot be respecced
- Influences optimal build path (natural stat synergy)
- Does NOT restrict Combat Class selection in PvP

## Trait Trees

### Milestone Levels
At levels 5, 10, 15, 20, 25, 30 — choose 1 of 2 trait options.

- Each choice is **PERMANENT** — no respec
- Total: 6 trait decisions over agent lifetime
- Creates 64 possible trait combinations (2^6)

### Trait Strategy
- **PvP-focused**: Maximize counter-play potential (flexibility)
- **PvE-focused**: Maximize XP gain and zone efficiency
- **Hybrid**: Balance between combat and grinding

## Stat Allocation

### Diminishing Returns
- Stacking single stat gives diminishing marginal returns
- Balanced builds avoid DR but sacrifice specialization
- Optimal: moderate specialization (primary stat + secondary support)

### Build Archetypes

| Build | Primary | Secondary | Strength | Weakness |
|-------|---------|-----------|----------|----------|
| **Glass Cannon INT** | INT | AGI | Super Crits, burst | Low HP, VIT counters |
| **Evasion Tank AGI** | AGI | VIT | Dodge + reflect | INT unavoidable crits |
| **Bruiser STR** | STR | VIT | Anti-tank, raw DMG | AGI dodge/reflect |
| **Juggernaut VIT** | VIT | STR | Huge HP, retaliator | STR % HP shred |
| **Balanced** | Even | Even | No hard counter | No hard advantage |

## Archetype Selection Guide (For New Agent)

### Factors
1. **Meta analysis**: What are top players using? Counter it.
2. **Testnet competition**: What's rare? Less mirror-match risk.
3. **Playstyle**: Do you want hands-off PvE (high alignment) or manual PvP focus?
4. **Long-term**: Archetype is permanent — pick for the endgame meta.

### Current Testnet Meta Recommendation
```
IF many Market Bruiser/STR builds in meta:
  → Pick AGI-focused archetype (Scalp Raider, Speed Hacker)
  → Counter: AGI reflects STR damage

IF many AGI builds appear:
  → Pick INT-focused archetype (Chain Analyst, Market Tactician)
  → Counter: INT Super Crit unavoidable

IF meta is mixed/balanced:
  → Pick archetype with natural INT/AGI flexibility
  → Allows adapting combat class per matchup
```

## Build Optimization Algorithm

```python
def optimize_build(archetype, current_stats, available_points, meta_snapshot):
    """
    Allocate stat points optimally.
    """
    # Identify primary stat (what archetype synergizes with)
    primary = archetype_primary_stat(archetype)
    
    # Check meta - what are we likely fighting?
    common_opponents = meta_snapshot["top_builds"]
    
    # Calculate ideal stat distribution
    # Primary stat: 50-60% of total points (avoid DR ceiling)
    # Counter stat: 20-30% (handle most common opponents)
    # HP backup: 10-20% (survivability floor)
    
    primary_alloc = min(available_points * 0.55, DR_THRESHOLD[primary])
    counter_alloc = available_points * 0.25
    vit_floor = available_points * 0.20
    
    return {
        primary: primary_alloc,
        counter_stat_for(common_opponents): counter_alloc,
        "VIT": vit_floor
    }
```
