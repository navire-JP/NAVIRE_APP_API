"""
Configuration Pressing Maria — uniquement des variables préfixées PRESSING_MARIA_.

Même règle que Kitly : ce qui touche à la sécurité (mot de passe de la console,
clé des jetons) n'a jamais de repli sur la configuration NAVIRE ; seule
l'infrastructure (clé API Brevo) peut retomber sur celle de NAVIRE.
"""

from __future__ import annotations

import hashlib
import hmac
import os
from zoneinfo import ZoneInfo


def _csv(value: str) -> list[str]:
    return [x.strip() for x in (value or "").split(",") if x.strip()]


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


def _origins(value: str) -> list[str]:
    """Normalise les origines (minuscules, sans « / » final ni chemin)."""
    out: list[str] = []
    for item in _csv(value):
        item = item.strip().strip('"').strip("'").lower()
        scheme, sep, rest = item.partition("://")
        origin = f"{scheme}://{rest.split('/', 1)[0]}" if sep else item.rstrip("/")
        if origin and origin not in out:
            out.append(origin)
    return out


PREFIX = "/pressing-maria"
TZ = ZoneInfo("Europe/Paris")

# Site Framer du pressing (liens des emails : suivi / annulation d'un rendez-vous).
FRONTEND_URL = os.getenv("PRESSING_MARIA_FRONTEND_URL", "https://pressing-maria.framer.website").rstrip("/")

# CORS propre aux routes /pressing-maria/* : la liste ci-dessous, plus tous les
# sous-domaines Framer (site publié *.framer.website / *.framer.app et aperçu
# de l'éditeur). Ajouter le domaine définitif (ex. https://pressingmaria.fr).
CORS_ORIGINS = _origins(os.getenv("PRESSING_MARIA_CORS_ORIGINS", FRONTEND_URL))
CORS_ORIGIN_REGEX = os.getenv(
    "PRESSING_MARIA_CORS_REGEX",
    r"https://([a-z0-9-]+\.)*(framer\.website|framer\.app|framer\.com|framercanvas\.com|framer\.media)",
)

# Console admin : un mot de passe unique (celui de Maria / de l'équipe).
ADMIN_PASSWORD = os.getenv("PRESSING_MARIA_ADMIN_PASSWORD", "")
ADMIN_SESSION_MINUTES = _int("PRESSING_MARIA_ADMIN_SESSION_MINUTES", 12 * 60)

_NAVIRE_JWT_SECRET = os.getenv("JWT_SECRET", "") or "DEV_ONLY_CHANGE_ME"


def _derive_secret() -> str:
    explicit = os.getenv("PRESSING_MARIA_JWT_SECRET", "")
    if explicit:
        return explicit
    # Dérivée, donc différente de JWT_SECRET : un jeton NAVIRE n'est jamais accepté ici.
    return hmac.new(_NAVIRE_JWT_SECRET.encode(), b"pressing-maria-jwt-v1", hashlib.sha256).hexdigest()


JWT_SECRET = _derive_secret()
JWT_ALGO = "HS256"
JWT_AUDIENCE = "pressing-maria"

# Emails (Brevo) : confirmation au client, alerte au pressing.
BREVO_API_KEY = os.getenv("PRESSING_MARIA_BREVO_API_KEY", "") or os.getenv("BREVO_API_KEY", "")
SENDER_EMAIL = os.getenv("PRESSING_MARIA_SENDER_EMAIL", "")
SENDER_NAME = os.getenv("PRESSING_MARIA_SENDER_NAME", "Pressing Maria")
# Adresse(s) qui reçoivent chaque nouvelle demande (rendez-vous, devis).
NOTIFY_EMAILS = _csv(os.getenv("PRESSING_MARIA_NOTIFY_EMAILS", ""))


def missing_env() -> list[str]:
    missing = []
    if not ADMIN_PASSWORD:
        missing.append("PRESSING_MARIA_ADMIN_PASSWORD")
    if not SENDER_EMAIL:
        missing.append("PRESSING_MARIA_SENDER_EMAIL")
    if not NOTIFY_EMAILS:
        missing.append("PRESSING_MARIA_NOTIFY_EMAILS")
    return missing
