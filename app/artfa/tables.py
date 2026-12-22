"""
app/artfa/tables.py
===================
Tables du site ArtFa (vitrine de l'artiste, puis e-commerce).

Toutes les tables sont préfixées `artfa_` et décrites avec SQLAlchemy Core,
sur un MetaData propre au sous-projet : elles ne touchent ni `Base` ni
`app/db/models.py`, et le sous-dossier reste détachable.

`ensure_artfa_tables()` est appelée au démarrage (lifespan) : `create_all`
avec `checkfirst` est idempotent, sur Postgres comme sur SQLite. Elle ne lève
jamais, comme les autres migrations de l'API.
"""

from __future__ import annotations

import logging

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    func,
)

logger = logging.getLogger("artfa")

metadata = MetaData()

# ── Œuvres ─────────────────────────────────────────────────────────────
# status : disponible | precommande | reserve | vendu | sur_demande
# energies : liste de clés de pierres (lapis, turquoise, cornaline, soleil)
# images : liste d'URL (https://… ou data:image/… compressée par la console)
artworks = Table(
    "artfa_artworks",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("slug", String(140), nullable=False, unique=True, index=True),
    Column("title", String(160), nullable=False),
    Column("description", Text, nullable=False, server_default=""),
    Column("energies", JSON, nullable=False),
    Column("technique", String(160), nullable=False, server_default=""),
    Column("dimensions", String(80), nullable=False, server_default=""),
    Column("year", Integer, nullable=True),
    Column("price_cents", Integer, nullable=True),
    Column("status", String(20), nullable=False, server_default="disponible"),
    Column("preorder_note", String(240), nullable=False, server_default=""),
    Column("images", JSON, nullable=False),
    Column("featured", Boolean, nullable=False, server_default="0"),
    Column("published", Boolean, nullable=False, server_default="1"),
    Column("position", Integer, nullable=False, server_default="0"),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("updated_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
)

# ── Articles du journal (/blog) ────────────────────────────────────────
posts = Table(
    "artfa_posts",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("slug", String(160), nullable=False, unique=True, index=True),
    Column("title", String(200), nullable=False),
    Column("excerpt", String(400), nullable=False, server_default=""),
    Column("body", Text, nullable=False, server_default=""),
    Column("cover", Text, nullable=False, server_default=""),
    Column("energies", JSON, nullable=False),
    Column("published", Boolean, nullable=False, server_default="1"),
    Column("published_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("updated_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
)

# ── Demandes reçues (formulaire en étapes, précommandes, sur-mesure) ────
# kind   : oeuvre | sur_mesure | precommande | seance | autre
# status : nouvelle | en_cours | traitee | archivee
# answers : réponses brutes des étapes du formulaire (JSON libre)
requests = Table(
    "artfa_requests",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("kind", String(20), nullable=False, index=True),
    Column("answers", JSON, nullable=False),
    Column("artwork_id", Integer, nullable=True),
    Column("artwork_title", String(160), nullable=False, server_default=""),
    Column("name", String(120), nullable=False, server_default=""),
    Column("email", String(200), nullable=False, server_default=""),
    Column("phone", String(40), nullable=False, server_default=""),
    Column("contact_pref", String(20), nullable=False, server_default="email"),
    Column("status", String(20), nullable=False, server_default="nouvelle", index=True),
    Column("admin_note", Text, nullable=False, server_default=""),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("updated_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
)

# ── Réglages du site (sections visibles, textes, images) ───────────────
# Une ligne par clé ; la clé "site" porte tout le contenu éditable.
settings = Table(
    "artfa_settings",
    metadata,
    Column("key", String(64), primary_key=True),
    Column("value", JSON, nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
)


def ensure_artfa_tables() -> None:
    """Crée les tables ArtFa manquantes. Idempotent, ne lève jamais."""
    try:
        from app.db.database import engine

        metadata.create_all(engine, checkfirst=True)
        logger.info("[artfa] tables prêtes")
    except Exception as exc:  # noqa: BLE001 : ne jamais bloquer le démarrage de l'API
        logger.error("[artfa] création des tables impossible : %s", exc)
        print(f"[artfa] ❌ création des tables impossible : {exc}")
