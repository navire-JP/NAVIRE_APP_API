"""
Page d'accueil publique (landing) : données des embeds hero et avis.

Public (sans compte) :
  GET /landing/hero          → 4 premiers du classement (pseudo, photo) et nombre de membres
  GET /landing/avis          → avis affichés, dans l'ordre de la console
  GET /landing/professeurs   → professeurs actifs : nom, photo, grade, matières, bio ; fiche
                               publique en ligne : données de la fiche + lien /professeurs#slug
  GET /landing/agenda        → séances Prép'AdJuris à venir (agenda de la console), sans lien de visio
  GET /landing/embed/hero    → embeds/landing_hero.html servi par l'API
  GET /landing/embed/avis    → embeds/landing_avis.html servi par l'API
  GET /landing/embed/features → embeds/landing_features.html servi par l'API
  GET /landing/embed/professeurs → embeds/landing_professeurs.html servi par l'API
  GET /landing/embed/suite   → embeds/landing_suite.html (dernière actu, emploi du temps) servi par l'API

Console (admin, onglet « Avis ») :
  GET    /admin/avis         → tous les avis, masqués compris
  GET    /admin/avis/comptes?q= → recherche du compte à relier (pseudo ou email)
  POST   /admin/avis         → ajoute un avis relié à un compte (user_id)
  PATCH  /admin/avis/{id}    → texte, note, mention, ordre, affiché / masqué
  DELETE /admin/avis/{id}

Le nom et la photo d'un avis viennent toujours du compte relié : aucun avis
sans vrai compte NAVIRE.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.core.cloudinary_client import resolve_avatar_url
from app.db.database import get_db
from app.core.prepa_adjuris_config import PREPA_MATIERE_NAMES, PREPA_NIVEAUX, PREPA_PRICES, matiere_niveau, meta_matiere
from app.db.models import LandingAvis, PrepaAdjurisProfesseur, PrepaAdjurisSeance, User
from app.routers.admin_console import require_admin

router = APIRouter(tags=["landing"])

EMBEDS_DIR = Path(__file__).resolve().parents[2] / "embeds"


# ============================================================
# Helpers
# ============================================================

def _clean(v: str | None) -> str | None:
    v = " ".join((v or "").split())
    return v or None


def _auteur(u: User) -> dict:
    return {
        "id": u.id,
        "username": u.username,
        "avatar_url": resolve_avatar_url(u.avatar_url),
        "university": u.university or "",
        "study_level": u.study_level or "",
    }


def _mention(a: LandingAvis) -> str:
    if a.mention:
        return a.mention
    u = a.user
    return " · ".join(x for x in (u.study_level, u.university) if x)


def _avis_public(a: LandingAvis) -> dict:
    return {
        "id": a.id,
        "texte": a.texte,
        "note": int(a.note or 5),
        "mention": _mention(a),
        "user": {"username": a.user.username, "avatar_url": resolve_avatar_url(a.user.avatar_url)},
    }


def _avis_admin(a: LandingAvis) -> dict:
    return {
        "id": a.id,
        "texte": a.texte,
        "note": int(a.note or 5),
        "mention": a.mention,
        "mention_affichee": _mention(a),
        "position": a.position,
        "active": bool(a.active),
        "created_at": a.created_at.isoformat() if a.created_at else None,
        "user": {**_auteur(a.user), "email": a.user.email},
    }


def _embed(fichier: str, titre: str, fond: str = "#05070d") -> HTMLResponse:
    contenu = (EMBEDS_DIR / fichier).read_text(encoding="utf-8")
    contenu = contenu.replace('API: "https://navire-app-api.onrender.com"', 'API: ""')
    return HTMLResponse(
        '<!DOCTYPE html><html lang="fr"><head><meta charset="UTF-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f'<title>{titre}</title></head>'
        f'<body style="margin:0;background:{fond}">{contenu}</body></html>'
    )


# ============================================================
# Public
# ============================================================

@router.get("/landing/hero")
def landing_hero(db: Session = Depends(get_db)):
    """4 premiers du classement général (Elo), pour la pastille du hero."""
    top = db.execute(
        select(User).where(User.elo > 0).order_by(desc(User.elo), User.id).limit(4)
    ).scalars().all()
    membres = db.execute(select(func.count(User.id))).scalar_one()
    return {
        "top": [{"username": u.username, "avatar_url": resolve_avatar_url(u.avatar_url)} for u in top],
        "membres": int(membres or 0),
    }


@router.get("/landing/avis")
def landing_avis(db: Session = Depends(get_db)):
    rows = db.execute(
        select(LandingAvis)
        .where(LandingAvis.active.is_(True))
        .order_by(LandingAvis.position, LandingAvis.id)
    ).scalars().all()
    return {"items": [_avis_public(a) for a in rows if a.user]}


# Grades techniques → libellé affiché. Un grade libre (« Avocate », « Juriste »)
# s'affiche tel quel.
GRADES_AFFICHES = {"ChargéTD": "Chargé de TD", "ChargeeTD": "Chargée de TD", "ChargéeTD": "Chargée de TD"}


@router.get("/landing/professeurs")
def landing_professeurs(db: Session = Depends(get_db)):
    """
    Professeurs actifs de la Prép'AdJuris, pour la page d'accueil. Ni email,
    ni rémunération, ni groupe. Matières : celles des groupes actifs où le
    professeur est affecté.

    Fiche publique en ligne (app/services/prof_profils.py) : nom tel que le
    professeur l'a choisi, photo, statut et extrait de la fiche, `slug` et
    `lien` vers /professeurs#slug ; ces professeurs passent en premier, dans
    l'ordre du catalogue. Sans fiche : prénom + initiale, photo et bio du
    compte, `slug` et `lien` à null.
    """
    from app.routers.prof_profils import lien_fiche
    from app.services import prof_profils

    ordre = {k: i for i, k in enumerate(PREPA_PRICES)}
    fiches = {f.professeur_id: f for f in prof_profils.profils_publics(db)}
    rang = {pid: i for i, pid in enumerate(fiches)}
    profs = db.execute(
        select(PrepaAdjurisProfesseur)
        .where(PrepaAdjurisProfesseur.status == "active")
        .order_by(PrepaAdjurisProfesseur.created_at, PrepaAdjurisProfesseur.id)
    ).scalars().all()
    profs = sorted(profs, key=lambda p: rang.get(p.id, len(rang)))
    items = []
    for p in profs:
        u = p.user
        if not u:
            continue
        cles = sorted(
            {a.classe.matiere_key for a in p.affectations if a.classe and a.classe.is_active},
            key=lambda k: ordre.get(k, 99),
        )
        matieres = [{"niveau": matiere_niveau(k), "nom": PREPA_MATIERE_NAMES.get(k, k)} for k in cles]
        f = fiches.get(p.id)
        if f is not None:
            carte = prof_profils.carte_publique(f)
            items.append({
                "nom": carte["nom"],
                "avatar_url": carte["photo_url"],
                "grade": carte["statut_label"] or GRADES_AFFICHES.get(p.grade, p.grade or ""),
                "bio": carte["extrait"],
                "matieres": matieres,
                "slug": f.slug,
                "lien": lien_fiche(f.slug),
            })
            continue
        prenom = (p.prenom or "").strip() or (u.username or "").strip()
        initiale = (p.nom or "").strip()[:1].upper()
        items.append({
            "nom": f"{prenom} {initiale}." if initiale else prenom,
            "avatar_url": resolve_avatar_url(u.avatar_url),
            "grade": GRADES_AFFICHES.get(p.grade, p.grade or ""),
            "bio": (u.bio or "").strip(),
            "matieres": matieres,
            "slug": None,
            "lien": None,
        })
    return {"items": items}


@router.get("/landing/agenda")
def landing_agenda(jours: int = Query(default=28, ge=1, le=90), db: Session = Depends(get_db)):
    """
    Emploi du temps public de la Prép'AdJuris : les séances prévues dans la
    console (onglet agenda) sur les `jours` à venir. Séances annulées exclues.
    Jamais de lien de visio : il reste réservé aux inscrits (espace Prépa).
    """
    maintenant = datetime.now(timezone.utc)
    rows = db.execute(
        select(PrepaAdjurisSeance)
        .where(
            PrepaAdjurisSeance.statut != "annulee",
            # séance en cours comprise : début jusqu'à 3 h avant maintenant
            PrepaAdjurisSeance.date_debut >= maintenant - timedelta(hours=3),
            PrepaAdjurisSeance.date_debut < maintenant + timedelta(days=jours),
        )
        .order_by(PrepaAdjurisSeance.date_debut, PrepaAdjurisSeance.id)
    ).scalars().all()

    def utc(dt: datetime) -> datetime:
        return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)

    items = []
    for s in rows:
        debut = utc(s.date_debut)
        fin = debut + timedelta(minutes=int(s.duree_minutes or 60))
        if fin <= maintenant:
            continue
        items.append({
            "id": s.id,
            "niveau": s.niveau,
            "matiere": PREPA_MATIERE_NAMES.get(s.matiere_key, "") if s.matiere_key else "",
            "matiere_key": s.matiere_key,
            "semestre": meta_matiere(s.matiere_key).get("semestre") if s.matiere_key else None,
            "titre": (s.titre or "").strip(),
            "date_debut": debut.isoformat(),
            "duree_minutes": int(s.duree_minutes or 60),
            "en_cours": debut <= maintenant < fin,
        })
    return {"niveaux": list(PREPA_NIVEAUX), "items": items}


@router.get("/landing/embed/hero", response_class=HTMLResponse, include_in_schema=False)
def embed_hero():
    return _embed("landing_hero.html", "NAVIRE")


@router.get("/landing/embed/avis", response_class=HTMLResponse, include_in_schema=False)
def embed_avis():
    return _embed("landing_avis.html", "Avis NAVIRE")


@router.get("/landing/embed/features", response_class=HTMLResponse, include_in_schema=False)
def embed_features():
    return _embed("landing_features.html", "Fonctionnalités NAVIRE", fond="#f6f7fb")


@router.get("/landing/embed/suite", response_class=HTMLResponse, include_in_schema=False)
def embed_suite():
    return _embed("landing_suite.html", "NAVIRE", fond="#ffffff")


@router.get("/landing/embed/professeurs", response_class=HTMLResponse, include_in_schema=False)
def embed_professeurs():
    return _embed("landing_professeurs.html", "Professeurs NAVIRE", fond="#ffffff")


# ============================================================
# Console admin
# ============================================================

class AvisIn(BaseModel):
    user_id: int
    texte: str = Field(..., min_length=1, max_length=600)
    note: int = Field(default=5, ge=1, le=5)
    mention: str | None = Field(default=None, max_length=80)
    active: bool = True


class AvisPatch(BaseModel):
    user_id: int | None = None
    texte: str | None = Field(default=None, min_length=1, max_length=600)
    note: int | None = Field(default=None, ge=1, le=5)
    mention: str | None = Field(default=None, max_length=80)
    position: int | None = None
    active: bool | None = None


def _texte(v: str | None) -> str:
    # Garde les retours à la ligne, retire les espaces en trop autour.
    t = "\n".join(" ".join(l.split()) for l in (v or "").strip().splitlines()).strip()
    if not t:
        raise HTTPException(400, detail="Avis vide.")
    return t


def _user_or_404(db: Session, user_id: int) -> User:
    u = db.get(User, user_id)
    if not u:
        raise HTTPException(404, detail="Compte introuvable.")
    return u


@router.get("/admin/avis")
def admin_avis_list(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    rows = db.execute(
        select(LandingAvis).order_by(LandingAvis.position, LandingAvis.id)
    ).scalars().all()
    return {"items": [_avis_admin(a) for a in rows if a.user]}


@router.get("/admin/avis/comptes")
def admin_avis_comptes(q: str = "", db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    """
    Comptes dont le pseudo ou l'email contient `q` (sans tenir compte des
    majuscules), exacts d'abord. Route propre à l'onglet Avis : /admin/users
    (app/routers/admin.py) ne filtre pas.
    """
    s = (q or "").strip()
    if len(s) < 2:
        return {"items": []}
    like = f"%{s}%"
    rows = db.execute(
        select(User)
        .where(User.email.ilike(like) | User.username.ilike(like))
        .order_by(User.id)
        .limit(50)
    ).scalars().all()
    low = s.lower()
    rows.sort(key=lambda u: (
        0 if low in ((u.email or "").lower(), (u.username or "").lower()) else 1,
        0 if (u.username or "").lower().startswith(low) or (u.email or "").lower().startswith(low) else 1,
        u.id,
    ))
    return {"items": [{**_auteur(u), "email": u.email} for u in rows[:8]]}


@router.post("/admin/avis")
def admin_avis_create(body: AvisIn, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    _user_or_404(db, body.user_id)
    position = (db.execute(select(func.max(LandingAvis.position))).scalar_one() or 0) + 1
    a = LandingAvis(
        user_id=body.user_id,
        texte=_texte(body.texte),
        note=body.note,
        mention=_clean(body.mention),
        active=body.active,
        position=position,
    )
    db.add(a)
    db.commit()
    db.refresh(a)
    return _avis_admin(a)


@router.patch("/admin/avis/{avis_id}")
def admin_avis_update(
    avis_id: int, body: AvisPatch, db: Session = Depends(get_db), admin: User = Depends(require_admin)
):
    a = db.get(LandingAvis, avis_id)
    if not a:
        raise HTTPException(404, detail="Avis introuvable.")
    fields = body.model_dump(exclude_unset=True)
    if fields.get("user_id") is not None:
        _user_or_404(db, body.user_id)
        a.user_id = body.user_id
    if fields.get("texte") is not None:
        a.texte = _texte(body.texte)
    if fields.get("note") is not None:
        a.note = body.note
    if "mention" in fields:
        a.mention = _clean(body.mention)
    if fields.get("position") is not None:
        a.position = body.position
    if fields.get("active") is not None:
        a.active = body.active
    db.commit()
    db.refresh(a)
    return _avis_admin(a)


@router.delete("/admin/avis/{avis_id}")
def admin_avis_delete(avis_id: int, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    a = db.get(LandingAvis, avis_id)
    if not a:
        raise HTTPException(404, detail="Avis introuvable.")
    db.delete(a)
    db.commit()
    return {"ok": True, "deleted_id": avis_id}
