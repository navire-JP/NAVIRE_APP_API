"""
Emails Pressing Maria (Brevo). N'empêchent jamais une réservation : un échec
d'envoi est journalisé, la demande reste enregistrée et visible dans la console.
"""

from __future__ import annotations

import html as _html
import re

import httpx

from app.pressing_maria import config

BREVO_API_URL = "https://api.brevo.com/v3/smtp/email"
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")


def esc(value) -> str:
    return _html.escape(str(value or ""))


def euros(cents: int | None) -> str:
    if cents is None:
        return "sur devis"
    return f"{cents / 100:.2f} €".replace(".", ",")


def send(to: str, subject: str, html: str, reply_to: str | None = None) -> bool:
    if not config.BREVO_API_KEY or not _EMAIL_RE.match(config.SENDER_EMAIL or ""):
        print(f"[pressing-maria] ⚠️  Email non envoyé ({subject}) : Brevo ou PRESSING_MARIA_SENDER_EMAIL manquant.")
        return False
    payload: dict = {
        "sender": {"email": config.SENDER_EMAIL, "name": config.SENDER_NAME},
        "to": [{"email": to}],
        "subject": subject,
        "htmlContent": html,
    }
    if reply_to and _EMAIL_RE.match(reply_to):
        payload["replyTo"] = {"email": reply_to}
    try:
        r = httpx.post(BREVO_API_URL, json=payload,
                       headers={"api-key": config.BREVO_API_KEY, "Content-Type": "application/json"}, timeout=10.0)
        if r.status_code >= 300:
            print(f"[pressing-maria] ⚠️  Brevo {r.status_code} pour « {subject} »")
            return False
        return True
    except Exception as exc:  # réseau
        print(f"[pressing-maria] ⚠️  Envoi impossible (« {subject} ») : {type(exc).__name__}")
        return False


def _layout(title: str, body: str) -> str:
    return f"""<!doctype html><html><body style="margin:0;background:#f4f3f0;font-family:Helvetica,Arial,sans-serif;color:#111">
<table width="100%" cellpadding="0" cellspacing="0"><tr><td align="center" style="padding:32px 16px">
<table width="560" cellpadding="0" cellspacing="0" style="background:#fff;border:1px solid #111;max-width:560px">
<tr><td style="padding:28px 32px;border-bottom:1px solid #111;font-size:13px;letter-spacing:.2em;text-transform:uppercase">Pressing Maria</td></tr>
<tr><td style="padding:32px"><h1 style="margin:0 0 16px;font-size:24px;font-weight:600">{esc(title)}</h1>{body}</td></tr>
</table></td></tr></table></body></html>"""


def _recap(appt) -> str:
    rows = "".join(
        f"<tr><td style='padding:4px 0'>{esc(i.get('qty', 1))} × {esc(i.get('name'))}</td>"
        f"<td align='right'>{'sur devis' if i.get('on_quote') else euros((i.get('unit_price_cents') or 0) * int(i.get('qty') or 1))}</td></tr>"
        for i in (appt.items or [])
    )
    kind = "Collecte à domicile" if appt.kind == "collecte" else "Dépôt en boutique"
    return (
        f"<p style='margin:0 0 6px'><b>{kind}</b> — {appt.day.strftime('%d/%m/%Y')} à {esc(appt.time)}</p>"
        f"<p style='margin:0 0 16px;color:#555'>Référence {esc(appt.ref)}</p>"
        f"<table width='100%' style='font-size:14px;border-top:1px solid #ddd;padding-top:8px'>{rows}"
        f"<tr><td style='padding-top:8px;border-top:1px solid #ddd'><b>Estimation</b></td>"
        f"<td align='right' style='padding-top:8px;border-top:1px solid #ddd'><b>{euros(appt.estimated_cents)}</b></td></tr></table>"
    )


def manage_url(appt) -> str:
    return f"{config.FRONTEND_URL}/rendez-vous?ref={appt.ref}&t={appt.token}"


STATUS_MAIL = {
    "en_attente": ("Demande de rendez-vous reçue", "Maria confirme votre rendez-vous très vite : vous recevrez un email."),
    "confirme": ("Rendez-vous confirmé", "Votre rendez-vous est confirmé. À bientôt au pressing !"),
    "refuse": ("Rendez-vous non disponible", "Ce créneau ne peut malheureusement pas être assuré. Choisissez-en un autre en ligne."),
    "pret": ("Vos vêtements sont prêts", "Vos vêtements sont prêts : vous pouvez passer les récupérer aux heures d'ouverture."),
    "annule": ("Rendez-vous annulé", "Votre rendez-vous est annulé."),
}


def appointment_status(appt) -> bool:
    title, intro = STATUS_MAIL.get(appt.status, (None, None))
    if not title:
        return False
    extra = f"<p style='padding:12px 16px;background:#f4f3f0'>{esc(appt.message_client)}</p>" if appt.message_client else ""
    total = f"<p>Montant : <b>{euros(appt.final_cents)}</b></p>" if appt.status == "pret" and appt.final_cents else ""
    body = (
        f"<p>Bonjour {esc(appt.customer_name)},</p><p>{esc(intro)}</p>{extra}{total}{_recap(appt)}"
        f"<p style='margin-top:24px'><a href='{esc(manage_url(appt))}' style='display:inline-block;background:#111;color:#fff;"
        f"padding:12px 20px;text-decoration:none'>Suivre mon rendez-vous</a></p>"
    )
    return send(appt.customer_email, f"{title} — Pressing Maria", _layout(title, body))


def notify_shop_appointment(appt) -> None:
    body = (
        f"<p><b>{esc(appt.customer_name)}</b> — {esc(appt.customer_phone)} — {esc(appt.customer_email)}</p>"
        + (f"<p>Adresse de collecte : {esc(appt.address)}</p>" if appt.address else "")
        + (f"<p>Note : {esc(appt.notes)}</p>" if appt.notes else "")
        + _recap(appt)
        + "<p style='margin-top:20px'>À confirmer dans la console admin du site.</p>"
    )
    for to in config.NOTIFY_EMAILS:
        send(to, f"Nouveau rendez-vous {appt.ref} — {appt.day.strftime('%d/%m')} {appt.time}",
             _layout("Nouveau rendez-vous", body), reply_to=appt.customer_email)


def quote_received(quote) -> None:
    body = (f"<p>Bonjour {esc(quote.customer_name)},</p><p>Votre demande de prix est bien reçue "
            f"(référence {esc(quote.ref)}). Maria vous répond par email sous 24 h ouvrées.</p>"
            f"<p style='padding:12px 16px;background:#f4f3f0'>{esc(quote.description)}</p>")
    send(quote.customer_email, "Demande de prix reçue — Pressing Maria", _layout("Demande reçue", body))
    for to in config.NOTIFY_EMAILS:
        send(to, f"Demande de prix {quote.ref} — {quote.category or 'divers'}",
             _layout("Nouvelle demande de prix",
                     f"<p><b>{esc(quote.customer_name)}</b> — {esc(quote.customer_phone)} — {esc(quote.customer_email)}</p>"
                     f"<p>{esc(quote.description)}</p>"), reply_to=quote.customer_email)


def quote_reply(quote) -> bool:
    price = f"<p style='font-size:20px'>Prix proposé : <b>{euros(quote.price_cents)}</b></p>" if quote.price_cents else ""
    body = (f"<p>Bonjour {esc(quote.customer_name)},</p><p>Voici la réponse à votre demande {esc(quote.ref)} :</p>"
            f"{price}<p style='padding:12px 16px;background:#f4f3f0;white-space:pre-line'>{esc(quote.reply)}</p>"
            f"<p><a href='{esc(config.FRONTEND_URL)}/rendez-vous' style='display:inline-block;background:#111;color:#fff;"
            f"padding:12px 20px;text-decoration:none'>Prendre rendez-vous</a></p>")
    return send(quote.customer_email, "Votre devis — Pressing Maria", _layout("Votre devis", body))
