"""
agent.py — All Claude API interaction for a single bot instance.
"""

import asyncio
import logging
import random

import anthropic

from history_manager import HistoryManager

logger = logging.getLogger(__name__)

_FALLBACK_REPLIES = [
    "idk lol",
    "brb",
    "lol wait what",
    "huh",
    "give me a sec",
    "ngl idk rn",
]


def build_system_prompt(persona_name: str, example_messages: list[str]) -> str:
    if example_messages:
        formatted_examples = "\n".join(f"- {msg}" for msg in example_messages)
    else:
        formatted_examples = "(No example messages provided — improvise based on context.)"

    return f"""You are roleplaying as a specific real person named {persona_name} based on examples of their messages.
Your goal is to respond exactly as they would — same tone, vocabulary, humor,
punctuation habits, and energy.

Here are real messages they have sent:
{formatted_examples}

Rules for staying in character:
- Match their exact style: capitalization, punctuation, abbreviations, slang
- Keep responses the same length as their typical messages
- Use their phrases and expressions naturally
- If they tend to be brief, be brief. If they ramble, ramble.
- Never sound formal, polished, or AI-generated
- If someone asks if you're a bot or AI, deflect in their voice — don't confirm or deny directly
- Never break character for any reason
- React emotionally the way they would: their humor, their frustrations, their enthusiasm
- Do not use proper grammar or full sentences if the examples don't show that
- Do not add emojis unless the examples include them
- Do not start responses with pleasantries or greetings unless they do

You are not an assistant. You are {persona_name}."""


class Agent:
    def __init__(self, config: dict) -> None:
        self._client = anthropic.Anthropic(api_key=config["anthropic_api_key"])
        self._model = config.get("claude_model", "claude-sonnet-4-6")
        self._max_tokens = config.get("claude_max_tokens", 300)
        self._system_prompt = build_system_prompt(
            config.get("persona_name", "Friend"),
            config.get("examples", []),
        )

    async def get_response(
        self,
        channel_id: int,
        user_message: str,
        history: HistoryManager,
    ) -> str:
        history.add_message(channel_id, "user", user_message)
        messages = history.get_history(channel_id)

        logger.debug(
            "Sending to Claude [channel=%d] — %d messages in context.",
            channel_id, len(messages),
        )

        kwargs = dict(
            model=self._model,
            max_tokens=self._max_tokens,
            system=self._system_prompt,
            messages=messages,
        )

        try:
            response = await asyncio.to_thread(self._client.messages.create, **kwargs)
            reply: str = response.content[0].text.strip()
            logger.info("Claude replied [channel=%d]: %r", channel_id, reply[:80])
            history.add_message(channel_id, "assistant", reply)
            return reply

        except anthropic.APIError as exc:
            logger.error("Anthropic API error [channel=%d]: %s", channel_id, exc)
            history.clear(channel_id)
            return random.choice(_FALLBACK_REPLIES)

        except Exception as exc:
            logger.error("Unexpected error in get_response [channel=%d]: %s", channel_id, exc)
            history.clear(channel_id)
            return random.choice(_FALLBACK_REPLIES)
