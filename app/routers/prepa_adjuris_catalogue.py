"""
app/routers/prepa_adjuris_catalogue.py
=======================================
Console (onglet Cours particuliers → Cours) : créer et gérer les cours à
souscrire, en droit ou en économie (champ discipline, PREPA_DISCIPLINES).

Jeton d'un compte is_admin (ou X-Admin-Code) sur toutes les routes.

  GET    /prepa/adjuris/admin/catalogue              → tous les cours (historiques + console)
  POST   /prepa/adjuris/admin/catalogue              → crée un cours : produit et Prices
                                                       Stripe, séances de la période,
                                                       groupe professeur, ouverture
  PATCH  /prepa/adjuris/admin/catalogue/{key}        → modifie (nom, période, ouverture…)
  POST   /prepa/adjuris/admin/catalogue/{key}/stripe → (re)crée le produit / les Prices
  POST   /prepa/adjuris/admin/catalogue/{key}/seances→ crée les séances de la période
  DELETE /prepa/adjuris/admin/catalogue/{key}        → supprime un cours sans inscrit

La route publique de l'offre est GET /prepa/adjuris/catalogue
(app/routers/prepa_adjuris.py).
"""

from __future__ import annotations

import logging
import re
from datetime import date, datetime, timezone

import stripe
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core import prepa_adjuris_config as cfg
from app.db.database import get_db
from app.db.models import (
    PrepaAdjurisClasse,
    PrepaAdjurisEnrollment,
    PrepaAdjurisMatiere,
    PrepaAdjurisSeance,
)
from app.routers.admin import verify_admin_code
from app.services import prepa_adjuris_catalogue as catalogue
from app.services import prepa_adjuris_facturation as facturation
from app.services.prepa_adjuris_billing import TZ

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/prepa/adjuris/admin/catalogue",
    tags=["prepa-adjuris-catalogue"],
    dependencies=[Depends(verify_admin_code)],
)

_ANNEE = r"^\d{4}-\d{4}$"
_HEURE = r"^\d{1,2}:\d{2}$"


class CoursIn(BaseModel):
    niveau: str
    discipline: str = cfg.PREPA_DISCIPLINE_DEFAUT   # droit | eco (PREPA_DISCIPLINES)
    nom: str = Field(..., min_length=2, max_length=120)
    semestre: str | None = None                 # S1 | S2
    annee: str | None = Field(None, pattern=_ANNEE)
    date_debut: date
    date_fin: date
    description: str = Field("", max_length=2000)
    jour_semaine: int | None = Field(None, ge=0, le=6)
    heure: str | None = Field(None, pattern=_HEURE)
    duree_minutes: int = Field(60, ge=15, le=300)
    ouvert: bool = True
    ordre: int = 0
    discord_role_id: str | None = Field(None, max_length=32)
    # Création : séances hebdomadaires de la période dans l'agenda (créneau
    # requis), sauf les dates exclues (vacances), et groupe professeur.
    generer_seances: bool = True
    sauf: list[date] = []
    lien: str = Field("", max_length=500)
    creer_groupe: bool = True


class CoursModifIn(BaseModel):
    nom: str | None = Field(None, min_length=2, max_length=120)
    discipline: str | None = None
    semestre: str | None = None
    annee: str | None = Field(None, pattern=_ANNEE)
    date_debut: date | None = None
    date_fin: date | None = None
    description: str | None = Field(None, max_length=2000)
    jour_semaine: int | None = Field(None, ge=-1, le=6)   # -1 : retirer le créneau
    heure: str | None = Field(None, pattern=_HEURE)
    duree_minutes: int | None = Field(None, ge=15, le=300)
    ouvert: bool | None = None
    ordre: int | None = None
    discord_role_id: str | None = Field(None, max_length=32)


class SeancesIn(BaseModel):
    sauf: list[date] = []
    lien: str = Field("", max_length=500)


# ============================================================
# Helpers
# ============================================================

def _niveau(n: str) -> str:
    n = (n or "").strip().upper()
    if n not in cfg.PREPA_NIVEAUX:
        raise HTTPException(400, detail=f"Niveau invalide ({', '.join(cfg.PREPA_NIVEAUX)}).")
    return n


def _discipline(d: str | None) -> str:
    ok = cfg.discipline_valide(d)
    if ok is None:
        raise HTTPException(400, detail=f"Discipline invalide ({', '.join(cfg.PREPA_DISCIPLINES)}).")
    return ok


def _semestre(s: str | None) -> str | None:
    s = (s or "").strip().upper() or None
    if s is not None and s not in catalogue.SEMESTRES:
        raise HTTPException(400, detail="Semestre invalide (S1 | S2).")
    return s


def _annee(a: str | None) -> str | None:
    if not a:
        return None
    debut, fin = (int(x) for x in a.split("-"))
    if fin != debut + 1:
        raise HTTPException(400, detail="Année universitaire invalide (ex. 2026-2027).")
    return a


def _periode(debut: date | None, fin: date | None) -> None:
    if debut and fin and fin < debut:
        raise HTTPException(400, detail="La date de fin précède la date de début.")
    if debut and fin and (fin - debut).days > 400:
        raise HTTPException(400, detail="Période trop longue (13 mois maximum).")


def _heure(h: str | None) -> str | None:
    if not h:
        return None
    hh, mm = (int(x) for x in h.split(":"))
    if not (0 <= hh <= 23 and 0 <= mm <= 59):
        raise HTTPException(400, detail="Heure invalide.")
    return f"{hh:02d}:{mm:02d}"


def _role(r: str | None) -> str | None:
    r = (r or "").strip()
    if r and not re.fullmatch(r"\d{5,32}", r):
        raise HTTPException(400, detail="Identifiant de rôle Discord invalide (chiffres).")
    return r or None


def _inscrits(db: Session) -> dict[str, int]:
    out: dict[str, int] = {}
    for key, n in db.execute(
        select(PrepaAdjurisEnrollment.matiere_key, func.count(PrepaAdjurisEnrollment.id))
        .where(PrepaAdjurisEnrollment.status.in_(facturation.STATUTS_EN_COURS))
        .group_by(PrepaAdjurisEnrollment.matiere_key)
    ).all():
        out[key] = n
    return out


def _row(db: Session, key: str) -> PrepaAdjurisMatiere | None:
    return db.execute(
        select(PrepaAdjurisMatiere).where(PrepaAdjurisMatiere.key == key)
    ).scalar_one_or_none()


def _row_ou_surcharge(db: Session, key: str) -> PrepaAdjurisMatiere:
    """Ligne du cours ; pour une matière historique, crée la ligne qui la
    surcharge (période, ouverture), à partir de ce qu'on sait d'elle."""
    row = _row(db, key)
    if row:
        return row
    if key not in cfg.PREPA_PRICES:
        raise HTTPException(404, detail="Cours introuvable.")
    m = cfg.meta_matiere(key)
    row = PrepaAdjurisMatiere(
        key=key, niveau=cfg.matiere_niveau(key), discipline=cfg.matiere_discipline(key),
        nom=cfg.PREPA_MATIERE_NAMES.get(key, key), description="",
        semestre=m.get("semestre"), annee=m.get("annee"),
        date_debut=m.get("date_debut"), date_fin=m.get("date_fin"),
        ouvert=bool(m.get("ouvert", True)), ordre=0,
    )
    db.add(row)
    db.flush()
    return row


def _creer_seances(db: Session, row: PrepaAdjurisMatiere, sauf: list[date], lien: str) -> tuple[int, int]:
    """Une séance par semaine sur la période, au créneau du cours. Une
    séance qui existe déjà (même début) est ignorée : rejouable."""
    jours = catalogue.dates_periode(row, sauf)
    if not jours:
        return 0, 0
    hh, mm = (int(x) for x in row.heure.split(":"))
    existantes = {
        facturation._aware(d) for (d,) in db.execute(
            select(PrepaAdjurisSeance.date_debut).where(PrepaAdjurisSeance.matiere_key == row.key)
        ).all()
    }
    crees = ignores = 0
    for j in jours:
        debut = datetime(j.year, j.month, j.day, hh, mm, tzinfo=TZ).astimezone(timezone.utc)
        if debut in existantes:
            ignores += 1
            continue
        db.add(PrepaAdjurisSeance(
            niveau=row.niveau, matiere_key=row.key, titre="",
            date_debut=debut, duree_minutes=row.duree_minutes or 60,
            lien=(lien or "").strip(), statut="prevue",
        ))
        crees += 1
    return crees, ignores


def _serialiser(db: Session, key: str, inscrits: dict[str, int] | None = None) -> dict:
    inscrits = inscrits if inscrits is not None else _inscrits(db)
    return catalogue.item_admin(db, key, _row(db, key), inscrits.get(key, 0))


# ============================================================
# Routes
# ============================================================

@router.get("")
def lister(db: Session = Depends(get_db)):
    catalogue.charger(db)
    inscrits = _inscrits(db)
    items = [_serialiser(db, k, inscrits) for k in cfg.PREPA_PRICES]
    return {
        "items": items,
        "niveaux": list(cfg.PREPA_NIVEAUX),
        "disciplines": [{"key": k, "nom": d["nom"], "court": d["court"]} for k, d in cfg.PREPA_DISCIPLINES.items()],
        "suggestions": cfg.PREPA_MATIERES_SUGGEREES,
        "semestres": list(catalogue.SEMESTRES),
        "prix_seance_cents": cfg.PREPA_PRIX_SEANCE_CENTS,
        "jours": ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"],
        "creneaux_niveau": {
            n: {"jour_semaine": j, "heure": h, "duree_minutes": d}
            for n, (j, h, d) in cfg.PREPA_CRENEAUX.items()
        },
    }


@router.post("")
def creer(payload: CoursIn, db: Session = Depends(get_db)):
    """
    Crée un cours souscriptible : clé technique, produit Stripe et ses deux
    Prices (20 € par séance : mensuel + inscription), séances de la période
    dans l'agenda, groupe professeur par défaut. Le cours apparaît aussitôt
    dans l'offre du site s'il est ouvert et si Stripe a répondu.
    """
    niveau = _niveau(payload.niveau)
    discipline = _discipline(payload.discipline)
    semestre = _semestre(payload.semestre)
    annee = _annee(payload.annee)
    _periode(payload.date_debut, payload.date_fin)
    heure = _heure(payload.heure)
    if (payload.jour_semaine is None) != (heure is None):
        raise HTTPException(400, detail="Créneau incomplet : jour et heure vont ensemble.")
    if payload.generer_seances and heure is None:
        raise HTTPException(400, detail="Indique le créneau (jour et heure) pour créer les séances.")

    nom = " ".join(payload.nom.split())
    key = catalogue.nouvelle_cle(db, niveau, nom, semestre, annee, discipline)
    row = PrepaAdjurisMatiere(
        key=key, niveau=niveau, discipline=discipline, nom=nom, description=payload.description.strip(),
        semestre=semestre, annee=annee,
        date_debut=payload.date_debut, date_fin=payload.date_fin,
        jour_semaine=payload.jour_semaine, heure=heure, duree_minutes=payload.duree_minutes,
        ouvert=payload.ouvert, ordre=payload.ordre, discord_role_id=_role(payload.discord_role_id),
    )
    db.add(row)
    db.commit()

    seances = (0, 0)
    if payload.generer_seances:
        seances = _creer_seances(db, row, payload.sauf, payload.lien)
    if payload.creer_groupe:
        db.add(PrepaAdjurisClasse(matiere_key=key, nom=f"{niveau} – {nom}", discord_url=""))
    db.commit()

    stripe_ok = catalogue.creer_stripe(db, row)
    catalogue.charger(db)
    return {
        "ok": True,
        "stripe_ok": stripe_ok,
        "seances_creees": seances[0],
        "item": _serialiser(db, key),
    }


@router.patch("/{key}")
def modifier(key: str, payload: CoursModifIn, db: Session = Depends(get_db)):
    """
    Modifie un cours. Changer la période d'un cours qui a des inscrits
    recalcule leurs échéanciers (séances hors période retirées des mois pas
    encore prélevés, comme une annulation dans l'agenda).
    """
    row = _row_ou_surcharge(db, key)
    data = payload.model_dump(exclude_unset=True)
    periode_changee = False
    renomme = False

    if "nom" in data and data["nom"]:
        row.nom = " ".join(data["nom"].split())
        renomme = True
    if data.get("discipline"):
        d = _discipline(data["discipline"])
        if d != (row.discipline or cfg.PREPA_DISCIPLINE_DEFAUT):
            row.discipline = d
            renomme = True
    if "semestre" in data:
        row.semestre = _semestre(data["semestre"])
        renomme = True
    if "annee" in data:
        row.annee = _annee(data["annee"])
        renomme = True
    if "description" in data:
        row.description = (data["description"] or "").strip()
    for champ in ("date_debut", "date_fin"):
        if champ in data and getattr(row, champ) != data[champ]:
            setattr(row, champ, data[champ])
            periode_changee = True
    _periode(row.date_debut, row.date_fin)
    if "jour_semaine" in data:
        row.jour_semaine = None if data["jour_semaine"] in (None, -1) else data["jour_semaine"]
        if row.jour_semaine is None:
            row.heure = None
    if "heure" in data:
        row.heure = _heure(data["heure"])
    if "duree_minutes" in data and data["duree_minutes"]:
        row.duree_minutes = data["duree_minutes"]
    if "ouvert" in data and data["ouvert"] is not None:
        row.ouvert = data["ouvert"]
    if "ordre" in data and data["ordre"] is not None:
        row.ordre = data["ordre"]
    if "discord_role_id" in data:
        row.discord_role_id = _role(data["discord_role_id"])
    db.commit()
    catalogue.charger(db)

    if renomme and key not in cfg._STATIQUES_PRICES:
        catalogue.renommer_stripe(row)

    impacts = []
    if periode_changee and _inscrits(db).get(key):
        impacts = facturation.resynchroniser_matieres(db, [key])
    return {"ok": True, "item": _serialiser(db, key), "impacts": impacts}


@router.post("/{key}/stripe")
def stripe_relancer(key: str, db: Session = Depends(get_db)):
    row = _row(db, key)
    if not row:
        raise HTTPException(404, detail="Cours de la console introuvable.")
    ok = catalogue.creer_stripe(db, row)
    catalogue.charger(db)
    if not ok:
        raise HTTPException(502, detail=f"Stripe : {row.stripe_erreur}")
    return {"ok": True, "item": _serialiser(db, key)}


@router.post("/{key}/seances")
def seances_periode(key: str, payload: SeancesIn, db: Session = Depends(get_db)):
    row = _row(db, key)
    if not row or row.jour_semaine is None or not row.heure:
        raise HTTPException(400, detail="Renseigne d'abord le créneau (jour et heure) du cours.")
    if not row.date_debut or not row.date_fin:
        raise HTTPException(400, detail="Renseigne d'abord la période du cours.")
    crees, ignores = _creer_seances(db, row, payload.sauf, payload.lien)
    db.commit()
    impacts = facturation.resynchroniser_matieres(db, [key]) if crees and _inscrits(db).get(key) else []
    return {"ok": True, "crees": crees, "ignores": ignores, "impacts": impacts,
            "item": _serialiser(db, key)}


@router.delete("/{key}")
def supprimer(key: str, db: Session = Depends(get_db)):
    """Supprime un cours créé par erreur : aucune inscription, jamais.
    Ses séances et groupes sont supprimés, le produit Stripe archivé. Un
    cours qui a eu des élèves se ferme (ouvert = non) au lieu d'être supprimé."""
    row = _row(db, key)
    if not row or key in cfg._STATIQUES_PRICES:
        raise HTTPException(400, detail="Seuls les cours créés dans la console peuvent être supprimés.")
    deja = db.execute(
        select(PrepaAdjurisEnrollment.id).where(PrepaAdjurisEnrollment.matiere_key == key).limit(1)
    ).first()
    if deja:
        raise HTTPException(400, detail="Ce cours a déjà eu des inscrits : ferme-le plutôt que de le supprimer.")
    for s in db.execute(select(PrepaAdjurisSeance).where(PrepaAdjurisSeance.matiere_key == key)).scalars():
        db.delete(s)
    for c in db.execute(select(PrepaAdjurisClasse).where(PrepaAdjurisClasse.matiere_key == key)).scalars():
        db.delete(c)
    product = row.stripe_product_id
    db.delete(row)
    db.commit()
    catalogue.charger(db)
    if product:
        catalogue._cle_stripe()
        try:
            stripe.Product.modify(product, active=False)
        except stripe.StripeError as e:
            logger.warning("Produit Stripe %s non archivé (%s)", product, e)
    return {"ok": True, "deleted": key}
