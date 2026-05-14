"""
runner.py — Multi-tenant bot orchestrator.

Manages one subprocess per active user. Each process runs an independent
Discord bot with its own config, history, and agent state.
"""

import logging
import multiprocessing
import os
import sys

logger = logging.getLogger(__name__)

# Registry of running bot processes: {user_id: Process}
_running_bots: dict[str, multiprocessing.Process] = {}


def _run_bot_process(config: dict) -> None:
    """Subprocess entry point — importable at module level for Windows spawn."""
    sys.path.insert(0, os.path.dirname(__file__))
    from bot import run_bot
    run_bot(config)


def start_bot(user_id: str, config: dict) -> None:
    """
    Spawn a new Process running the Discord bot with the given config.

    Raises RuntimeError if a bot is already running for this user_id.
    """
    if user_id in _running_bots and _running_bots[user_id].is_alive():
        raise RuntimeError(f"Bot is already running for user {user_id}.")

    # Inject shared platform credentials from environment
    config = {
        **config,
        "anthropic_api_key": os.getenv("ANTHROPIC_API_KEY", ""),
        "claude_model": os.getenv("CLAUDE_MODEL", "claude-sonnet-4-6"),
        "claude_max_tokens": int(os.getenv("CLAUDE_MAX_TOKENS", "300")),
        "log_level": os.getenv("LOG_LEVEL", "INFO"),
    }

    process = multiprocessing.Process(
        target=_run_bot_process,
        args=(config,),
        name=f"friendbot-{user_id}",
        daemon=True,
    )
    process.start()
    _running_bots[user_id] = process
    logger.info("Bot started for user %s (pid=%s).", user_id, process.pid)


def stop_bot(user_id: str) -> None:
    """
    Terminate the bot process for user_id.
    Graceful: terminate + wait 5s, then kill if still alive.

    Raises KeyError if no bot is running for this user.
    """
    if user_id not in _running_bots:
        raise KeyError(f"No bot running for user {user_id}.")

    process = _running_bots.pop(user_id)
    if process.is_alive():
        process.terminate()
        process.join(timeout=5)
        if process.is_alive():
            process.kill()
            process.join(timeout=2)
        logger.info("Bot stopped for user %s.", user_id)
    else:
        logger.info("Bot for user %s was already dead.", user_id)


def is_running(user_id: str) -> bool:
    """Return True if a live process exists for user_id."""
    process = _running_bots.get(user_id)
    return process is not None and process.is_alive()


def restart_bot(user_id: str, config: dict) -> None:
    """Stop (if running) then start. Used when config is updated."""
    try:
        stop_bot(user_id)
    except KeyError:
        pass
    start_bot(user_id, config)


def cleanup_dead_processes() -> list[str]:
    """
    Remove dead processes from the registry and return their user IDs.
    Call periodically to detect unexpected crashes.
    """
    dead = [uid for uid, p in _running_bots.items() if not p.is_alive()]
    for uid in dead:
        del _running_bots[uid]
        logger.error("Bot process for user %s died unexpectedly.", uid)
    return dead
