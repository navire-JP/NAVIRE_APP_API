"""
CORS propre aux routes /artfa/* : le site Framer ArtFa (et son aperçu dans
l'éditeur Framer) peut les appeler, sans ouvrir les routes NAVIRE.
Aucun cookie : la console s'authentifie par l'en-tête X-ArtFa-Code.
"""

from __future__ import annotations

import os

PREFIX = "/artfa"


def _origins(value: str) -> list[str]:
    out: list[str] = []
    for item in (value or "").split(","):
        item = item.strip().strip('"').strip("'").lower()
        if not item:
            continue
        scheme, sep, rest = item.partition("://")
        origin = f"{scheme}://{rest.split('/', 1)[0]}" if sep else item.rstrip("/")
        if origin not in out:
            out.append(origin)
    return out


# Site publié + domaine définitif à ajouter (ex. https://artfa.fr), séparés par des virgules.
CORS_ORIGINS = _origins(os.getenv("ARTFA_CORS_ORIGINS", "https://main-football-812037.framer.app"))
# Tous les sous-domaines Framer : site publié, aperçu et canvas de l'éditeur.
CORS_ORIGIN_REGEX = os.getenv(
    "ARTFA_CORS_REGEX",
    r"https://([a-z0-9-]+\.)*(framer\.website|framer\.app|framer\.com|framercanvas\.com|framer\.media)",
)


def artfa_cors() -> tuple[str, dict]:
    return PREFIX, {
        "allow_origins": CORS_ORIGINS,
        "allow_origin_regex": CORS_ORIGIN_REGEX or None,
        "allow_credentials": False,
        "allow_methods": ["*"],
        "allow_headers": ["*"],
    }
