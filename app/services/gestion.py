"""
app/services/gestion.py
=======================
Données du hub « Gestion » de la console (routes : app/routers/gestion.py).

Chaque carte lit un service extérieur ou la base :

  brevo_overview()     Brevo : formule et crédits, délivrabilité sur 30 jours,
                       dernières campagnes, listes, domaines authentifiés
  stripe_overview()    Stripe : solde, revenu abonnements (MRR), encaissé
                       sur 30 jours, paiements récents, échecs, litiges, virements
  render_overview()    Render : services, derniers déploiements (RENDER_API_KEY)
  sites_overview()     Sites (Framer et API) : réponse, temps, certificat SSL
  api_overview()       Console / API : version, base, tâches planifiées,
                       variables configurées, stockage Cloudinary
  visites(days)        Pixel interne : vues, visiteurs, pages, sources…
  urssaf_overview()    Chiffre d'affaires encaissé (Stripe + ajustements),
                       échéances de déclaration et cotisations estimées

Aucune carte ne casse les autres : une erreur est renvoyée dans `error`, et la
console affiche « — ». Les appels aux services extérieurs sont mis en cache
quelques minutes (paramètre `fresh` pour forcer).
"""

from __future__ import annotations

import os
import platform
import socket
import ssl
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from typing import Any, Callable
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

import httpx
from sqlalchemy import delete, func, select, text
from sqlalchemy.orm import Session

from app.core.config import APP_VERSION, BREVO_API_KEY, PUBLIC_API_URL, STRIPE_PRICES, STRIPE_SECRET_KEY
from app.db.gestion_models import GestionPageView, GestionSetting

PARIS = ZoneInfo("Europe/Paris")
STARTED_AT = datetime.now(timezone.utc)

RENDER_API_KEY = os.getenv("RENDER_API_KEY", "")
RENDER_API = "https://api.render.com/v1"
BREVO_API = "https://api.brevo.com/v3"

# Sites surveillés : « Nom|URL » séparés par des virgules. La console ne
# s'occupe que de NAVIRE (le site et son API).
DEFAULT_SITES = (
    "NAVIRE|https://navire-ai.com,"
    "API NAVIRE|" + PUBLIC_API_URL + "/health"
)
GESTION_SITES = os.getenv("GESTION_SITES", DEFAULT_SITES)

# Services Render affichés : ids (srv-…) ou noms séparés par des virgules.
# Par défaut, ceux dont le nom contient « navire » et le service courant :
# les autres projets hébergés sur le même compte Render n'apparaissent pas.
RENDER_SERVICES = os.getenv("RENDER_SERVICES", "")


def is_navire_service(s: dict, wanted: str = "", current_id: str | None = None) -> bool:
    sid, name = s.get("id") or "", (s.get("name") or "").lower()
    if wanted.strip():
        keys = {k.strip().lower() for k in wanted.split(",") if k.strip()}
        return sid.lower() in keys or name in keys
    return "navire" in name or (bool(current_id) and sid == current_id)

# Rétention des vues du pixel (mois). La CNIL recommande 13 mois au plus
# pour les traceurs d'audience ; on applique la même durée aux données.
VISITES_RETENTION_DAYS = 395


# ════════════════════════════════════════════════════════════
# Cache
# ════════════════════════════════════════════════════════════

_cache: dict[str, tuple[float, Any]] = {}
_cache_lock = threading.Lock()


def cached(key: str, ttl: int, fn: Callable[[], Any], fresh: bool = False) -> Any:
    now = time.time()
    if not fresh:
        with _cache_lock:
            hit = _cache.get(key)
        if hit and hit[0] > now:
            return hit[1]
    value = fn()
    with _cache_lock:
        _cache[key] = (now + ttl, value)
    return value


def _iso(dt: datetime | None) -> str | None:
    return dt.isoformat() if dt else None


def _ts(epoch: int | None) -> str | None:
    if not epoch:
        return None
    return datetime.fromtimestamp(int(epoch), tz=timezone.utc).isoformat()


# ════════════════════════════════════════════════════════════
# Brevo
# ════════════════════════════════════════════════════════════

def _brevo_get(path: str, params: dict | None = None) -> dict:
    r = httpx.get(
        f"{BREVO_API}{path}",
        params=params,
        headers={"api-key": BREVO_API_KEY, "accept": "application/json"},
        timeout=12.0,
    )
    r.raise_for_status()
    return r.json() if r.content else {}


def _rate(part: int | float, total: int | float) -> float | None:
    return round(100.0 * part / total, 1) if total else None


def _brevo() -> dict:
    if not BREVO_API_KEY:
        return {"configured": False}
    out: dict[str, Any] = {"configured": True, "errors": []}

    def soft(label: str, fn: Callable[[], Any]) -> Any:
        try:
            return fn()
        except Exception as e:
            out["errors"].append(f"{label} : {e}")
            return None

    calls = {
        "account": lambda: _brevo_get("/account"),
        "agg": lambda: _brevo_get("/smtp/statistics/aggregatedReport", {"days": 30}),
        "daily": lambda: _brevo_get("/smtp/statistics/reports", {"days": 30}),
        "campaigns": lambda: _brevo_get(
            "/emailCampaigns", {"status": "sent", "limit": 5, "sort": "desc", "statistics": "globalStats"}
        ),
        "lists": lambda: _brevo_get("/contacts/lists", {"limit": 10, "sort": "desc"}),
        "contacts": lambda: _brevo_get("/contacts", {"limit": 1}),
        "domains": lambda: _brevo_get("/senders/domains"),
    }
    with ThreadPoolExecutor(max_workers=len(calls)) as pool:
        futures = {k: pool.submit(soft, k, fn) for k, fn in calls.items()}
        res = {k: f.result() for k, f in futures.items()}

    acc = res["account"] or {}
    out["account"] = {
        "email": acc.get("email"),
        "company": acc.get("companyName"),
        "plans": [
            {"type": p.get("type"), "credits": p.get("credits"), "credits_type": p.get("creditsType"),
             "end_date": p.get("endDate")}
            for p in (acc.get("plan") or [])
        ],
    } if acc else None

    agg = res["agg"]
    if agg:
        req = int(agg.get("requests") or 0)
        deliv = int(agg.get("delivered") or 0)
        bounces = int(agg.get("hardBounces") or 0) + int(agg.get("softBounces") or 0)
        out["transac"] = {
            "requests": req,
            "delivered": deliv,
            "opens": int(agg.get("uniqueOpens") or 0),
            "clicks": int(agg.get("uniqueClicks") or 0),
            "bounces": bounces,
            "hard_bounces": int(agg.get("hardBounces") or 0),
            "spam": int(agg.get("spamReports") or 0),
            "blocked": int(agg.get("blocked") or 0),
            "unsubscribed": int(agg.get("unsubscribed") or 0),
            "delivery_rate": _rate(deliv, req),
            "open_rate": _rate(int(agg.get("uniqueOpens") or 0), deliv),
            "click_rate": _rate(int(agg.get("uniqueClicks") or 0), deliv),
            "bounce_rate": _rate(bounces, req),
        }
    else:
        out["transac"] = None

    daily = (res["daily"] or {}).get("reports") or []
    out["daily"] = sorted(
        [{"date": d.get("date"), "requests": int(d.get("requests") or 0), "delivered": int(d.get("delivered") or 0),
          "opens": int(d.get("uniqueOpens") or 0)} for d in daily if d.get("date")],
        key=lambda d: d["date"],
    )

    camps = []
    for c in ((res["campaigns"] or {}).get("campaigns") or [])[:5]:
        st = ((c.get("statistics") or {}).get("globalStats") or {})
        sent = int(st.get("sent") or 0)
        delivered = int(st.get("delivered") or 0)
        camps.append({
            "id": c.get("id"),
            "name": c.get("name"),
            "subject": c.get("subject"),
            "sent_at": c.get("sentDate"),
            "sent": sent,
            "open_rate": _rate(int(st.get("uniqueViews") or 0), delivered),
            "click_rate": _rate(int(st.get("uniqueClicks") or 0), delivered),
            "unsubscribed": int(st.get("unsubscriptions") or 0),
        })
    out["campaigns"] = camps

    lists = (res["lists"] or {}).get("lists") or []
    out["lists"] = [{"id": l.get("id"), "name": l.get("name"), "subscribers": l.get("uniqueSubscribers", l.get("totalSubscribers"))}
                    for l in lists]
    out["contacts"] = (res["contacts"] or {}).get("count")

    domains = (res["domains"] or {}).get("domains") or []
    out["domains"] = [{"name": d.get("domain_name"), "authenticated": bool(d.get("authenticated")),
                       "verified": bool(d.get("verified"))} for d in domains]
    return out


def brevo_overview(fresh: bool = False) -> dict:
    return cached("brevo", 300, _brevo, fresh)


# ════════════════════════════════════════════════════════════
# Stripe
# ════════════════════════════════════════════════════════════

def _stripe_mod():
    import stripe
    return stripe


def _price_labels() -> dict[str, str]:
    """price_id → nom de l'offre NAVIRE, d'après la configuration."""
    labels = {"membre": "Membre", "membre+": "Membre+", "beta": "Bêta", "prepa": "Prépa"}
    cycles = {"monthly": "mensuel", "annual": "annuel", "onetime": "unique"}
    out = {}
    for plan, by_cycle in STRIPE_PRICES.items():
        for cycle, pid in by_cycle.items():
            if pid:
                out[pid] = f"{labels.get(plan, plan)} {cycles.get(cycle, cycle)}"
    return out


def _monthly_amount(price: dict, quantity: int) -> float:
    rec = price.get("recurring") or {}
    unit = price.get("unit_amount")
    if unit is None:
        try:
            unit = float(price.get("unit_amount_decimal") or 0)
        except (TypeError, ValueError):
            unit = 0
    amount = float(unit) * max(1, int(quantity or 1))
    interval = rec.get("interval") or "month"
    count = max(1, int(rec.get("interval_count") or 1))
    per_month = {"day": 365 / 12, "week": 52 / 12, "month": 1, "year": 1 / 12}.get(interval, 1)
    return amount * per_month / count


def balance_transactions(since: datetime, fresh: bool = False) -> list[dict]:
    """Mouvements Stripe (paiements, remboursements, litiges) depuis `since`, en cache 10 min."""
    key = f"stripe_bt_{since.date().isoformat()}"

    def load() -> list[dict]:
        stripe = _stripe_mod()
        rows = []
        it = stripe.BalanceTransaction.list(
            created={"gte": int(since.timestamp())}, limit=100, api_key=STRIPE_SECRET_KEY
        ).auto_paging_iter()
        for bt in it:
            rows.append({
                "created": int(bt["created"]),
                "amount": int(bt["amount"]),
                "fee": int(bt["fee"]),
                "net": int(bt["net"]),
                "type": bt["type"],
                "category": bt.get("reporting_category") or bt["type"],
                "currency": bt["currency"],
            })
            if len(rows) >= 20000:
                break
        return rows

    return cached(key, 600, load, fresh)


# Catégories qui forment le chiffre d'affaires encaissé.
CA_CATEGORIES = {"charge", "refund", "dispute", "dispute_reversal", "partial_capture_reversal"}


def _stripe(fresh: bool) -> dict:
    if not STRIPE_SECRET_KEY:
        return {"configured": False}
    stripe = _stripe_mod()
    key = STRIPE_SECRET_KEY
    out: dict[str, Any] = {"configured": True, "errors": [], "live": key.startswith(("sk_live", "rk_live"))}
    now = datetime.now(timezone.utc)
    d30 = now - timedelta(days=30)

    def soft(label: str, fn: Callable[[], Any]) -> Any:
        try:
            return fn()
        except Exception as e:
            out["errors"].append(f"{label} : {getattr(e, 'user_message', None) or e}")
            return None

    def subs(status: str) -> list:
        return list(stripe.Subscription.list(status=status, limit=100, api_key=key).auto_paging_iter())

    calls = {
        "balance": lambda: stripe.Balance.retrieve(api_key=key),
        "active": lambda: subs("active"),
        "trialing": lambda: subs("trialing"),
        "past_due": lambda: subs("past_due"),
        "canceled": lambda: list(stripe.Subscription.list(status="canceled", limit=100, api_key=key)),
        "charges": lambda: list(stripe.Charge.list(created={"gte": int(d30.timestamp())}, limit=100, api_key=key).auto_paging_iter()),
        "payouts": lambda: stripe.Payout.list(limit=6, api_key=key),
        "disputes": lambda: stripe.Dispute.list(limit=20, api_key=key),
        "invoices": lambda: stripe.Invoice.list(status="open", limit=50, api_key=key),
        "bt": lambda: balance_transactions(_bt_since(), fresh),
    }
    with ThreadPoolExecutor(max_workers=len(calls)) as pool:
        futures = {k: pool.submit(soft, k, fn) for k, fn in calls.items()}
        res = {k: f.result() for k, f in futures.items()}

    bal = res["balance"]
    if bal:
        def pick(lst):
            return sum(int(x["amount"]) for x in (lst or []) if x["currency"] == "eur")
        out["balance"] = {"available": pick(bal.get("available")), "pending": pick(bal.get("pending"))}
    else:
        out["balance"] = None

    # Abonnements et revenu mensuel récurrent (hors remises).
    labels = _price_labels()
    if res["active"] is not None:
        mrr = 0.0
        by_plan: dict[str, dict] = {}
        for s in (res["active"] or []) + (res["past_due"] or []):
            for it in (s.get("items") or {}).get("data") or []:
                price = it.get("price") or {}
                m = _monthly_amount(price, it.get("quantity") or 1)
                mrr += m
                label = labels.get(price.get("id")) or price.get("nickname") or price.get("lookup_key") or "Autre offre"
                slot = by_plan.setdefault(label, {"label": label, "count": 0, "mrr": 0.0})
                slot["count"] += 1
                slot["mrr"] += m
        canceled_30 = [s for s in (res["canceled"] or []) if (s.get("canceled_at") or 0) >= d30.timestamp()]
        new_30 = [s for s in (res["active"] or []) if (s.get("created") or 0) >= d30.timestamp()]
        out["subscriptions"] = {
            "active": len(res["active"] or []),
            "trialing": len(res["trialing"] or []),
            "past_due": len(res["past_due"] or []),
            "new_30d": len(new_30),
            "canceled_30d": len(canceled_30),
            "mrr": int(round(mrr)),
            "by_plan": sorted(
                [{**p, "mrr": int(round(p["mrr"]))} for p in by_plan.values()], key=lambda p: -p["mrr"]
            ),
        }
    else:
        out["subscriptions"] = None

    # Encaissements sur 30 jours (mouvements du solde : brut, frais, net).
    bt = res["bt"]
    if bt is not None:
        days: dict[str, dict] = {}
        for i in range(29, -1, -1):
            k = (now.astimezone(PARIS) - timedelta(days=i)).date().isoformat()
            days[k] = {"date": k, "gross": 0, "net": 0}
        gross = fees = net = refunds = 0
        for r in bt:
            if r["created"] < d30.timestamp() or r["currency"] != "eur" or r["category"] not in CA_CATEGORIES:
                continue
            k = datetime.fromtimestamp(r["created"], tz=timezone.utc).astimezone(PARIS).date().isoformat()
            if k in days:
                days[k]["gross"] += r["amount"]
                days[k]["net"] += r["net"]
            gross += r["amount"]
            fees += r["fee"]
            net += r["net"]
            if r["category"] == "refund":
                refunds += -r["amount"]
        out["revenue_30d"] = {"gross": gross, "fees": fees, "net": net, "refunds": refunds, "series": list(days.values())}
        # Mois en cours (heure de Paris).
        start_month = now.astimezone(PARIS).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        out["revenue_month"] = sum(
            r["amount"] for r in bt
            if r["created"] >= start_month.timestamp() and r["currency"] == "eur" and r["category"] in CA_CATEGORIES
        )
    else:
        out["revenue_30d"] = None
        out["revenue_month"] = None

    charges = res["charges"]
    if charges is not None:
        failed = [c for c in charges if c.get("status") == "failed"]
        out["failed_30d"] = len(failed)
        out["succeeded_30d"] = len([c for c in charges if c.get("status") == "succeeded"])
        recent = sorted(charges, key=lambda c: -(c.get("created") or 0))[:8]
        out["recent"] = [{
            "id": c.get("id"),
            "amount": int(c.get("amount") or 0),
            "refunded": int(c.get("amount_refunded") or 0),
            "status": c.get("status"),
            "email": ((c.get("billing_details") or {}).get("email") or c.get("receipt_email")),
            "name": (c.get("billing_details") or {}).get("name"),
            "description": c.get("description"),
            "failure": c.get("failure_message"),
            "created": _ts(c.get("created")),
        } for c in recent]
    else:
        out["failed_30d"] = None
        out["recent"] = []

    payouts = res["payouts"]
    out["payouts"] = [{
        "amount": int(p.get("amount") or 0),
        "status": p.get("status"),
        "arrival": _ts(p.get("arrival_date")),
    } for p in ((payouts or {}).get("data") or [])] if payouts else []

    disputes = res["disputes"]
    open_disputes = [d for d in ((disputes or {}).get("data") or [])
                     if d.get("status") in ("needs_response", "warning_needs_response", "under_review", "warning_under_review")]
    out["disputes"] = [{
        "id": d.get("id"),
        "amount": int(d.get("amount") or 0),
        "status": d.get("status"),
        "reason": d.get("reason"),
        "due_by": _ts(((d.get("evidence_details") or {}).get("due_by"))),
    } for d in open_disputes] if disputes else []

    invoices = res["invoices"]
    if invoices is not None:
        overdue = [i for i in ((invoices or {}).get("data") or [])
                   if (i.get("due_date") and i["due_date"] < now.timestamp()) or (i.get("attempt_count") or 0) > 0]
        out["unpaid_invoices"] = {
            "count": len(overdue),
            "amount": sum(int(i.get("amount_remaining") or 0) for i in overdue),
        }
    else:
        out["unpaid_invoices"] = None
    return out


def stripe_overview(fresh: bool = False) -> dict:
    return cached("stripe", 180, lambda: _stripe(fresh), fresh)


def _bt_since() -> datetime:
    """Depuis le 1er octobre de l'an dernier : couvre l'année et la déclaration du 4e trimestre."""
    y = datetime.now(PARIS).year
    return datetime(y - 1, 10, 1, tzinfo=PARIS).astimezone(timezone.utc)


# ════════════════════════════════════════════════════════════
# Render
# ════════════════════════════════════════════════════════════

def _render_get(path: str, params: dict | None = None) -> Any:
    r = httpx.get(
        f"{RENDER_API}{path}",
        params=params,
        headers={"Authorization": f"Bearer {RENDER_API_KEY}", "Accept": "application/json"},
        timeout=12.0,
    )
    r.raise_for_status()
    return r.json()


def _render() -> dict:
    current = {
        "service": os.getenv("RENDER_SERVICE_NAME"),
        "service_id": os.getenv("RENDER_SERVICE_ID"),
        "commit": os.getenv("RENDER_GIT_COMMIT"),
        "branch": os.getenv("RENDER_GIT_BRANCH"),
        "instance": os.getenv("RENDER_INSTANCE_ID"),
        "url": os.getenv("RENDER_EXTERNAL_URL"),
    }
    out: dict[str, Any] = {"configured": bool(RENDER_API_KEY), "current": current, "errors": [], "services": []}
    if not RENDER_API_KEY:
        return out
    try:
        services = _render_get("/services", {"limit": 50})
    except Exception as e:
        out["errors"].append(f"services : {e}")
        return out
    services = [
        e for e in services
        if is_navire_service(e.get("service") or e, RENDER_SERVICES, current.get("service_id"))
    ]

    def one(entry: dict) -> dict:
        s = entry.get("service") or entry
        sid = s.get("id")
        details = s.get("serviceDetails") or {}
        item = {
            "id": sid,
            "name": s.get("name"),
            "type": s.get("type"),
            "suspended": s.get("suspended") == "suspended",
            "url": details.get("url"),
            "plan": details.get("plan"),
            "region": details.get("region"),
            "dashboard": s.get("dashboardUrl"),
            "branch": s.get("branch"),
            "updated_at": s.get("updatedAt"),
            "deploys": [],
        }
        try:
            deps = _render_get(f"/services/{sid}/deploys", {"limit": 5})
            for d in deps:
                dd = d.get("deploy") or d
                commit = dd.get("commit") or {}
                item["deploys"].append({
                    "id": dd.get("id"),
                    "status": dd.get("status"),
                    "trigger": dd.get("trigger"),
                    "message": (commit.get("message") or "").split("\n")[0][:140],
                    "commit": (commit.get("id") or "")[:7],
                    "created_at": dd.get("createdAt"),
                    "finished_at": dd.get("finishedAt"),
                })
        except Exception as e:
            item["error"] = str(e)
        return item

    with ThreadPoolExecutor(max_workers=6) as pool:
        out["services"] = list(pool.map(one, services[:12]))
    return out


def render_overview(fresh: bool = False) -> dict:
    return cached("render", 120, _render, fresh)


def render_deploy(service_id: str, clear_cache: bool = False) -> dict:
    if not RENDER_API_KEY:
        raise RuntimeError("RENDER_API_KEY manquant sur Render")
    # Seuls les services NAVIRE affichés dans la console peuvent être relancés.
    shown = {s.get("id") for s in (render_overview().get("services") or [])}
    if service_id not in shown:
        raise PermissionError("Service hors NAVIRE")
    r = httpx.post(
        f"{RENDER_API}/services/{service_id}/deploys",
        json={"clearCache": "clear" if clear_cache else "do_not_clear"},
        headers={"Authorization": f"Bearer {RENDER_API_KEY}", "Accept": "application/json"},
        timeout=15.0,
    )
    r.raise_for_status()
    with _cache_lock:
        _cache.pop("render", None)
    d = r.json() or {}
    return {"id": d.get("id"), "status": d.get("status")}


# ════════════════════════════════════════════════════════════
# Sites (Framer, API) : disponibilité et certificats
# ════════════════════════════════════════════════════════════

def parse_sites(raw: str) -> list[dict]:
    out = []
    for part in raw.split(","):
        part = part.strip()
        if not part:
            continue
        name, _, url = part.partition("|")
        if not url:
            url, name = name, urlparse(name).hostname or name
        out.append({"name": name.strip(), "url": url.strip()})
    return out


def ssl_days_left(host: str, timeout: float = 6.0) -> tuple[int | None, str | None]:
    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((host, 443), timeout=timeout) as sock:
            with ctx.wrap_socket(sock, server_hostname=host) as s:
                cert = s.getpeercert()
        not_after = datetime.strptime(cert["notAfter"], "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
        return (not_after - datetime.now(timezone.utc)).days, not_after.isoformat()
    except Exception:
        return None, None


def _check_site(site: dict) -> dict:
    url = site["url"]
    host = urlparse(url).hostname or ""
    res = {**site, "host": host, "ok": False, "status": None, "ms": None, "server": None, "error": None}
    t0 = time.perf_counter()
    try:
        r = httpx.get(url, timeout=15.0, follow_redirects=True, headers={"User-Agent": "NAVIRE-console-monitor"})
        res["ms"] = int((time.perf_counter() - t0) * 1000)
        res["status"] = r.status_code
        res["ok"] = r.status_code < 400
        server = (r.headers.get("server") or "").lower()
        res["server"] = "Framer" if "framer" in server or r.headers.get("x-framer-version") else (r.headers.get("server") or None)
    except Exception as e:
        res["ms"] = int((time.perf_counter() - t0) * 1000)
        res["error"] = type(e).__name__
    days, until = ssl_days_left(host) if url.startswith("https") and host else (None, None)
    res["ssl_days"] = days
    res["ssl_until"] = until
    return res


def _sites() -> dict:
    sites = parse_sites(GESTION_SITES)
    with ThreadPoolExecutor(max_workers=max(1, len(sites))) as pool:
        checked = list(pool.map(_check_site, sites))
    return {"sites": checked, "checked_at": datetime.now(timezone.utc).isoformat()}


def sites_overview(fresh: bool = False) -> dict:
    return cached("sites", 120, _sites, fresh)


# ════════════════════════════════════════════════════════════
# Console / API
# ════════════════════════════════════════════════════════════

ENV_CHECKS = [
    ("Stripe", "STRIPE_SECRET_KEY"),
    ("Webhook Stripe", "STRIPE_WEBHOOK_SECRET"),
    ("Brevo", "BREVO_API_KEY"),
    ("Render (API)", "RENDER_API_KEY"),
    ("OpenAI", "OPENAI_API_KEY"),
    ("Cloudinary", "CLOUDINARY_URL"),
    ("Bot Discord", "DISCORD_BOT_TOKEN"),
    ("Base de données", "DATABASE_URL"),
]


def _cloudinary_usage() -> dict | None:
    if not os.getenv("CLOUDINARY_URL"):
        return None
    try:
        import cloudinary.api
        u = cloudinary.api.usage()
        credits = u.get("credits") or {}
        return {
            "plan": u.get("plan"),
            "credits_used": credits.get("usage"),
            "credits_limit": credits.get("limit"),
            "credits_percent": credits.get("used_percent"),
            "storage_bytes": (u.get("storage") or {}).get("usage"),
            "bandwidth_bytes": (u.get("bandwidth") or {}).get("usage"),
            "resources": u.get("resources"),
        }
    except Exception as e:
        return {"error": str(e)}


def api_overview(db: Session) -> dict:
    t0 = time.perf_counter()
    db_ok = True
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_ok = False
    db_ms = round((time.perf_counter() - t0) * 1000, 1)

    from app.db.models import User

    users = db.execute(select(func.count(User.id))).scalar() or 0
    since_day = datetime.now(PARIS).replace(hour=0, minute=0, second=0, microsecond=0).astimezone(timezone.utc)
    views_today = db.execute(
        select(func.count(GestionPageView.id)).where(GestionPageView.ts >= since_day)
    ).scalar() or 0

    jobs = []
    try:
        from app.main import scheduler

        for j in scheduler.get_jobs():
            jobs.append({
                "id": j.id,
                "name": getattr(j.func, "__name__", j.name),
                "next_run": _iso(j.next_run_time),
            })
        jobs.sort(key=lambda j: j["next_run"] or "9999")
    except Exception:
        pass

    db_url = os.getenv("DATABASE_URL", "sqlite")
    return {
        "version": APP_VERSION,
        "commit": (os.getenv("RENDER_GIT_COMMIT") or "")[:7] or None,
        "started_at": STARTED_AT.isoformat(),
        "uptime_s": int((datetime.now(timezone.utc) - STARTED_AT).total_seconds()),
        "python": platform.python_version(),
        "db": {"ok": db_ok, "ms": db_ms, "engine": "PostgreSQL" if db_url.startswith("postgres") else "SQLite"},
        "users": int(users),
        "views_today": int(views_today),
        "jobs": jobs,
        "env": [{"label": label, "key": k, "ok": bool(os.getenv(k))} for label, k in ENV_CHECKS],
        "cloudinary": cached("cloudinary", 900, _cloudinary_usage),
    }


# ════════════════════════════════════════════════════════════
# Visites (pixel interne)
# ════════════════════════════════════════════════════════════

_last_purge: dict[str, date] = {}


def purge_old_views(db: Session) -> int:
    """Supprime les vues de plus de 13 mois (au plus une fois par jour)."""
    today = date.today()
    if _last_purge.get("d") == today:
        return 0
    _last_purge["d"] = today
    cutoff = datetime.now(timezone.utc) - timedelta(days=VISITES_RETENTION_DAYS)
    res = db.execute(delete(GestionPageView).where(GestionPageView.ts < cutoff))
    db.commit()
    return res.rowcount or 0


def _rows(db: Session, start: datetime, end: datetime, path: str | None = None) -> list:
    stmt = select(
        GestionPageView.ts, GestionPageView.path, GestionPageView.visitor, GestionPageView.session,
        GestionPageView.referrer_host, GestionPageView.utm_source, GestionPageView.device,
        GestionPageView.browser, GestionPageView.os, GestionPageView.logged, GestionPageView.duration_ms,
    ).where(GestionPageView.ts >= start, GestionPageView.ts < end)
    if path:
        stmt = stmt.where(GestionPageView.path == path)
    return db.execute(stmt).all()


def _aware(ts: datetime) -> datetime:
    return ts if ts.tzinfo else ts.replace(tzinfo=timezone.utc)


def _summary(rows: list) -> dict:
    """Totaux d'une période. Visiteurs : empreintes distinctes par jour, additionnées."""
    views = len(rows)
    per_day: dict[str, set] = defaultdict(set)
    sessions: Counter = Counter()
    durations = [r.duration_ms for r in rows if r.duration_ms]
    for r in rows:
        per_day[_aware(r.ts).astimezone(PARIS).date().isoformat()].add(r.visitor)
        if r.session:
            sessions[r.session] += 1
    visitors = sum(len(v) for v in per_day.values())
    bounces = sum(1 for n in sessions.values() if n == 1)
    return {
        "views": views,
        "visitors": visitors,
        "sessions": len(sessions),
        "pages_per_session": round(views / len(sessions), 2) if sessions else None,
        "bounce_rate": _rate(bounces, len(sessions)),
        "avg_duration_s": round(sum(durations) / len(durations) / 1000) if durations else None,
        "logged_rate": _rate(sum(1 for r in rows if r.logged), views),
    }


def _series(rows: list, start_day: date, days: int) -> list[dict]:
    buckets = {}
    for i in range(days):
        d = (start_day + timedelta(days=i)).isoformat()
        buckets[d] = {"date": d, "views": 0, "_v": set()}
    for r in rows:
        k = _aware(r.ts).astimezone(PARIS).date().isoformat()
        if k in buckets:
            buckets[k]["views"] += 1
            buckets[k]["_v"].add(r.visitor)
    return [{"date": b["date"], "views": b["views"], "visitors": len(b["_v"])} for b in buckets.values()]


def _top(counter: Counter, n: int = 10) -> list[dict]:
    total = sum(counter.values()) or 1
    return [{"label": k or "", "count": v, "share": round(100 * v / total, 1)} for k, v in counter.most_common(n)]


def _period(days: int) -> tuple[datetime, datetime, datetime, date]:
    days = max(1, min(400, int(days)))
    today = datetime.now(PARIS).date()
    start_day = today - timedelta(days=days - 1)
    start = datetime(start_day.year, start_day.month, start_day.day, tzinfo=PARIS).astimezone(timezone.utc)
    end = datetime.now(timezone.utc) + timedelta(minutes=1)
    prev_start = start - timedelta(days=days)
    return start, end, prev_start, start_day


def visites(db: Session, days: int = 30) -> dict:
    purge_old_views(db)
    days = max(1, min(400, int(days)))
    start, end, prev_start, start_day = _period(days)
    rows = _rows(db, start, end)
    prev = _rows(db, prev_start, start)

    # Pages : vues, visiteurs, durée moyenne, évolution.
    pages: dict[str, dict] = {}
    for r in rows:
        p = pages.setdefault(r.path, {"path": r.path, "views": 0, "_v": set(), "_d": [], "_s": Counter()})
        p["views"] += 1
        p["_v"].add((_aware(r.ts).astimezone(PARIS).date(), r.visitor))
        if r.duration_ms:
            p["_d"].append(r.duration_ms)
    prev_pages = Counter(r.path for r in prev)
    # Pages d'entrée : première vue de chaque session.
    first_seen: dict[str, tuple[datetime, str]] = {}
    for r in rows:
        if r.session and (r.session not in first_seen or r.ts < first_seen[r.session][0]):
            first_seen[r.session] = (r.ts, r.path)
    entries = Counter(p for _, p in first_seen.values())

    top_pages = []
    for p in sorted(pages.values(), key=lambda x: -x["views"])[:60]:
        before = prev_pages.get(p["path"], 0)
        top_pages.append({
            "path": p["path"],
            "views": p["views"],
            "visitors": len(p["_v"]),
            "entries": entries.get(p["path"], 0),
            "avg_duration_s": round(sum(p["_d"]) / len(p["_d"]) / 1000) if p["_d"] else None,
            "prev_views": before,
            "trend": _rate(p["views"] - before, before) if before else None,
        })

    live_since = datetime.now(timezone.utc) - timedelta(minutes=5)
    live_rows = [r for r in rows if _aware(r.ts) >= live_since]
    live_sessions: dict[str, str] = {}
    for r in sorted(live_rows, key=lambda r: r.ts):
        live_sessions[r.session or r.visitor] = r.path

    return {
        "days": days,
        "from": start_day.isoformat(),
        "summary": _summary(rows),
        "previous": _summary(prev),
        "series": _series(rows, start_day, days),
        "pages": top_pages,
        "referrers": _top(Counter(r.referrer_host or "(direct)" for r in rows)),
        "utm": _top(Counter(r.utm_source for r in rows if r.utm_source)),
        "devices": _top(Counter(r.device for r in rows)),
        "browsers": _top(Counter(r.browser for r in rows)),
        "os": _top(Counter(r.os for r in rows)),
        "live": {
            "visitors": len(live_sessions),
            "pages": _top(Counter(live_sessions.values()), 5),
        },
        "tracking_total": db.execute(select(func.count(GestionPageView.id))).scalar() or 0,
    }


def visites_page(db: Session, path: str, days: int = 30) -> dict:
    start, end, prev_start, start_day = _period(days)
    rows = _rows(db, start, end, path)
    prev = _rows(db, prev_start, start, path)
    return {
        "path": path,
        "days": max(1, min(400, int(days))),
        "summary": _summary(rows),
        "previous": _summary(prev),
        "series": _series(rows, start_day, max(1, min(400, int(days)))),
        "referrers": _top(Counter(r.referrer_host or "(direct)" for r in rows)),
        "devices": _top(Counter(r.device for r in rows)),
    }


# ════════════════════════════════════════════════════════════
# Réglages (clé → JSON)
# ════════════════════════════════════════════════════════════

def get_setting(db: Session, key: str, default: dict) -> dict:
    row = db.get(GestionSetting, key)
    if not row or not isinstance(row.value, dict):
        return dict(default)
    return {**default, **row.value}


def set_setting(db: Session, key: str, value: dict) -> dict:
    row = db.get(GestionSetting, key)
    if row:
        row.value = dict(value)
        row.updated_at = datetime.now(timezone.utc)
    else:
        db.add(GestionSetting(key=key, value=dict(value)))
    db.commit()
    return value


# ════════════════════════════════════════════════════════════
# URSSAF — chiffre d'affaires et échéances
# ════════════════════════════════════════════════════════════
#
# Repères par défaut, modifiables dans la console (ils évoluent chaque année :
# vérifier sur autoentrepreneur.urssaf.fr). Le calcul reste une estimation :
# la déclaration officielle se fait sur le site de l'URSSAF.

ACTIVITES = {
    # taux de cotisations sociales, formation professionnelle, versement libératoire
    "bnc": {"label": "Prestations libérales (BNC)", "taux": 26.1, "cfp": 0.2, "vl": 2.2,
            "plafond": 7770000, "tva": 3750000, "tva_majore": 4125000},
    "bic_services": {"label": "Prestations de services (BIC)", "taux": 21.2, "cfp": 0.1, "vl": 1.7,
                     "plafond": 7770000, "tva": 3750000, "tva_majore": 4125000},
    "vente": {"label": "Vente de marchandises (BIC)", "taux": 12.3, "cfp": 0.1, "vl": 1.0,
              "plafond": 18870000, "tva": 8500000, "tva_majore": 9350000},
}

URSSAF_DEFAULT = {
    "activite": "bnc",
    "periodicite": "trimestrielle",   # ou « mensuelle »
    "taux": ACTIVITES["bnc"]["taux"],
    "taux_cfp": ACTIVITES["bnc"]["cfp"],
    "versement_liberatoire": False,
    "taux_vl": ACTIVITES["bnc"]["vl"],
    "plafond_ca": ACTIVITES["bnc"]["plafond"],      # centimes
    "seuil_tva": ACTIVITES["bnc"]["tva"],
    "seuil_tva_majore": ACTIVITES["bnc"]["tva_majore"],
    "inclure_stripe": True,
    "siret": "",
    # Échéances antérieures à cette date : « avant le suivi », jamais « en
    # retard » (posée à la première ouverture, modifiable dans les réglages).
    "suivi_depuis": None,
}


def _last_day(y: int, m: int) -> date:
    nxt = date(y + (m // 12), m % 12 + 1, 1)
    return nxt - timedelta(days=1)


def periods_for_year(year: int, periodicite: str) -> list[dict]:
    """Périodes de déclaration de l'année, avec leur date limite."""
    out = []
    if periodicite == "mensuelle":
        for m in range(1, 13):
            dy, dm = (year + 1, 1) if m == 12 else (year, m + 1)
            out.append({
                "key": f"{year}-{m:02d}",
                "label": date(year, m, 1).strftime("%m/%Y"),
                "start": date(year, m, 1),
                "end": _last_day(year, m),
                "due": _last_day(dy, dm),
            })
    else:
        for q in range(1, 5):
            m0 = 3 * (q - 1) + 1
            dy, dm = (year + 1, 1) if q == 4 else (year, m0 + 3)
            out.append({
                "key": f"{year}-T{q}",
                "label": f"T{q} {year}",
                "start": date(year, m0, 1),
                "end": _last_day(year, m0 + 2),
                "due": _last_day(dy, dm),
            })
    return out


def ca_by_day(bt: list[dict]) -> dict[str, int]:
    """Chiffre d'affaires encaissé par jour (heure de Paris), en centimes."""
    out: dict[str, int] = defaultdict(int)
    for r in bt:
        if r["currency"] != "eur" or r["category"] not in CA_CATEGORIES:
            continue
        d = datetime.fromtimestamp(r["created"], tz=timezone.utc).astimezone(PARIS).date().isoformat()
        out[d] += r["amount"]
    return out


def urssaf_overview(db: Session, year: int | None = None, fresh: bool = False) -> dict:
    cfg = get_setting(db, "urssaf_config", URSSAF_DEFAULT)
    suivi = get_setting(db, "urssaf_periodes", {})
    today = datetime.now(PARIS).date()
    year = int(year or today.year)
    if not cfg.get("suivi_depuis"):
        cfg["suivi_depuis"] = today.isoformat()
        set_setting(db, "urssaf_config", cfg)
    try:
        suivi_depuis = date.fromisoformat(str(cfg["suivi_depuis"])[:10])
    except ValueError:
        suivi_depuis = today

    stripe_error = None
    daily: dict[str, int] = {}
    if cfg.get("inclure_stripe") and STRIPE_SECRET_KEY:
        try:
            since = datetime(year - 1, 10, 1, tzinfo=PARIS).astimezone(timezone.utc)
            since = min(since, _bt_since())
            daily = ca_by_day(balance_transactions(since, fresh))
        except Exception as e:
            stripe_error = str(e)

    def ca_between(a: date, b: date) -> int:
        return sum(v for k, v in daily.items() if a.isoformat() <= k <= b.isoformat())

    rate = float(cfg.get("taux") or 0) + float(cfg.get("taux_cfp") or 0)
    if cfg.get("versement_liberatoire"):
        rate += float(cfg.get("taux_vl") or 0)

    def build(p: dict) -> dict:
        s = suivi.get(p["key"]) or {}
        stripe_ca = ca_between(p["start"], p["end"])
        adj = int(s.get("ajustement") or 0)
        ca = stripe_ca + adj
        if s.get("declare"):
            status = "declare"
        elif p["due"] < suivi_depuis:
            status = "hors_suivi"
        elif today > p["due"]:
            status = "en_retard"
        elif today > p["end"]:
            status = "a_declarer"
        elif today >= p["start"]:
            status = "en_cours"
        else:
            status = "a_venir"
        return {
            "key": p["key"],
            "label": p["label"],
            "start": p["start"].isoformat(),
            "end": p["end"].isoformat(),
            "due": p["due"].isoformat(),
            "days_left": (p["due"] - today).days,
            "ca_stripe": stripe_ca,
            "ajustement": adj,
            "ca": ca,
            "cotisations": int(round(ca * rate / 100)),
            "status": status,
            "declare": bool(s.get("declare")),
            "montant_declare": s.get("montant_declare"),
            "declare_le": s.get("declare_le"),
            "paye": bool(s.get("paye")),
            "note": s.get("note") or "",
        }

    periods = [build(p) for p in periods_for_year(year, cfg.get("periodicite") or "trimestrielle")]
    # Le 4e trimestre / décembre de l'an dernier se déclare en janvier.
    prev_last = [build(p) for p in periods_for_year(year - 1, cfg.get("periodicite") or "trimestrielle")][-1:]

    pending = [p for p in prev_last + periods if p["status"] in ("a_declarer", "en_retard")]
    upcoming = [p for p in prev_last + periods if p["status"] in ("en_cours", "a_venir")]
    next_due = (pending or upcoming or [None])[0]

    ca_year = sum(p["ca"] for p in periods)
    ytd_days = (min(today, date(year, 12, 31)) - date(year, 1, 1)).days + 1
    projection = int(ca_year * (365 / ytd_days)) if year == today.year and ytd_days > 0 else ca_year

    monthly = []
    for m in range(1, 13):
        a, b = date(year, m, 1), _last_day(year, m)
        monthly.append({"month": f"{year}-{m:02d}", "ca": ca_between(a, b)})

    return {
        "year": year,
        "config": cfg,
        "activites": {k: {"label": v["label"]} for k, v in ACTIVITES.items()},
        "taux_total": round(rate, 2),
        "periods": periods,
        "previous_last": prev_last[0] if prev_last else None,
        "next_due": next_due,
        "pending": len(pending),
        "ca_year": ca_year,
        "cotisations_year": int(round(ca_year * rate / 100)),
        "projection_year": projection,
        "monthly": monthly,
        "stripe_error": stripe_error,
        "reminders": _reminders(today),
    }


def _reminders(today: date) -> list[dict]:
    """Autres échéances fiscales courantes (dates indicatives)."""
    y = today.year
    items = [
        {"label": "Déclaration de revenus (case micro / 2042-C-PRO)", "date": date(y, 5, 31), "approx": True},
        {"label": "CFE : paiement de la cotisation foncière", "date": date(y, 12, 15), "approx": False},
    ]
    out = []
    for it in items:
        d = it["date"] if it["date"] >= today else it["date"].replace(year=y + 1)
        out.append({"label": it["label"], "date": d.isoformat(), "days_left": (d - today).days, "approx": it["approx"]})
    return sorted(out, key=lambda x: x["date"])


def activite_defaults(activite: str) -> dict:
    a = ACTIVITES.get(activite) or ACTIVITES["bnc"]
    return {"taux": a["taux"], "taux_cfp": a["cfp"], "taux_vl": a["vl"], "plafond_ca": a["plafond"],
            "seuil_tva": a["tva"], "seuil_tva_majore": a["tva_majore"]}
