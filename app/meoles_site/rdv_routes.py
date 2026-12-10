"""
MEOLES — prise de rendez-vous depuis le site Carrd (embeds/meoles/04-rdv.html).

    POST /meoles/rdv/submit   → envoie la demande à MEOLES_RDV_TO (meoles.shop@gmail.com)
                                et un accusé de réception au client.
    GET  /meoles/rdv/ping     → réveille l'API (le formulaire l'appelle au chargement).

CORS propre (pas de cookie) : meoles.com, www.meoles.com et *.carrd.co par
défaut, réglable par MEOLES_RDV_CORS_ORIGINS / MEOLES_RDV_CORS_REGEX.
Envoi via Brevo avec la clé BREVO_API_KEY_MEOLES déjà utilisée par MEOLES.
"""

from __future__ import annotations

import html
import logging
import os
import re
import time
import uuid
from collections import defaultdict, deque
from datetime import date, datetime
from typing import Optional

import httpx
from fastapi import APIRouter, BackgroundTasks, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

PREFIX = "/meoles/rdv"
router = APIRouter(prefix=PREFIX, tags=["meoles-rdv"])

BREVO_URL = "https://api.brevo.com/v3/smtp/email"
SENDER_EMAIL = os.getenv("MEOLES_RDV_SENDER", "contact.meoles@gmail.com")
RDV_TO = os.getenv("MEOLES_RDV_TO", "meoles.shop@gmail.com")

CORS_ORIGINS = [
    o.strip()
    for o in os.getenv(
        "MEOLES_RDV_CORS_ORIGINS", "https://meoles.com,https://www.meoles.com"
    ).split(",")
    if o.strip()
]
CORS_ORIGIN_REGEX = os.getenv("MEOLES_RDV_CORS_REGEX", r"https://[a-z0-9-]+\.carrd\.co")

MOTIFS = ["Création sur-mesure", "Essayage", "Retrait de commande", "Conseil / SAV", "Autre"]
MODES = ["Atelier", "Visio", "Téléphone"]
CRENEAUX = ["Matin", "Midi", "Après-midi", "Soir"]

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

# Anti-abus simple : 5 demandes par IP sur 10 minutes.
RATE_MAX, RATE_WINDOW = 5, 600
_hits: dict[str, deque] = defaultdict(deque)


def cors() -> tuple[str, dict]:
    return PREFIX, {
        "allow_origins": CORS_ORIGINS,
        "allow_origin_regex": CORS_ORIGIN_REGEX or None,
        "allow_credentials": False,
        "allow_methods": ["GET", "POST", "OPTIONS"],
        "allow_headers": ["Content-Type"],
    }


class RdvRequest(BaseModel):
    prenom: str = Field(max_length=60)
    nom: str = Field(default="", max_length=60)
    email: str = Field(max_length=120)
    telephone: str = Field(default="", max_length=30)
    motif: str = Field(max_length=40)
    mode: str = Field(default="Atelier", max_length=20)
    date: str = Field(max_length=10)  # AAAA-MM-JJ
    creneau: str = Field(default="", max_length=20)
    message: str = Field(default="", max_length=1500)
    consent: bool = False
    website: Optional[str] = ""  # piège à robots : doit rester vide


def _limited(ip: str) -> bool:
    now = time.monotonic()
    q = _hits[ip]
    while q and now - q[0] > RATE_WINDOW:
        q.popleft()
    if len(q) >= RATE_MAX:
        return True
    q.append(now)
    return False


def _validate(b: RdvRequest) -> Optional[str]:
    if not b.prenom.strip():
        return "Prénom manquant"
    if not EMAIL_RE.match(b.email.strip()):
        return "Email invalide"
    if b.motif not in MOTIFS:
        return "Motif invalide"
    if b.mode not in MODES:
        return "Mode invalide"
    if b.creneau and b.creneau not in CRENEAUX:
        return "Créneau invalide"
    try:
        d = date.fromisoformat(b.date)
    except ValueError:
        return "Date invalide"
    if d < date.today():
        return "La date est passée"
    if not b.consent:
        return "Consentement requis"
    return None


def _fr_date(iso: str) -> str:
    d = date.fromisoformat(iso)
    jours = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
    return f"{jours[d.weekday()]} {d.strftime('%d/%m/%Y')}"


def _row(label: str, value: str) -> str:
    return (
        '<tr style="border-top:1px solid #e8e8e8;">'
        '<td style="padding:12px 0;width:35%;font-size:11px;font-weight:700;letter-spacing:2px;'
        f'text-transform:uppercase;color:#999;vertical-align:top;">{label}</td>'
        '<td style="padding:12px 0;font-size:14px;font-family:\'Courier New\',monospace;'
        f'line-height:1.6;">{value}</td></tr>'
    )


def _shell(title: str, body: str) -> str:
    return (
        '<div style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;color:#111;">'
        '<div style="background:#0a0a0a;padding:22px 32px;">'
        '<p style="color:#fff;font-size:20px;font-weight:900;font-style:italic;letter-spacing:6px;margin:0;">'
        "M E O L E S</p></div>"
        f'<div style="padding:32px;"><h2 style="margin:0 0 16px;">{title}</h2>{body}</div>'
        '<div style="background:#f6f6f6;padding:14px 32px;font-size:11px;color:#999;">'
        f"MEOLES · {html.escape(RDV_TO)}</div></div>"
    )


def admin_html(d: dict, ref: str) -> str:
    e = {k: html.escape(str(v)) for k, v in d.items()}
    rows = "".join([
        _row("Réf.", f"<code>{ref}</code>"),
        _row("Client", f"{e['prenom']} {e['nom']}"),
        _row("Email", f'<a href="mailto:{e["email"]}">{e["email"]}</a>'),
        _row("Téléphone", e["telephone"] or "—"),
        _row("Motif", e["motif"]),
        _row("Mode", e["mode"]),
        _row("Date souhaitée", html.escape(_fr_date(d["date"]))),
        _row("Créneau", e["creneau"] or "Indifférent"),
        _row("Message", e["message"].replace("\n", "<br>") or "—"),
    ])
    sent = datetime.now().strftime("%d/%m/%Y à %H:%M")
    body = (
        f'<p style="margin:0 0 8px;color:#666;font-size:13px;">Reçue le {sent}. '
        "Répondez directement à ce mail pour confirmer le créneau au client.</p>"
        f'<table style="width:100%;border-collapse:collapse;margin-top:16px;">{rows}</table>'
    )
    return _shell("◆ Nouvelle demande de rendez-vous", body)


def client_html(d: dict, ref: str) -> str:
    e = {k: html.escape(str(v)) for k, v in d.items()}
    rows = "".join([
        _row("Réf.", f"<code>{ref}</code>"),
        _row("Motif", e["motif"]),
        _row("Mode", e["mode"]),
        _row("Date souhaitée", html.escape(_fr_date(d["date"]))),
        _row("Créneau", e["creneau"] or "Indifférent"),
    ])
    body = (
        f"<p>Bonjour {e['prenom']},</p>"
        "<p>Votre demande de rendez-vous est bien reçue. Nous revenons vers vous "
        "rapidement pour confirmer le créneau.</p>"
        f'<table style="width:100%;border-collapse:collapse;margin-top:16px;">{rows}</table>'
        '<p style="margin-top:24px;color:#666;font-size:13px;">Une question ? Répondez simplement à ce mail.</p>'
    )
    return _shell("Demande reçue", body)


def _brevo_send(payload: dict) -> None:
    key = os.getenv("BREVO_API_KEY_MEOLES", "")
    if not key:
        logger.error("MEOLES RDV : BREVO_API_KEY_MEOLES absente, mail non envoyé")
        return
    try:
        r = httpx.post(
            BREVO_URL,
            headers={"accept": "application/json", "content-type": "application/json", "api-key": key},
            json=payload,
            timeout=10,
        )
        r.raise_for_status()
    except Exception:  # noqa: BLE001 — on journalise, le client a déjà sa réponse
        logger.exception("MEOLES RDV : échec d'envoi Brevo")


def send_admin(d: dict, ref: str) -> None:
    _brevo_send({
        "sender": {"name": "MEOLES · Site", "email": SENDER_EMAIL},
        "to": [{"email": RDV_TO, "name": "MEOLES"}],
        "replyTo": {"email": d["email"], "name": f"{d['prenom']} {d['nom']}".strip()},
        "subject": f"◆ RDV — {d['prenom']} {d['nom']} — {d['motif']} — {_fr_date(d['date'])}",
        "htmlContent": admin_html(d, ref),
    })


def send_client(d: dict, ref: str) -> None:
    _brevo_send({
        "sender": {"name": "MEOLES", "email": SENDER_EMAIL},
        "to": [{"email": d["email"], "name": d["prenom"]}],
        "replyTo": {"email": RDV_TO, "name": "MEOLES"},
        "subject": "MEOLES — votre demande de rendez-vous",
        "htmlContent": client_html(d, ref),
    })


@router.get("/ping")
def ping():
    return {"ok": True}


@router.post("/submit")
def submit(body: RdvRequest, request: Request, tasks: BackgroundTasks):
    if body.website:  # robot : on fait semblant d'accepter
        return {"status": "ok", "ref": "OK"}
    ip = (request.headers.get("x-forwarded-for") or (request.client.host if request.client else "")).split(",")[0].strip()
    if _limited(ip):
        return JSONResponse(status_code=429, content={"error": "Trop de demandes, réessayez plus tard"})
    err = _validate(body)
    if err:
        return JSONResponse(status_code=400, content={"error": err})

    d = body.model_dump(exclude={"website", "consent"})
    d = {k: (v.strip() if isinstance(v, str) else v) for k, v in d.items()}
    ref = "RDV-" + uuid.uuid4().hex[:6].upper()
    tasks.add_task(send_admin, d, ref)
    tasks.add_task(send_client, d, ref)
    return {"status": "ok", "ref": ref}
