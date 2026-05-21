"""PHANTOM Testnet Grinder — Main Entry Point.

Hermes Agent Framework architecture:
  Orchestrator → Scheduler → Agents → Tools → Memory

Usage:
    python main.py                # Normal mode
    python main.py --headless     # Production (no VNC debug)
    python main.py --dry-run      # Log actions without executing
"""

from __future__ import annotations

import asyncio
import signal
import sys
from pathlib import Path

# Ensure project root on path
sys.path.insert(0, str(Path(__file__).parent))

from src.agents import GrinderAgent, FighterAgent, QuesterAgent, WatcherAgent, SocializerAgent
from src.llm.model_router import ModelRouter
from src.memory.sqlite import MemoryBackend
from src.orchestrator.core import PhantomOrchestrator
from src.orchestrator.telegram_interface import TelegramInterface
from src.strategy.engine import StrategyEngine
from src.tools.browser import BrowserHarness
from src.tools.faucet import FaucetClaimer
from src.tools.notifier import TelegramNotifier
from src.tools.rpc import RpcClient
from src.tools.wallet_manager import WalletManager
from src.utils.config import load_env
from src.utils.logger import get_logger

log = get_logger("main")


async def main() -> None:
    """Initialize all components and run the PHANTOM system."""
    log.info("=" * 50)
    log.info("PHANTOM Testnet Grinder — Starting...")
    log.info("=" * 50)

    # Load environment
    load_env()

    # Initialize shared tools
    log.info("Initializing tools...")
    memory = MemoryBackend()
    await memory.connect()

    browser = BrowserHarness()
    await browser.launch()

    wallet_manager = WalletManager(browser.context)
    rpc = RpcClient()
    faucet = FaucetClaimer(browser)
    notifier = TelegramNotifier()
    strategy = StrategyEngine(memory)

    # Shared tools dict — injected into all agents
    tools = {
        "browser": browser,
        "memory": memory,
        "rpc": rpc,
        "faucet": faucet,
        "notifier": notifier,
        "strategy": strategy,
        "wallet_manager": wallet_manager,
    }

    # Initialize model router
    router = ModelRouter()

    # Initialize orchestrator
    orch = PhantomOrchestrator(router)

    # Register all agents
    orch.register_agent(WatcherAgent(router, **tools))
    orch.register_agent(GrinderAgent(router, **tools))
    orch.register_agent(FighterAgent(router, **tools))
    orch.register_agent(QuesterAgent(router, **tools))
    orch.register_agent(SocializerAgent(router, **tools))

    # Initialize Telegram interface
    tg = TelegramInterface(orch)

    # Start
    await orch.start()
    await tg.start()

    # Keep running
    stop_event = asyncio.Event()

    def _signal_handler():
        log.info("Shutdown signal received")
        stop_event.set()

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, _signal_handler)
        except NotImplementedError:
            pass  # Windows

    log.info("PHANTOM running. Press Ctrl+C to stop.")

    try:
        await stop_event.wait()
    except KeyboardInterrupt:
        pass
    finally:
        log.info("Shutting down...")
        await tg.stop()
        await orch.shutdown()
        await memory.close()
        await notifier.close()
        log.info("Goodbye.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
