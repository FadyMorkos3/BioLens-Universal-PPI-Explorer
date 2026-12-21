from __future__ import annotations

import hashlib
import hmac
import os
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import HTTPException, Request, Response

from backend.core import database

SESSION_COOKIE = "ppi_session"
SESSION_DAYS = 14
PASSWORD_BYTES = 64
PASSWORD_SCRYPT_N = 2**14
PASSWORD_SCRYPT_R = 8
PASSWORD_SCRYPT_P = 1


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(value: datetime) -> str:
    return value.isoformat()


def _password_hash(password: str, salt: bytes) -> str:
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt,
        n=PASSWORD_SCRYPT_N, r=PASSWORD_SCRYPT_R, p=PASSWORD_SCRYPT_P, dklen=PASSWORD_BYTES)
    return digest.hex()


def _new_session(user_id: str, response: Response) -> None:
    raw_token = secrets.token_urlsafe(32)
    now = _now()
    expires = now + timedelta(days=SESSION_DAYS)
    token_hash = hashlib.sha256(raw_token.encode("ascii")).hexdigest()
    database.save_session(token_hash, user_id, _iso(now), _iso(expires))
    response.set_cookie(SESSION_COOKIE, raw_token, max_age=SESSION_DAYS * 86400,
        httponly=True, secure=os.getenv("PPI_COOKIE_SECURE", "0") == "1",
        samesite="lax", path="/")


def register(email: str, password: str, display_name: str, response: Response) -> dict[str, str]:
    email = email.strip().casefold()
    display_name = display_name.strip()
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise HTTPException(422, "Enter a valid email address.")
    if not 8 <= len(password) <= 256:
        raise HTTPException(422, "Password must be between 8 and 256 characters.")
    if not 2 <= len(display_name) <= 80:
        raise HTTPException(422, "Name must be between 2 and 80 characters.")
    salt = secrets.token_bytes(16)
    password_hash = _password_hash(password, salt)
    try:
        user = database.create_user(email, display_name, password_hash, salt.hex(), _iso(_now()))
    except Exception as exc:
        if "UNIQUE constraint failed" in str(exc):
            raise HTTPException(409, "An account with this email already exists.") from exc
        raise
    _new_session(user["id"], response)
    return user


def login(email: str, password: str, response: Response) -> dict[str, str]:
    user = database.get_user_by_email(email.strip())
    valid = False
    if user:
        expected = _password_hash(password, bytes.fromhex(user["password_salt"]))
        valid = hmac.compare_digest(expected, user["password_hash"])
    if not valid:
        raise HTTPException(401, "Email or password is incorrect.")
    _new_session(user["id"], response)
    return {"id": user["id"], "email": user["email"], "display_name": user["display_name"]}


def current_user(request: Request) -> dict[str, str]:
    raw_token = request.cookies.get(SESSION_COOKIE)
    if raw_token:
        token_hash = hashlib.sha256(raw_token.encode("ascii", errors="ignore")).hexdigest()
        user = database.get_session_user(token_hash, _iso(_now()))
        if user:
            return user
    raise HTTPException(401, "Sign in to access this workspace.")


def logout(request: Request, response: Response) -> None:
    raw_token = request.cookies.get(SESSION_COOKIE)
    if raw_token:
        database.delete_session(hashlib.sha256(raw_token.encode("ascii", errors="ignore")).hexdigest())
    response.delete_cookie(SESSION_COOKIE, path="/", httponly=True, secure=os.getenv("PPI_COOKIE_SECURE", "0") == "1", samesite="lax")
