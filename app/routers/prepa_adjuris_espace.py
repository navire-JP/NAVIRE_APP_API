"""
app/routers/prepa_adjuris_espace.py
====================================
Espace pédagogique Prép'AdJuris : ressources PDF, séances, accès accordés à la
main. Volontairement séparé de prepa_adjuris.py, qui reste centré sur le
paiement (Stripe) et la liaison Discord.

Étudiant (auth NAVIRE) :
  GET  /prepa/adjuris/espace                    → matières, méthodo, prochain cours
  GET  /prepa/adjuris/ressources/{id}/download  → PDF, accès vérifié côté serveur
  GET  /prepa/adjuris/seances                   → séances visibles (calendrier)

Admin (jeton d'un compte is_admin, ou X-Admin-Code) :
  GET    /prepa/adjuris/admin/etudiants
  GET    /prepa/adjuris/admin/ressources
  POST   /prepa/adjuris/admin/ressources                  (upload PDF)
  PATCH  /prepa/adjuris/admin/ressources/{id}
  DELETE /prepa/adjuris/admin/ressources/{id}
  GET    /prepa/adjuris/admin/ressources/{id}/download
  GET    /prepa/adjuris/admin/seances
  POST   /prepa/adjuris/admin/seances
  PATCH  /prepa/adjuris/admin/seances/{id}
  DELETE /prepa/adjuris/admin/seances/{id}
         (l'agenda de la console passe par prepa_adjuris_agenda.py, qui ajoute
          les séries et l'aperçu de l'impact ; ces quatre routes restent pour
          compatibilité et déclenchent le même recalcul de facturation)
  POST   /prepa/adjuris/admin/acces               (accès sans paiement, limité)
  POST   /prepa/adjuris/admin/acces/revoquer
  GET    /prepa/adjuris/admin/promo                (codes promo inscription)
  POST   /prepa/adjuris/admin/promo
  PATCH  /prepa/adjuris/admin/promo/{id}
  DELETE /prepa/adjuris/admin/promo/{id}

expirer_acces_adjuris() est appelée par le job horaire de subscriptions.py.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    UploadFile,
    File as FastAPIFile,
    Form,
)
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import select, desc
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import (
    AdjurisPromoCode,
    PrepaAdjurisEnrollment,
    PrepaAdjurisInscription,
    PrepaAdjurisRessource,
    PrepaAdjurisSeance,
    User,
)
from app.core.prepa_storage import (
    save_prepa_pdf,
    delete_prepa_file,
    PREPA_ADJURIS_DIR,
    PREPA_COURSE_MAX_BYTES,
)
from app.core.config import DISCORD_GUILD_ID, DISCORD_PREPA_ADJURIS_CHANNEL_ID
from app.core.prepa_adjuris_config import (
    PREPA_NIVEAUX,
    PREPA_PRICES,
    PREPA_MATIERE_NAMES,
    matiere_label,
    matiere_niveau,
)
from app.services.prepa_adjuris_facturation import (
    ChangementMatiereErreur,
    changer_matiere,
    resynchroniser_matieres,
)
from app.services.professeurs import groupes_de_l_etudiant, ressource_visible
from app.routers.auth import get_current_user
from app.routers.admin import verify_admin_code
from app.bot_discord.role_sync import (
    assign_adjuris_role_sync,
    remove_adjuris_role_sync,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/prepa/adjuris", tags=["prepa-adjuris-espace"])

VALID_NIVEAUX = set(PREPA_NIVEAUX)


def _discord_url() -> str | None:
    if DISCORD_GUILD_ID and DISCORD_PREPA_ADJURIS_CHANNEL_ID:
        return f"https://discord.com/channels/{DISCORD_GUILD_ID}/{DISCORD_PREPA_ADJURIS_CHANNEL_ID}"
    return None


# ============================================================
# Schemas
# ============================================================

class AccesIn(BaseModel):
    email: str
    matiere_key: str
    jours: int | None = 7
    avec_grade: bool = True   # passe aussi User.plan à "prepa" (rôle Discord)


class AccesRevokeIn(BaseModel):
    email: str
    matiere_key: str


class ChangementMatiereIn(BaseModel):
    matiere_key: str


class AdjurisPromoCreateIn(BaseModel):
    code: str = Field(..., min_length=3, max_length=50)
    prix_euros: float = Field(..., ge=0)
    max_uses: int | None = Field(None, gt=0)
    expires_at: datetime | None = None


class AdjurisPromoUpdateIn(BaseModel):
    is_active: bool | None = None
    prix_euros: float | None = Field(None, ge=0)
    max_uses: int | None = None
    expires_at: datetime | None = None


class RessourceUpdateIn(BaseModel):
    titre: str | None = None
    description: str | None = None
    ordre: int | None = None
    is_published: bool | None = None


class SeanceIn(BaseModel):
    niveau: str
    date_debut: datetime
    matiere_key: str | None = None   # vide → séance commune au niveau
    titre: str | None = ""
    duree_minutes: int | None = 60
    lien: str | None = ""


class SeanceUpdateIn(BaseModel):
    titre: str | None = None
    date_debut: datetime | None = None
    duree_minutes: int | None = None
    lien: str | None = None
    statut: str | None = None        # prevue | annulee


# ============================================================
# Sérialisation
# ============================================================

def _serialize_ressource(r: PrepaAdjurisRessource) -> dict:
    return {
        "id": r.id,
        "titre": r.titre,
        "description": r.description,
        "filename_original": r.filename_original,
        "size_bytes": r.size_bytes,
        "ordre": r.ordre,
        "is_published": r.is_published,
        "classe_id": r.classe_id,
        "created_at": r.created_at.isoformat() if r.created_at else None,
    }


def _serialize_seance(s: PrepaAdjurisSeance) -> dict:
    return {
        "id": s.id,
        "niveau": s.niveau,
        "matiere_key": s.matiere_key,
        "matiere_label": (
            PREPA_MATIERE_NAMES.get(s.matiere_key, s.matiere_key)
            if s.matiere_key else "Séance commune"
        ),
        "titre": s.titre,
        # Une date sans fuseau (SQLite en dev) est en UTC : on le dit au front,
        # sinon le navigateur la lirait comme une heure locale.
        "date_debut": (
            (s.date_debut if s.date_debut.tzinfo else s.date_debut.replace(tzinfo=timezone.utc)).isoformat()
            if s.date_debut else None
        ),
        "date_initiale": (
            (s.date_initiale if s.date_initiale.tzinfo else s.date_initiale.replace(tzinfo=timezone.utc)).isoformat()
            if s.date_initiale else None
        ),
        "duree_minutes": s.duree_minutes,
        "lien": s.lien,
        "statut": s.statut,
    }


# ============================================================
# Espace étudiant
# ============================================================

@router.get("/espace")
def mon_espace_adjuris(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Contenu complet de l'espace étudiant : ses matières et celles de son
    niveau (verrouillées s'il n'y est pas inscrit), le bloc méthodo, et la
    prochaine séance.

    Le niveau est figé par les matières souscrites : un L1 ne voit que des
    matières de L1. Tant qu'il n'a rien payé, l'espace est vide et le front
    renvoie vers l'inscription.
    """
    enrollments = db.execute(
        select(PrepaAdjurisEnrollment).where(
            PrepaAdjurisEnrollment.user_id == user.id,
            PrepaAdjurisEnrollment.status.in_(("active", "payment_failed", "suspendu")),
        )
    ).scalars().all()

    actives = {e.matiere_key for e in enrollments if e.status == "active"}
    niveaux = sorted({matiere_niveau(e.matiere_key) for e in enrollments})
    niveau = niveaux[0] if niveaux else None

    if not niveau:
        return {
            "niveau": None, "inscrit": False, "matieres": [],
            "methodo": [], "prochaine_seance": None,
            "discord_url": _discord_url(), "discord_lie": bool(user.discord_id),
        }

    # Ressources publiées du niveau, en une requête.
    ressources = db.execute(
        select(PrepaAdjurisRessource)
        .where(
            PrepaAdjurisRessource.niveau == niveau,
            PrepaAdjurisRessource.is_published.is_(True),
        )
        .order_by(PrepaAdjurisRessource.ordre, PrepaAdjurisRessource.id)
    ).scalars().all()

    # Documents des chargés de TD : seulement ceux du groupe de l'étudiant.
    groupes = groupes_de_l_etudiant(db, user.id)
    ressources = [r for r in ressources if ressource_visible(r, groupes)]

    par_matiere: dict[str, list] = {}
    methodo = []
    for r in ressources:
        if r.matiere_key:
            par_matiere.setdefault(r.matiere_key, []).append(r)
        else:
            methodo.append(r)

    # Toutes les matières du niveau : celles non souscrites sont renvoyées
    # verrouillées, sans leurs ressources.
    matieres = []
    for key in PREPA_PRICES:
        if matiere_niveau(key) != niveau:
            continue
        debloquee = key in actives
        liste = par_matiere.get(key, [])
        matieres.append({
            "matiere_key": key,
            "label": PREPA_MATIERE_NAMES.get(key, key),
            "debloquee": debloquee,
            "nb_ressources": len(liste),
            "ressources": [_serialize_ressource(r) for r in liste] if debloquee else [],
        })

    # Prochaine séance : commune au niveau, ou d'une matière souscrite.
    maintenant = datetime.now(timezone.utc)
    seances = db.execute(
        select(PrepaAdjurisSeance)
        .where(
            PrepaAdjurisSeance.niveau == niveau,
            PrepaAdjurisSeance.statut == "prevue",
            PrepaAdjurisSeance.date_debut >= maintenant,
        )
        .order_by(PrepaAdjurisSeance.date_debut)
    ).scalars().all()

    prochaine = next(
        (s for s in seances if s.matiere_key is None or s.matiere_key in actives),
        None,
    )

    return {
        "niveau": niveau,
        "inscrit": bool(actives),
        "matieres": matieres,
        "methodo": [_serialize_ressource(r) for r in methodo],
        "prochaine_seance": _serialize_seance(prochaine) if prochaine else None,
        "discord_url": _discord_url(),
        "discord_lie": bool(user.discord_id),
    }


@router.get("/ressources/{ressource_id}/download")
def telecharger_ressource(
    ressource_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Sert un PDF de l'espace. L'accès est vérifié ici, pas côté front : une
    ressource de matière n'est servie qu'à un étudiant inscrit à cette matière.
    """
    r = db.execute(
        select(PrepaAdjurisRessource).where(PrepaAdjurisRessource.id == ressource_id)
    ).scalar_one_or_none()
    if not r or not r.is_published:
        raise HTTPException(status_code=404, detail="Ressource introuvable.")

    # Aperçu admin de la vue Prépa (NAVIRE Lib) : tous les documents publiés.
    if user.is_admin:
        if not Path(r.path).exists():
            raise HTTPException(status_code=404, detail="Fichier introuvable sur le disque.")
        return FileResponse(r.path, media_type="application/pdf", filename=r.filename_original,
                            content_disposition_type="inline")

    actives = set(db.execute(
        select(PrepaAdjurisEnrollment.matiere_key).where(
            PrepaAdjurisEnrollment.user_id == user.id,
            PrepaAdjurisEnrollment.status == "active",
        )
    ).scalars().all())

    if not actives:
        raise HTTPException(status_code=403, detail="Aucune inscription active.")

    niveaux = {matiere_niveau(k) for k in actives}
    if r.matiere_key:
        # Ressource de matière : réservée aux inscrits de cette matière.
        if r.matiere_key not in actives:
            raise HTTPException(status_code=403, detail="Matière non débloquée.")
        if not ressource_visible(r, groupes_de_l_etudiant(db, user.id)):
            raise HTTPException(status_code=403, detail="Document réservé à un autre groupe.")
    elif r.niveau not in niveaux:
        # Méthodo : réservée aux étudiants du niveau.
        raise HTTPException(status_code=403, detail="Niveau non autorisé.")

    if not Path(r.path).exists():
        raise HTTPException(status_code=404, detail="Fichier introuvable sur le disque.")
    # inline : le front l'affiche dans une visionneuse, comme PREPASSERELLE.
    return FileResponse(
        r.path,
        media_type="application/pdf",
        filename=r.filename_original,
        content_disposition_type="inline",
    )


@router.get("/seances")
def mes_seances(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Toutes les séances visibles par l'étudiant — alimente le calendrier."""
    actives = set(db.execute(
        select(PrepaAdjurisEnrollment.matiere_key).where(
            PrepaAdjurisEnrollment.user_id == user.id,
            PrepaAdjurisEnrollment.status == "active",
        )
    ).scalars().all())
    if not actives:
        return {"niveau": None, "items": []}

    niveau = sorted({matiere_niveau(k) for k in actives})[0]
    rows = db.execute(
        select(PrepaAdjurisSeance)
        .where(PrepaAdjurisSeance.niveau == niveau)
        .order_by(PrepaAdjurisSeance.date_debut)
    ).scalars().all()

    return {
        "niveau": niveau,
        "items": [
            _serialize_seance(s) for s in rows
            if s.matiere_key is None or s.matiere_key in actives
        ],
    }


# ============================================================
# Admin — ressources (PDF matières et méthodo)
# ============================================================

@router.get("/admin/ressources", dependencies=[Depends(verify_admin_code)])
def admin_list_ressources(db: Session = Depends(get_db)):
    """Toutes les ressources, publiées ou non. Réservé aux admins."""
    rows = db.execute(
        select(PrepaAdjurisRessource).order_by(
            PrepaAdjurisRessource.niveau,
            PrepaAdjurisRessource.matiere_key,
            PrepaAdjurisRessource.ordre,
            PrepaAdjurisRessource.id,
        )
    ).scalars().all()
    return {
        "total": len(rows),
        "items": [
            {
                **_serialize_ressource(r),
                "niveau": r.niveau,
                "matiere_key": r.matiere_key,
                "matiere_label": (
                    PREPA_MATIERE_NAMES.get(r.matiere_key, r.matiere_key)
                    if r.matiere_key else "Méthodologie"
                ),
            }
            for r in rows
        ],
    }


@router.post("/admin/ressources", dependencies=[Depends(verify_admin_code)])
async def admin_upload_ressource(
    file: UploadFile = FastAPIFile(...),
    niveau: str = Form(...),
    titre: str = Form(...),
    matiere_key: str = Form(""),
    description: str = Form(""),
    ordre: int = Form(0),
    db: Session = Depends(get_db),
):
    """
    Dépose un PDF. matiere_key vide → ressource du bloc méthodo du niveau.
    """
    niveau = niveau.strip().upper()
    if niveau not in VALID_NIVEAUX:
        raise HTTPException(status_code=400, detail=f"Niveau invalide ({', '.join(PREPA_NIVEAUX)}).")

    key = matiere_key.strip() or None
    if key:
        if key not in PREPA_PRICES:
            raise HTTPException(status_code=400, detail=f"Matière inconnue : {key}")
        if matiere_niveau(key) != niveau:
            raise HTTPException(
                status_code=400,
                detail=f"La matière {key} n'appartient pas au niveau {niveau}.",
            )

    meta = await save_prepa_pdf(
        file, PREPA_ADJURIS_DIR / niveau, max_bytes=PREPA_COURSE_MAX_BYTES
    )
    row = PrepaAdjurisRessource(
        niveau=niveau,
        matiere_key=key,
        titre=titre.strip() or meta["filename_original"],
        description=description.strip(),
        filename_original=meta["filename_original"],
        filename_stored=meta["filename_stored"],
        path=meta["path"],
        size_bytes=meta["size_bytes"],
        ordre=ordre,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"ok": True, **_serialize_ressource(row)}


@router.patch("/admin/ressources/{ressource_id}", dependencies=[Depends(verify_admin_code)])
def admin_update_ressource(
    ressource_id: int,
    payload: RessourceUpdateIn,
    db: Session = Depends(get_db),
):
    r = db.execute(
        select(PrepaAdjurisRessource).where(PrepaAdjurisRessource.id == ressource_id)
    ).scalar_one_or_none()
    if not r:
        raise HTTPException(status_code=404, detail="Ressource introuvable.")

    if payload.titre is not None:
        r.titre = payload.titre.strip()
    if payload.description is not None:
        r.description = payload.description.strip()
    if payload.ordre is not None:
        r.ordre = payload.ordre
    if payload.is_published is not None:
        r.is_published = payload.is_published
    db.commit()
    db.refresh(r)
    return {"ok": True, **_serialize_ressource(r)}


@router.delete("/admin/ressources/{ressource_id}", dependencies=[Depends(verify_admin_code)])
def admin_delete_ressource(ressource_id: int, db: Session = Depends(get_db)):
    r = db.execute(
        select(PrepaAdjurisRessource).where(PrepaAdjurisRessource.id == ressource_id)
    ).scalar_one_or_none()
    if not r:
        raise HTTPException(status_code=404, detail="Ressource introuvable.")
    from app.routers.lib_prepa import supprimer_doc_prepa

    supprimer_doc_prepa(db, r.id)   # sa version NAVIRE Lib
    delete_prepa_file(r.path)
    db.delete(r)
    db.commit()
    return {"ok": True, "deleted_id": ressource_id}


@router.get("/admin/ressources/{ressource_id}/download", dependencies=[Depends(verify_admin_code)])
def admin_download_ressource(ressource_id: int, db: Session = Depends(get_db)):
    r = db.execute(
        select(PrepaAdjurisRessource).where(PrepaAdjurisRessource.id == ressource_id)
    ).scalar_one_or_none()
    if not r:
        raise HTTPException(status_code=404, detail="Ressource introuvable.")
    if not Path(r.path).exists():
        raise HTTPException(status_code=404, detail="Fichier introuvable sur le disque.")
    return FileResponse(r.path, media_type="application/pdf", filename=r.filename_original)


# ============================================================
# Admin — séances (cours datés)
# ============================================================

@router.get("/admin/seances", dependencies=[Depends(verify_admin_code)])
def admin_list_seances(db: Session = Depends(get_db)):
    rows = db.execute(
        select(PrepaAdjurisSeance).order_by(PrepaAdjurisSeance.date_debut)
    ).scalars().all()
    return {"total": len(rows), "items": [_serialize_seance(s) for s in rows]}


@router.post("/admin/seances", dependencies=[Depends(verify_admin_code)])
def admin_create_seance(payload: SeanceIn, db: Session = Depends(get_db)):
    """
    Programme une séance. matiere_key vide → séance commune au niveau
    (cas de la séance offerte du 10 septembre).
    """
    niveau = payload.niveau.strip().upper()
    if niveau not in VALID_NIVEAUX:
        raise HTTPException(status_code=400, detail=f"Niveau invalide ({', '.join(PREPA_NIVEAUX)}).")

    key = (payload.matiere_key or "").strip() or None
    if key:
        if key not in PREPA_PRICES:
            raise HTTPException(status_code=400, detail=f"Matière inconnue : {key}")
        if matiere_niveau(key) != niveau:
            raise HTTPException(
                status_code=400,
                detail=f"La matière {key} n'appartient pas au niveau {niveau}.",
            )

    row = PrepaAdjurisSeance(
        niveau=niveau,
        matiere_key=key,
        titre=(payload.titre or "").strip(),
        date_debut=payload.date_debut,
        duree_minutes=payload.duree_minutes or 60,
        lien=(payload.lien or "").strip(),
        statut="prevue",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    impacts = resynchroniser_matieres(db, [key]) if key else []
    return {"ok": True, **_serialize_seance(row), "impacts_facturation": impacts}


@router.patch("/admin/seances/{seance_id}", dependencies=[Depends(verify_admin_code)])
def admin_update_seance(
    seance_id: int,
    payload: SeanceUpdateIn,
    db: Session = Depends(get_db),
):
    """
    Modifie ou annule une séance. La facturation des élèves de la matière est
    recalculée (voir prepa_adjuris_facturation.resynchroniser_matieres).
    """
    s = db.execute(
        select(PrepaAdjurisSeance).where(PrepaAdjurisSeance.id == seance_id)
    ).scalar_one_or_none()
    if not s:
        raise HTTPException(status_code=404, detail="Séance introuvable.")

    if payload.titre is not None:
        s.titre = payload.titre.strip()
    if payload.date_debut is not None:
        s.deplacer(payload.date_debut)
    if payload.duree_minutes is not None:
        s.duree_minutes = payload.duree_minutes
    if payload.lien is not None:
        s.lien = payload.lien.strip()
    if payload.statut is not None:
        if payload.statut not in ("prevue", "annulee"):
            raise HTTPException(status_code=400, detail="Statut invalide (prevue | annulee).")
        s.statut = payload.statut
    db.commit()
    db.refresh(s)
    impacts = resynchroniser_matieres(db, [s.matiere_key]) if s.matiere_key else []
    return {"ok": True, **_serialize_seance(s), "impacts_facturation": impacts}


@router.delete("/admin/seances/{seance_id}", dependencies=[Depends(verify_admin_code)])
def admin_delete_seance(seance_id: int, db: Session = Depends(get_db)):
    s = db.execute(
        select(PrepaAdjurisSeance).where(PrepaAdjurisSeance.id == seance_id)
    ).scalar_one_or_none()
    if not s:
        raise HTTPException(status_code=404, detail="Séance introuvable.")
    key = s.matiere_key
    db.delete(s)
    db.commit()
    impacts = resynchroniser_matieres(db, [key]) if key else []
    return {"ok": True, "deleted_id": seance_id, "impacts_facturation": impacts}


# ============================================================
# Admin — accès accordés à la main (essai, geste commercial…)
# ============================================================

@router.post("/admin/acces", dependencies=[Depends(verify_admin_code)])
def admin_accorder_acces(payload: AccesIn, db: Session = Depends(get_db)):
    """
    Ouvre l'accès à une matière sans paiement, pour une durée limitée
    (7 jours par défaut). Le rôle Discord de la matière est posé immédiatement
    si le compte est lié, et retiré automatiquement à l'échéance par
    expirer_acces_adjuris().

    avec_grade=True passe aussi User.plan à "prepa" jusqu'à la même échéance :
    c'est ce qui déclenche le rôle d'abonnement côté Discord (PLAN_TO_ROLE).
    ⚠️ Ce plan ouvre également l'accès aux cours PREPASSERELLE, qui partagent
    le même champ. Mettre avec_grade=False pour n'accorder que la matière.
    """
    if payload.matiere_key not in PREPA_PRICES:
        raise HTTPException(status_code=400, detail=f"Matière inconnue : {payload.matiere_key}")

    email = payload.email.strip().lower()
    user = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="Aucun compte NAVIRE avec cet email.")

    jours = max(1, min(int(payload.jours or 7), 365))
    echeance = datetime.now(timezone.utc) + timedelta(days=jours)

    # Une ligne déjà présente pour cette matière est prolongée plutôt que
    # dupliquée — sauf si elle vient d'un paiement Stripe encore actif.
    existante = db.execute(
        select(PrepaAdjurisEnrollment).where(
            PrepaAdjurisEnrollment.user_id == user.id,
            PrepaAdjurisEnrollment.matiere_key == payload.matiere_key,
        ).order_by(desc(PrepaAdjurisEnrollment.created_at))
    ).scalars().first()

    if existante and existante.source == "stripe" and existante.status == "active":
        raise HTTPException(status_code=400, detail={
            "code": "DEJA_PAYE",
            "message": "Cet étudiant a déjà payé cette matière.",
        })

    if existante:
        existante.status = "active"
        existante.source = "admin"
        existante.expires_at = echeance
        existante.email = email
    else:
        db.add(PrepaAdjurisEnrollment(
            user_id=user.id,
            email=email,
            matiere_key=payload.matiere_key,
            status="active",
            source="admin",
            expires_at=echeance,
        ))

    if payload.avec_grade:
        user.plan = "prepa"
        user.prepa_annee = matiere_niveau(payload.matiere_key)
        user.prepa_expires_at = echeance
    db.commit()

    if user.discord_id:
        assign_adjuris_role_sync(user.discord_id, payload.matiere_key)

    return {
        "ok": True,
        "email": email,
        "matiere_key": payload.matiere_key,
        "matiere_label": PREPA_MATIERE_NAMES.get(payload.matiere_key, payload.matiere_key),
        "expires_at": echeance.isoformat(),
        "jours": jours,
        "grade_prepa": bool(payload.avec_grade),
        "discord_lie": bool(user.discord_id),
    }


@router.post("/admin/acces/revoquer", dependencies=[Depends(verify_admin_code)])
def admin_revoquer_acces(payload: AccesRevokeIn, db: Session = Depends(get_db)):
    """Coupe immédiatement un accès accordé à la main et retire le rôle Discord."""
    email = payload.email.strip().lower()
    user = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="Aucun compte NAVIRE avec cet email.")

    enrollment = db.execute(
        select(PrepaAdjurisEnrollment).where(
            PrepaAdjurisEnrollment.user_id == user.id,
            PrepaAdjurisEnrollment.matiere_key == payload.matiere_key,
            PrepaAdjurisEnrollment.source == "admin",
        )
    ).scalars().first()
    if not enrollment:
        raise HTTPException(status_code=404, detail="Aucun accès manuel sur cette matière.")

    enrollment.status = "expired"
    db.commit()

    if user.discord_id:
        remove_adjuris_role_sync(user.discord_id, payload.matiere_key)

    return {"ok": True, "email": email, "matiere_key": payload.matiere_key}


# ============================================================
# Admin — codes promo sur le tarif d'inscription (toutes matières)
# ============================================================

@router.get("/admin/promo", dependencies=[Depends(verify_admin_code)])
def admin_list_adjuris_promos(db: Session = Depends(get_db)):
    """Liste des codes promo AdJuris, plus récents d'abord."""
    promos = db.execute(
        select(AdjurisPromoCode).order_by(desc(AdjurisPromoCode.created_at))
    ).scalars().all()
    return {
        "items": [
            {
                "id": p.id,
                "code": p.code,
                "prix_euros": p.override_price_cents / 100,
                "max_uses": p.max_uses,
                "uses_count": p.uses_count,
                "expires_at": p.expires_at,
                "is_active": p.is_active,
                "created_at": p.created_at,
            }
            for p in promos
        ]
    }


@router.post("/admin/promo", dependencies=[Depends(verify_admin_code)])
def admin_create_adjuris_promo(payload: AdjurisPromoCreateIn, db: Session = Depends(get_db)):
    """
    Crée un code promo qui, utilisé au checkout, remplace le prix
    d'inscription (one_time) par payload.prix_euros — pour chaque matière
    du panier, quel que soit son prix normal.
    """
    code = payload.code.strip().upper()
    existing = db.execute(
        select(AdjurisPromoCode).where(AdjurisPromoCode.code == code)
    ).scalar_one_or_none()
    if existing:
        raise HTTPException(400, detail={
            "code": "PROMO_CODE_EXISTS",
            "message": f"Le code '{code}' existe déjà.",
        })

    promo = AdjurisPromoCode(
        code=code,
        override_price_cents=round(payload.prix_euros * 100),
        max_uses=payload.max_uses,
        expires_at=payload.expires_at,
        is_active=True,
    )
    db.add(promo)
    db.commit()
    db.refresh(promo)

    return {
        "ok": True,
        "id": promo.id,
        "code": promo.code,
        "prix_euros": promo.override_price_cents / 100,
        "max_uses": promo.max_uses,
        "expires_at": promo.expires_at,
    }


@router.patch("/admin/promo/{promo_id}", dependencies=[Depends(verify_admin_code)])
def admin_update_adjuris_promo(
    promo_id: int, payload: AdjurisPromoUpdateIn, db: Session = Depends(get_db)
):
    promo = db.execute(
        select(AdjurisPromoCode).where(AdjurisPromoCode.id == promo_id)
    ).scalar_one_or_none()
    if not promo:
        raise HTTPException(404, detail="Code promo introuvable.")

    if payload.is_active is not None:
        promo.is_active = payload.is_active
    if payload.prix_euros is not None:
        promo.override_price_cents = round(payload.prix_euros * 100)
    if payload.max_uses is not None:
        promo.max_uses = payload.max_uses
    if payload.expires_at is not None:
        promo.expires_at = payload.expires_at

    db.commit()
    return {"ok": True, "id": promo.id, "code": promo.code}


@router.delete("/admin/promo/{promo_id}", dependencies=[Depends(verify_admin_code)])
def admin_delete_adjuris_promo(promo_id: int, db: Session = Depends(get_db)):
    promo = db.execute(
        select(AdjurisPromoCode).where(AdjurisPromoCode.id == promo_id)
    ).scalar_one_or_none()
    if not promo:
        raise HTTPException(404, detail="Code promo introuvable.")

    db.delete(promo)
    db.commit()
    return {"ok": True, "deleted_code": promo.code}


def expirer_acces_adjuris(db_factory) -> int:
    """
    Passe en "expired" les accès manuels arrivés à échéance et retire les rôles
    Discord correspondants. Appelé par le job horaire existant
    (check_expired_subscriptions). Ne lève jamais : un échec ne doit pas
    interrompre le reste du job.
    """
    db: Session = db_factory()
    try:
        maintenant = datetime.now(timezone.utc)
        echus = db.execute(
            select(PrepaAdjurisEnrollment).where(
                PrepaAdjurisEnrollment.status == "active",
                PrepaAdjurisEnrollment.expires_at.isnot(None),
                PrepaAdjurisEnrollment.expires_at < maintenant,
            )
        ).scalars().all()

        for e in echus:
            e.status = "expired"
        if echus:
            db.commit()

        for e in echus:
            if not e.user_id:
                continue
            user = db.execute(select(User).where(User.id == e.user_id)).scalar_one_or_none()
            if user and user.discord_id:
                remove_adjuris_role_sync(user.discord_id, e.matiere_key)
            logger.info(
                "Adjuris : accès expiré (%s, %s)", e.email or e.user_id, e.matiere_key
            )
        return len(echus)
    except Exception as exc:  # noqa: BLE001 — ne doit jamais casser le job horaire
        logger.error("expirer_acces_adjuris : %s", exc)
        db.rollback()
        return 0
    finally:
        db.close()


# ============================================================
# Admin — étudiants
# ============================================================

@router.get("/admin/etudiants", dependencies=[Depends(verify_admin_code)])
def admin_list_etudiants(db: Session = Depends(get_db)):
    """
    Étudiants ayant un accès (payé ou accordé), regroupés par personne et non
    par matière. Distinct de /admin/inscriptions, qui liste les formulaires
    déposés sans paiement. Réservé aux admins.
    """
    rows = db.execute(
        select(PrepaAdjurisEnrollment, User)
        .join(User, PrepaAdjurisEnrollment.user_id == User.id, isouter=True)
        .where(PrepaAdjurisEnrollment.status != "expired")
        .order_by(desc(PrepaAdjurisEnrollment.created_at))
    ).all()

    # Regroupe par email : un étudiant peut avoir plusieurs matières, et son
    # compte NAVIRE peut ne pas exister encore (paiement avant inscription).
    par_email: dict[str, dict] = {}
    for enr, user in rows:
        email = (enr.email or (user.email if user else "") or "").lower()
        if not email:
            continue
        fiche = par_email.setdefault(email, {
            "email": email,
            "user_id": enr.user_id,
            "username": user.username if user else None,
            "compte_cree": user is not None,
            "discord_lie": bool(user.discord_id) if user else False,
            "niveaux": set(),
            "matieres": [],
            "premiere_inscription": enr.created_at,
        })
        if enr.user_id and not fiche["user_id"]:
            fiche["user_id"] = enr.user_id
        fiche["niveaux"].add(matiere_niveau(enr.matiere_key))
        fiche["matieres"].append({
            "id": enr.id,
            "matiere_key": enr.matiere_key,
            "label": PREPA_MATIERE_NAMES.get(enr.matiere_key, enr.matiere_key),
            "niveau": matiere_niveau(enr.matiere_key),
            "status": enr.status,
            "source": enr.source,
            "expires_at": enr.expires_at.isoformat() if enr.expires_at else None,
            "stripe_subscription_id": enr.stripe_subscription_id,
            "created_at": enr.created_at.isoformat() if enr.created_at else None,
        })
        if enr.created_at and fiche["premiere_inscription"] and enr.created_at < fiche["premiere_inscription"]:
            fiche["premiere_inscription"] = enr.created_at

    # Complète prénom/nom depuis le formulaire d'inscription quand il existe.
    identites = {
        i.email: (i.prenom, i.nom, i.telephone)
        for i in db.execute(select(PrepaAdjurisInscription)).scalars().all()
    }

    items = []
    for email, f in par_email.items():
        prenom, nom, telephone = identites.get(email, ("", "", None))
        actives = [m for m in f["matieres"] if m["status"] == "active"]
        items.append({
            "email": email,
            "prenom": prenom,
            "nom": nom,
            "telephone": telephone,
            "user_id": f["user_id"],
            "username": f["username"],
            "compte_cree": f["compte_cree"],
            "discord_lie": f["discord_lie"],
            "niveau": sorted(f["niveaux"])[0] if len(f["niveaux"]) == 1 else "mixte",
            "matieres": f["matieres"],
            "nb_actives": len(actives),
            "a_un_impaye": any(m["status"] in ("payment_failed", "suspendu") for m in f["matieres"]),
            "premiere_inscription": (
                f["premiere_inscription"].isoformat() if f["premiere_inscription"] else None
            ),
        })

    items.sort(key=lambda x: x["premiere_inscription"] or "", reverse=True)
    return {
        "total": len(items),
        "total_matieres_actives": sum(i["nb_actives"] for i in items),
        "items": items,
    }


@router.post(
    "/admin/etudiants/inscriptions/{enrollment_id}/matiere",
    dependencies=[Depends(verify_admin_code)],
)
def admin_changer_matiere(
    enrollment_id: int,
    payload: ChangementMatiereIn,
    simulation: bool = False,
    db: Session = Depends(get_db),
):
    """
    Reporte une inscription sur une autre matière (élève inscrit dans la
    mauvaise matière). Échéancier recalculé sur l'agenda de la nouvelle
    matière, groupe par défaut, rôles Discord échangés.
    ?simulation=true : aperçu sans rien enregistrer.
    """
    e = db.get(PrepaAdjurisEnrollment, enrollment_id)
    if not e:
        raise HTTPException(status_code=404, detail="Inscription introuvable.")
    avant = e.matiere_key
    try:
        impacts = changer_matiere(db, e, payload.matiere_key, simulation=simulation)
    except ChangementMatiereErreur as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {
        "ok": True,
        "simulation": simulation,
        "enrollment_id": enrollment_id,
        "avant": {"matiere_key": avant, "label": matiere_label(avant)},
        "apres": {"matiere_key": payload.matiere_key, "label": matiere_label(payload.matiere_key)},
        "facture": bool(e.stripe_subscription_id),
        "impacts": impacts,
        "resume": {
            "delta_total_cents": sum(i.get("delta_cents", 0) for i in impacts),
            "credits_cents": -sum(i["delta_cents"] for i in impacts if i.get("type") == "credit"),
        },
    }
