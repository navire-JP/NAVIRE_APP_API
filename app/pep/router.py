"""
Point d'entrée Proche & Pro : un seul routeur à inclure dans app/main.py.
Toutes les routes vivent sous /pep.

  GET /pep/health          santé du module
  GET /pep/offers          les trois formules (création + mensualité) et ce que comprend l'abonnement
  GET /pep/static/<nom>    fichiers statiques du site (image du hero : hero-home.webp)
"""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.pep.config import PEP_FRONTEND_URL
from app.pep.offers import INCLUDED_IN_SUBSCRIPTION, OFFERS

router = APIRouter(prefix="/pep")

STATIC_DIR = Path(__file__).resolve().parent / "static"
STATIC_TYPES = {
    "hero-home.webp": "image/webp",
    "logo.png": "image/png",
    "favicon.png": "image/png",
}


@router.get("/health", tags=["pep · meta"])
def pep_health():
    return {"ok": True, "app": "pep", "frontend_url": PEP_FRONTEND_URL}


@router.get("/offers", tags=["pep · offres"])
def pep_offers():
    return {"currency": "EUR", "offers": OFFERS, "subscription_includes": INCLUDED_IN_SUBSCRIPTION}


@router.get("/static/{name}", include_in_schema=False)
def pep_static(name: str):
    media_type = STATIC_TYPES.get(name)
    path = STATIC_DIR / name
    if not media_type or not path.is_file():
        raise HTTPException(status_code=404, detail="Fichier introuvable")
    return FileResponse(path, media_type=media_type, headers={"Cache-Control": "public, max-age=86400"})
