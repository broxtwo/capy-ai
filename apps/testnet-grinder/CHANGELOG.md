# PHANTOM v2.1 — Changelog

## Summary

v2.0 → v2.1 is a structural cleanup + capability layer:
- Removed ~30 dead/duplicate source files.
- Added multi-provider LLM client (Anthropic native, OpenAI, OpenRouter, Groq, DeepSeek, Kimi, OpenCode Go).
- Added encrypted wallet keystore (v3) — `WALLET_PRIVATE_KEY` no longer required in `.env`.
- Added structured error types, async retry, RPC URL fallback, decimal-correct token balances.
- Added x1-style self-audit (`src/strategy/audit.py`) and x3-style debug payload (`src/utils/debug.py`).
- Added SUPERAGENT-style 3-block cycle log (`wiki/cycle-log.md`).
- Fixed system-prompt loader path bug (was reading from never-existing `docs/agents/...`).
- Test suite grew from ~35 → 71 tests.

## Deleted (dead parallel stack)

These were the v1 stack, abandoned when the project migrated to the Hermes-style `main.py` entry point. Nothing in the active code path imported them.

| Path | Reason |
|------|--------|
| `daemon.py` (root, 307 lines) | Superseded by `main.py` |
| `automation/daemon.py`, `health_check.py`, `scheduler.py` | Stub placeholders with no integration |
| `src/core/{config,logger,memory}.py` | Replaced by `src/utils/{config,logger}.py` + `src/memory/sqlite.py` |
| `src/browser/{actions,harness}.py` | Replaced by `src/tools/browser.py` |
| `src/wallet/{faucet,manager,rpc}.py` | Replaced by `src/tools/{faucet,wallet_manager,rpc}.py` |
| `src/game/{mint,pve,pvp,quests}.py` | Replaced by `src/agents/{grinder,fighter,quester}.py` |
| `src/social/twitter.py` | Replaced by `src/agents/socializer.py` |
| `src/monitor/{health,leaderboard}.py` | Replaced by `WatcherAgent` |
| `src/notify/telegram.py` | Replaced by `src/tools/notifier.py` + `src/orchestrator/telegram_interface.py` |
| `config/env.example` | Duplicate of `config/.env.example` (kept the dotfile) |

## Archived (kept under `archive/exploration/`)

30+ ad-hoc test scripts at root (`test_phase*.py`, `test_curve*.py`, `test_fight*.py`, etc.) and four exploration utilities (`explore.py`, `explore_live.py`, `intercept_api.py`, `discover_contracts.py`). Useful for debugging but not part of the runtime; moved out of the active tree to stop polluting CI / packaging.

## Added

### Multi-provider LLM (`src/llm/providers.py`)

- `MultiProviderClient` dispatches on the model-id prefix.
- Supported: `anthropic/`, `openai/`, `openrouter/`, `groq/`, `deepseek/`, `moonshot/`, `opencode/` (default), legacy `kr/` aliased to opencode.
- Anthropic uses the native Messages API (`x-api-key`, `anthropic-version` header, top-level `system` field).
- Per-provider httpx clients reused across calls.
- Missing API key → `ProviderUnavailable` → ModelRouter falls back.
- 12 new unit tests.

### Encrypted wallet (`src/utils/wallet_security.py`)

- v3 keystore (Web3 Secret Storage / scrypt) via `eth_account.Account.encrypt`.
- New `setup_wallet.py --keystore` (default) and `--import-from stdin` (avoid argv leakage).
- `--legacy-plaintext` opt-in to keep the old `WALLET_PRIVATE_KEY` flow working.
- `.env.example` updated: `WALLET_KEYSTORE_PATH` + `WALLET_PASSWORD` replace `WALLET_PRIVATE_KEY`.

### Resilience layer

- `src/utils/errors.py` — `PhantomError` hierarchy: `LLMError`, `BudgetExhausted`, `ProviderUnavailable`, `WalletError`, `RpcError`, `BrowserError`, `SelectorMiss`, `StrategyError`.
- `src/utils/retry.py` — `async_retry` decorator (exponential backoff + jitter, no extra deps).
- `src/tools/rpc.py` rewrite:
  - Multi-URL failover (uses every URL in `config.networks.<net>.rpc_urls`).
  - `@async_retry` on every read.
  - `get_token_balance` now returns a decimal-corrected float.
  - `get_token_decimals` cached per token.

### Audit + debug protocols (SUPERAGENT integration)

- `src/strategy/audit.py` — `SelfAudit(memory).run(hours=24)`:
  - Layer 1: output quality (matches in window).
  - Layer 2: execution stability (error rate).
  - Layer 3: wallet posture (gas + reserve).
  - Layer 4: loss streaks.
  - Returns structured `AuditReport` with severity-weighted health score.
- `src/utils/debug.py` — `build_debug_payload(memory)` produces a compact snapshot (recent matches, errors, wallet, last screenshot) for human/LLM review.
- `src/utils/cycle_format.py` — SUPERAGENT 3-block format (`[OUTPUT] / [NEXT] / [🔧 UPGRADE]`); agents call `self.cycle_log(...)` to append to `wiki/cycle-log.md`.

### Bug fixes

- `BaseAgent.load_system_prompt()` looked under `DOCS_DIR / "agents" / ...` which never existed. Now looks under `PROJECT_ROOT / "agents" / <name> / "AGENT.md"` with a phantom-wide fallback.
- `WatcherAgent` previously read `WALLET_ADDRESS` via `cfg.get("WALLET_ADDRESS")` which never resolved (the YAML doesn't carry top-level uppercase keys). Now env-first, then `wallet.address`.
- `ModelRouter.chat` raised `RuntimeError` on exhaustion; now raises `BudgetExhausted` so callers can distinguish budget vs. transient errors.
- `scripts/start.sh` was invoking the deleted `daemon.py`; now points at `main.py`.
- `scripts/deploy.sh` excluded `agents/`, `knowledge-base/`, `skills/`, `tools/`, `rtk/` from the rsync; those are required at runtime and now ship.

### Other

- `pyproject.toml` bumped to `2.1.0`.
- `config/agents.yaml` now uses provider-prefixed model IDs with legacy aliases preserved.
- `config/.env.example` enumerates every supported LLM provider's env key.
- `verify_install.py` extended to cover new modules.

## Not changed

- Strategy engine (`src/strategy/engine.py`) — counter-pick map, EV calc, zone selection logic unchanged. Existing 18 tests still pass.
- SQLite schema (`src/memory/sqlite.py`).
- Agent cycle lifecycle in `BaseAgent.run_cycle`.
- Telegram operator commands.
- APScheduler trigger configuration.
- Selectors / UI scraping logic for Micro.fun.
