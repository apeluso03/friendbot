"""
history_manager.py — Per-channel rolling conversation history for Claude context.
"""

import logging
from collections import defaultdict, deque

logger = logging.getLogger(__name__)


class HistoryManager:
    """
    Stores the last N messages per Discord channel_id.

    Each entry is {"role": "user"|"assistant", "content": str}, ready
    to be passed directly to the Anthropic messages array.
    """

    def __init__(self, max_messages: int = 20) -> None:
        self._max = max_messages
        self._histories: dict[int, deque[dict[str, str]]] = defaultdict(
            lambda: deque(maxlen=self._max)
        )

    def add_message(self, channel_id: int, role: str, content: str) -> None:
        if role not in ("user", "assistant"):
            raise ValueError(f"Invalid role '{role}' — must be 'user' or 'assistant'.")
        self._histories[channel_id].append({"role": role, "content": content})
        logger.debug(
            "History [channel=%d] +%s message. Total: %d/%d",
            channel_id, role, len(self._histories[channel_id]), self._max,
        )

    def get_history(self, channel_id: int) -> list[dict[str, str]]:
        return list(self._histories[channel_id])

    def clear(self, channel_id: int) -> None:
        if channel_id in self._histories:
            self._histories[channel_id].clear()
            logger.info("History cleared for channel %d.", channel_id)
