"""
ArtFa : site vitrine (puis e-commerce) d'une artiste peintre « énergies ».
Module isolé : routes /artfa, tables artfa_*, CORS propre (voir cors.py).
"""

from app.artfa.cors import artfa_cors
from app.artfa.router import router as artfa_router, seed_artfa_defaults, seed_artfa_demo
from app.artfa.tables import ensure_artfa_tables


def artfa_startup() -> None:
    """Crée les tables artfa_* si besoin, puis les œuvres par défaut (une seule fois). Ne lève jamais."""
    ensure_artfa_tables()
    seed_artfa_defaults()
    seed_artfa_demo()


__all__ = ["artfa_router", "artfa_cors", "artfa_startup", "ensure_artfa_tables", "seed_artfa_demo"]
