"""
persona_loader.py — Loads example message files and returns a clean list of strings.

Supports .txt (one message per line) and .json (flat list or conversation pairs).
"""

import json
import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)

_DEFAULT_CAP = 100


def load_examples(directory: str = "examples", cap: int = _DEFAULT_CAP) -> list[str]:
    """
    Scan a directory and load all supported file types.
    Used for local dev/testing only.
    """
    examples_dir = Path(directory)
    if not examples_dir.exists():
        logger.warning("Examples directory '%s' not found.", directory)
        return []

    all_messages: list[str] = []
    for file_path in sorted(examples_dir.iterdir()):
        if len(all_messages) >= cap:
            break
        suffix = file_path.suffix.lower()
        try:
            if suffix == ".txt":
                messages = _parse_txt(str(file_path))
            elif suffix == ".json":
                messages = _parse_json(str(file_path))
            else:
                continue
            all_messages.extend(messages)
            logger.info("Loaded %d messages from %s", len(messages), file_path.name)
        except Exception as exc:
            logger.error("Failed to read '%s': %s — skipping.", file_path.name, exc)

    logger.info("Total persona examples loaded: %d (cap: %d)", len(all_messages), cap)
    return all_messages[:cap]


def load_examples_from_list(messages: list[str], cap: int = _DEFAULT_CAP) -> list[str]:
    """
    Accept an already-parsed list of example strings from decrypted DB config.
    Apply the same cap and cleaning as load_examples().
    Used by runner.py when passing decrypted config to the bot process.
    """
    cleaned = [m.strip() for m in messages if isinstance(m, str) and m.strip()]
    return cleaned[:cap]


# ---------------------------------------------------------------------------
# Parsers used by both file loading and the examples_router upload endpoint
# ---------------------------------------------------------------------------

def _parse_txt(path: str) -> list[str]:
    messages: list[str] = []
    with open(path, encoding="utf-8") as fh:
        for raw_line in fh:
            line = raw_line.strip()
            if line and not line.startswith("#"):
                messages.append(line)
    return messages


def _parse_txt_bytes(content: bytes) -> list[str]:
    messages: list[str] = []
    for raw_line in content.decode("utf-8").splitlines():
        line = raw_line.strip()
        if line and not line.startswith("#"):
            messages.append(line)
    return messages


def _parse_json(path: str) -> list[str]:
    filename = os.path.basename(path)
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    return _parse_json_data(data, filename)


def _parse_json_bytes(content: bytes) -> list[str]:
    data = json.loads(content.decode("utf-8"))
    return _parse_json_data(data, "<upload>")


def _parse_json_data(data, filename: str) -> list[str]:
    if not isinstance(data, list):
        raise ValueError(f"{filename}: top-level JSON value must be a list, got {type(data).__name__}")
    if not data:
        return []
    first = data[0]
    if isinstance(first, str):
        return [item for item in data if isinstance(item, str) and item.strip()]
    if isinstance(first, dict) and "role" in first and "content" in first:
        return [
            item["content"].strip()
            for item in data
            if isinstance(item, dict)
            and item.get("role") == "friend"
            and isinstance(item.get("content"), str)
            and item["content"].strip()
        ]
    raise ValueError(
        f"{filename}: unrecognized JSON schema. "
        "Expected a flat list of strings or a list of {role, content} objects."
    )
