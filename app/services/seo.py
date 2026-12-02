"""
Adresses lisibles (SEO) des actus et des documents NAVIRE Lib
=============================================================

Chaque actu (ou article) et chaque document Lib public a sa page, avec son
titre dans l'adresse :

  navire-ai.com/actus/<slug>    ex. /actus/larzul-3-la-nullite-des-decisions-de-sas-prises-en-violation-des-statuts
  navire-ai.com/lib/<slug>      ex. /lib/droit-des-societes

Ces pages sont des pages CMS de Framer (collections « Actus » et « Lib »),
remplies par l'automatisation Framer de synchronisation à partir de
GET /seo/actus et GET /seo/lib (app/routers/seo.py). Elles sont rendues côté
serveur par Framer (titre, description, contenu) et listées dans son
sitemap.xml : c'est ce qui les rend indexables, contrairement aux embeds.

Le slug vient d'ici, pas de Framer : l'API, les embeds et le CMS parlent de
la même adresse. Règles (les mêmes que celles qu'appliquait l'automatisation,
pour garder les adresses déjà publiées) : titre sans accents, en minuscules,
mots séparés par des tirets, 75 caractères au plus sans couper un mot, sans
mot vide en fin ; s'il est déjà pris, « -<id> » à la fin.

Une adresse indexée ne doit plus bouger : le slug est fixé à la création et
ne suit plus le titre. Seule exception : un document Lib encore en brouillon,
dont le slug suit le titre jusqu'à sa publication.

Un document « Mes fichiers » (perso) ou Prép'AdJuris n'a pas de slug : il n'a
pas de page publique.
"""
from __future__ import annotations

import re
import unicodedata

from sqlalchemy import event, inspect, select, update
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import set_committed_value

from app.core.config import FRONTEND_URL
from app.db.models import LibDocument, VeilleItem

SLUG_MAX = 75

# Mots vides retirés en fin de slug (« …-de-la » → « … »).
_STOP_FIN = frozenset(
    "de du des la le les l d a au aux et est en un une pour par sur sans ne n qui que se s ou dans".split()
)
_SLUG_OK = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def slugify(texte: str, max_len: int = SLUG_MAX) -> str:
    s = unicodedata.normalize("NFKD", texte or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    mots: list[str] = []
    for mot in (m for m in re.split(r"[^a-z0-9]+", s) if m):
        if len("-".join(mots + [mot])) > max_len:
            break
        mots.append(mot)
    if not mots and s:
        # Un premier mot plus long que la limite : on le coupe.
        premier = next((m for m in re.split(r"[^a-z0-9]+", s) if m), "")
        mots = [premier[:max_len]] if premier else []
    while mots and mots[-1] in _STOP_FIN:
        mots.pop()
    return "-".join(mots)


def slug_valide(slug: str) -> bool:
    return bool(slug) and len(slug) <= 120 and bool(_SLUG_OK.match(slug))


def actu_page_url(slug: str | None) -> str | None:
    return f"{FRONTEND_URL}/actus/{slug}" if slug else None


def lib_page_url(slug: str | None) -> str | None:
    return f"{FRONTEND_URL}/lib/{slug}" if slug else None


def lib_public(doc: LibDocument) -> bool:
    """Document de la bibliothèque commune (ni « Mes fichiers », ni Prép'AdJuris)."""
    return doc.owner_id is None and doc.prepa_ressource_id is None


# ============================================================
# Attribution
# ============================================================

def _libre(conn, table, slug: str, row_id: int | None) -> bool:
    q = select(table.c.id).where(table.c.slug == slug)
    if row_id is not None:
        q = q.where(table.c.id != row_id)
    return conn.execute(q.limit(1)).first() is None


def _slug_pour(conn, table, titre: str, row_id: int, repli: str) -> str:
    base = slugify(titre) or f"{repli}-{row_id}"
    if _libre(conn, table, base, row_id):
        return base
    return f"{base}-{row_id}"


def slug_disponible(db: Session, model, slug: str, row_id: int | None) -> bool:
    return _libre(db.connection(), model.__table__, slug, row_id)


@event.listens_for(VeilleItem, "after_insert")
def _slug_actu(mapper, conn, target: VeilleItem) -> None:
    if target.slug:
        return
    table = VeilleItem.__table__
    slug = _slug_pour(conn, table, target.title, target.id, "actu")
    conn.execute(update(table).where(table.c.id == target.id).values(slug=slug))
    set_committed_value(target, "slug", slug)


@event.listens_for(LibDocument, "after_insert")
def _slug_lib(mapper, conn, target: LibDocument) -> None:
    if target.slug or not lib_public(target):
        return
    table = LibDocument.__table__
    slug = _slug_pour(conn, table, target.titre, target.id, "cours")
    conn.execute(update(table).where(table.c.id == target.id).values(slug=slug))
    set_committed_value(target, "slug", slug)


def _avant(target, attr: str):
    """Valeur d'un attribut avant les changements en cours de flush."""
    hist = inspect(target).attrs[attr].history
    if hist.deleted:
        return hist.deleted[0]
    return getattr(target, attr)


@event.listens_for(LibDocument, "before_update")
def _slug_brouillon(mapper, conn, target: LibDocument) -> None:
    """Brouillon renommé : le slug suit le titre tant que le document n'a pas
    été publié (un slug saisi à la main dans la console reste)."""
    if not lib_public(target) or _avant(target, "is_published"):
        return
    state = inspect(target)
    if state.attrs.slug.history.has_changes():
        return
    if not state.attrs.titre.history.has_changes() and target.slug:
        return
    target.slug = _slug_pour(conn, LibDocument.__table__, target.titre, target.id, "cours")


def backfill(db: Session) -> int:
    """Donne un slug aux lignes qui n'en ont pas (lignes créées avant le
    champ), de la plus ancienne à la plus récente. Renvoie le nombre de slugs
    posés."""
    n = 0
    for model, titre_attr, repli, filtre in (
        (VeilleItem, "title", "actu", None),
        (LibDocument, "titre", "cours", (LibDocument.owner_id.is_(None), LibDocument.prepa_ressource_id.is_(None))),
    ):
        pris = set(db.execute(select(model.slug).where(model.slug.is_not(None))).scalars())
        q = select(model).where(model.slug.is_(None)).order_by(model.id)
        if filtre is not None:
            q = q.where(*filtre)
        for row in db.execute(q).scalars():
            base = slugify(getattr(row, titre_attr)) or f"{repli}-{row.id}"
            slug = base if base not in pris else f"{base}-{row.id}"
            pris.add(slug)
            # Pas d'événement before_update ici : on écrit la colonne directement.
            db.execute(update(model.__table__).where(model.__table__.c.id == row.id).values(slug=slug))
            n += 1
    db.commit()
    return n
