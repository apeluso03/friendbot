import logging
import os

from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


def _require(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise ValueError(f"Required environment variable '{name}' is not set.")
    return value


class Config:
    def __init__(self) -> None:
        self.anthropic_api_key: str = _require("ANTHROPIC_API_KEY")
        self.jwt_secret_key: str = _require("JWT_SECRET_KEY")
        self._encryption_master_key_hex: str = _require("ENCRYPTION_MASTER_KEY")
        self.stripe_secret_key: str = _require("STRIPE_SECRET_KEY")
        self.stripe_webhook_secret: str = _require("STRIPE_WEBHOOK_SECRET")
        self.stripe_price_id: str = _require("STRIPE_PRICE_ID")
        self.database_url: str = _require("DATABASE_URL")
        self.redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
        self.frontend_url: str = os.getenv("FRONTEND_URL", "http://localhost:5173")
        self.jwt_expiry_hours: int = int(os.getenv("JWT_EXPIRY_HOURS", "24"))
        self.max_example_messages: int = int(os.getenv("MAX_EXAMPLE_MESSAGES", "100"))
        self.claude_model: str = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-6")
        self.claude_max_tokens: int = int(os.getenv("CLAUDE_MAX_TOKENS", "300"))
        self.claude_temperature: float = float(os.getenv("CLAUDE_TEMPERATURE", "1.0"))
        self.log_level: str = os.getenv("LOG_LEVEL", "INFO")

    @property
    def encryption_master_key(self) -> bytes:
        return bytes.fromhex(self._encryption_master_key_hex)


cfg = Config()
