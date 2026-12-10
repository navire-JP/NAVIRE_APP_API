"""
Accueil de l'élève (embeds/home.html) : tout ce que l'accueil affiche, en un
seul appel, et les annonces / événements réglés depuis la console.

Élève (connecté) :
  GET /home/dashboard  → compte (photo, elo, rang, offre), Discord lié ou non
                         (et de quoi le lier), dernière actu, dernier cours Lib
                         publié, dernier article, quelques fichiers, calendrier
                         (séances Prép'AdJuris, épreuves, événements de la
                         console), devoir à faire (inscrits Prép'AdJuris) ou
                         offre Prép'AdJuris, annonces
  GET /home/feed       → fil de l'accueil : derniers posts des élèves, actus,
                         articles et cours NAVIRE Lib, du plus récent au plus
                         ancien, page par page (?offset=&limit=)
  GET /home/embed      → embeds/home.html servi par l'API

Console (admin, onglet « Accueil ») :
  GET    /admin/home/annonces            → toutes les annonces, masquées comprises
  POST   /admin/home/annonces            → ajoute une annonce
  PATCH  /admin/home/annonces/{id}       → modifie (titre, image, bouton, audience, dates, ordre, affichée)
  DELETE /admin/home/annonces/{id}
  POST   /admin/home/annonces/image      → envoie une image de fond (Cloudinary), renvoie son adresse
  GET    /admin/home/evenements          → événements du calendrier
  POST   /admin/home/evenements
  PATCH  /admin/home/evenements/{id}
  DELETE /admin/home/evenements/{id}
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, File as FastAPIFile, HTTPException, Query, UploadFile
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from sqlalchemy import desc, func, or_, select
from sqlalchemy.orm import Session

from app.core.lib_cover import lib_image_url
from app.core.cloudinary_client import (
    MAX_AVATAR_BYTES,
    is_allowed_image,
    resolve_avatar_url,
    upload_annonce_image,
)
from app.core.config import DISCORD_GUILD_ID, DISCORD_INVITE_URL, DISCORD_PREPA_ADJURIS_CHANNEL_ID
from app.core.navire_plans import plan_label
from app.core.prepa_adjuris_config import PREPA_MATIERE_NAMES, PREPA_NIVEAUX, matiere_niveau
from app.db.database import get_db
from app.db.models import (
    File as FileModel,
    HomeAnnonce,
    HomeEvenement,
    LibDocument,
    PrepaAdjurisDevoir,
    PrepaAdjurisEnrollment,
    PrepaAdjurisSeance,
    PrepaEpreuve,
    PrepaEpreuveSession,
    User,
    UserPost,
    VeilleItem,
)
from app.routers.admin_console import require_admin
from app.routers.auth import get_current_user
from app.services.discord_link import SOURCE_PROFILE, active_codes, seconds_left
from app.services.elo import tier_from_elo
from app.services.email import discord_sync_channel_url

router = APIRouter(tags=["home"])

EMBED = Path(__file__).resolve().parents[2] / "embeds" / "home.html"

AUDIENCES = ("tous", "prepa", "non_prepa")
FICHIERS_MAX = 4
ANNONCES_MAX = 6
# Calendrier : du début du mois en cours à deux mois devant.
CAL_JOURS_DEVANT = 62
EPREUVE_TYPES = {
    "dissertation": "Dissertation",
    "commentaire": "Commentaire d'arrêt",
    "cas_pratique": "Cas pratique",
    "fiche_arret": "Fiche d'arrêt",
}


# ============================================================
# Helpers
# ============================================================

def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def aware(dt: datetime | None) -> datetime | None:
    """SQLite rend des dates sans fuseau : elles sont en UTC."""
    if dt is not None and dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def iso(dt: datetime | None) -> str | None:
    dt = aware(dt)
    return dt.isoformat() if dt else None


def _clean(v: str | None, n: int | None = None) -> str:
    v = " ".join((v or "").split())
    return v[:n] if n else v


def _niveau_etudes(user: User) -> str | None:
    """L1…M1 lu dans le niveau d'études du compte (« L2 », « Licence 2 »…)."""
    s = (user.study_level or "").upper().replace("LICENCE ", "L").replace("MASTER ", "M")
    for n in PREPA_NIVEAUX:
        if n in s.split() or s.startswith(n):
            return n
    return None


def _contexte_prepa(db: Session, user: User) -> tuple[set[str], str | None]:
    actives = set(db.execute(
        select(PrepaAdjurisEnrollment.matiere_key).where(
            PrepaAdjurisEnrollment.user_id == user.id,
            PrepaAdjurisEnrollment.status == "active",
        )
    ).scalars().all())
    niveaux = sorted({matiere_niveau(k) for k in actives})
    return actives, (niveaux[0] if niveaux else None)


def _pour_audience(audience: str, prepa: bool) -> bool:
    return audience == "tous" or (audience == "prepa") == prepa


def _actu(it: VeilleItem | None) -> dict | None:
    if it is None:
        return None
    from app.routers.veille import RUBRIQUES
    from app.services import articles as articles_svc
    from app.services import seo

    when = aware(it.published_at or it.created_at)
    return {
        "id": it.id,
        "kind": it.kind or "actu",
        "title": it.title,
        "essentiel": it.essentiel,
        "category": it.category,
        "category_label": RUBRIQUES.get(it.category, (it.category or "").capitalize()),
        "source_name": it.source_name,
        "published_at": iso(when),
        "today": bool(when and when.date() == utcnow().date()),
        "url": articles_svc.article_url(it.id) if it.kind == articles_svc.ARTICLE_KIND else None,
        "slug": it.slug,
        "page_url": seo.actu_page_url(it.slug),
    }


def _dernier(db: Session, kind: str) -> VeilleItem | None:
    date_key = func.coalesce(VeilleItem.published_at, VeilleItem.created_at)
    q = select(VeilleItem).order_by(date_key.desc(), VeilleItem.id.desc()).limit(1)
    if kind == "article":
        q = q.where(VeilleItem.kind == "article")
    else:
        q = q.where(or_(VeilleItem.kind.is_(None), VeilleItem.kind != "article"))
    return db.execute(q).scalar_one_or_none()


def _cours(db: Session) -> dict | None:
    """Dernier document NAVIRE Lib publié par la console (ni perso, ni Prépa)."""
    d = db.execute(
        select(LibDocument)
        .where(
            LibDocument.is_published.is_(True),
            LibDocument.owner_id.is_(None),
            LibDocument.prepa_ressource_id.is_(None),
        )
        .order_by(LibDocument.created_at.desc(), LibDocument.id.desc())
        .limit(1)
    ).scalar_one_or_none()
    if d is None:
        return None
    stats = (d.content or {}).get("stats") or {}
    return {
        "id": d.id,
        "kind": d.kind,
        "titre": d.titre,
        "sous_titre": d.sous_titre,
        "matiere": d.matiere,
        "niveau": d.niveau,
        "plus": d.is_plus,
        "minutes": stats.get("minutes"),
        "image_url": lib_image_url(d),
        "description": d.description or None,
        "published_at": iso(d.created_at),
    }


def _fichiers(db: Session, user: User) -> dict:
    total = db.execute(
        select(func.count()).select_from(FileModel).where(FileModel.user_id == user.id)
    ).scalar_one()
    rows = db.execute(
        select(FileModel)
        .where(FileModel.user_id == user.id)
        .order_by(desc(FileModel.created_at))
        .limit(FICHIERS_MAX)
    ).scalars().all()
    return {
        "total": int(total or 0),
        "items": [
            {
                "id": r.id,
                "name": r.filename_original,
                "size_bytes": r.size_bytes,
                "created_at": iso(r.created_at),
            }
            for r in rows
        ],
    }


def _groupes(db: Session, user: User) -> set[int]:
    from app.services.professeurs import groupes_de_l_etudiant

    return groupes_de_l_etudiant(db, user.id)


def _calendrier(db: Session, user: User, actives: set[str], niveau: str | None,
                groupes: set[int], prepa: bool) -> list[dict]:
    now = utcnow()
    debut = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0) - timedelta(days=1)
    fin = now + timedelta(days=CAL_JOURS_DEVANT)
    items: list[dict] = []

    if niveau:
        seances = db.execute(
            select(PrepaAdjurisSeance).where(
                PrepaAdjurisSeance.niveau == niveau,
                PrepaAdjurisSeance.date_debut >= debut,
                PrepaAdjurisSeance.date_debut <= fin,
            ).order_by(PrepaAdjurisSeance.date_debut)
        ).scalars().all()
        for s in seances:
            if s.matiere_key is not None and s.matiere_key not in actives:
                continue
            items.append({
                "id": f"s{s.id}",
                "type": "cours",
                "titre": s.titre or PREPA_MATIERE_NAMES.get(s.matiere_key or "", "Séance commune"),
                "sous_titre": PREPA_MATIERE_NAMES.get(s.matiere_key, s.matiere_key) if s.matiere_key else "Séance commune",
                "date": iso(s.date_debut),
                "duree_minutes": s.duree_minutes,
                "annule": s.statut == "annulee",
                "lien": s.lien or None,
            })

    if groupes:
        epreuves = db.execute(
            select(PrepaEpreuve).where(
                PrepaEpreuve.classe_id.in_(groupes),
                PrepaEpreuve.ouvre_le >= debut,
                PrepaEpreuve.ouvre_le <= fin,
            )
        ).scalars().all()
        for e in epreuves:
            items.append({
                "id": f"e{e.id}",
                "type": "devoir",
                "titre": e.titre,
                "sous_titre": EPREUVE_TYPES.get(e.type, e.type),
                "date": iso(e.ouvre_le),
                "duree_minutes": e.duree_minutes,
                "annule": False,
                "lien": None,
            })

    niveau_compte = niveau or _niveau_etudes(user)
    evenements = db.execute(
        select(HomeEvenement).where(
            HomeEvenement.active.is_(True),
            HomeEvenement.date_debut >= debut,
            HomeEvenement.date_debut <= fin,
        )
    ).scalars().all()
    for ev in evenements:
        if not _pour_audience(ev.audience, prepa):
            continue
        if ev.niveau and ev.niveau != niveau_compte:
            continue
        items.append({
            "id": f"v{ev.id}",
            "type": "evenement",
            "titre": ev.titre,
            "sous_titre": ev.description,
            "date": iso(ev.date_debut),
            "duree_minutes": ev.duree_minutes,
            "annule": False,
            "lien": ev.lien or None,
        })

    items.sort(key=lambda x: x["date"] or "")
    return items


def _devoir(db: Session, user: User, groupes: set[int]) -> dict:
    """
    Épreuve à faire : ouverte ou à venir dans un groupe de l'élève, pas encore
    rendue ni abandonnée. La plus urgente passe devant (ouverte d'abord, puis
    la plus proche). Et la dernière copie corrigée, pour la retrouver vite.
    """
    now = utcnow()
    a_faire = []
    if groupes:
        epreuves = db.execute(
            select(PrepaEpreuve).where(
                PrepaEpreuve.classe_id.in_(groupes),
                PrepaEpreuve.ferme_le >= now,
            ).order_by(PrepaEpreuve.ouvre_le)
        ).scalars().all()
        faites = set(db.execute(
            select(PrepaEpreuveSession.epreuve_id).where(
                PrepaEpreuveSession.user_id == user.id,
                PrepaEpreuveSession.epreuve_id.is_not(None),
                or_(PrepaEpreuveSession.rendu_le.is_not(None), PrepaEpreuveSession.abandonnee.is_(True)),
            )
        ).scalars().all())
        a_faire = [e for e in epreuves if e.id not in faites]

    def row(e: PrepaEpreuve) -> dict:
        from app.db.models import PrepaAdjurisClasse

        c = db.get(PrepaAdjurisClasse, e.classe_id)
        ouverte = aware(e.ouvre_le) <= now
        return {
            "id": e.id,
            "titre": e.titre,
            "type_label": EPREUVE_TYPES.get(e.type, e.type),
            "matiere": PREPA_MATIERE_NAMES.get(c.matiere_key, c.matiere_key) if c else None,
            "duree_minutes": e.duree_minutes,
            "ouvre_le": iso(e.ouvre_le),
            "ferme_le": iso(e.ferme_le),
            "etat": "ouverte" if ouverte else "a_venir",
            "nouveau": aware(e.created_at) >= now - timedelta(days=7) if e.created_at else False,
        }

    a_faire.sort(key=lambda e: (aware(e.ouvre_le) > now, aware(e.ouvre_le)))

    corrige = db.execute(
        select(PrepaAdjurisDevoir)
        .where(PrepaAdjurisDevoir.user_id == user.id, PrepaAdjurisDevoir.statut == "corrige")
        .order_by(PrepaAdjurisDevoir.corrige_le.desc(), PrepaAdjurisDevoir.id.desc())
        .limit(1)
    ).scalar_one_or_none()

    return {
        "mode": "prepa",
        "a_faire": [row(e) for e in a_faire[:3]],
        "nb_a_faire": len(a_faire),
        "derniere_correction": {
            "id": corrige.id,
            "titre": corrige.titre,
            "matiere": PREPA_MATIERE_NAMES.get(corrige.matiere_key, corrige.matiere_key),
            "note": corrige.note or None,
            "corrige_le": iso(corrige.corrige_le),
        } if corrige else None,
    }


def _annonces(db: Session, prepa: bool) -> list[dict]:
    now = utcnow()
    rows = db.execute(
        select(HomeAnnonce)
        .where(HomeAnnonce.active.is_(True))
        .order_by(HomeAnnonce.position, HomeAnnonce.id)
    ).scalars().all()
    out = []
    for a in rows:
        if not _pour_audience(a.audience, prepa):
            continue
        if a.debut and aware(a.debut) > now:
            continue
        if a.fin and aware(a.fin) < now:
            continue
        out.append(_annonce_public(a))
    return out[:ANNONCES_MAX]


def _annonce_public(a: HomeAnnonce) -> dict:
    return {
        "id": a.id,
        "titre": a.titre,
        "sous_titre": a.sous_titre,
        "image_url": a.image_url or None,
        "bouton_label": a.bouton_label or None,
        "bouton_url": a.bouton_url or None,
    }


def _discord(db: Session, user: User, prepa: bool = False) -> dict:
    out = {
        "linked": bool(user.discord_id),
        "invite_url": DISCORD_INVITE_URL or None,
        "channel_url": discord_sync_channel_url() or None,
        # Encart Discord de l'accueil : le serveur, et pour les inscrits
        # Prép'AdJuris le salon principal des cours (s'il est configuré).
        "server_url": f"https://discord.com/channels/{DISCORD_GUILD_ID}" if DISCORD_GUILD_ID else None,
        "cours_url": (
            f"https://discord.com/channels/{DISCORD_GUILD_ID}/{DISCORD_PREPA_ADJURIS_CHANNEL_ID}"
            if prepa and DISCORD_GUILD_ID and DISCORD_PREPA_ADJURIS_CHANNEL_ID else None
        ),
        "code": None,
    }
    if out["linked"]:
        return out
    # Code encore valable (rechargement de la page) : on reprend le décompte.
    actif = next((r for r in active_codes(db, user.id) if r.source == SOURCE_PROFILE), None)
    if actif and seconds_left(actif) > 0:
        out["code"] = {"code": actif.code, "expires_in": seconds_left(actif)}
    return out


def _peut_publier_articles(db: Session, user: User) -> bool:
    from app.services import articles as articles_svc
    return bool(articles_svc.can_publish(db, user))


# ============================================================
# Fil de l'accueil : posts, actus, articles, cours
# ============================================================

FEED_LIMIT_MAX = 20
FEED_TYPES = ("post", "actu", "article", "cours")


def _feed_post(d: dict) -> dict:
    """Post d'élève, sérialisé comme sur le profil (social._serialize)."""
    a = d.get("author") or None
    return {
        **d,
        "type": "post",
        "date": d.get("created_at"),
        "title": None,
        "text": d.get("text") or "",
        "author": {"id": a["id"], "name": a["username"], "avatar_url": a["avatar_url"],
                   "university": a.get("university"), "role": None} if a else None,
        "url": None,
    }


def _feed_veille(h: dict) -> dict:
    """Actu ou article, sérialisé comme dans la Veille (veille._hub_item)."""
    return {
        **h,
        "type": "article" if h.get("kind") == "article" else "actu",
        "date": h.get("published_at"),
        "text": h.get("essentiel") or "",
    }


def _feed_cours(d: LibDocument) -> dict:
    stats = (d.content or {}).get("stats") or {}
    return {
        "type": "cours",
        "id": d.id,
        "date": iso(aware(d.created_at)),
        "title": d.titre,
        "text": d.description or d.sous_titre or "",
        "kind": d.kind,
        "matiere": d.matiere,
        "niveau": d.niveau,
        "plus": d.is_plus,
        "minutes": stats.get("minutes"),
        "image_url": lib_image_url(d),
        "author": None,
        "url": None,
    }


@router.get("/home/feed")
def home_feed(
    offset: int = Query(0, ge=0, le=500),
    limit: int = Query(6, ge=1, le=FEED_LIMIT_MAX),
    type: str | None = Query(None, description="post, actu, article ou cours ; rien : tout"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Fil de l'accueil, du plus récent au plus ancien : posts des élèves, actus,
    articles et documents NAVIRE Lib publiés (`type` pour n'en garder qu'un).
    Page par page : on prend les offset + limit plus récents de chaque source,
    on fusionne, on coupe. Posts et actus ont les champs du profil et de la
    Veille (is_saved, saves_count, author, rubrique, source…).
    """
    from app.routers import social, veille
    from app.services import articles as articles_svc

    if type is not None and type not in FEED_TYPES:
        raise HTTPException(400, detail=f"type invalide : {type}")
    types = {type} if type else set(FEED_TYPES)
    n = offset + limit
    items: list[dict] = []
    total = 0

    if "post" in types:
        posts = db.execute(select(UserPost).order_by(UserPost.created_at.desc(), UserPost.id.desc()).limit(n)).scalars().all()
        items += [_feed_post(d) for d in social._serialize(db, list(posts), user)]
        total += int(db.execute(select(func.count(UserPost.id))).scalar_one() or 0)

    if types & {"actu", "article"}:
        est_article = VeilleItem.kind == articles_svc.ARTICLE_KIND
        cond = [] if {"actu", "article"} <= types else [est_article if "article" in types else or_(VeilleItem.kind.is_(None), ~est_article)]
        date_veille = func.coalesce(VeilleItem.published_at, VeilleItem.created_at)
        veilles = db.execute(select(VeilleItem).where(*cond).order_by(date_veille.desc(), VeilleItem.id.desc()).limit(n)).scalars().all()
        lus, gardes = veille._read_ids(db, user), veille._saved_ids(db, user)
        items += [_feed_veille(veille._hub_item(v, lus, gardes)) for v in veilles]
        total += int(db.execute(select(func.count(VeilleItem.id)).where(*cond)).scalar_one() or 0)

    if "cours" in types:
        lib_where = (
            LibDocument.is_published.is_(True),
            LibDocument.owner_id.is_(None),
            LibDocument.prepa_ressource_id.is_(None),
        )
        cours = db.execute(select(LibDocument).where(*lib_where).order_by(LibDocument.created_at.desc(), LibDocument.id.desc()).limit(n)).scalars().all()
        items += [_feed_cours(c) for c in cours]
        total += int(db.execute(select(func.count(LibDocument.id)).where(*lib_where)).scalar_one() or 0)

    items.sort(key=lambda x: x["date"] or "", reverse=True)
    page = items[offset:offset + limit]
    return {"offset": offset, "limit": limit, "total": total, "has_more": offset + len(page) < total, "items": page}


# ============================================================
# Élève
# ============================================================

@router.get("/home/dashboard")
def home_dashboard(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    actives, niveau = _contexte_prepa(db, user)
    prepa = bool(actives)
    groupes = _groupes(db, user) if prepa else set()

    elo = int(user.elo or 0)
    rank = int(db.execute(select(func.count()).select_from(User).where(User.elo > elo)).scalar_one() or 0) + 1
    tier = tier_from_elo(elo)

    return {
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "avatar_url": resolve_avatar_url(user.avatar_url),
            "banner_url": user.banner_url or None,
            "university": user.university or "",
            "study_level": user.study_level or "",
            "plan": user.plan or "free",
            "plan_label": plan_label(user.plan),
            "elo": elo,
            "rank": rank,
            "tier": tier["tier"],
            "next_tier": tier["next_tier"],
            "next_tier_min": tier["next_tier_min"],
            "progress": tier["progress"],
            "streak": int(user.discord_streak or 0),
            "is_admin": bool(user.is_admin),
            "can_publish_articles": _peut_publier_articles(db, user),
        },
        "prepa": {
            "inscrit": prepa,
            "niveau": niveau,
            "matieres": [PREPA_MATIERE_NAMES.get(k, k) for k in sorted(actives)],
        },
        "discord": _discord(db, user, prepa),
        "actu": _actu(_dernier(db, "actu")),
        "article": _actu(_dernier(db, "article")),
        "cours": _cours(db),
        "fichiers": _fichiers(db, user),
        "calendrier": _calendrier(db, user, actives, niveau, groupes, prepa),
        "devoir": _devoir(db, user, groupes) if prepa else {"mode": "promo"},
        "annonces": _annonces(db, prepa),
        "server_now": iso(utcnow()),
    }


@router.get("/home/embed", response_class=HTMLResponse, include_in_schema=False)
def home_embed():
    html = EMBED.read_text(encoding="utf-8")
    return HTMLResponse(
        "<!doctype html><html lang=\"fr\"><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
        "<title>NAVIRE</title><style>html,body{margin:0;background:#05070d}</style></head><body>"
        + html + "</body></html>"
    )


# ============================================================
# Console : annonces
# ============================================================

Audience = Literal["tous", "prepa", "non_prepa"]


class AnnonceIn(BaseModel):
    titre: str = Field(..., min_length=1, max_length=140)
    sous_titre: str = Field("", max_length=240)
    image_url: str = Field("", max_length=500)
    bouton_label: str = Field("", max_length=40)
    bouton_url: str = Field("", max_length=500)
    audience: Audience = "tous"
    debut: datetime | None = None
    fin: datetime | None = None
    active: bool = True


class AnnoncePatch(BaseModel):
    titre: str | None = Field(None, min_length=1, max_length=140)
    sous_titre: str | None = Field(None, max_length=240)
    image_url: str | None = Field(None, max_length=500)
    bouton_label: str | None = Field(None, max_length=40)
    bouton_url: str | None = Field(None, max_length=500)
    audience: Audience | None = None
    debut: datetime | None = None
    fin: datetime | None = None
    position: int | None = None
    active: bool | None = None


def _url(v: str | None) -> str:
    v = (v or "").strip()
    if v and not v.lower().startswith(("https://", "http://", "/")):
        raise HTTPException(400, detail="Adresse invalide : elle doit commencer par https://")
    return v


def _annonce_admin(a: HomeAnnonce) -> dict:
    return {
        **_annonce_public(a),
        "audience": a.audience,
        "debut": iso(a.debut),
        "fin": iso(a.fin),
        "position": a.position,
        "active": a.active,
        "created_at": iso(a.created_at),
    }


def _check_dates(debut: datetime | None, fin: datetime | None) -> None:
    if debut and fin and aware(fin) <= aware(debut):
        raise HTTPException(400, detail="La fin d'affichage doit suivre le début.")


@router.get("/admin/home/annonces")
def admin_annonces(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    rows = db.execute(select(HomeAnnonce).order_by(HomeAnnonce.position, HomeAnnonce.id)).scalars().all()
    return {"items": [_annonce_admin(a) for a in rows]}


@router.post("/admin/home/annonces")
def admin_annonce_create(body: AnnonceIn, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    _check_dates(body.debut, body.fin)
    if bool(body.bouton_label.strip()) != bool(body.bouton_url.strip()):
        raise HTTPException(400, detail="Le bouton a besoin d'un texte et d'un lien.")
    pos = db.execute(select(func.max(HomeAnnonce.position))).scalar_one() or 0
    a = HomeAnnonce(
        titre=_clean(body.titre, 140),
        sous_titre=_clean(body.sous_titre, 240),
        image_url=_url(body.image_url),
        bouton_label=_clean(body.bouton_label, 40),
        bouton_url=_url(body.bouton_url),
        audience=body.audience,
        debut=body.debut,
        fin=body.fin,
        active=body.active,
        position=pos + 1,
    )
    db.add(a)
    db.commit()
    db.refresh(a)
    return _annonce_admin(a)


@router.patch("/admin/home/annonces/{annonce_id}")
def admin_annonce_update(annonce_id: int, body: AnnoncePatch, db: Session = Depends(get_db),
                         admin: User = Depends(require_admin)):
    a = db.get(HomeAnnonce, annonce_id)
    if a is None:
        raise HTTPException(404, detail="Annonce introuvable.")
    data = body.model_dump(exclude_unset=True)
    if "titre" in data and data["titre"] is not None:
        a.titre = _clean(data["titre"], 140)
    if "sous_titre" in data:
        a.sous_titre = _clean(data["sous_titre"], 240)
    if "image_url" in data:
        a.image_url = _url(data["image_url"])
    if "bouton_label" in data:
        a.bouton_label = _clean(data["bouton_label"], 40)
    if "bouton_url" in data:
        a.bouton_url = _url(data["bouton_url"])
    if data.get("audience"):
        a.audience = data["audience"]
    if "debut" in data:
        a.debut = data["debut"]
    if "fin" in data:
        a.fin = data["fin"]
    if data.get("position") is not None:
        a.position = data["position"]
    if data.get("active") is not None:
        a.active = data["active"]
    _check_dates(a.debut, a.fin)
    if bool(a.bouton_label) != bool(a.bouton_url):
        raise HTTPException(400, detail="Le bouton a besoin d'un texte et d'un lien.")
    db.commit()
    db.refresh(a)
    return _annonce_admin(a)


@router.delete("/admin/home/annonces/{annonce_id}")
def admin_annonce_delete(annonce_id: int, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    a = db.get(HomeAnnonce, annonce_id)
    if a is None:
        raise HTTPException(404, detail="Annonce introuvable.")
    db.delete(a)
    db.commit()
    return {"ok": True}


@router.post("/admin/home/annonces/image")
async def admin_annonce_image(file: UploadFile = FastAPIFile(...), admin: User = Depends(require_admin)):
    if not is_allowed_image(file.content_type):
        raise HTTPException(400, detail="Image JPG, PNG ou WebP uniquement.")
    data = await file.read()
    if not data:
        raise HTTPException(400, detail="Fichier vide.")
    if len(data) > MAX_AVATAR_BYTES:
        raise HTTPException(413, detail="Image trop lourde (8 Mo au plus).")
    try:
        url = upload_annonce_image(data, uuid.uuid4().hex[:12])
    except Exception:
        raise HTTPException(502, detail="Envoi de l'image impossible. Réessaie.")
    return {"url": url}


# ============================================================
# Console : événements du calendrier
# ============================================================

class EvenementIn(BaseModel):
    titre: str = Field(..., min_length=1, max_length=160)
    description: str = Field("", max_length=400)
    date_debut: datetime
    duree_minutes: int = Field(60, ge=0, le=24 * 60)
    lien: str = Field("", max_length=500)
    audience: Audience = "tous"
    niveau: Literal["", "L1", "L2", "L3", "M1"] = ""
    active: bool = True


class EvenementPatch(BaseModel):
    titre: str | None = Field(None, min_length=1, max_length=160)
    description: str | None = Field(None, max_length=400)
    date_debut: datetime | None = None
    duree_minutes: int | None = Field(None, ge=0, le=24 * 60)
    lien: str | None = Field(None, max_length=500)
    audience: Audience | None = None
    niveau: Literal["", "L1", "L2", "L3", "M1"] | None = None
    active: bool | None = None


def _evenement_admin(e: HomeEvenement) -> dict:
    return {
        "id": e.id,
        "titre": e.titre,
        "description": e.description,
        "date_debut": iso(e.date_debut),
        "duree_minutes": e.duree_minutes,
        "lien": e.lien or None,
        "audience": e.audience,
        "niveau": e.niveau,
        "active": e.active,
    }


@router.get("/admin/home/evenements")
def admin_evenements(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    rows = db.execute(select(HomeEvenement).order_by(HomeEvenement.date_debut.desc())).scalars().all()
    return {"items": [_evenement_admin(e) for e in rows]}


@router.post("/admin/home/evenements")
def admin_evenement_create(body: EvenementIn, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    e = HomeEvenement(
        titre=_clean(body.titre, 160),
        description=_clean(body.description, 400),
        date_debut=body.date_debut,
        duree_minutes=body.duree_minutes,
        lien=_url(body.lien),
        audience=body.audience,
        niveau=body.niveau,
        active=body.active,
    )
    db.add(e)
    db.commit()
    db.refresh(e)
    return _evenement_admin(e)


@router.patch("/admin/home/evenements/{evenement_id}")
def admin_evenement_update(evenement_id: int, body: EvenementPatch, db: Session = Depends(get_db),
                           admin: User = Depends(require_admin)):
    e = db.get(HomeEvenement, evenement_id)
    if e is None:
        raise HTTPException(404, detail="Événement introuvable.")
    data = body.model_dump(exclude_unset=True)
    if data.get("titre") is not None:
        e.titre = _clean(data["titre"], 160)
    if "description" in data:
        e.description = _clean(data["description"], 400)
    if data.get("date_debut") is not None:
        e.date_debut = data["date_debut"]
    if data.get("duree_minutes") is not None:
        e.duree_minutes = data["duree_minutes"]
    if "lien" in data:
        e.lien = _url(data["lien"])
    if data.get("audience"):
        e.audience = data["audience"]
    if data.get("niveau") is not None:
        e.niveau = data["niveau"]
    if data.get("active") is not None:
        e.active = data["active"]
    db.commit()
    db.refresh(e)
    return _evenement_admin(e)


@router.delete("/admin/home/evenements/{evenement_id}")
def admin_evenement_delete(evenement_id: int, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    e = db.get(HomeEvenement, evenement_id)
    if e is None:
        raise HTTPException(404, detail="Événement introuvable.")
    db.delete(e)
    db.commit()
    return {"ok": True}
