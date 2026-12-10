"""
CORS propre aux routes /pressing-maria/* : le site Framer du pressing (et son
aperçu dans l'éditeur Framer) peut les appeler, sans ouvrir les routes NAVIRE.
Aucun cookie : la console s'authentifie par en-tête Bearer.
"""

from __future__ import annotations

from app.pressing_maria import config


def pressing_maria_cors() -> tuple[str, dict]:
    return config.PREFIX, {
        "allow_origins": config.CORS_ORIGINS,
        "allow_origin_regex": config.CORS_ORIGIN_REGEX or None,
        "allow_credentials": False,
        "allow_methods": ["*"],
        "allow_headers": ["*"],
    }
