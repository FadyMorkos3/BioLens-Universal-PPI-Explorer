from __future__ import annotations

import hashlib
import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import Request, Response

from backend.core import database

SESSION_COOKIE = "ppi_session"
SESSION_DAYS = 14


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(value: datetime) -> str:
    return value.isoformat()


def _new_session(user_id: str, response: Response) -> None:
    raw_token = secrets.token_urlsafe(32)
    now = _now()
    expires = now + timedelta(days=SESSION_DAYS)
    token_hash = hashlib.sha256(raw_token.encode("ascii")).hexdigest()
    database.save_session(token_hash, user_id, _iso(now), _iso(expires))
    response.set_cookie(SESSION_COOKIE, raw_token, max_age=SESSION_DAYS * 86400,
        httponly=True, secure=os.getenv("PPI_COOKIE_SECURE", "1" if os.getenv("VERCEL") else "0") == "1",
        samesite="lax", path="/")


def current_user(request: Request, response: Response) -> dict[str, str]:
    raw_token = request.cookies.get(SESSION_COOKIE)
    if raw_token:
        token_hash = hashlib.sha256(raw_token.encode("ascii", errors="ignore")).hexdigest()
        user = database.get_session_user(token_hash, _iso(_now()))
        if user:
            return user
        database.delete_session(token_hash)

    guest_id = secrets.token_urlsafe(24)
    user = database.create_user(
        f"guest-{guest_id}@anonymous.invalid",
        "Guest researcher",
        secrets.token_hex(64),
        secrets.token_hex(16),
        _iso(_now()),
    )
    _new_session(user["id"], response)
    return user
