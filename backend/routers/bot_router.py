import json
import logging
import os
import sys

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from auth import get_current_user
from database import get_session
from encryption import decrypt, encrypt
from models import BotConfig, Subscription, User
from schemas import BotConfigCreate, BotConfigResponse, BotConfigUpdate

logger = logging.getLogger(__name__)

router = APIRouter()

# Add bot_engine to path once at import time so `import runner` always resolves.
_BOT_ENGINE_PATH = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "..", "bot_engine"))
if _BOT_ENGINE_PATH not in sys.path:
    sys.path.insert(0, _BOT_ENGINE_PATH)

import runner as _runner_module  # noqa: E402


@router.get("", response_model=BotConfigResponse)
async def get_bot(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    result = await session.execute(select(BotConfig).where(BotConfig.user_id == current_user.id))
    config = result.scalar_one_or_none()
    if not config:
        raise HTTPException(status_code=404, detail="Bot not configured.")
    return config


@router.post("", response_model=BotConfigResponse, status_code=status.HTTP_201_CREATED)
async def create_bot(
    body: BotConfigCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    result = await session.execute(select(BotConfig).where(BotConfig.user_id == current_user.id))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Bot config already exists. Use PATCH to update.")

    user_id_str = str(current_user.id)
    config = BotConfig(
        user_id=current_user.id,
        discord_token_encrypted=encrypt(body.discord_token, user_id_str),
        persona_name=body.persona_name,
        response_mode=body.response_mode,
        random_response_chance=body.random_response_chance,
        max_history_messages=body.max_history_messages,
        examples_encrypted=encrypt(json.dumps([]), user_id_str),
    )
    session.add(config)
    await session.commit()
    await session.refresh(config)
    logger.info("Bot config created for user %s", user_id_str)
    return config


@router.patch("", response_model=BotConfigResponse)
async def update_bot(
    body: BotConfigUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    result = await session.execute(select(BotConfig).where(BotConfig.user_id == current_user.id))
    config = result.scalar_one_or_none()
    if not config:
        raise HTTPException(status_code=404, detail="Bot not configured.")

    user_id_str = str(current_user.id)

    if body.discord_token is not None:
        config.discord_token_encrypted = encrypt(body.discord_token, user_id_str)
    if body.persona_name is not None:
        config.persona_name = body.persona_name
    if body.response_mode is not None:
        config.response_mode = body.response_mode
    if body.random_response_chance is not None:
        config.random_response_chance = body.random_response_chance
    if body.max_history_messages is not None:
        config.max_history_messages = body.max_history_messages

    await session.commit()
    await session.refresh(config)
    logger.info("Bot config updated for user %s", user_id_str)
    return config


@router.post("/start", status_code=status.HTTP_200_OK)
async def start_bot(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    sub_result = await session.execute(select(Subscription).where(Subscription.user_id == current_user.id))
    subscription = sub_result.scalar_one_or_none()
    if not subscription or subscription.status != "active":
        raise HTTPException(status_code=402, detail="Active subscription required.")

    result = await session.execute(select(BotConfig).where(BotConfig.user_id == current_user.id))
    config = result.scalar_one_or_none()
    if not config:
        raise HTTPException(status_code=404, detail="Bot not configured.")

    user_id_str = str(current_user.id)
    discord_token = decrypt(config.discord_token_encrypted, user_id_str)
    examples_json = config.examples_encrypted
    examples = json.loads(decrypt(examples_json, user_id_str)) if examples_json else []

    bot_config = {
        "discord_token": discord_token,
        "persona_name": config.persona_name,
        "response_mode": config.response_mode,
        "random_response_chance": config.random_response_chance,
        "max_history_messages": config.max_history_messages,
        "examples": examples,
    }

    try:
        _runner_module.start_bot(user_id_str, bot_config)
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc))

    config.is_active = True
    await session.commit()
    logger.info("Bot started for user %s", user_id_str)
    return {"detail": "Bot started."}


@router.post("/stop", status_code=status.HTTP_200_OK)
async def stop_bot(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    user_id_str = str(current_user.id)
    try:
        _runner_module.stop_bot(user_id_str)
    except KeyError:
        pass  # Bot wasn't running — that's fine, still mark inactive

    result = await session.execute(select(BotConfig).where(BotConfig.user_id == current_user.id))
    config = result.scalar_one_or_none()
    if config:
        config.is_active = False
        await session.commit()

    logger.info("Bot stopped for user %s", user_id_str)
    return {"detail": "Bot stopped."}


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
async def delete_bot(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    user_id_str = str(current_user.id)

    try:
        _runner_module.stop_bot(user_id_str)
    except KeyError:
        pass

    result = await session.execute(select(BotConfig).where(BotConfig.user_id == current_user.id))
    config = result.scalar_one_or_none()
    if config:
        await session.delete(config)
        await session.commit()
        logger.info("Bot config deleted for user %s", user_id_str)
