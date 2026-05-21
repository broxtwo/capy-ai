---
name: PHANTOM
framework: hermes-agent
version: 1.0.0
created: 2026-05-18
---

# Agent Operational Configuration

## Models

| Role | Model | Usage |
|------|-------|-------|
| **Strategy** | kr/claude-sonnet-4.6 | PvP decisions, build optimization, meta analysis |
| **Routine** | kr/claude-haiku-4.5 | PvE execution, quest completion, monitoring |
| **Vision** | kr/claude-sonnet-4.6 | Screenshot analysis, UI element detection |
| **Fallback** | kr/glm-5 | If primary models unavailable |

## Behavior

```yaml
execution_mode: autonomous
log_level: info
retry_on_failure: true
max_retries: 3
retry_delay_ms: 5000
cooldown_between_actions_ms: [3000, 8000]  # randomized range
session_timeout_minutes: 120
crash_recovery: true
state_persistence: sqlite
```

## Approval Matrix

### auto_approve (execute immediately, no confirmation)
- `pve_run` — Enter PvE zone, handle scenarios, fight boss
- `quest_check` — Check quest status
- `quest_complete_pve` — Complete PvE-related quests
- `faucet_claim` — Claim testnet tokens from faucet
- `screenshot_capture` — Take screenshot for state analysis
- `balance_check` — Query wallet/token balances
- `energy_check` — Check energy/cooldown status
- `leaderboard_check` — Check current position

### log_only (execute, log for review)
- `pvp_match` — Enter PvP matchmaking and fight
- `gear_equip` — Equip gear to agent
- `gear_burn` — Burn gear for XP
- `gear_sell` — List gear for sale
- `build_select_trait` — Choose trait at milestone
- `combat_class_select` — Pick combat class for PvP
- `social_quest` — Like/RT/Share for social quests
- `strategy_adjust` — Modify strategy parameters

### require_human (wait for confirmation)
- `new_testnet_join` — First time joining a new testnet
- `wallet_create` — Create or import wallet
- `mainnet_action` — Any mainnet-related action (BLOCK)
- `unknown_transaction` — Unrecognized tx request
- `ui_anomaly` — UI doesn't match known patterns
- `high_risk_pvp` — PvP when wallet reserve <8%

## Schedule

```yaml
cycles:
  pve:
    interval: "0 */4 * * *"  # Every 4 hours (aligned with energy regen)
    priority: 1
    condition: "energy > 0"
    
  quest_daily:
    interval: "0 */6 * * *"  # Every 6 hours
    priority: 2
    condition: "daily_quests_incomplete"
    
  pvp:
    times: ["08:00", "20:00"]  # 2x daily UTC
    priority: 3
    condition: "pvp_ready AND wallet_health > 0.10"
    
  health_check:
    interval: "*/30 * * * *"  # Every 30 minutes
    priority: 0  # Highest
    condition: "always"
    
  meta_review:
    interval: "0 0 * * *"  # Daily midnight UTC
    priority: 4
    condition: "always"
    
  testnet_scan:
    interval: "0 12 * * 1"  # Weekly Monday noon
    priority: 5
    condition: "manual_or_scheduled"
```

## Platform Configuration

```yaml
browser:
  engine: chromium
  headless: false  # true for production
  viewport: [1920, 1080]
  user_agent: "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
  locale: "en-US"
  timezone: "Asia/Jakarta"
  extensions:
    - metamask-flask  # testnet-compatible MetaMask

wallet:
  type: metamask-flask
  network: base-sepolia
  chain_id: 84532
  rpc_url: "https://sepolia.base.org"
  explorer: "https://sepolia.basescan.org"

notifications:
  platform: telegram
  bot_token: "${TELEGRAM_BOT_TOKEN}"
  chat_id: "${TELEGRAM_CHAT_ID}"
  alert_on:
    - wallet_health_critical  # <5%
    - pvp_loss_streak         # 3+ consecutive losses
    - error_unrecoverable     # Agent can't self-recover
    - new_testnet_found       # Potential opportunity
    - daily_summary           # End of day report
```

## Terminal

```yaml
shell: powershell  # Windows
working_dir: "./testnet-grinder/"
env_file: "./config/.env"
```

## Memory

```yaml
persist: true
backend: sqlite
location: "./data/phantom.db"
max_history: 10000  # entries
backup_interval: daily
export_format: json
```

## Security

```yaml
wallet_encryption: aes-256-gcm
key_derivation: argon2id
no_plaintext_keys: true
screenshot_redact:
  - private_key
  - seed_phrase
  - full_wallet_address  # show only first6...last4
session_isolation: true
cookie_persistence: encrypted_file
```

## Resource Limits

```yaml
max_concurrent_browsers: 1
max_screenshots_per_hour: 60
max_transactions_per_hour: 30
max_api_calls_per_minute: 10
gas_budget_per_day: 0.1  # ETH (testnet)
vision_api_budget_per_day: 50  # calls
```

## Game-Specific Config (Micro.fun)

```yaml
micro_fun:
  url: "https://www.micro.fun/"
  network: base-sepolia
  agent_address: null  # Set after minting
  token_address: null  # Set after migration
  
  pve:
    preferred_zones: ["airdrop", "pending-transaction", "rugville"]  # Start low
    max_stress_before_rest: 2  # Don't accumulate max stress
    boss_strategy: "aggressive"  # aggressive / defensive / balanced
    
  pvp:
    min_wallet_reserve: 0.10  # 10% minimum before entering PvP
    preferred_class: "counter"  # always counter-pick opponent
    batch_matches: false  # single match at a time for safety
    
  build:
    primary_stat: null  # Determined by archetype choice
    trait_priority: "pvp_focused"  # pvp_focused / pve_focused / balanced
    
  quests:
    prioritize: ["daily_training", "daily_battle", "social"]
    social_enabled: true
```
