"""
Routes Pressing Maria — préfixe /pressing-maria.

Public : infos boutique, catalogue, créneaux, rendez-vous, suivi, devis.
Admin  : /pressing-maria/admin/* (jeton Bearer obtenu avec le mot de passe).
"""

from __future__ import annotations

import datetime as dt
import hmac
import re
from datetime import date, datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request
from pydantic import BaseModel, EmailStr, Field, field_validator
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.db.database import SessionLocal, get_db
from app.pressing_maria import config, emails
from app.pressing_maria import models  # noqa: F401 — enregistre les tables pressing_maria_*
from app.pressing_maria.agenda import (
    JOURS,
    availability,
    get_setting,
    now_paris,
    put_setting,
    seed,
    slot_is_free,
)
from app.pressing_maria.models import (
    STATUTS_DEVIS,
    STATUTS_LIBRES,
    STATUTS_RDV,
    PressingAppointment,
    PressingQuote,
    PressingService,
    new_ref,
    new_token,
)
from app.pressing_maria.security import check_password, create_token, require_admin

router = APIRouter(prefix=config.PREFIX, tags=["pressing-maria"])

_TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
_PHONE_RE = re.compile(r"^[0-9+().\s-]{6,30}$")


# ============================================================
# Sérialisation
# ============================================================

def service_out(s: PressingService) -> dict:
    return {
        "id": s.id, "category": s.category, "name": s.name, "description": s.description,
        "price_cents": s.price_cents, "from_price": s.from_price, "unit": s.unit,
        "on_quote": s.on_quote or s.price_cents is None, "delay": s.delay,
        "position": s.position, "active": s.active,
    }


def appointment_public(a: PressingAppointment) -> dict:
    return {
        "ref": a.ref, "kind": a.kind, "date": a.day.isoformat(), "time": a.time,
        "weekday": JOURS[a.day.weekday()], "status": a.status, "items": a.items or [],
        "estimated_cents": a.estimated_cents, "final_cents": a.final_cents, "express": a.express,
        "message_client": a.message_client, "ready_on": a.ready_on.isoformat() if a.ready_on else None,
        "customer_name": a.customer_name, "address": a.address,
        "can_cancel": a.status in ("en_attente", "confirme"),
    }


def appointment_admin(a: PressingAppointment) -> dict:
    out = appointment_public(a)
    out.update({
        "id": a.id, "customer_email": a.customer_email, "customer_phone": a.customer_phone,
        "notes": a.notes, "admin_note": a.admin_note, "ticket": a.ticket, "paid": a.paid,
        "history": a.history or [], "created_at": a.created_at.isoformat() if a.created_at else None,
    })
    return out


def quote_out(q: PressingQuote) -> dict:
    return {
        "id": q.id, "ref": q.ref, "customer_name": q.customer_name, "customer_email": q.customer_email,
        "customer_phone": q.customer_phone, "category": q.category, "service_id": q.service_id,
        "description": q.description, "status": q.status, "price_cents": q.price_cents, "reply": q.reply,
        "replied_at": q.replied_at.isoformat() if q.replied_at else None,
        "created_at": q.created_at.isoformat() if q.created_at else None,
    }


def _history(a: PressingAppointment, status: str, by: str) -> None:
    a.history = [*(a.history or []), {"at": datetime.now(timezone.utc).isoformat(), "status": status, "by": by}]


def _send_in_background(fn, entity_cls, entity_id: int) -> None:
    """Relit l'objet dans une session neuve : la session de la requête est fermée après la réponse."""
    db = SessionLocal()
    try:
        obj = db.get(entity_cls, entity_id)
        if obj is not None:
            fn(obj)
    except Exception as exc:
        print(f"[pressing-maria] ⚠️  Email en échec : {type(exc).__name__}: {exc}")
    finally:
        db.close()


# ============================================================
# Public
# ============================================================

@router.get("/health")
def health():
    return {"ok": True, "missing_env": config.missing_env()}


@router.get("/info")
def info(db: Session = Depends(get_db)):
    agenda = get_setting(db, "agenda")
    horaires = get_setting(db, "horaires")
    return {
        "boutique": get_setting(db, "boutique"),
        "horaires": [{"day": i, "label": JOURS[i], "ranges": horaires.get(str(i)) or []} for i in range(7)],
        "collecte": {
            "enabled": bool(agenda.get("collecte_enabled", True)),
            "fee_cents": int(agenda.get("collecte_fee_cents") or 0),
            "zone": agenda.get("collecte_zone", ""),
        },
        "express_fee_percent": int(agenda.get("express_fee_percent") or 0),
        "auto_confirm": bool(agenda.get("auto_confirm")),
    }


@router.get("/catalogue")
def catalogue(db: Session = Depends(get_db)):
    rows = db.scalars(
        select(PressingService).where(PressingService.active.is_(True))
        .order_by(PressingService.position, PressingService.id)
    ).all()
    categories: list[dict] = []
    index: dict[str, dict] = {}
    for s in rows:
        if s.category not in index:
            index[s.category] = {"name": s.category, "services": []}
            categories.append(index[s.category])
        index[s.category]["services"].append(service_out(s))
    return {"categories": categories}


@router.get("/creneaux")
def creneaux(
    kind: Literal["depot", "collecte"] = "depot",
    start: date | None = Query(None, alias="from"),
    days: int = Query(14, ge=1, le=62),
    db: Session = Depends(get_db),
):
    return availability(db, start or now_paris().date(), days, kind)


class ItemIn(BaseModel):
    service_id: int
    qty: int = Field(1, ge=1, le=50)


class AppointmentIn(BaseModel):
    kind: Literal["depot", "collecte"] = "depot"
    date: dt.date
    time: str
    name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    phone: str = Field(..., min_length=6, max_length=40)
    address: str = Field("", max_length=300)
    items: list[ItemIn] = Field(default_factory=list, max_length=40)
    express: bool = False
    notes: str = Field("", max_length=2000)
    # Champ piège invisible : rempli seulement par les robots.
    website: str = ""

    @field_validator("time")
    @classmethod
    def _time(cls, v: str) -> str:
        if not _TIME_RE.match(v or ""):
            raise ValueError("Heure invalide (HH:MM).")
        return v

    @field_validator("phone")
    @classmethod
    def _phone(cls, v: str) -> str:
        if not _PHONE_RE.match(v.strip()):
            raise ValueError("Numéro de téléphone invalide.")
        return v.strip()


@router.post("/rendez-vous", status_code=201)
def create_appointment(body: AppointmentIn, background: BackgroundTasks, db: Session = Depends(get_db)):
    if body.website:
        raise HTTPException(400, "Demande refusée.")
    if body.kind == "collecte" and len(body.address.strip()) < 8:
        raise HTTPException(422, "Indiquez l'adresse de collecte.")
    ok, why = slot_is_free(db, body.date, body.time, body.kind)
    if not ok:
        raise HTTPException(409, why)

    services = {s.id: s for s in db.scalars(
        select(PressingService).where(PressingService.id.in_([i.service_id for i in body.items]))
    ).all()} if body.items else {}
    items, total = [], 0
    for it in body.items:
        s = services.get(it.service_id)
        if s is None or not s.active:
            raise HTTPException(422, "Un article du panier n'existe plus : rechargez la page.")
        on_quote = s.on_quote or s.price_cents is None
        items.append({"service_id": s.id, "name": s.name, "qty": it.qty, "unit": s.unit,
                      "unit_price_cents": None if on_quote else s.price_cents,
                      "from_price": s.from_price, "on_quote": on_quote})
        if not on_quote:
            total += (s.price_cents or 0) * it.qty

    agenda = get_setting(db, "agenda")
    if body.express:
        total += round(total * int(agenda.get("express_fee_percent") or 0) / 100)
    if body.kind == "collecte":
        total += int(agenda.get("collecte_fee_cents") or 0)
        items.append({"service_id": None, "name": "Collecte à domicile", "qty": 1, "unit": "forfait",
                      "unit_price_cents": int(agenda.get("collecte_fee_cents") or 0), "on_quote": False})

    status = "confirme" if agenda.get("auto_confirm") else "en_attente"
    ref = new_ref("PM")
    while db.scalar(select(PressingAppointment.id).where(PressingAppointment.ref == ref)):
        ref = new_ref("PM")
    appt = PressingAppointment(
        ref=ref, token=new_token(), kind=body.kind, day=body.date, time=body.time,
        customer_name=body.name.strip(), customer_email=str(body.email).lower(), customer_phone=body.phone,
        address=body.address.strip(), items=items, estimated_cents=total, express=body.express,
        notes=body.notes.strip(), status=status,
    )
    _history(appt, status, "client")
    db.add(appt)
    db.commit()
    db.refresh(appt)

    background.add_task(_send_in_background, emails.appointment_status, PressingAppointment, appt.id)
    background.add_task(_send_in_background, emails.notify_shop_appointment, PressingAppointment, appt.id)
    return {**appointment_public(appt), "token": appt.token}


def _by_ref(db: Session, ref: str, token: str) -> PressingAppointment:
    appt = db.scalar(select(PressingAppointment).where(PressingAppointment.ref == ref.upper().strip()))
    if appt is None or not token or not hmac.compare_digest(appt.token, token):
        raise HTTPException(404, "Rendez-vous introuvable.")
    return appt


@router.get("/rendez-vous/{ref}")
def get_appointment(ref: str, t: str = "", db: Session = Depends(get_db)):
    return appointment_public(_by_ref(db, ref, t))


@router.post("/rendez-vous/{ref}/annuler")
def cancel_appointment(ref: str, background: BackgroundTasks, t: str = "", db: Session = Depends(get_db)):
    appt = _by_ref(db, ref, t)
    if appt.status not in ("en_attente", "confirme"):
        raise HTTPException(409, "Ce rendez-vous ne peut plus être annulé en ligne : appelez le pressing.")
    appt.status = "annule"
    _history(appt, "annule", "client")
    db.commit()
    background.add_task(_send_in_background, emails.appointment_status, PressingAppointment, appt.id)
    return appointment_public(appt)


class QuoteIn(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    phone: str = Field("", max_length=40)
    category: str = Field("", max_length=80)
    service_id: int | None = None
    description: str = Field(..., min_length=10, max_length=4000)
    website: str = ""


@router.post("/devis", status_code=201)
def create_quote(body: QuoteIn, background: BackgroundTasks, db: Session = Depends(get_db)):
    if body.website:
        raise HTTPException(400, "Demande refusée.")
    ref = new_ref("DV")
    while db.scalar(select(PressingQuote.id).where(PressingQuote.ref == ref)):
        ref = new_ref("DV")
    q = PressingQuote(ref=ref, customer_name=body.name.strip(), customer_email=str(body.email).lower(),
                      customer_phone=body.phone.strip(), category=body.category.strip(),
                      service_id=body.service_id, description=body.description.strip())
    db.add(q)
    db.commit()
    db.refresh(q)
    background.add_task(_send_in_background, emails.quote_received, PressingQuote, q.id)
    return {"ref": q.ref, "status": q.status}


# ============================================================
# Admin
# ============================================================

class LoginIn(BaseModel):
    password: str = Field(..., max_length=200)


@router.post("/admin/login")
def admin_login(body: LoginIn, request: Request):
    check_password(request, body.password)
    token, exp = create_token()
    return {"token": token, "expires_at": exp.isoformat()}


@router.get("/admin/me")
def admin_me(_: dict = Depends(require_admin)):
    return {"ok": True, "missing_env": config.missing_env()}


@router.get("/admin/stats")
def admin_stats(db: Session = Depends(get_db), _: dict = Depends(require_admin)):
    today = now_paris().date()
    week_end = today + timedelta(days=6)

    def count(*where) -> int:
        return db.scalar(select(func.count()).select_from(PressingAppointment).where(*where)) or 0

    month_start = today.replace(day=1)
    revenue = db.scalar(
        select(func.coalesce(func.sum(PressingAppointment.final_cents), 0))
        .where(PressingAppointment.status == "termine", PressingAppointment.day >= month_start)
    ) or 0
    return {
        "a_confirmer": count(PressingAppointment.status == "en_attente"),
        "aujourd_hui": count(PressingAppointment.day == today, PressingAppointment.status.notin_(STATUTS_LIBRES)),
        "semaine": count(PressingAppointment.day >= today, PressingAppointment.day <= week_end,
                         PressingAppointment.status.notin_(STATUTS_LIBRES)),
        "en_cours": count(PressingAppointment.status == "en_cours"),
        "prets": count(PressingAppointment.status == "pret"),
        "devis_nouveaux": db.scalar(select(func.count()).select_from(PressingQuote)
                                    .where(PressingQuote.status == "nouveau")) or 0,
        "ca_mois_cents": int(revenue),
    }


@router.get("/admin/rendez-vous")
def admin_appointments(
    status: str = "",
    start: date | None = Query(None, alias="from"),
    end: date | None = Query(None, alias="to"),
    q: str = "",
    limit: int = Query(200, ge=1, le=500),
    db: Session = Depends(get_db),
    _: dict = Depends(require_admin),
):
    stmt = select(PressingAppointment)
    statuses = [s for s in status.split(",") if s in STATUTS_RDV]
    if statuses:
        stmt = stmt.where(PressingAppointment.status.in_(statuses))
    if start:
        stmt = stmt.where(PressingAppointment.day >= start)
    if end:
        stmt = stmt.where(PressingAppointment.day <= end)
    if q.strip():
        like = f"%{q.strip().lower()}%"
        stmt = stmt.where(or_(
            func.lower(PressingAppointment.customer_name).like(like),
            func.lower(PressingAppointment.customer_email).like(like),
            PressingAppointment.customer_phone.like(like),
            func.lower(PressingAppointment.ref).like(like),
            func.lower(PressingAppointment.ticket).like(like),
        ))
    stmt = stmt.order_by(PressingAppointment.day, PressingAppointment.time, PressingAppointment.id).limit(limit)
    return {"items": [appointment_admin(a) for a in db.scalars(stmt).all()]}


class AppointmentPatch(BaseModel):
    status: str | None = None
    date: dt.date | None = None
    time: str | None = None
    admin_note: str | None = Field(None, max_length=4000)
    message_client: str | None = Field(None, max_length=2000)
    final_cents: int | None = Field(None, ge=0, le=10_000_000)
    ticket: str | None = Field(None, max_length=40)
    ready_on: dt.date | None = None
    paid: bool | None = None
    notify: bool = True


@router.patch("/admin/rendez-vous/{appt_id}")
def admin_update_appointment(appt_id: int, body: AppointmentPatch, background: BackgroundTasks,
                             db: Session = Depends(get_db), _: dict = Depends(require_admin)):
    appt = db.get(PressingAppointment, appt_id)
    if appt is None:
        raise HTTPException(404, "Rendez-vous introuvable.")
    fields = body.model_fields_set

    if body.date is not None or body.time is not None:
        new_day, new_time = body.date or appt.day, body.time or appt.time
        if not _TIME_RE.match(new_time):
            raise HTTPException(422, "Heure invalide (HH:MM).")
        if (new_day, new_time) != (appt.day, appt.time):
            ok, why = slot_is_free(db, new_day, new_time, appt.kind, exclude_id=appt.id)
            if not ok:
                raise HTTPException(409, why)
            appt.day, appt.time = new_day, new_time
            _history(appt, f"déplacé au {new_day.strftime('%d/%m')} {new_time}", "admin")

    for name in ("admin_note", "message_client", "ticket"):
        if name in fields and getattr(body, name) is not None:
            setattr(appt, name, getattr(body, name).strip())
    if "final_cents" in fields:
        appt.final_cents = body.final_cents
    if "ready_on" in fields:
        appt.ready_on = body.ready_on
    if body.paid is not None:
        appt.paid = body.paid

    changed = False
    if body.status is not None and body.status != appt.status:
        if body.status not in STATUTS_RDV:
            raise HTTPException(422, "Statut inconnu.")
        appt.status = body.status
        _history(appt, body.status, "admin")
        changed = True
    db.commit()
    db.refresh(appt)
    if changed and body.notify:
        background.add_task(_send_in_background, emails.appointment_status, PressingAppointment, appt.id)
    return appointment_admin(appt)


@router.get("/admin/devis")
def admin_quotes(status: str = "", db: Session = Depends(get_db), _: dict = Depends(require_admin)):
    stmt = select(PressingQuote).order_by(PressingQuote.created_at.desc()).limit(300)
    statuses = [s for s in status.split(",") if s in STATUTS_DEVIS]
    if statuses:
        stmt = stmt.where(PressingQuote.status.in_(statuses))
    return {"items": [quote_out(q) for q in db.scalars(stmt).all()]}


class QuotePatch(BaseModel):
    status: str | None = None
    price_cents: int | None = Field(None, ge=0, le=10_000_000)
    reply: str | None = Field(None, max_length=4000)
    send: bool = False


@router.patch("/admin/devis/{quote_id}")
def admin_update_quote(quote_id: int, body: QuotePatch, background: BackgroundTasks,
                       db: Session = Depends(get_db), _: dict = Depends(require_admin)):
    q = db.get(PressingQuote, quote_id)
    if q is None:
        raise HTTPException(404, "Demande introuvable.")
    if "price_cents" in body.model_fields_set:
        q.price_cents = body.price_cents
    if body.reply is not None:
        q.reply = body.reply.strip()
    if body.status is not None:
        if body.status not in STATUTS_DEVIS:
            raise HTTPException(422, "Statut inconnu.")
        q.status = body.status
    if body.send:
        if not q.reply and q.price_cents is None:
            raise HTTPException(422, "Écrivez une réponse ou un prix avant d'envoyer.")
        q.status = "repondu" if q.status == "nouveau" else q.status
        q.replied_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(q)
    if body.send:
        background.add_task(_send_in_background, emails.quote_reply, PressingQuote, q.id)
    return quote_out(q)


class ServiceIn(BaseModel):
    category: str = Field(..., min_length=1, max_length=80)
    name: str = Field(..., min_length=1, max_length=160)
    description: str = Field("", max_length=400)
    price_cents: int | None = Field(None, ge=0, le=10_000_000)
    from_price: bool = False
    unit: str = Field("pièce", max_length=30)
    on_quote: bool = False
    delay: str = Field("", max_length=60)
    position: int | None = None
    active: bool = True


@router.get("/admin/catalogue")
def admin_catalogue(db: Session = Depends(get_db), _: dict = Depends(require_admin)):
    rows = db.scalars(select(PressingService).order_by(PressingService.position, PressingService.id)).all()
    return {"items": [service_out(s) for s in rows]}


@router.post("/admin/catalogue", status_code=201)
def admin_create_service(body: ServiceIn, db: Session = Depends(get_db), _: dict = Depends(require_admin)):
    data = body.model_dump()
    if data["position"] is None:
        data["position"] = (db.scalar(select(func.max(PressingService.position))) or 0) + 1
    s = PressingService(**data)
    db.add(s)
    db.commit()
    db.refresh(s)
    return service_out(s)


@router.patch("/admin/catalogue/{service_id}")
def admin_update_service(service_id: int, body: ServiceIn, db: Session = Depends(get_db),
                         _: dict = Depends(require_admin)):
    s = db.get(PressingService, service_id)
    if s is None:
        raise HTTPException(404, "Article introuvable.")
    for k, v in body.model_dump().items():
        if k == "position" and v is None:
            continue
        setattr(s, k, v)
    db.commit()
    db.refresh(s)
    return service_out(s)


@router.delete("/admin/catalogue/{service_id}")
def admin_delete_service(service_id: int, db: Session = Depends(get_db), _: dict = Depends(require_admin)):
    s = db.get(PressingService, service_id)
    if s is None:
        raise HTTPException(404, "Article introuvable.")
    # Les rendez-vous gardent une copie du nom et du prix : supprimer ne casse rien.
    db.delete(s)
    db.commit()
    return {"ok": True}


SETTING_KEYS = ("boutique", "horaires", "agenda")


@router.get("/admin/reglages")
def admin_settings(db: Session = Depends(get_db), _: dict = Depends(require_admin)):
    return {k: get_setting(db, k) for k in SETTING_KEYS}


@router.put("/admin/reglages/{key}")
def admin_put_setting(key: str, value: dict, db: Session = Depends(get_db), _: dict = Depends(require_admin)):
    if key not in SETTING_KEYS:
        raise HTTPException(404, "Réglage inconnu.")
    if key == "horaires":
        clean = {}
        for day in range(7):
            ranges = value.get(str(day)) or []
            ok = []
            for r in ranges:
                if (isinstance(r, list) and len(r) == 2 and all(isinstance(x, str) and _TIME_RE.match(x) for x in r)
                        and r[0] < r[1]):
                    ok.append([r[0], r[1]])
            clean[str(day)] = ok
        value = clean
    if key == "agenda":
        current = get_setting(db, "agenda")
        current.update({k: v for k, v in value.items() if k in current})
        dates = []
        for d in current.get("closed_dates") or []:
            try:
                dates.append(date.fromisoformat(str(d)).isoformat())
            except ValueError:
                continue
        current["closed_dates"] = sorted(set(dates))
        value = current
    return put_setting(db, key, value)


# ============================================================
# Démarrage
# ============================================================

def pressing_maria_startup() -> None:
    db = SessionLocal()
    try:
        seed(db)
    except Exception as exc:  # ne doit jamais empêcher NAVIRE de démarrer
        db.rollback()
        print(f"[pressing-maria] ⚠️  Initialisation impossible : {exc}")
    finally:
        db.close()
    missing = config.missing_env()
    if missing:
        print(f"[pressing-maria] ⚠️  Variables manquantes : {', '.join(missing)}")
