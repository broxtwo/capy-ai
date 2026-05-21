---
title: PHANTOM Skill Registry
version: 1.0.0
agent: phantom
created: 2026-05-18
---

# Skill Registry

## Routing Table

| Intent / Trigger | Skill | Priority | Autonomy |
|-----------------|-------|----------|----------|
| "energy available" / timer 4h | game-execution (PvE) | 1 | auto |
| "daily quest incomplete" / timer 6h | quest-completion | 2 | auto |
| "pvp window" / timer 2x daily | game-execution (PvP) | 3 | log |
| "social quest pending" | social-engagement | 4 | log |
| "health check" / timer 30min | progress-monitor | 0 | auto |
| "navigate to page" | browser-automation | — | auto |
| "connect wallet" / "sign tx" | wallet-operations | — | auto |
| "analyze matchup" / "pick class" | strategy-engine | — | auto |
| "new testnet found" / weekly scan | testnet-discovery | 5 | confirm |

## Skill Dependencies

```
game-execution
  ├── browser-automation (navigates, clicks, screenshots)
  ├── wallet-operations (signs transactions)
  └── strategy-engine (decides zone, class, gear)

quest-completion
  ├── browser-automation (navigates quest UI)
  ├── game-execution (triggers PvE/PvP if needed)
  └── social-engagement (for social quests)

progress-monitor
  ├── browser-automation (reads leaderboard)
  └── wallet-operations (checks balances)

testnet-discovery
  ├── social-engagement (monitors Twitter/Discord)
  └── browser-automation (explores new sites)
```

## Execution Flow

```
TRIGGER → Route to Skill → Skill calls sub-skills → Execute → Record → Sleep

Example: Energy available
  1. progress-monitor detects energy > 0
  2. Routes to game-execution.pve_run()
  3. game-execution calls strategy-engine.select_zone()
  4. game-execution calls browser-automation.navigate(zone_url)
  5. game-execution calls wallet-operations.approve_tx(entry_fee)
  6. game-execution handles scenarios + boss fight
  7. Results recorded in memory
  8. Daemon sleeps until next trigger
```

## Cross-Skill Workflows

### Full PvE Cycle
```
progress-monitor.check_energy()
  → strategy-engine.select_zone(state)
    → browser-automation.navigate(game_url)
      → wallet-operations.ensure_connected()
        → game-execution.enter_pve(zone)
          → game-execution.handle_boss(strategy)
            → game-execution.collect_rewards()
              → strategy-engine.evaluate_gear(loot)
                → progress-monitor.update_state()
```

### Full PvP Cycle
```
progress-monitor.check_pvp_ready()
  → strategy-engine.should_pvp(state)
    → game-execution.queue_match()
      → strategy-engine.analyze_opponent(stats)
        → strategy-engine.select_combat_class(counter)
          → game-execution.equip_gear(optimal)
            → game-execution.lock_selections()
              → game-execution.wait_for_result()
                → progress-monitor.update_state()
```

### Daily Quest Sweep
```
quest-completion.check_all_quests()
  → IF pve_daily_incomplete: game-execution.pve_run()
  → IF pvp_daily_incomplete: game-execution.pvp_run()
  → IF social_incomplete: social-engagement.complete_social()
  → quest-completion.claim_rewards()
```

## Skill Versioning

All skills follow semver. Breaking changes require REGISTRY update.

| Skill | Version | Last Updated |
|-------|---------|--------------|
| browser-automation | 1.0.0 | 2026-05-18 |
| wallet-operations | 1.0.0 | 2026-05-18 |
| game-execution | 1.0.0 | 2026-05-18 |
| quest-completion | 1.0.0 | 2026-05-18 |
| strategy-engine | 1.0.0 | 2026-05-18 |
| social-engagement | 1.0.0 | 2026-05-18 |
| progress-monitor | 1.0.0 | 2026-05-18 |
| testnet-discovery | 1.0.0 | 2026-05-18 |
