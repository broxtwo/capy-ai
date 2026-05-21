# PHANTOM — Autonomous Testnet Grinder Agent

> Hermes-style multi-agent system for autonomous blockchain testnet grinding.
> v2.1 — restructured, multi-provider LLM support, encrypted wallet, structured errors.

## Current Focus

**Micro.fun** on **Base Sepolia** — gamified AI-agent arena. Five agents collaborate over a single browser to grind PvE, fight PvP, claim quests, monitor health, and complete social quests.

## Architecture

```
testnet-grinder/
├── main.py                   → Entry point (Orchestrator + Agents)
├── src/
│   ├── agents/               → 5 agents extending BaseAgent
│   │   ├── base.py           → LLM, wiki, cycle lifecycle
│   │   ├── grinder.py        → PvE zone runner
│   │   ├── fighter.py        → PvP arena runner
│   │   ├── quester.py        → Quest detection + claim
│   │   ├── watcher.py        → Health + wallet monitoring
│   │   └── socializer.py     → Twitter social quests
│   ├── orchestrator/         → Coordinator + APScheduler + Telegram
│   ├── llm/                  → Multi-provider client + ModelRouter (NEW)
│   │   ├── client.py         → Compat shim
│   │   ├── providers.py      → Anthropic / OpenAI / OpenRouter / Groq /
│   │   │                       DeepSeek / Kimi / OpenCode Go
│   │   └── model_router.py   → Per-agent model + fallback chain
│   ├── memory/sqlite.py      → Async SQLite backend
│   ├── strategy/
│   │   ├── engine.py         → Pure decision logic (counter-pick, zones, EV)
│   │   ├── meta.py           → Weekly performance review
│   │   └── audit.py          → x1-style self-audit (NEW)
│   ├── tools/                → browser, wallet_manager, rpc, faucet, notifier
│   └── utils/                → config, logger, types, retry (NEW),
│                                errors (NEW), cycle_format (NEW),
│                                debug (NEW), wallet_security (NEW)
├── config/                   → config.yaml + agents.yaml + schedule.yaml + .env
├── agents/phantom/           → SOUL.md, AGENT.md, MEMORY.md (persona)
├── knowledge-base/           → Game/network/strategy/pattern docs
├── hermes-skills/            → Skill manifests for Hermes integration
├── scripts/                  → setup, start, deploy, install_metamask
├── systemd/phantom.service   → Long-running daemon
├── tests/                    → Unit tests (71 passing)
└── archive/exploration/      → 30+ ad-hoc scripts kept for reference only
```

## Quick start

```bash
# 1. Setup (Ubuntu, on the server)
bash scripts/setup.sh

# 2. Configure env
cp config/.env.example config/.env
nano config/.env                # Telegram + LLM API keys

# 3. Wallet (encrypted keystore by default)
python setup_wallet.py          # generates wallet + writes keystore
# or import:
python setup_wallet.py --import-from stdin
# or legacy plaintext (NOT recommended):
python setup_wallet.py --legacy-plaintext

# 4. MetaMask extension
bash scripts/install_metamask.sh

# 5. Run
python main.py                  # foreground
sudo systemctl start phantom    # background
journalctl -u phantom -f        # live logs
```

## How it works

| Time | Action | Trigger |
|------|--------|---------|
| Every 30 min | Health check | Gas + reserve monitoring |
| Every 4 h | PvE run | Energy regen window |
| Every 6 h | Quest sweep | Quest reset |
| 08:00 / 20:00 UTC | PvP match | Strategic windows |
| 00:00 UTC | Daily report | Telegram summary |
| Manual | x1 self-audit | `SelfAudit(memory).run()` |

## Strategy engine (RPS counter-pick)

```
Opponent AGI → Pick INT  (unavoidable Super Crit)
Opponent STR → Pick AGI  (dodge + reflect)
Opponent VIT → Pick STR  (% HP shred)
Opponent INT → Pick VIT  (reduce crit + Enraged)
```

## Safety thresholds (single source of truth: `config/config.yaml`)

| Threshold | Default | Action |
|-----------|---------|--------|
| Reserve < 3% | game hard limit | PvP auto-disabled by game |
| Reserve < 8% | agent limit | PHANTOM stops PvP, alerts user |
| Reserve > 15% | green light | Aggressive PvP allowed |
| Gas < 0.005 ETH | critical | WatcherAgent auto-claims faucet |
| 3+ losses | tilt | PvP paused, PvE only |

## LLM providers (v2.1)

Agents pick a provider via the `<provider>/<model>` prefix in `config/agents.yaml`:

```yaml
models:
  sonnet: {id: "anthropic/claude-sonnet-4-5"}
  haiku:  {id: "anthropic/claude-haiku-4-5"}
  glm:    {id: "openrouter/zhipuai/glm-4.5-air"}
  legacy_sonnet: {id: "kr/claude-sonnet-4.6"}     # OpenCode Go (legacy)
```

Supported provider prefixes: `anthropic/`, `openai/`, `openrouter/`, `groq/`, `deepseek/`, `moonshot/`, `opencode/`, legacy `kr/`.

Per-agent fallback chain in `config/agents.yaml`. Missing API key for a provider triggers `ProviderUnavailable` and the router falls back to the next model.

## Running tests

```bash
python -m pytest tests/ -v         # full suite (71 tests, no network)
python verify_install.py           # smoke check: all imports + tests
```

## Design principles

- **Zero financial risk** — testnet only, `security.testnet_only: true` hard block.
- **Anti-flag** — randomized delays, Xvfb on server, persistent browser profile, stealth init script.
- **Fail-safe** — async retries with exponential backoff on RPC, multi-URL fallback, structured errors.
- **Encrypted at rest** — wallet key in v3 keystore, never plaintext (unless `--legacy-plaintext`).
- **Multi-provider LLM** — Anthropic-native first, OpenRouter / DeepSeek / Groq fallback; no single-vendor dependency.
- **Observable** — full logging, screenshot trail, Telegram alerts, SUPERAGENT-style cycle log (`wiki/cycle-log.md`).

## Changes vs v2.0

See [CHANGELOG.md](CHANGELOG.md) and [AUDIT.md](AUDIT.md) for the full v2.0 → v2.1 audit + refactor.
