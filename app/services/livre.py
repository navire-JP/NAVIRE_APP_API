"""
app/services/livre.py
=====================
Livre de recettes (micro-entreprise), tenu automatiquement depuis Stripe.

Une seule source : la table `gestion_livre`. La vue de la console, l'export
Excel (.xlsx) et la feuille Google Sheet sont tous construits par `livre()`,
puis par `table()` pour les deux exports : mêmes lignes, mêmes colonnes, même
numérotation.

  sync_livre(db)        Recopie les encaissements Stripe (paiements,
                        remboursements, litiges) : client, nature, n° de
                        facture, mode de règlement, montant, frais, net
  livre(db, year, month) Lignes de l'année (numérotées dans l'ordre des dates),
                        totaux et récapitulatif par mois
  table(data)           Mêmes lignes en cellules (euros, dates) pour les exports
  xlsx(data)            Fichier Excel : feuille « Recettes » + « Récap »
  apps_script(...)      Script Google Apps Script à coller dans la feuille

Le livre de recettes d'un micro-entrepreneur liste, dans l'ordre
chronologique, chaque encaissement : date, client, nature de la prestation,
montant, mode de règlement et référence de la facture. Les montants sont
bruts (frais Stripe à part) ; un remboursement est une ligne négative.
"""

from __future__ import annotations

import hmac
import io
import re
import secrets
import threading
import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import PUBLIC_API_URL, STRIPE_SECRET_KEY
from app.db.gestion_models import GestionLivre
from app.services import gestion as g

PARIS = g.PARIS

# Les colonnes, dans l'ordre, pour la console et les exports.
# type : int | date | text | eur
COLUMNS: list[tuple[str, str, str]] = [
    ("n", "N°", "int"),
    ("date", "Date d'encaissement", "date"),
    ("client", "Client", "text"),
    ("email", "Email", "text"),
    ("nature", "Nature", "text"),
    ("reference", "Référence", "text"),
    ("mode", "Mode de règlement", "text"),
    ("montant", "Montant (€)", "eur"),
    ("frais", "Frais Stripe (€)", "eur"),
    ("net", "Net (€)", "eur"),
    ("type", "Type", "text"),
    ("origine", "Origine", "text"),
    ("note", "Note", "text"),
]

RECAP_COLUMNS: list[tuple[str, str, str]] = [
    ("mois", "Mois", "text"),
    ("encaisse", "Encaissé (€)", "eur"),
    ("rembourse", "Remboursé (€)", "eur"),
    ("total", "Total (€)", "eur"),
    ("frais", "Frais Stripe (€)", "eur"),
    ("net", "Net (€)", "eur"),
    ("nb", "Opérations", "int"),
]

KINDS = {
    "paiement": "Paiement",
    "remboursement": "Remboursement",
    "litige": "Litige",
    "litige_annule": "Litige annulé",
}

CATEGORY_KIND = {
    "charge": "paiement",
    "refund": "remboursement",
    "partial_capture_reversal": "remboursement",
    "dispute": "litige",
    "dispute_reversal": "litige_annule",
}

# Colonnes affichées en chips dans la feuille Google : valeurs connues
# d'avance (le script ajoute celles vues dans les lignes).
CHIPS: dict[str, list[str]] = {
    "Type": list(KINDS.values()),
    "Origine": ["Stripe", "Saisie"],
}

MOIS = ["Janvier", "Février", "Mars", "Avril", "Mai", "Juin", "Juillet",
        "Août", "Septembre", "Octobre", "Novembre", "Décembre"]

# Une synchro est relancée à la lecture si la dernière date de plus de 15 min.
SYNC_TTL = 15 * 60
# Les mouvements des 3 derniers jours déjà vus sont relus (remboursements
# rattachés, fiches clients complétées entre-temps).
SYNC_OVERLAP = 3 * 86400

_sync_lock = threading.Lock()


# ════════════════════════════════════════════════════════════
# Stripe → table
# ════════════════════════════════════════════════════════════

def _get(obj: Any, *path: str) -> Any:
    """obj["a"]["b"]… sans erreur si une clé manque (objets Stripe ou dicts)."""
    for k in path:
        if obj is None or isinstance(obj, str):
            return None
        try:
            obj = obj.get(k) if hasattr(obj, "get") else obj[k]
        except (KeyError, AttributeError, TypeError):
            return None
    return obj


def _id(obj: Any) -> str:
    if obj is None:
        return ""
    if isinstance(obj, str):
        return obj
    return _get(obj, "id") or ""


_QTY = re.compile(r"^\s*\d+\s*[×x]\s*")
_AT = re.compile(r"\s*\((at|à)\s[^)]*\)\s*$")


def clean_line(desc: str | None) -> str:
    """« 1 × NAVIRE Membre (at €9.90 / month) » → « NAVIRE Membre »."""
    s = _AT.sub("", _QTY.sub("", desc or "")).strip()
    return s


def _natures(lines: list[str]) -> str:
    out: list[str] = []
    for d in lines:
        d = clean_line(d)
        if d and d not in out:
            out.append(d)
    return " + ".join(out)[:300]


def payment_mode(charge: Any) -> str:
    pm = _get(charge, "payment_method_details") or {}
    t = _get(pm, "type") or ""
    if t == "card":
        brand = (_get(pm, "card", "brand") or "").replace("_", " ").title()
        last4 = _get(pm, "card", "last4") or ""
        wallet = _get(pm, "card", "wallet", "type")
        label = f"Carte {brand}".strip()
        if last4:
            label += f" •••• {last4}"
        if wallet:
            label += f" ({str(wallet).replace('_', ' ').title()})"
        return label
    return {
        "sepa_debit": "Prélèvement SEPA",
        "link": "Link",
        "paypal": "PayPal",
        "bancontact": "Bancontact",
        "customer_balance": "Virement bancaire",
        "sofort": "Sofort",
        "ideal": "iDEAL",
        "klarna": "Klarna",
        "revolut_pay": "Revolut Pay",
    }.get(t, t.replace("_", " ").capitalize() if t else "Stripe")


def _invoice_info(inv: Any) -> dict:
    lines = [_get(li, "description") or "" for li in (_get(inv, "lines", "data") or [])]
    return {
        "reference": _get(inv, "number") or "",
        "nature": _natures(lines),
        "client": _get(inv, "customer_name") or "",
        "email": _get(inv, "customer_email") or "",
    }


def _invoice_keys(inv: Any) -> list[str]:
    """Clés qui relient une facture à son paiement, selon la version d'API."""
    keys = [_id(_get(inv, "charge")), _id(_get(inv, "payment_intent"))]
    for p in _get(inv, "payments", "data") or []:
        keys.append(_id(_get(p, "payment", "payment_intent")))
        keys.append(_id(_get(p, "payment", "charge")))
    return [k for k in keys if k]


def _charge_info(stripe, charge: Any, invoices: dict, sessions: dict) -> dict:
    """Client, nature, référence et mode d'un paiement Stripe."""
    cid, pi = _id(charge), _id(_get(charge, "payment_intent"))
    inv = invoices.get(cid) or invoices.get(pi)
    inv_id = _id(_get(charge, "invoice"))
    if not inv and inv_id:
        try:
            inv = _invoice_info(stripe.Invoice.retrieve(inv_id, api_key=STRIPE_SECRET_KEY))
            invoices[cid] = inv
        except Exception:
            inv = None
    inv = inv or {}
    ses = sessions.get(pi) or {}
    bd = _get(charge, "billing_details") or {}
    meta = _get(charge, "metadata") or {}

    nature = inv.get("nature") or ses.get("nature") or (_get(charge, "description") or "").strip()
    if not nature and _get(meta, "matiere_keys"):
        nature = "Cours particuliers"
    return {
        "client": (inv.get("client") or ses.get("client") or _get(bd, "name") or "").strip()[:200],
        "email": (inv.get("email") or ses.get("email") or _get(bd, "email")
                  or _get(charge, "receipt_email") or "").strip()[:200],
        "nature": (nature or "Paiement Stripe")[:300],
        "reference": (inv.get("reference") or _get(charge, "receipt_number") or cid)[:120],
        "mode": payment_mode(charge)[:80],
    }


def _sync_start(db: Session, full: bool) -> int:
    st = g.get_setting(db, "livre_sync", {})
    last = st.get("last_ts")
    if last and not full:
        return int(last) - SYNC_OVERLAP
    y = datetime.now(PARIS).year
    return int(datetime(y - 1, 1, 1, tzinfo=PARIS).timestamp())


def sync_livre(db: Session, full: bool = False) -> dict:
    """Recopie les encaissements Stripe dans `gestion_livre`. Renvoie un résumé."""
    if not STRIPE_SECRET_KEY:
        return {"configured": False, "added": 0, "updated": 0}
    if not _sync_lock.acquire(blocking=False):
        return {"configured": True, "running": True, "added": 0, "updated": 0}
    try:
        return _sync(db, full)
    except Exception as e:
        db.rollback()
        st = g.get_setting(db, "livre_sync", {})
        st.update({"error": str(e)[:300], "tried_at": datetime.now(timezone.utc).isoformat()})
        g.set_setting(db, "livre_sync", st)
        raise
    finally:
        _sync_lock.release()


def _sync(db: Session, full: bool) -> dict:
    stripe = g._stripe_mod()
    since = _sync_start(db, full)
    key = STRIPE_SECRET_KEY

    bts = []
    for bt in stripe.BalanceTransaction.list(
        created={"gte": since}, limit=100, expand=["data.source"], api_key=key
    ).auto_paging_iter():
        cat = _get(bt, "reporting_category") or _get(bt, "type")
        if cat in CATEGORY_KIND and _get(bt, "currency") == "eur":
            bts.append(bt)
        if len(bts) >= 20000:
            break

    # Factures et sessions Checkout de la période (et un peu avant : une
    # facture peut être payée plusieurs jours après sa création).
    lookback = since - 40 * 86400
    invoices: dict[str, dict] = {}
    sessions: dict[str, dict] = {}
    if bts:
        try:
            for inv in stripe.Invoice.list(
                created={"gte": lookback}, status="paid", limit=100, api_key=key
            ).auto_paging_iter():
                info = _invoice_info(inv)
                for k in _invoice_keys(inv):
                    invoices[k] = info
        except Exception:
            pass
        try:
            for s in stripe.checkout.Session.list(
                created={"gte": lookback}, status="complete", limit=100,
                expand=["data.line_items"], api_key=key,
            ).auto_paging_iter():
                pi = _id(_get(s, "payment_intent"))
                if not pi:
                    continue
                lines = [_get(li, "description") or "" for li in (_get(s, "line_items", "data") or [])]
                sessions[pi] = {
                    "nature": _natures(lines),
                    "client": _get(s, "customer_details", "name") or "",
                    "email": _get(s, "customer_details", "email") or "",
                }
        except Exception:
            pass

    charges: dict[str, dict] = {}   # charge_id → infos (paiements vus ou relus)
    added = updated = 0
    max_ts = since

    def info_for_charge(charge_ref: Any) -> tuple[str, dict]:
        cid = _id(charge_ref)
        if not cid:
            return "", {}
        if cid in charges:
            return cid, charges[cid]
        row = db.execute(
            select(GestionLivre).where(GestionLivre.charge_id == cid, GestionLivre.kind == "paiement")
        ).scalars().first()
        if row:
            info = {k: getattr(row, k) for k in ("client", "email", "nature", "reference", "mode")}
        else:
            ch = charge_ref if not isinstance(charge_ref, str) else stripe.Charge.retrieve(cid, api_key=key)
            info = _charge_info(stripe, ch, invoices, sessions)
        charges[cid] = info
        return cid, info

    # Paiements d'abord : les remboursements du même lot les retrouvent.
    order = {"paiement": 0}
    bts.sort(key=lambda b: (order.get(CATEGORY_KIND[_get(b, "reporting_category") or _get(b, "type")], 1),
                            int(_get(b, "created") or 0)))

    for bt in bts:
        cat = _get(bt, "reporting_category") or _get(bt, "type")
        kind = CATEGORY_KIND[cat]
        src = _get(bt, "source")
        if kind == "paiement":
            obj = src
            if isinstance(src, str) and src.startswith(("ch_", "py_")):
                obj = stripe.Charge.retrieve(src, api_key=key)
            cid, info = info_for_charge(obj)
        else:
            # Remboursement ou litige : on remonte au paiement d'origine.
            if isinstance(src, str):
                if src.startswith(("re_", "pyr_")):
                    src = stripe.Refund.retrieve(src, api_key=key)
                elif src.startswith("dp_") or src.startswith("du_"):
                    src = stripe.Dispute.retrieve(src, api_key=key)
            cid, info = info_for_charge(_get(src, "charge"))

        created = int(_get(bt, "created") or 0)
        max_ts = max(max_ts, created)
        values = {
            "ts": datetime.fromtimestamp(created, tz=timezone.utc),
            "kind": kind,
            "client": info.get("client", ""),
            "email": info.get("email", ""),
            "nature": info.get("nature", ""),
            "reference": info.get("reference", ""),
            "mode": info.get("mode", ""),
            "amount": int(_get(bt, "amount") or 0),
            "fee": int(_get(bt, "fee") or 0),
            "net": int(_get(bt, "net") or 0),
            "currency": "eur",
            "source": "stripe",
            "charge_id": cid,
        }
        row = db.get(GestionLivre, _id(bt))
        if row:
            changed = False
            for k, v in values.items():
                cur = getattr(row, k)
                if k == "ts" and cur is not None and cur.tzinfo is None:
                    cur = cur.replace(tzinfo=timezone.utc)
                if cur != v:
                    setattr(row, k, v)
                    changed = True
            updated += int(changed)
        else:
            db.add(GestionLivre(id=_id(bt), **values))
            added += 1

    now = datetime.now(timezone.utc).isoformat()
    st = g.get_setting(db, "livre_sync", {})
    st.update({"last_ts": max(int(st.get("last_ts") or 0), max_ts), "synced_at": now,
               "error": None, "tried_at": now})
    db.commit()
    g.set_setting(db, "livre_sync", st)
    return {"configured": True, "added": added, "updated": updated, "seen": len(bts), "synced_at": now}


def ensure_synced(db: Session) -> str | None:
    """Synchro incrémentale si la dernière a plus de 15 min. Renvoie l'erreur éventuelle."""
    if not STRIPE_SECRET_KEY:
        return None
    st = g.get_setting(db, "livre_sync", {})
    tried = st.get("tried_at")
    if tried:
        try:
            age = (datetime.now(timezone.utc) - datetime.fromisoformat(tried)).total_seconds()
            if age < SYNC_TTL:
                return st.get("error")
        except ValueError:
            pass
    try:
        sync_livre(db)
        return None
    except Exception as e:
        return str(e)[:300]


# ════════════════════════════════════════════════════════════
# Lecture : une seule vue pour la console et les exports
# ════════════════════════════════════════════════════════════

def _year_bounds(year: int) -> tuple[datetime, datetime]:
    a = datetime(year, 1, 1, tzinfo=PARIS).astimezone(timezone.utc)
    b = datetime(year + 1, 1, 1, tzinfo=PARIS).astimezone(timezone.utc)
    return a, b


def _aware(ts: datetime) -> datetime:
    return ts if ts.tzinfo else ts.replace(tzinfo=timezone.utc)


def _row(r: GestionLivre, n: int) -> dict:
    local = _aware(r.ts).astimezone(PARIS)
    stripe_url = ""
    if r.source == "stripe" and r.charge_id:
        stripe_url = f"https://dashboard.stripe.com/payments/{r.charge_id}"
    return {
        "id": r.id,
        "n": n,
        "date": local.date().isoformat(),
        "heure": local.strftime("%H:%M"),
        "client": r.client or "",
        "email": r.email or "",
        "nature": r.nature or "",
        "reference": r.reference or "",
        "mode": r.mode or "",
        "montant": int(r.amount or 0),
        "frais": int(r.fee or 0),
        "net": int(r.net or 0),
        "type": KINDS.get(r.kind, r.kind),
        "kind": r.kind,
        "origine": "Stripe" if r.source == "stripe" else "Saisie",
        "note": r.note or "",
        "manual": r.source != "stripe",
        "stripe_url": stripe_url,
    }


def _totals(rows: list[dict]) -> dict:
    enc = sum(r["montant"] for r in rows if r["montant"] > 0)
    remb = -sum(r["montant"] for r in rows if r["montant"] < 0)
    return {
        "encaisse": enc,
        "rembourse": remb,
        "total": enc - remb,
        "frais": sum(r["frais"] for r in rows),
        "net": sum(r["net"] for r in rows),
        "nb": len(rows),
    }


def livre(db: Session, year: int | None = None, month: int | None = None, sync: bool = True) -> dict:
    """Le livre de l'année `year` (mois `month` seulement si donné)."""
    sync_error = ensure_synced(db) if sync else None
    year = int(year or datetime.now(PARIS).year)
    a, b = _year_bounds(year)
    items = db.execute(
        select(GestionLivre).where(GestionLivre.ts >= a, GestionLivre.ts < b)
        .order_by(GestionLivre.ts, GestionLivre.id)
    ).scalars().all()
    # Numérotation sur l'année entière : le n° d'une ligne ne change pas
    # quand on filtre un mois.
    all_rows = [_row(r, i + 1) for i, r in enumerate(items)]

    recap = []
    for m in range(1, 13):
        part = [r for r in all_rows if int(r["date"][5:7]) == m]
        recap.append({"mois": f"{MOIS[m - 1]} {year}", "month": m, **_totals(part)})

    rows = [r for r in all_rows if not month or int(r["date"][5:7]) == month]
    st = g.get_setting(db, "livre_sync", {})
    first = db.execute(select(GestionLivre.ts).order_by(GestionLivre.ts).limit(1)).scalar()
    return {
        "year": year,
        "month": month,
        "columns": [{"key": k, "label": lbl, "type": t} for k, lbl, t in COLUMNS],
        "rows": rows,
        "totals": _totals(rows),
        "totals_year": _totals(all_rows),
        "recap": recap,
        "recap_columns": [{"key": k, "label": lbl, "type": t} for k, lbl, t in RECAP_COLUMNS],
        "years": _years(first, year),
        "sync": {
            "configured": bool(STRIPE_SECRET_KEY),
            "synced_at": st.get("synced_at"),
            "error": sync_error or st.get("error"),
        },
    }


def _years(first: datetime | None, year: int) -> list[int]:
    now = datetime.now(PARIS).year
    start = _aware(first).astimezone(PARIS).year if first else now
    return list(range(min(start, year), max(now, year) + 1))


def _cell(v: Any, t: str) -> Any:
    if t == "eur":
        return round(int(v or 0) / 100, 2)
    return v


def table(data: dict) -> dict:
    """Les lignes de `livre()` en cellules : euros (nombres) et dates ISO."""
    return {
        "year": data["year"],
        "month": data["month"],
        "columns": [lbl for _, lbl, _ in COLUMNS],
        "types": [t for _, _, t in COLUMNS],
        "rows": [[_cell(r[k], t) for k, _, t in COLUMNS] for r in data["rows"]],
        "totals": {k: _cell(v, "int" if k == "nb" else "eur") for k, v in data["totals"].items()},
        "recap_columns": [lbl for _, lbl, _ in RECAP_COLUMNS],
        "recap_types": [t for _, _, t in RECAP_COLUMNS],
        "recap": [[_cell(r[k], t) for k, _, t in RECAP_COLUMNS] for r in data["recap"]],
        "chips": {k: list(v) for k, v in CHIPS.items()},
        "synced_at": data["sync"]["synced_at"],
    }


# ════════════════════════════════════════════════════════════
# Excel
# ════════════════════════════════════════════════════════════

EUR_FMT = '#,##0.00 "€";-#,##0.00 "€"'


def xlsx(data: dict) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    t = table(data)
    wb = Workbook()
    ws = wb.active
    suffix = f" {MOIS[data['month'] - 1]}" if data.get("month") else ""
    ws.title = f"Recettes {data['year']}"[:31]

    head_font = Font(bold=True, color="FFFFFF")
    head_fill = PatternFill("solid", fgColor="1A1A2E")
    ws.append(t["columns"])
    for c in ws[1]:
        c.font, c.fill = head_font, head_fill
        c.alignment = Alignment(vertical="center")

    for row in t["rows"]:
        out = []
        for v, typ in zip(row, t["types"]):
            out.append(date.fromisoformat(v) if typ == "date" and v else v)
        ws.append(out)

    n = len(t["rows"])
    total_row = n + 2
    if n:
        ws.cell(total_row, 1, "Total" + suffix).font = Font(bold=True)
        for i, typ in enumerate(t["types"], start=1):
            if typ == "eur":
                col = get_column_letter(i)
                c = ws.cell(total_row, i, f"=SUM({col}2:{col}{n + 1})")
                c.font = Font(bold=True)

    widths = {"int": 6, "date": 13, "eur": 14}
    text_widths = {"Client": 24, "Email": 28, "Nature": 40, "Référence": 18,
                   "Mode de règlement": 24, "Type": 15, "Origine": 9, "Note": 30}
    for i, (lbl, typ) in enumerate(zip(t["columns"], t["types"]), start=1):
        col = get_column_letter(i)
        ws.column_dimensions[col].width = widths.get(typ) or text_widths.get(lbl, 18)
        for r in range(2, max(total_row, 2) + 1):
            if typ == "eur":
                ws[f"{col}{r}"].number_format = EUR_FMT
            elif typ == "date":
                ws[f"{col}{r}"].number_format = "DD/MM/YYYY"
    ws.freeze_panes = "A2"
    if n:
        ws.auto_filter.ref = f"A1:{get_column_letter(len(t['columns']))}{n + 1}"

    rc = wb.create_sheet(f"Récap {data['year']}"[:31])
    rc.append(t["recap_columns"])
    for c in rc[1]:
        c.font, c.fill = head_font, head_fill
    for row in t["recap"]:
        rc.append(row)
    rc.append([])
    tot = rc.max_row + 1
    rc.cell(tot, 1, f"Total {data['year']}").font = Font(bold=True)
    for i, typ in enumerate(t["recap_types"], start=1):
        if i > 1:
            col = get_column_letter(i)
            c = rc.cell(tot, i, f"=SUM({col}2:{col}13)")
            c.font = Font(bold=True)
    for i, typ in enumerate(t["recap_types"], start=1):
        col = get_column_letter(i)
        rc.column_dimensions[col].width = 18 if i == 1 else 16
        if typ == "eur":
            for r in range(2, tot + 1):
                rc[f"{col}{r}"].number_format = EUR_FMT
    rc.freeze_panes = "A2"

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def xlsx_filename(data: dict) -> str:
    m = f"_{data['month']:02d}" if data.get("month") else ""
    return f"NAVIRE_livre_recettes_{data['year']}{m}.xlsx"


# ════════════════════════════════════════════════════════════
# Lignes saisies à la main (virement, espèces, chèque…)
# ════════════════════════════════════════════════════════════

MANUAL_FIELDS = ("client", "email", "nature", "reference", "mode", "note")


def add_manual(db: Session, *, day: date, amount: int, **fields: str) -> dict:
    ts = datetime(day.year, day.month, day.day, 12, 0, tzinfo=PARIS).astimezone(timezone.utc)
    row = GestionLivre(
        id=f"man_{uuid.uuid4().hex[:20]}",
        ts=ts,
        kind="paiement" if amount >= 0 else "remboursement",
        amount=int(amount), fee=0, net=int(amount),
        source="manuel",
        **{k: (fields.get(k) or "").strip() for k in MANUAL_FIELDS},
    )
    db.add(row)
    db.commit()
    return {"id": row.id}


def update_row(db: Session, row_id: str, patch: dict) -> dict:
    """Note pour toutes les lignes ; tous les champs pour une ligne saisie."""
    row = db.get(GestionLivre, row_id)
    if not row:
        raise KeyError(row_id)
    if row.source == "stripe" and set(patch) - {"note"}:
        raise PermissionError("Seule la note d'une ligne Stripe se modifie : le reste vient de Stripe.")
    for k in MANUAL_FIELDS:
        if k in patch and patch[k] is not None:
            setattr(row, k, str(patch[k]).strip())
    if patch.get("day"):
        d = patch["day"]
        row.ts = datetime(d.year, d.month, d.day, 12, 0, tzinfo=PARIS).astimezone(timezone.utc)
    if patch.get("amount") is not None:
        row.amount = row.net = int(patch["amount"])
        row.kind = "paiement" if row.amount >= 0 else "remboursement"
    db.commit()
    return {"id": row.id}


def delete_manual(db: Session, row_id: str) -> None:
    row = db.get(GestionLivre, row_id)
    if not row:
        raise KeyError(row_id)
    if row.source == "stripe":
        raise PermissionError("Une ligne Stripe ne se supprime pas : rembourser dans Stripe.")
    db.delete(row)
    db.commit()


# ════════════════════════════════════════════════════════════
# Google Sheet (Apps Script qui lit /gestion/livre/sheet)
# ════════════════════════════════════════════════════════════

def sheet_token(db: Session, regenerate: bool = False) -> str:
    st = g.get_setting(db, "livre_sheet", {})
    if regenerate or not st.get("token"):
        st["token"] = secrets.token_urlsafe(32)
        st["created_at"] = datetime.now(timezone.utc).isoformat()
        g.set_setting(db, "livre_sheet", st)
    return st["token"]


def check_token(db: Session, token: str | None) -> bool:
    st = g.get_setting(db, "livre_sheet", {})
    good = st.get("token") or ""
    return bool(good and token) and hmac.compare_digest(good, token)


def mark_sheet_read(db: Session) -> None:
    st = g.get_setting(db, "livre_sheet", {})
    st["last_read_at"] = datetime.now(timezone.utc).isoformat()
    g.set_setting(db, "livre_sheet", st)


def sheet_url() -> str:
    return PUBLIC_API_URL.rstrip("/") + "/gestion/livre/sheet"


def apps_script(token: str) -> str:
    return APPS_SCRIPT.replace("__URL__", sheet_url()).replace("__TOKEN__", token)


APPS_SCRIPT = r"""/**
 * NAVIRE — Livre de recettes (copie automatique depuis la console)
 *
 * Installation : Extensions > Apps Script, coller ce code, enregistrer,
 * puis recharger la feuille et cliquer NAVIRE > Activer la synchro auto.
 * Les onglets « Recettes AAAA » et « Récap AAAA » sont réécrits à chaque
 * synchro : ce sont exactement les lignes de la console et de l'export Excel.
 * Les notes se modifient dans la console.
 * Chips (Type, Origine) : style et couleurs à régler une fois dans
 * l'onglet « Chips », recopiés ensuite à chaque synchro.
 */
const NAVIRE_URL = "__URL__";
const NAVIRE_TOKEN = "__TOKEN__"; // secret : ne pas partager la feuille en édition

const ONGLET_CHIPS = "Chips";
const NOIR = "#1a1a2e";
const FILET = "#e5e5e5";
const EUR = '#,##0.00 "€";[Red]-#,##0.00 "€";"–"';
const ENTIER = '0;-0;"–"';

function onOpen() {
  SpreadsheetApp.getUi()
    .createMenu("NAVIRE")
    .addItem("Synchroniser maintenant", "synchroniser")
    .addItem("Activer la synchro auto (toutes les heures)", "activerSynchro")
    .addItem("Arrêter la synchro auto", "arreterSynchro")
    .addToUi();
}

function activerSynchro() {
  arreterSynchro();
  ScriptApp.newTrigger("synchroniser").timeBased().everyHours(1).create();
  synchroniser();
}

function arreterSynchro() {
  ScriptApp.getProjectTriggers()
    .filter(function (t) { return t.getHandlerFunction() === "synchroniser"; })
    .forEach(function (t) { ScriptApp.deleteTrigger(t); });
}

function synchroniser() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const an = new Date().getFullYear();
  // L'année passée reste à jour en janvier (remboursements tardifs).
  [an - 1, an].forEach(function (y) { ecrireAnnee(ss, y); });
}

function lire(y) {
  const r = UrlFetchApp.fetch(NAVIRE_URL + "?year=" + y, {
    headers: { "X-Navire-Token": NAVIRE_TOKEN },
    muteHttpExceptions: true,
  });
  if (r.getResponseCode() !== 200) {
    throw new Error("NAVIRE " + r.getResponseCode() + " : " + r.getContentText().slice(0, 200));
  }
  return JSON.parse(r.getContentText());
}

function versCellule(v, type) {
  if (type === "date" && v) {
    const p = String(v).split("-");
    return new Date(Number(p[0]), Number(p[1]) - 1, Number(p[2]));
  }
  return v === null || v === undefined ? "" : v;
}

// Remet un onglet à blanc : valeurs, formats, listes, mises en forme.
function vider(sh) {
  sh.clear();
  sh.clearConditionalFormatRules();
  sh.getBandings().forEach(function (b) { b.remove(); });
  sh.getRange(1, 1, sh.getMaxRows(), sh.getMaxColumns()).clearDataValidations();
}

function remplir(sh, titres, types, lignes, totalLabel, sommes, chips) {
  vider(sh);
  const nc = titres.length;
  const n = lignes.length;
  const data = [titres].concat(lignes.map(function (l) {
    return l.map(function (v, i) { return versCellule(v, types[i]); });
  }));
  sh.getRange(1, 1, data.length, nc).setValues(data);
  sh.setHiddenGridlines(true);

  // En-tête
  sh.getRange(1, 1, 1, nc)
    .setFontWeight("bold").setFontColor("#ffffff").setBackground(NOIR)
    .setVerticalAlignment("middle");
  sh.setRowHeight(1, 30);
  sh.setFrozenRows(1);

  // Lignes : filets horizontaux seulement
  if (n) {
    sh.getRange(2, 1, n, nc)
      .setVerticalAlignment("middle")
      .setBorder(null, null, true, null, null, true, FILET, SpreadsheetApp.BorderStyle.SOLID);
    sh.setRowHeights(2, n, 26);
  }

  types.forEach(function (t, i) {
    const col = sh.getRange(2, i + 1, Math.max(n + 2, 1), 1);
    if (t === "eur") col.setNumberFormat(EUR).setHorizontalAlignment("right");
    if (t === "int") col.setNumberFormat(ENTIER).setHorizontalAlignment("center");
    if (t === "date") col.setNumberFormat("dd/mm/yyyy").setHorizontalAlignment("center");
  });

  // Chips (copiées depuis l'onglet « Chips » : style et couleurs compris)
  const enChips = [];
  Object.keys(chips || {}).forEach(function (nom) {
    const i = titres.indexOf(nom);
    if (i < 0 || !n) return;
    chips[nom].copyTo(sh.getRange(2, i + 1, n, 1),
      SpreadsheetApp.CopyPasteType.PASTE_DATA_VALIDATION, false);
    enChips.push(i + 1);
  });

  // Total
  if (n && totalLabel) {
    const r = n + 3;
    sh.getRange(r, 1, 1, nc)
      .setFontWeight("bold")
      .setBorder(true, null, null, null, null, null, NOIR, SpreadsheetApp.BorderStyle.SOLID_MEDIUM);
    sh.getRange(r, 1).setValue(totalLabel);
    types.forEach(function (t, i) {
      if (i > 0 && sommes.indexOf(t) >= 0) {
        const a1 = sh.getRange(2, i + 1, n, 1).getA1Notation();
        sh.getRange(r, i + 1).setFormula("=SUM(" + a1 + ")");
      }
    });
    sh.setRowHeight(r, 30);
  }

  // Largeurs : ajustées au contenu, avec de l'air (plus pour les chips)
  sh.autoResizeColumns(1, nc);
  for (let c = 1; c <= nc; c++) {
    const marge = enChips.indexOf(c) >= 0 ? 40 : 20;
    sh.setColumnWidth(c, Math.min(sh.getColumnWidth(c) + marge, 360));
  }
}

// Onglet « Chips » : une liste déroulante modèle par colonne, créée par le
// script ; son style (Chip) et ses couleurs se règlent une fois à la main.
// Renvoie { "Type": Range, … } : les cellules modèles à recopier.
function modelesChips(ss, d) {
  const chips = d.chips || {};
  const noms = Object.keys(chips);
  if (!noms.length) return {};
  let sh = ss.getSheetByName(ONGLET_CHIPS);
  if (!sh) {
    sh = ss.insertSheet(ONGLET_CHIPS, ss.getSheets().length);
    sh.setHiddenGridlines(true);
    sh.getRange(1, 1).setValue("Modèles des chips").setFontWeight("bold").setFontSize(14);
    sh.getRange(2, 1).setValue(
      "Une fois : clic droit sur chaque cellule de la ligne 5 > Liste déroulante > " +
      "Options avancées > Style d'affichage « Chip », puis une couleur par valeur. " +
      "Les onglets Recettes reprennent ces chips à chaque synchro. Cet onglet peut être masqué.");
    sh.getRange(2, 1).setFontColor("#666666");
  }
  const larg = Math.max(sh.getLastColumn(), 1);
  const titres = sh.getRange(4, 1, 1, larg).getValues()[0];
  const out = {};
  noms.forEach(function (nom) {
    // Valeurs connues + valeurs vues dans les lignes de l'année
    const valeurs = chips[nom].slice();
    const idx = d.columns.indexOf(nom);
    if (idx >= 0) d.rows.forEach(function (l) {
      const v = l[idx];
      if (v !== "" && v !== null && valeurs.indexOf(v) < 0) valeurs.push(v);
    });

    let c = titres.indexOf(nom) + 1;
    if (!c) {
      c = titres.filter(function (t) { return t !== ""; }).length + 1;
      titres[c - 1] = nom;
      sh.getRange(4, c).setValue(nom)
        .setFontWeight("bold").setFontColor("#ffffff").setBackground(NOIR);
      sh.setColumnWidth(c, 190);
    }
    const cell = sh.getRange(5, c);
    let regle = cell.getDataValidation();
    if (!regle) {
      regle = SpreadsheetApp.newDataValidation()
        .requireValueInList(valeurs, true).setAllowInvalid(true).build();
      cell.setDataValidation(regle).setValue(valeurs[0]);
    }
    // Valeur nouvelle absente du modèle : signalée (pas réécrite, pour
    // ne pas perdre les couleurs déjà choisies).
    let manque = [];
    if (regle.getCriteriaType() === SpreadsheetApp.DataValidationCriteria.VALUE_IN_LIST) {
      const liste = regle.getCriteriaValues()[0] || [];
      manque = valeurs.filter(function (v) { return liste.indexOf(v) < 0; });
    }
    sh.getRange(6, c)
      .setValue(manque.length ? "À ajouter : " + manque.join(", ") : "")
      .setFontColor("#b45309").setWrap(true);
    out[nom] = cell;
  });
  return out;
}

function ecrireAnnee(ss, y) {
  const d = lire(y);
  const nom = "Recettes " + y;
  let sh = ss.getSheetByName(nom);
  if (!d.rows.length && !sh) return;
  if (!sh) sh = ss.insertSheet(nom, 0);
  remplir(sh, d.columns, d.types, d.rows, "Total", ["eur"], modelesChips(ss, d));
  sh.getRange(1, d.columns.length + 2)
    .setValue("Synchronisé le " + Utilities.formatDate(new Date(), "Europe/Paris", "dd/MM/yyyy HH:mm"))
    .setFontColor("#888888").setFontStyle("italic").setVerticalAlignment("middle");

  const nomRecap = "Récap " + y;
  const rc = ss.getSheetByName(nomRecap) || ss.insertSheet(nomRecap);
  remplir(rc, d.recap_columns, d.recap_types, d.recap, "Total " + y, ["eur", "int"], {});
}
"""
