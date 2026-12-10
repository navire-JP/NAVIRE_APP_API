"""
Console admin Pressing Maria : un mot de passe (PRESSING_MARIA_ADMIN_PASSWORD)
échangé contre un jeton signé avec une clé propre au module (audience
« pressing-maria ») — un jeton NAVIRE ou Kitly n'est jamais accepté ici.
"""

from __future__ import annotations

import hmac
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.pressing_maria import config

_bearer = HTTPBearer(auto_error=False)

# Limitation des essais : 5 échecs par IP sur 15 minutes.
_FAILS: dict[str, deque] = defaultdict(deque)
MAX_FAILS = 5
WINDOW_S = 15 * 60


def client_ip(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for", "")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else "?"


def _recent_fails(ip: str) -> deque:
    q = _FAILS[ip]
    cutoff = time.monotonic() - WINDOW_S
    while q and q[0] < cutoff:
        q.popleft()
    return q


def check_password(request: Request, password: str) -> None:
    if not config.ADMIN_PASSWORD:
        raise HTTPException(503, "Console non configurée : définir PRESSING_MARIA_ADMIN_PASSWORD sur Render.")
    ip = client_ip(request)
    fails = _recent_fails(ip)
    if len(fails) >= MAX_FAILS:
        raise HTTPException(429, "Trop d'essais. Réessayez dans 15 minutes.")
    if not hmac.compare_digest((password or "").encode(), config.ADMIN_PASSWORD.encode()):
        fails.append(time.monotonic())
        raise HTTPException(401, "Mot de passe incorrect.")
    fails.clear()


def create_token() -> tuple[str, datetime]:
    issued = datetime.now(timezone.utc)
    exp = issued + timedelta(minutes=config.ADMIN_SESSION_MINUTES)
    token = jwt.encode(
        {"sub": "admin", "aud": config.JWT_AUDIENCE, "iss": "pressing-maria",
         "iat": int(issued.timestamp()), "exp": int(exp.timestamp())},
        config.JWT_SECRET, algorithm=config.JWT_ALGO,
    )
    return token, exp


def require_admin(creds: HTTPAuthorizationCredentials | None = Depends(_bearer)) -> dict:
    if creds is None or not creds.credentials:
        raise HTTPException(401, "Connexion requise.")
    try:
        return jwt.decode(creds.credentials, config.JWT_SECRET, algorithms=[config.JWT_ALGO],
                          audience=config.JWT_AUDIENCE, issuer="pressing-maria")
    except jwt.ExpiredSignatureError:
        raise HTTPException(401, "Session expirée : reconnectez-vous.")
    except jwt.PyJWTError:
        raise HTTPException(401, "Session invalide : reconnectez-vous.")
