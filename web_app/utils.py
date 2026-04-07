from __future__ import annotations

import re
from datetime import datetime


def clip_text(text: str, length: int = 72) -> str:
    normalized = normalize_whitespace(text)
    if len(normalized) <= length:
        return normalized
    return f"{normalized[: length - 1].rstrip()}…"


def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip()


def humanize_bytes(size_bytes: int) -> str:
    units = ["B", "KB", "MB", "GB", "TB"]
    value = float(max(size_bytes, 0))
    for unit in units:
        if value < 1024 or unit == units[-1]:
            return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} {unit}"
        value /= 1024
    return f"{int(size_bytes)} B"


def friendly_datetime(value: str) -> str:
    if not value:
        return "—"
    try:
        dt = datetime.fromisoformat(value)
        return dt.strftime("%Y-%m-%d %H:%M")
    except ValueError:
        return value


def now_iso() -> str:
    return datetime.now().isoformat()
