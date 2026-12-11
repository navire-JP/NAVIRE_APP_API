"""
app/routers/gestion.py
======================
Hub « Gestion » de la console (Navire_Gestion.tsx) : une route par carte.
Compte administrateur requis (Bearer).

  GET  /admin/gestion/brevo                  Brevo : crédits, délivrabilité, campagnes
  GET  /admin/gestion/stripe                 Stripe : solde, MRR, encaissé, alertes
  GET  /admin/gestion/render                 Render : services et déploiements
  POST /admin/gestion/render/{id}/deploy     Redéployer un service Render
  GET  /admin/gestion/sites                  Sites Framer / API : réponse et SSL
  GET  /admin/gestion/api                    Console : santé de l'API, tâches, variables
  GET  /admin/gestion/visites?days=30        Pixel interne : vues, pages, sources
  GET  /admin/gestion/visites/page?path=…    Détail d'une page
  GET  /admin/gestion/urssaf?year=2026       CA encaissé, échéances, cotisations
  PUT  /admin/gestion/urssaf/config          Réglages (activité, taux, périodicité…)
  PUT  /admin/gestion/urssaf/periodes/{key}  Suivi d'une période (déclarée, payée, ajustement)

`?fresh=1` ignore le cache des services extérieurs.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import User
from app.routers.admin_console import require_admin
from app.services import gestion as svc

router = APIRouter(prefix="/admin/gestion", tags=["admin-gestion"])


@router.get("/brevo")
async def brevo(fresh: bool = False, admin: User = Depends(require_admin)):
    return await run_in_threadpool(svc.brevo_overview, fresh)


@router.get("/stripe")
async def stripe_card(fresh: bool = False, admin: User = Depends(require_admin)):
    return await run_in_threadpool(svc.stripe_overview, fresh)


@router.get("/render")
async def render(fresh: bool = False, admin: User = Depends(require_admin)):
    return await run_in_threadpool(svc.render_overview, fresh)


class DeployIn(BaseModel):
    clear_cache: bool = False


@router.post("/render/{service_id}/deploy")
async def render_deploy(service_id: str, body: DeployIn | None = None, admin: User = Depends(require_admin)):
    try:
        return await run_in_threadpool(svc.render_deploy, service_id, bool(body and body.clear_cache))
    except PermissionError as e:
        raise HTTPException(403, detail=str(e))
    except Exception as e:
        raise HTTPException(502, detail=f"Render : {e}")


@router.get("/sites")
async def sites(fresh: bool = False, admin: User = Depends(require_admin)):
    return await run_in_threadpool(svc.sites_overview, fresh)


@router.get("/api")
def api_health(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    return svc.api_overview(db)


@router.get("/visites")
def visites(days: int = Query(30, ge=1, le=400), db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    return svc.visites(db, days)


@router.get("/visites/page")
def visites_page(
    path: str = Query(..., min_length=1, max_length=300),
    days: int = Query(30, ge=1, le=400),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    return svc.visites_page(db, path, days)


# ── URSSAF ──

@router.get("/urssaf")
def urssaf(
    year: int | None = Query(None, ge=2020, le=2100),
    fresh: bool = False,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    return svc.urssaf_overview(db, year, fresh)


class UrssafConfigIn(BaseModel):
    activite: Literal["bnc", "bic_services", "vente"] | None = None
    periodicite: Literal["mensuelle", "trimestrielle"] | None = None
    taux: float | None = Field(None, ge=0, le=100)
    taux_cfp: float | None = Field(None, ge=0, le=10)
    versement_liberatoire: bool | None = None
    taux_vl: float | None = Field(None, ge=0, le=10)
    plafond_ca: int | None = Field(None, ge=0)
    seuil_tva: int | None = Field(None, ge=0)
    seuil_tva_majore: int | None = Field(None, ge=0)
    inclure_stripe: bool | None = None
    siret: str | None = Field(None, max_length=20)
    suivi_depuis: str | None = Field(None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    reset_taux: bool = False  # reprend les taux et seuils par défaut de l'activité


@router.put("/urssaf/config")
def urssaf_config(body: UrssafConfigIn, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    cfg = svc.get_setting(db, "urssaf_config", svc.URSSAF_DEFAULT)
    patch = body.model_dump(exclude_none=True, exclude={"reset_taux"})
    if "activite" in patch and patch["activite"] != cfg.get("activite"):
        cfg.update(svc.activite_defaults(patch["activite"]))
    elif body.reset_taux:
        cfg.update(svc.activite_defaults(patch.get("activite") or cfg.get("activite") or "bnc"))
    cfg.update(patch)
    svc.set_setting(db, "urssaf_config", cfg)
    return cfg


class PeriodeIn(BaseModel):
    declare: bool | None = None
    paye: bool | None = None
    ajustement: int | None = Field(None, ge=-100_000_000, le=100_000_000, description="Centimes, hors Stripe")
    montant_declare: int | None = Field(None, ge=0)
    note: str | None = Field(None, max_length=300)


@router.put("/urssaf/periodes/{key}")
def urssaf_periode(key: str, body: PeriodeIn, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    import re

    if not re.fullmatch(r"\d{4}-(T[1-4]|0[1-9]|1[0-2])", key):
        raise HTTPException(400, detail="Période invalide (ex. 2026-T1 ou 2026-03)")
    suivi = svc.get_setting(db, "urssaf_periodes", {})
    cur = dict(suivi.get(key) or {})
    patch = body.model_dump(exclude_none=True)
    if patch.get("declare") and not cur.get("declare"):
        cur["declare_le"] = datetime.now(timezone.utc).isoformat()
    if patch.get("declare") is False:
        cur.pop("declare_le", None)
    cur.update(patch)
    suivi[key] = cur
    svc.set_setting(db, "urssaf_periodes", suivi)
    return {"key": key, **cur}
