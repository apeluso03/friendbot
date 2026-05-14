import json
import logging
import os
import sys

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from auth import get_current_user
from config import cfg
from database import get_session
from encryption import decrypt, encrypt
from models import BotConfig, User
from schemas import ExampleCountResponse

logger = logging.getLogger(__name__)

router = APIRouter()

_BOT_ENGINE_PATH = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "..", "bot_engine"))
if _BOT_ENGINE_PATH not in sys.path:
    sys.path.insert(0, _BOT_ENGINE_PATH)

import persona_loader as _persona_loader_module  # noqa: E402


async def _get_config_or_404(user_id, session: AsyncSession) -> BotConfig:
    result = await session.execute(select(BotConfig).where(BotConfig.user_id == user_id))
    config = result.scalar_one_or_none()
    if not config:
        raise HTTPException(status_code=404, detail="Bot not configured.")
    return config


def _load_and_merge(existing: list[str], new: list[str], max_count: int) -> list[str]:
    combined = existing + [m for m in new if m not in existing]
    return combined[:max_count]


@router.post("/upload", response_model=ExampleCountResponse)
async def upload_examples(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    if file.content_type not in ("text/plain", "application/json") and not (
        file.filename.endswith(".txt") or file.filename.endswith(".json")
    ):
        raise HTTPException(status_code=422, detail="Only .txt and .json files are supported.")

    content = await file.read()

    try:
        if file.filename.endswith(".json"):
            parsed = _persona_loader_module._parse_json_bytes(content)
        else:
            parsed = _persona_loader_module._parse_txt_bytes(content)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Could not parse file: {exc}")

    user_id_str = str(current_user.id)
    config = await _get_config_or_404(current_user.id, session)

    existing: list[str] = []
    if config.examples_encrypted:
        existing = json.loads(decrypt(config.examples_encrypted, user_id_str))

    merged = _load_and_merge(existing, parsed, cfg.max_example_messages)
    config.examples_encrypted = encrypt(json.dumps(merged), user_id_str)
    await session.commit()

    logger.info("Uploaded %d examples for user %s (total: %d)", len(parsed), user_id_str, len(merged))
    return ExampleCountResponse(count=len(merged))


@router.post("/phrases", response_model=ExampleCountResponse)
async def add_phrases(
    phrases: list[str],
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    cleaned = [p.strip() for p in phrases if p.strip()]
    user_id_str = str(current_user.id)
    config = await _get_config_or_404(current_user.id, session)

    existing: list[str] = []
    if config.examples_encrypted:
        existing = json.loads(decrypt(config.examples_encrypted, user_id_str))

    merged = _load_and_merge(existing, cleaned, cfg.max_example_messages)
    config.examples_encrypted = encrypt(json.dumps(merged), user_id_str)
    await session.commit()

    logger.info("Added %d phrases for user %s (total: %d)", len(cleaned), user_id_str, len(merged))
    return ExampleCountResponse(count=len(merged))


@router.get("/count", response_model=ExampleCountResponse)
async def count_examples(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    config = await _get_config_or_404(current_user.id, session)
    if not config.examples_encrypted:
        return ExampleCountResponse(count=0)
    user_id_str = str(current_user.id)
    examples = json.loads(decrypt(config.examples_encrypted, user_id_str))
    return ExampleCountResponse(count=len(examples))


@router.delete("", status_code=200)
async def delete_examples(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    user_id_str = str(current_user.id)
    config = await _get_config_or_404(current_user.id, session)
    config.examples_encrypted = encrypt(json.dumps([]), user_id_str)
    await session.commit()
    logger.info("Cleared all examples for user %s", user_id_str)
    return {"detail": "Examples cleared."}
