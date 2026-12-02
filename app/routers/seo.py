"""
app/routers/seo.py
==================
Pages indexables des actus et des documents NAVIRE Lib (voir
app/services/seo.py).

Les embeds (veille.html, lib.html) sont rendus dans le navigateur : Google y
voit peu de chose. Chaque actu et chaque document Lib public a donc aussi sa
page CMS sur Framer, rendue côté serveur, avec son titre dans l'adresse :
navire-ai.com/actus/<slug> et navire-ai.com/lib/<slug>.

Ces routes donnent à l'automatisation Framer de synchronisation les valeurs
prêtes à recopier dans les collections « Actus » et « Lib » : slug, titre,
texte en HTML déjà mis en forme, liens. Rien à recalculer côté Framer.

Public, sans compte :
  GET /seo/actus?limit=&offset=   → actus et articles (champs de la collection Actus)
  GET /seo/lib                    → documents Lib publiés (champs de la collection Lib)

Un document Lib+ ne donne que sa présentation et son plan ; un document Lib
donne en plus l'aperçu déjà lisible sans compte dans l'embed (jamais plus).
"""

from __future__ import annotations

import html
import re

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import FRONTEND_URL
from app.db.database import get_db
from app.db.models import LibDocument, VeilleItem
from app.services import articles as articles_svc
from app.services import seo

router = APIRouter(prefix="/seo", tags=["seo"])

PAGE_MAX = 100
EXTRAIT_MOTS_MAX = 1200     # aperçu d'un cours sur sa page : plafond en mots
PLAN_MAX = 80               # entrées du plan « Au programme »
DESCRIPTION_MAX = 160       # balise meta description

KIND_LABELS = {
    "cours": "Cours", "fiche": "Fiche", "fiche_arret": "Fiche d'arrêt", "commentaire": "Commentaire",
    "dissertation": "Dissertation", "cas_pratique": "Cas pratique",
}
NIVEAU_LABELS = {"L1": "Licence 1", "L2": "Licence 2", "L3": "Licence 3", "M1": "Master 1", "M2": "Master 2"}


def _e(s: str | None) -> str:
    return html.escape(s or "", quote=False)


def _date_cms(dt) -> str | None:
    """Date au format attendu par le champ date du CMS Framer (jour seul)."""
    return dt.strftime("%Y-%m-%dT00:00:00.000Z") if dt else None


def _court(texte: str, limite: int = DESCRIPTION_MAX) -> str:
    plat = " ".join((texte or "").split())
    if len(plat) <= limite:
        return plat
    return plat[: limite - 1].rsplit(" ", 1)[0].rstrip(" ,;:.") + "…"


# ============================================================
# Actus
# ============================================================

_BLOCS_SUIVANTS = r"(?!<p|<h|<ul|<ol|<blockquote|$)"


def norm_article_html(h: str | None) -> str:
    """
    HTML d'un article (sauts de ligne <br> de l'éditeur) → paragraphes et
    intertitres propres pour le texte riche du CMS Framer : <br><br> devient
    un nouveau paragraphe, pas de <br> collé aux intertitres, pas de h1 (le
    titre de la page l'est déjà).
    """
    f = re.I
    s = (h or "").strip()
    s = re.sub(r"(\s*<br\s*/?>\s*)+((?:</(?:strong|em|b|i|span|u)>\s*)*</h[1-6]>)", r"\2", s, flags=f)
    s = re.sub(r"(<h[1-6][^>]*>(?:\s*<(?:strong|em|b|i|span|u)[^>]*>)*)(\s*<br\s*/?>\s*)+", r"\1", s, flags=f)
    s = re.sub(r"(<br\s*/?>\s*){2,}", "</p><p>", s, flags=f)
    s = "<p>" + s + "</p>"
    # Texte suivi d'une liste, d'une citation ou d'un intertitre : le paragraphe se ferme avant.
    s = re.sub(r"([^>\s]|</(?:strong|em|b|i|u|span)>)\s*(<(?:ul|ol|blockquote|h[1-6])\b)", r"\1</p>\2", s, flags=f)
    s = re.sub(r"<p>\s*<p>", "<p>", s, flags=f)
    s = re.sub(r"</p>\s*</p>", "</p>", s, flags=f)
    s = re.sub(r"<p>\s*(<(?:h[1-6]|ul|ol|blockquote)[^>]*>)", r"\1", s, flags=f)
    s = re.sub(r"(</(?:h[1-6]|ul|ol|blockquote)>)\s*</p>", r"\1", s, flags=f)
    s = re.sub(r"(</h[1-6]>)\s*(<br\s*/?>\s*)*", r"\1", s, flags=f)
    s = re.sub(r"(</(?:h[1-6]|ul|ol|blockquote)>)\s*" + _BLOCS_SUIVANTS, r"\1<p>", s, flags=f)
    s = re.sub(r"<p>\s*(<br\s*/?>\s*)+", "<p>", s, flags=f)
    s = re.sub(r"(<br\s*/?>\s*)+</p>", "</p>", s, flags=f)
    s = re.sub(r"(</p>)\s*" + _BLOCS_SUIVANTS + r"([^<])", r"\1<p>\2", s, flags=f)
    s = re.sub(r"<p>\s*</p>", "", s, flags=f)
    s = re.sub(r"<(/?)h1\b", r"<\1h2", s, flags=f)
    return s


def actu_html(it: VeilleItem) -> str:
    if it.kind == articles_svc.ARTICLE_KIND and it.body_html:
        return norm_article_html(it.body_html)
    out = f"<h3>L’essentiel</h3><p>{_e(it.essentiel)}</p>"
    if (it.impact or "").strip():
        out += f"<h3>Pourquoi c’est important</h3><p>{_e(it.impact)}</p>"
    return out


def actu_cms(it: VeilleItem) -> dict:
    from app.routers.veille import RUBRIQUES, _author, _reading_minutes

    article = it.kind == articles_svc.ARTICLE_KIND
    when = it.published_at or it.created_at
    author = _author(it)
    return {
        "navire_id": it.id,
        "slug": it.slug,
        "url": seo.actu_page_url(it.slug),
        "titre": it.title,
        "type": "article" if article else "actu",
        "categorie": RUBRIQUES.get(it.category, (it.category or "").capitalize()),
        "date_publication": _date_cms(when),
        "essentiel": it.essentiel,
        "contenu_html": actu_html(it),
        "source": "" if article else it.source_name,
        "lien_source": None if article else (it.source_url or None),
        "auteur": author["name"] if author else "",
        "temps_lecture": _reading_minutes(it),
        # Bouton « Continue sur NAVIRE » : l'actu ouverte dans l'embed Actus
        "lien_navire": f"{FRONTEND_URL}/actus?actu={'NA' if article else ''}{it.id}",
        "updated_at": (it.updated_at or it.created_at).isoformat() if (it.updated_at or it.created_at) else None,
    }


@router.get("/actus")
def actus_cms(
    db: Session = Depends(get_db),
    limit: int = Query(default=50, ge=1, le=PAGE_MAX),
    offset: int = Query(default=0, ge=0),
):
    """Toutes les actus et articles, du plus ancien au plus récent (ordre
    stable pour paginer pendant une synchronisation)."""
    total = db.execute(select(func.count(VeilleItem.id))).scalar_one()
    rows = db.execute(
        select(VeilleItem).order_by(VeilleItem.id).offset(offset).limit(limit)
    ).scalars().all()
    return {
        "total": total,
        "offset": offset,
        "has_more": offset + len(rows) < total,
        "items": [actu_cms(it) for it in rows],
    }


# ============================================================
# Lib
# ============================================================

_INLINE_OK = re.compile(r"<(/?)(strong|em)\b[^>]*>", re.I)


def _inline(bloc: dict) -> str:
    """HTML d'un bloc réduit au gras et à l'italique (le parseur échappe déjà le texte)."""
    h = bloc.get("html")
    if not h:
        return _e(bloc.get("text"))
    h = _INLINE_OK.sub(lambda m: f"<{m.group(1)}{m.group(2).lower()}>", h)
    return re.sub(r"<(?!/?(?:strong|em)>)[^>]+>", "", h)


_TITRES = {"h1": "h3", "h2": "h4", "h3": "h5", "h4": "h5"}


def _blocs_html(blocs: list[dict]) -> str:
    out = []
    for b in blocs:
        t = b.get("t")
        if t in _TITRES:
            out.append(f"<{_TITRES[t]}>{_e(smart_case(b.get('text')))}</{_TITRES[t]}>")
        elif t in ("p", "goal"):
            out.append(f"<p>{_inline(b)}</p>")
        elif t == "quote":
            out.append(f"<blockquote><p>{_inline(b)}</p></blockquote>")
        # pdp (marqueur interne) et table : absents de la page
    return "".join(out)


def smart_case(t: str | None) -> str:
    """« TITRE 1. LES MODES » → « Titre 1. Les modes » (comme le plan de l'embed
    Lib) ; un titre déjà en casse mixte reste tel quel."""
    t = t or ""
    if t != t.upper() or not re.search(r"[A-ZÀ-Ý]{3}", t):
        return t
    t = re.sub(r"(^|[.:]\s+)([a-zà-ÿ])", lambda m: m.group(1) + m.group(2).upper(), t.lower())
    # Chiffres romains : « Titre ii. » → « Titre II. »
    return re.sub(r"\b(titre|chapitre|section|partie|livre|sous-titre)\s+([ivxlc]+)\b",
                  lambda m: f"{m.group(1)} {m.group(2).upper()}", t, flags=re.I)


def _plan_html(plan: list[dict]) -> str:
    """Plan à deux niveaux (étapes et titres) en listes imbriquées."""
    entrees = [h for h in plan if h.get("level") in (1, 2)][:PLAN_MAX]
    if not entrees:
        return ""
    out, ouvert = ["<ul>"], False
    for h in entrees:
        texte = _e(smart_case(h.get("text")))
        if h["level"] == 1:
            if ouvert:
                out.append("</ul></li>")
                ouvert = False
            elif len(out) > 1:
                out.append("</li>")
            out.append(f"<li><p>{texte}</p>")
        else:
            if len(out) == 1:          # un titre avant toute étape
                out.append("<li><p>Introduction</p>")
            if not ouvert:
                out.append("<ul>")
                ouvert = True
            out.append(f"<li><p>{texte}</p></li>")
    out.append("</ul></li>" if ouvert else "</li>")
    out.append("</ul>")
    return "".join(out)


def _extrait(blocs: list[dict]) -> list[dict]:
    """Aperçu lisible sans compte dans l'embed, plafonné en mots."""
    from app.routers.lib import _coupe_visiteur

    pris, mots = [], 0
    for b in blocs[: _coupe_visiteur(blocs)]:
        mots += len((b.get("text") or "").split())
        if pris and mots > EXTRAIT_MOTS_MAX:
            break
        pris.append(b)
    return pris


def lib_description(doc: LibDocument) -> str:
    if (doc.description or "").strip():
        return _court(doc.description)
    if (doc.sous_titre or "").strip():
        return _court(doc.sous_titre)
    kind = KIND_LABELS.get(doc.kind, "Cours")
    niveau = NIVEAU_LABELS.get(doc.niveau, doc.niveau)
    sur = f" ({niveau})" if niveau else ""
    return _court(f"{kind} de droit : {doc.titre}{sur}. Plan détaillé et aperçu sur NAVIRE Lib.")


def lib_html(doc: LibDocument) -> str:
    from app.services import lib_parser as parser

    blocs = (doc.content or {}).get("blocks") or []
    plan = (doc.content or {}).get("plan") or parser.build_plan(blocs)
    out = []
    intro = (doc.description or "").strip() or (doc.sous_titre or "").strip()
    if intro:
        out.append(f"<p>{_e(intro)}</p>")
    plan_html = _plan_html(plan)
    if plan_html:
        out.append("<h2>Au programme</h2>" + plan_html)
    if not doc.is_plus:
        extrait = _blocs_html(_extrait(blocs))
        if extrait:
            out.append("<h2>Extrait</h2>" + extrait)
    return "".join(out)


def lib_cms(doc: LibDocument) -> dict:
    stats = (doc.content or {}).get("stats") or {}
    return {
        "navire_id": doc.id,
        "slug": doc.slug,
        "url": seo.lib_page_url(doc.slug),
        "titre": doc.titre,
        "type": KIND_LABELS.get(doc.kind, "Cours"),
        "niveau": doc.niveau,
        "niveau_label": NIVEAU_LABELS.get(doc.niveau, doc.niveau),
        "matiere": doc.matiere,
        "sous_titre": doc.sous_titre,
        "description": lib_description(doc),
        "contenu_html": lib_html(doc),
        "image_url": doc.image_url or None,
        "temps_lecture": stats.get("minutes") or None,
        "mise_a_jour": doc.maj,
        "date_mise_a_jour": _date_cms(doc.updated_at),
        "lib_plus": bool(doc.is_plus),
        # Bouton « Lire le cours » : le document ouvert dans l'embed Lib
        "lien_navire": f"{FRONTEND_URL}/lib?doc={doc.id}",
        "updated_at": doc.updated_at.isoformat() if doc.updated_at else None,
    }


@router.get("/lib")
def lib_cms_list(db: Session = Depends(get_db)):
    """Documents publiés de la bibliothèque commune (ni « Mes fichiers », ni Prépa)."""
    docs = db.execute(
        select(LibDocument).where(
            LibDocument.is_published.is_(True),
            LibDocument.owner_id.is_(None),
            LibDocument.prepa_ressource_id.is_(None),
            LibDocument.slug.is_not(None),
        ).order_by(LibDocument.id)
    ).scalars().all()
    return {"total": len(docs), "items": [lib_cms(d) for d in docs]}
