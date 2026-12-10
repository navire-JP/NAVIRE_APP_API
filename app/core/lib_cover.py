"""
Image par défaut des documents NAVIRE Lib (livre blanc sur fond noir).

Un document importé depuis la console sans image d'encart affiche celle-ci
partout (bibliothèque, accueil, page publique, console). Rien n'est écrit en
base : image_url reste vide tant qu'aucune image n'est envoyée, et « Retirer »
ramène simplement à l'image par défaut. Les documents de « Mes fichiers »
(owner_id renseigné) n'en reçoivent pas.

L'image vit dans assets/ et est servie par GET /assets/<nom>
(voir app/routers/assets.py).
"""
from __future__ import annotations

from app.core.config import PUBLIC_API_URL

DEFAULT_LIB_IMAGE_FILE = "lib-cover-default.jpg"
DEFAULT_LIB_IMAGE_URL = f"{PUBLIC_API_URL}/assets/{DEFAULT_LIB_IMAGE_FILE}"


def lib_image_url(doc) -> str | None:
    """Image de l'encart du document, ou l'image par défaut pour un document de la console."""
    if doc.image_url:
        return doc.image_url
    if getattr(doc, "owner_id", None) is None:
        return DEFAULT_LIB_IMAGE_URL
    return None
