"""
config.py — Bot-level config for standalone / local dev mode.

In production, config is injected by runner.py as a dict.
This module is only used when running bot.py directly for testing.
"""

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()


def _require(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise ValueError(f"Required environment variable '{name}' is not set.")
    return value


@dataclass
class BotConfig:
    discord_token: str = field(default_factory=lambda: _require("DISCORD_TOKEN"))
    anthropic_api_key: str = field(default_factory=lambda: _require("ANTHROPIC_API_KEY"))
    persona_name: str = field(default_factory=lambda: os.getenv("PERSONA_NAME", "Friend"))
    response_mode: str = field(default_factory=lambda: os.getenv("BOT_RESPONSE_MODE", "mention"))
    random_response_chance: float = field(default_factory=lambda: float(os.getenv("RANDOM_RESPONSE_CHANCE", "0.3")))
    max_history_messages: int = field(default_factory=lambda: int(os.getenv("MAX_HISTORY_MESSAGES", "20")))
    max_example_messages: int = field(default_factory=lambda: int(os.getenv("MAX_EXAMPLE_MESSAGES", "100")))
    claude_model: str = field(default_factory=lambda: os.getenv("CLAUDE_MODEL", "claude-sonnet-4-6"))
    claude_max_tokens: int = field(default_factory=lambda: int(os.getenv("CLAUDE_MAX_TOKENS", "300")))
    log_level: str = field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO"))
    examples: list = field(default_factory=list)


cfg = BotConfig()
