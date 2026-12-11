"""
app/routers/tracking.py
=======================
Pixel interne de mesure d'audience du site (pages Framer de navire-ai.com).

À coller une fois dans Framer → Site Settings → Custom Code → « End of <body> » :

    <script defer src="https://navire-app-api.onrender.com/t/navire.js"></script>

Le script envoie une « page vue » à chaque changement de page (navigation
Framer comprise), puis le temps passé sur la page quand on la quitte.

Respect de la vie privée (mesure d'audience exemptée de consentement au sens
de la CNIL : outil interne, finalité unique, données non recoupées) :
- pas de cookie ; l'adresse IP n'est jamais enregistrée ;
- le visiteur est une empreinte qui change tous les jours
  (sel du jour + IP + navigateur, hachés) : impossible de suivre quelqu'un
  d'un jour à l'autre ;
- la session vit dans le sessionStorage de l'onglet (effacée à sa fermeture) ;
- `localStorage.navire_no_track = "1"` coupe la mesure sur un navigateur
  (pratique pour l'équipe) ; les robots sont ignorés ;
- les vues sont purgées au-delà de 13 mois (app/routers/gestion.py).

Routes publiques :
  GET  /t/navire.js   → le script
  POST /t/collect     → réception (corps JSON en text/plain, envoyé par sendBeacon)
  GET  /t/p.gif       → repli sans JavaScript (<noscript><img …></noscript>)
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import re
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlparse

from fastapi import APIRouter, Request, Response
from sqlalchemy import select

from app.core.config import JWT_SECRET, PUBLIC_API_URL
from app.db.database import SessionLocal
from app.db.gestion_models import GestionPageView

router = APIRouter(prefix="/t", tags=["tracking"])

# Domaines mesurés (séparés par des virgules). « * » : tous.
TRACK_HOSTS = [h.strip().lower() for h in os.getenv("TRACK_HOSTS", "navire-ai.com,www.navire-ai.com").split(",") if h.strip()]
# Préfixes de chemins jamais mesurés (la console, par exemple).
TRACK_EXCLUDE = [p.strip() for p in os.getenv("TRACK_EXCLUDE", "/console").split(",") if p.strip()]

MAX_DURATION_MS = 30 * 60 * 1000  # au-delà, l'onglet est resté ouvert sans lecteur

_BOT_RE = re.compile(
    r"bot|crawl|spider|slurp|headless|lighthouse|pagespeed|preview|facebookexternalhit|embedly|"
    r"whatsapp|telegram|discord|monitor|uptime|curl|wget|python|httpx|go-http|java/|okhttp|phantom|selenium|playwright",
    re.I,
)

_GIF = base64.b64decode("R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7")


# ── Analyse du navigateur ──

def parse_ua(ua: str) -> tuple[str, str, str]:
    """(appareil, navigateur, système) à partir du User-Agent, sans dépendance."""
    u = ua or ""
    if re.search(r"iPad|Tablet|PlayBook|Silk|(Android(?!.*Mobile))", u):
        device = "tablet"
    elif re.search(r"Mobi|iPhone|iPod|Android.*Mobile|Windows Phone", u):
        device = "mobile"
    else:
        device = "desktop"

    if "Edg/" in u or "EdgA/" in u or "EdgiOS" in u:
        browser = "Edge"
    elif "OPR/" in u or "Opera" in u:
        browser = "Opera"
    elif "SamsungBrowser" in u:
        browser = "Samsung"
    elif "Firefox/" in u or "FxiOS" in u:
        browser = "Firefox"
    elif "Chrome/" in u or "CriOS" in u:
        browser = "Chrome"
    elif "Safari/" in u:
        browser = "Safari"
    else:
        browser = "Autre"

    if "Windows" in u:
        os_name = "Windows"
    elif "iPhone" in u or "iPad" in u or "iPod" in u:
        os_name = "iOS"
    elif "Mac OS X" in u or "Macintosh" in u:
        os_name = "macOS"
    elif "Android" in u:
        os_name = "Android"
    elif "Linux" in u or "CrOS" in u:
        os_name = "Linux"
    else:
        os_name = "Autre"
    return device, browser, os_name


def is_bot(ua: str) -> bool:
    return not ua or bool(_BOT_RE.search(ua))


def client_ip(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for", "")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else ""


def visitor_hash(ip: str, ua: str, day: str) -> str:
    """Empreinte du jour : même visiteur le même jour, introuvable le lendemain."""
    raw = f"{JWT_SECRET}|{day}|{ip}|{ua}".encode()
    return hashlib.sha256(raw).hexdigest()[:16]


def clean_path(path: str) -> str:
    p = (path or "/").split("#")[0].split("?")[0] or "/"
    if len(p) > 1:
        p = p.rstrip("/") or "/"
    return p[:300]


def host_allowed(host: str) -> bool:
    if "*" in TRACK_HOSTS:
        return True
    return host.lower() in TRACK_HOSTS


def path_excluded(path: str) -> bool:
    return any(path == p or path.startswith(p.rstrip("/") + "/") for p in TRACK_EXCLUDE)


def referrer_host(ref: str, own_host: str) -> str:
    if not ref:
        return ""
    try:
        h = (urlparse(ref).hostname or "").lower()
    except ValueError:
        return ""
    if h.startswith("www."):
        h = h[4:]
    own = own_host.lower()
    if own.startswith("www."):
        own = own[4:]
    if not h or h == own:
        return ""
    return h[:160]


# ── Enregistrement ──

def record_view(payload: dict, ua: str, ip: str) -> bool:
    """Enregistre une page vue. Renvoie False si elle est ignorée."""
    url = str(payload.get("u") or "")[:1000]
    try:
        parsed = urlparse(url)
    except ValueError:
        return False
    host = (parsed.hostname or "").lower()
    if not host or not host_allowed(host):
        return False
    path = clean_path(parsed.path)
    if path_excluded(path):
        return False

    qs = parse_qs(parsed.query or "")
    utm_source = (qs.get("utm_source") or qs.get("ref") or [""])[0][:80]
    utm_campaign = (qs.get("utm_campaign") or [""])[0][:80]

    device, browser, os_name = parse_ua(ua)
    now = datetime.now(timezone.utc)
    row = GestionPageView(
        ts=now,
        pid=str(payload.get("pid") or "")[:32],
        host=host[:120],
        path=path,
        referrer_host=referrer_host(str(payload.get("r") or ""), host),
        utm_source=utm_source,
        utm_campaign=utm_campaign,
        visitor=visitor_hash(ip, ua, now.strftime("%Y-%m-%d")),
        session=str(payload.get("sid") or "")[:24],
        device=device,
        browser=browser,
        os=os_name,
        logged=bool(payload.get("l")),
    )
    db = SessionLocal()
    try:
        db.add(row)
        db.commit()
    finally:
        db.close()
    return True


def record_leave(payload: dict) -> bool:
    """Ajoute la durée de lecture à la vue (on garde la plus longue reçue)."""
    pid = str(payload.get("pid") or "")[:32]
    try:
        d = int(float(payload.get("d") or 0))
    except (TypeError, ValueError):
        return False
    if not pid or d <= 0:
        return False
    d = min(d, MAX_DURATION_MS)
    since = datetime.now(timezone.utc) - timedelta(hours=12)
    db = SessionLocal()
    try:
        row = db.execute(
            select(GestionPageView)
            .where(GestionPageView.pid == pid, GestionPageView.ts >= since)
            .order_by(GestionPageView.id.desc())
            .limit(1)
        ).scalar_one_or_none()
        if not row:
            return False
        if (row.duration_ms or 0) < d:
            row.duration_ms = d
            db.commit()
        return True
    finally:
        db.close()


# ── Routes ──

@router.post("/collect", include_in_schema=False)
async def collect(request: Request):
    ua = request.headers.get("user-agent", "")
    if is_bot(ua):
        return Response(status_code=204)
    try:
        body = await request.body()
        payload = json.loads(body[:4000] or b"{}")
        if not isinstance(payload, dict):
            raise ValueError
    except (ValueError, UnicodeDecodeError):
        return Response(status_code=204)
    try:
        if payload.get("t") == "leave":
            record_leave(payload)
        else:
            record_view(payload, ua, client_ip(request))
    except Exception as e:  # la mesure ne doit jamais renvoyer d'erreur au site
        print(f"⚠️ tracking : {e}")
    return Response(status_code=204)


@router.get("/p.gif", include_in_schema=False)
def pixel(request: Request, u: str = "", r: str = ""):
    ua = request.headers.get("user-agent", "")
    if not is_bot(ua):
        try:
            record_view({"u": u or request.headers.get("referer", ""), "r": r}, ua, client_ip(request))
        except Exception as e:
            print(f"⚠️ tracking gif : {e}")
    return Response(content=_GIF, media_type="image/gif", headers={"Cache-Control": "no-store"})


SCRIPT = r"""(function(){
if(window.__nvTrack)return;window.__nvTrack=1;
var API="__API__/t/collect";
try{if(localStorage.getItem("navire_no_track")==="1")return;}catch(e){}
if(navigator.webdriver)return;
function rid(){return Math.random().toString(36).slice(2,10)+Date.now().toString(36);}
var sid;try{sid=sessionStorage.getItem("nv_sid");if(!sid){sid=rid();sessionStorage.setItem("nv_sid",sid);}}catch(e){sid=rid();}
function send(o){var b=JSON.stringify(o);try{if(navigator.sendBeacon&&navigator.sendBeacon(API,new Blob([b],{type:"text/plain"})))return;}catch(e){}
try{fetch(API,{method:"POST",body:b,keepalive:true,mode:"no-cors",headers:{"Content-Type":"text/plain"}});}catch(e){}}
function logged(){try{return localStorage.getItem("navire_token")?1:0;}catch(e){return 0;}}
var cur=null,last=null,acc=0,since=0,first=true;
function visible(){return document.visibilityState!=="hidden";}
function elapsed(){return acc+(since?Date.now()-since:0);}
function flush(){if(cur){var d=elapsed();if(d>0)send({t:"leave",pid:cur,d:d});}}
function view(){var p=location.pathname;if(p===last)return;flush();last=p;cur=rid();acc=0;since=visible()?Date.now():0;
send({t:"pv",pid:cur,sid:sid,u:location.href,r:first?document.referrer:"",w:screen.width,l:logged()});first=false;}
document.addEventListener("visibilitychange",function(){if(visible()){if(!since)since=Date.now();}else{if(since){acc+=Date.now()-since;since=0;}flush();}});
window.addEventListener("pagehide",flush);
["pushState","replaceState"].forEach(function(k){var o=history[k];history[k]=function(){var r=o.apply(this,arguments);setTimeout(view,0);return r;};});
window.addEventListener("popstate",function(){setTimeout(view,0);});
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",view);else view();
})();
"""


@router.get("/navire.js", include_in_schema=False)
def script():
    return Response(
        content=SCRIPT.replace("__API__", PUBLIC_API_URL),
        media_type="application/javascript; charset=utf-8",
        headers={"Cache-Control": "public, max-age=3600"},
    )
