"""
Images importées depuis la console ArtFa.

La console envoie les photos compressées en « data URL ». À l'enregistrement,
elles sont déposées sur Cloudinary (dossier artfa/) et remplacées par leur URL
https : la base ne garde que des liens légers. Identifiants passés à chaque
appel : ARTFA_CLOUDINARY_URL, sinon CLOUDINARY_URL de NAVIRE. Sans Cloudinary
(ou en cas d'échec), l'image reste en data URL : rien n'est perdu.
"""

from __future__ import annotations

import logging
import os
from typing import Any
from urllib.parse import urlparse

logger = logging.getLogger("artfa")

FOLDER = os.getenv("ARTFA_CLOUDINARY_FOLDER", "artfa")


def _credentials() -> dict | None:
    raw = os.getenv("ARTFA_CLOUDINARY_URL") or os.getenv("CLOUDINARY_URL") or ""
    url = urlparse(raw)
    if url.scheme != "cloudinary" or not url.hostname or not url.username:
        return None
    return {"cloud_name": url.hostname, "api_key": url.username, "api_secret": url.password or ""}


def host_image(value: str) -> str:
    """Data URL → URL Cloudinary (https). Toute autre valeur est rendue telle quelle."""
    if not isinstance(value, str) or not value.startswith("data:image/"):
        return value
    creds = _credentials()
    if not creds:
        return value
    try:
        import cloudinary.uploader

        res = cloudinary.uploader.upload(value, folder=FOLDER, resource_type="image", **creds)
        return res.get("secure_url") or value
    except Exception as exc:  # réseau, quota : on garde l'image telle quelle
        logger.warning("ArtFa : envoi Cloudinary impossible (%s)", exc)
        return value


def host_images(values: list[str]) -> list[str]:
    return [host_image(v) for v in values]


def host_in(obj: Any) -> Any:
    """Parcourt les réglages du site (dict / listes) et héberge chaque data URL rencontrée."""
    if isinstance(obj, dict):
        return {k: host_in(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [host_in(v) for v in obj]
    return host_image(obj)
