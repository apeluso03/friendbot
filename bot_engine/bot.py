"""
bot.py — Discord client setup, event handlers, and bot commands.

Accepts a config dict injected by runner.py (multi-tenant mode) or
reads from env via config.py (local dev mode).
"""

import asyncio
import logging
import os
import random
import sys

import discord
from discord.ext import commands

from agent import Agent
from history_manager import HistoryManager


def run_bot(config: dict) -> None:
    """
    Entry point called by runner.py in a subprocess.
    config keys: discord_token, persona_name, response_mode,
                 random_response_chance, max_history_messages,
                 examples, anthropic_api_key, claude_model, claude_max_tokens, log_level.
    """
    logging.basicConfig(
        level=getattr(logging, config.get("log_level", "INFO"), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )
    logger = logging.getLogger(__name__)

    intents = discord.Intents.default()
    intents.message_content = True

    bot = commands.Bot(command_prefix="!", intents=intents)
    history = HistoryManager(max_messages=config.get("max_history_messages", 20))
    agent = Agent(config)

    response_mode = config.get("response_mode", "mention")
    random_chance = config.get("random_response_chance", 0.3)
    persona_name = config.get("persona_name", "Friend")

    def should_respond(message: discord.Message) -> bool:
        is_mentioned = bot.user in message.mentions
        random_fires = random.random() < random_chance
        if response_mode == "always":
            return True
        elif response_mode == "mention":
            return is_mentioned
        elif response_mode == "random":
            return random_fires
        elif response_mode == "hybrid":
            return is_mentioned or random_fires
        else:
            logger.warning("Unknown response_mode '%s' — defaulting to 'mention'.", response_mode)
            return is_mentioned

    @bot.event
    async def on_ready() -> None:
        logger.info(
            "Bot ready! Persona: %s | Logged in as %s | Guilds: %d | Examples: %d | Mode: %s",
            persona_name, bot.user, len(bot.guilds), len(config.get("examples", [])), response_mode,
        )

    @bot.event
    async def on_message(message: discord.Message) -> None:
        await bot.process_commands(message)
        if message.author.bot:
            return
        ctx = await bot.get_context(message)
        if ctx.valid:
            return
        if not should_respond(message):
            return

        logger.info(
            "Responding to %s in channel %d: %r",
            message.author, message.channel.id, message.content[:60],
        )

        try:
            async with message.channel.typing():
                reply = await agent.get_response(
                    channel_id=message.channel.id,
                    user_message=message.content,
                    history=history,
                )

            delay = min(len(reply) * 0.03, 4.0) + random.uniform(-0.5, 0.5)
            await asyncio.sleep(max(0.5, delay))
            await message.channel.send(reply)
            logger.info("Sent reply in channel %d.", message.channel.id)

        except discord.DiscordException as exc:
            logger.error("Discord error in channel %d: %s", message.channel.id, exc)
        except Exception as exc:
            logger.error("Unexpected error in channel %d: %s", message.channel.id, exc)

    @bot.command(name="clearchat")
    async def clearchat(ctx: commands.Context) -> None:
        history.clear(ctx.channel.id)
        await ctx.send("chat wiped")

    @bot.command(name="status")
    async def status(ctx: commands.Context) -> None:
        msg = (
            f"persona: {persona_name} | "
            f"examples: {len(config.get('examples', []))} | "
            f"mode: {response_mode}"
        )
        await ctx.send(msg)

    bot.run(config["discord_token"], log_handler=None)


if __name__ == "__main__":
    # Local dev: load from config.py / env
    sys.path.insert(0, os.path.dirname(__file__))
    from config import cfg
    from persona_loader import load_examples

    run_bot({
        "discord_token": cfg.discord_token,
        "anthropic_api_key": cfg.anthropic_api_key,
        "persona_name": cfg.persona_name,
        "response_mode": cfg.response_mode,
        "random_response_chance": cfg.random_response_chance,
        "max_history_messages": cfg.max_history_messages,
        "claude_model": cfg.claude_model,
        "claude_max_tokens": cfg.claude_max_tokens,
        "log_level": cfg.log_level,
        "examples": load_examples(),
    })
