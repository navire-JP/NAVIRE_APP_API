"""
Réglages et créneaux disponibles (heure de Paris).

Un créneau est libre tant que le nombre de rendez-vous actifs (ni refusés ni
annulés) du même type, même jour, même heure, est sous la capacité réglée.
"""

from __future__ import annotations

import copy
from datetime import date, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.pressing_maria.config import TZ
from app.pressing_maria.defaults import CATALOGUE, SETTINGS
from app.pressing_maria.models import (
    STATUTS_LIBRES,
    PressingAppointment,
    PressingService,
    PressingSetting,
)

KINDS = ("depot", "collecte")
JOURS = ("Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche")


# ============================================================
# Réglages
# ============================================================

def get_setting(db: Session, key: str) -> dict:
    """Valeur enregistrée, complétée par les valeurs par défaut (clés ajoutées plus tard)."""
    default = copy.deepcopy(SETTINGS.get(key, {}))
    row = db.get(PressingSetting, key)
    if row is None or not isinstance(row.value, dict):
        return default
    merged = default
    merged.update(row.value)
    return merged


def put_setting(db: Session, key: str, value: dict) -> dict:
    row = db.get(PressingSetting, key)
    if row is None:
        row = PressingSetting(key=key, value=value)
        db.add(row)
    else:
        row.value = value
    db.commit()
    return get_setting(db, key)


def seed(db: Session) -> None:
    """Catalogue et réglages de départ, seulement si rien n'existe encore."""
    if db.scalar(select(func.count()).select_from(PressingService)) == 0:
        for i, (cat, name, desc, price, from_price, unit, on_quote, delay) in enumerate(CATALOGUE):
            db.add(PressingService(
                category=cat, name=name, description=desc,
                price_cents=None if price is None else round(price * 100),
                from_price=from_price, unit=unit, on_quote=on_quote, delay=delay, position=i,
            ))
    for key, value in SETTINGS.items():
        if db.get(PressingSetting, key) is None:
            db.add(PressingSetting(key=key, value=copy.deepcopy(value)))
    db.commit()


# ============================================================
# Créneaux
# ============================================================

def now_paris() -> datetime:
    return datetime.now(TZ)


def _minutes(hhmm: str) -> int:
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def _hhmm(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def day_times(horaires: dict, agenda: dict, day: date) -> list[str]:
    """Heures de début de créneau d'un jour, d'après les plages d'ouverture."""
    if day.isoformat() in set(agenda.get("closed_dates") or []):
        return []
    step = max(10, int(agenda.get("slot_minutes") or 30))
    out: list[str] = []
    for plage in horaires.get(str(day.weekday())) or []:
        try:
            start, end = _minutes(plage[0]), _minutes(plage[1])
        except (ValueError, IndexError, AttributeError):
            continue
        t = start
        while t + step <= end:
            out.append(_hhmm(t))
            t += step
    return sorted(set(out))


def _booked(db: Session, start: date, end: date, kind: str) -> dict[tuple[str, str], int]:
    rows = db.execute(
        select(PressingAppointment.day, PressingAppointment.time, func.count())
        .where(
            PressingAppointment.day >= start,
            PressingAppointment.day <= end,
            PressingAppointment.kind == kind,
            PressingAppointment.status.notin_(STATUTS_LIBRES),
        )
        .group_by(PressingAppointment.day, PressingAppointment.time)
    ).all()
    return {(d.isoformat(), t): n for d, t, n in rows}


def availability(db: Session, start: date, days: int, kind: str) -> dict:
    agenda = get_setting(db, "agenda")
    horaires = get_setting(db, "horaires")
    capacity = int((agenda.get("capacity") or {}).get(kind, 1) or 0)
    if kind == "collecte" and not agenda.get("collecte_enabled", True):
        capacity = 0

    now = now_paris()
    earliest = now + timedelta(minutes=int(agenda.get("min_notice_minutes") or 0))
    last_day = now.date() + timedelta(days=int(agenda.get("max_days_ahead") or 30))
    start = max(start, now.date())
    end = min(start + timedelta(days=max(1, days) - 1), last_day)

    booked = _booked(db, start, end, kind) if end >= start else {}
    out_days = []
    d = start
    while d <= end:
        slots = []
        for t in day_times(horaires, agenda, d):
            at = datetime.combine(d, datetime.strptime(t, "%H:%M").time(), tzinfo=TZ)
            remaining = capacity - booked.get((d.isoformat(), t), 0)
            slots.append({"time": t, "remaining": max(0, remaining), "available": remaining > 0 and at >= earliest})
        out_days.append({
            "date": d.isoformat(),
            "weekday": JOURS[d.weekday()],
            "open": bool(slots),
            "slots": slots,
            "available": sum(1 for s in slots if s["available"]),
        })
        d += timedelta(days=1)
    return {"kind": kind, "capacity": capacity, "max_date": last_day.isoformat(), "days": out_days}


def slot_is_free(db: Session, day: date, time: str, kind: str, exclude_id: int | None = None) -> tuple[bool, str]:
    """Vérifie un créneau au moment de réserver (ou de déplacer un rendez-vous)."""
    agenda = get_setting(db, "agenda")
    horaires = get_setting(db, "horaires")
    if kind == "collecte" and not agenda.get("collecte_enabled", True):
        return False, "La collecte à domicile n'est pas proposée en ce moment."
    if time not in day_times(horaires, agenda, day):
        return False, "Le pressing est fermé à cette heure-là."
    now = now_paris()
    at = datetime.combine(day, datetime.strptime(time, "%H:%M").time(), tzinfo=TZ)
    if exclude_id is None:
        if at < now + timedelta(minutes=int(agenda.get("min_notice_minutes") or 0)):
            return False, "Ce créneau est trop proche : choisissez-en un plus tard."
        if day > now.date() + timedelta(days=int(agenda.get("max_days_ahead") or 30)):
            return False, "Les réservations ne sont pas encore ouvertes à cette date."
    capacity = int((agenda.get("capacity") or {}).get(kind, 1) or 0)
    q = select(func.count()).select_from(PressingAppointment).where(
        PressingAppointment.day == day,
        PressingAppointment.time == time,
        PressingAppointment.kind == kind,
        PressingAppointment.status.notin_(STATUTS_LIBRES),
    )
    if exclude_id is not None:
        q = q.where(PressingAppointment.id != exclude_id)
    if (db.scalar(q) or 0) >= capacity:
        return False, "Ce créneau vient d'être réservé : choisissez-en un autre."
    return True, ""
