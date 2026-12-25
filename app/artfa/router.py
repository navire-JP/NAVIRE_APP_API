"""
app/artfa/router.py
===================
API du site ArtFa, montée sous /artfa.

Public
  GET    /artfa/site                    réglages du site (sections, textes, images)
  GET    /artfa/artworks                œuvres publiées (?energy=lapis&status=disponible&limit=6)
  GET    /artfa/artworks/{slug}
  GET    /artfa/posts                   articles publiés (?limit=3)
  GET    /artfa/posts/{slug}
  POST   /artfa/requests                formulaire en étapes / précommande / sur-mesure

Console (en-tête X-ArtFa-Code = variable ARTFA_ADMIN_CODE, sans valeur par défaut)
  POST   /artfa/admin/login
  GET    /artfa/admin/stats
  GET    /artfa/admin/requests          ?status=nouvelle
  PATCH  /artfa/admin/requests/{id}
  DELETE /artfa/admin/requests/{id}
  GET    /artfa/admin/artworks          (brouillons compris)
  POST   /artfa/admin/artworks
  PUT    /artfa/admin/artworks/{id}
  DELETE /artfa/admin/artworks/{id}
  GET    /artfa/admin/posts
  POST   /artfa/admin/posts
  PUT    /artfa/admin/posts/{id}
  DELETE /artfa/admin/posts/{id}
  PUT    /artfa/admin/site
"""

from __future__ import annotations

import hmac
import html
import logging
import os
import re
import time
import unicodedata
from collections import defaultdict, deque
from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, insert, select, update
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.artfa.media import host_image, host_images, host_in
from app.artfa.content import DEFAULT_ARTWORKS, DEMO_ARTWORKS, DEMO_POSTS, STONE_KEYS, site_with_defaults
from app.artfa.tables import artworks, posts, requests, settings

logger = logging.getLogger("artfa")

router = APIRouter(prefix="/artfa", tags=["artfa"])

NOTIFY_EMAIL = os.getenv("ARTFA_NOTIFY_EMAIL", "")

ARTWORK_STATUSES = {"disponible", "precommande", "reserve", "vendu", "sur_demande"}
REQUEST_KINDS = {"oeuvre", "sur_mesure", "precommande", "seance", "autre"}
REQUEST_STATUSES = {"nouvelle", "en_cours", "traitee", "archivee"}
CONTACT_PREFS = {"email", "telephone", "whatsapp"}

MAX_IMAGES = 8
MAX_IMAGE_CHARS = 2_500_000  # une image compressée par la console pèse ~200-600 Ko en data URL


# ════════════════════════════════════════════════════════════════════════
# Utilitaires
# ════════════════════════════════════════════════════════════════════════

def _now() -> datetime:
    return datetime.now(timezone.utc)


def _dump(model: BaseModel, **kw) -> dict:
    """Compatibilité Pydantic v1 / v2."""
    return model.model_dump(**kw) if hasattr(model, "model_dump") else model.dict(**kw)


def _row(r) -> dict:
    d = dict(r._mapping)
    for k, v in d.items():
        if isinstance(v, datetime):
            d[k] = (v if v.tzinfo else v.replace(tzinfo=timezone.utc)).isoformat()
    return d


def slugify(text: str) -> str:
    s = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower()
    return s[:120] or "sans-titre"


def _unique_slug(db: Session, table, title: str, exclude_id: int | None = None) -> str:
    base = slugify(title)
    slug, n = base, 2
    while True:
        q = select(table.c.id).where(table.c.slug == slug)
        if exclude_id is not None:
            q = q.where(table.c.id != exclude_id)
        if db.execute(q).first() is None:
            return slug
        slug, n = f"{base}-{n}", n + 1


def _clean_energies(values: list[str] | None) -> list[str]:
    out: list[str] = []
    for v in values or []:
        if v in STONE_KEYS and v not in out:
            out.append(v)
    return out


def _clean_images(values: list[str] | None) -> list[str]:
    out: list[str] = []
    for v in (values or [])[:MAX_IMAGES]:
        v = (v or "").strip()
        if not v:
            continue
        if not (v.startswith("https://") or v.startswith("data:image/")):
            raise HTTPException(422, "Chaque image doit être une URL https:// ou une image importée.")
        if len(v) > MAX_IMAGE_CHARS:
            raise HTTPException(413, "Image trop lourde : réimporte-la depuis la console (elle sera compressée).")
        out.append(v)
    return out


# ── Code d'accès de la console, avec frein aux essais répétés ──────────
_failed: dict[str, deque] = defaultdict(deque)
_FAIL_WINDOW, _FAIL_MAX = 600, 10


def _client_ip(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for", "")
    return (fwd.split(",")[0].strip() if fwd else "") or (request.client.host if request.client else "?")


def require_admin(request: Request, x_artfa_code: str = Header(default="")) -> None:
    expected = os.getenv("ARTFA_ADMIN_CODE", "").strip()
    if not expected:  # jamais de code par défaut : le dépôt est public
        raise HTTPException(503, "Console fermée : la variable ARTFA_ADMIN_CODE n'est pas définie.")
    ip = _client_ip(request)
    q = _failed[ip]
    now = time.monotonic()
    while q and now - q[0] > _FAIL_WINDOW:
        q.popleft()
    if len(q) >= _FAIL_MAX:
        raise HTTPException(429, "Trop d'essais. Réessaie dans quelques minutes.")
    if not hmac.compare_digest(x_artfa_code.strip().upper().encode(), expected.upper().encode()):
        q.append(now)
        raise HTTPException(401, "Code d'accès invalide.")


# ── Frein aux envois du formulaire public ──────────────────────────────
_sent: dict[str, deque] = defaultdict(deque)
_SEND_WINDOW, _SEND_MAX = 600, 6


def _check_send_rate(ip: str) -> None:
    q = _sent[ip]
    now = time.monotonic()
    while q and now - q[0] > _SEND_WINDOW:
        q.popleft()
    if len(q) >= _SEND_MAX:
        raise HTTPException(429, "Plusieurs demandes viennent d'être envoyées. Réessaie un peu plus tard.")
    q.append(now)


# ════════════════════════════════════════════════════════════════════════
# Schémas
# ════════════════════════════════════════════════════════════════════════

class ArtworkIn(BaseModel):
    title: str = Field(..., min_length=1, max_length=160)
    description: str = ""
    energies: list[str] = []
    technique: str = ""
    dimensions: str = ""
    year: Optional[int] = None
    price_cents: Optional[int] = Field(default=None, ge=0)
    status: str = "disponible"
    preorder_note: str = ""
    images: list[str] = []
    featured: bool = False
    published: bool = True
    position: int = 0


class PostIn(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    excerpt: str = ""
    body: str = ""
    cover: str = ""
    energies: list[str] = []
    published: bool = True
    published_at: Optional[datetime] = None


class RequestIn(BaseModel):
    kind: str = "autre"
    answers: dict[str, Any] = {}
    artwork_slug: str = ""
    name: str = Field(default="", max_length=120)
    email: str = Field(default="", max_length=200)
    phone: str = Field(default="", max_length=40)
    contact_pref: str = "email"
    website: str = ""  # piège à robots : doit rester vide


class RequestPatch(BaseModel):
    status: Optional[str] = None
    admin_note: Optional[str] = None


class SiteIn(BaseModel):
    site: dict[str, Any]


# ════════════════════════════════════════════════════════════════════════
# Lecture publique
# ════════════════════════════════════════════════════════════════════════

def _load_site(db: Session) -> dict:
    r = db.execute(select(settings.c.value).where(settings.c.key == "site")).first()
    return site_with_defaults(r[0] if r else None)


@router.get("/site")
def get_site(db: Session = Depends(get_db)):
    return _load_site(db)


@router.get("/artworks")
def list_artworks(
    energy: str = Query(default=""),
    status: str = Query(default=""),
    limit: int = Query(default=200, ge=1, le=500),
    db: Session = Depends(get_db),
):
    q = select(artworks).where(artworks.c.published.is_(True))
    if status:
        q = q.where(artworks.c.status == status)
    q = q.order_by(artworks.c.position.desc(), artworks.c.created_at.desc(), artworks.c.id.desc())
    rows = [_row(r) for r in db.execute(q).all()]
    if energy:  # filtre JSON fait en Python : portable Postgres / SQLite
        rows = [r for r in rows if energy in (r.get("energies") or [])]
    return rows[:limit]


@router.get("/artworks/{slug}")
def get_artwork(slug: str, db: Session = Depends(get_db)):
    r = db.execute(select(artworks).where(artworks.c.slug == slug, artworks.c.published.is_(True))).first()
    if not r:
        raise HTTPException(404, "Œuvre introuvable.")
    return _row(r)


@router.get("/posts")
def list_posts(limit: int = Query(default=50, ge=1, le=200), db: Session = Depends(get_db)):
    q = (
        select(posts)
        .where(posts.c.published.is_(True), posts.c.published_at <= _now())
        .order_by(posts.c.published_at.desc(), posts.c.id.desc())
        .limit(limit)
    )
    return [_row(r) for r in db.execute(q).all()]


@router.get("/posts/{slug}")
def get_post(slug: str, db: Session = Depends(get_db)):
    r = db.execute(select(posts).where(posts.c.slug == slug, posts.c.published.is_(True))).first()
    if not r:
        raise HTTPException(404, "Article introuvable.")
    return _row(r)


# ════════════════════════════════════════════════════════════════════════
# Formulaire public
# ════════════════════════════════════════════════════════════════════════

KIND_LABELS = {
    "oeuvre": "Achat d'une œuvre",
    "sur_mesure": "Œuvre sur mesure",
    "precommande": "Précommande",
    "seance": "Séance énergétique",
    "autre": "Autre demande",
}


def _notify(to: str, payload: dict) -> None:
    """Prévient l'artiste par email (Brevo, via le service existant). Silencieux en cas d'échec."""
    try:
        from app.services.email import send_mail
    except Exception:  # noqa: BLE001
        return
    rows = "".join(
        f"<tr><td style='padding:4px 12px 4px 0;color:#6b7280'>{html.escape(str(k))}</td>"
        f"<td style='padding:4px 0'>{html.escape(', '.join(v) if isinstance(v, list) else str(v))}</td></tr>"
        for k, v in (payload.get("answers") or {}).items()
        if v not in (None, "", [])
    )
    who = html.escape(payload.get("name") or "Quelqu'un")
    body = f"""
<div style="font-family:Inter,Arial,sans-serif;max-width:560px;margin:auto;color:#0b1b3a">
  <p style="font-size:12px;letter-spacing:.12em;text-transform:uppercase;color:#e8702a">Beta Art · nouvelle demande</p>
  <h2 style="margin:4px 0 16px">{html.escape(KIND_LABELS.get(payload['kind'], 'Demande'))}</h2>
  <p><strong>{who}</strong> · {html.escape(payload.get('email') or '')} {html.escape(payload.get('phone') or '')}
  (préférence : {html.escape(payload.get('contact_pref') or 'email')})</p>
  {f"<p>Œuvre : <strong>{html.escape(payload['artwork_title'])}</strong></p>" if payload.get('artwork_title') else ''}
  <table style="font-size:14px;border-collapse:collapse">{rows}</table>
  <p style="margin-top:20px;font-size:13px;color:#6b7280">À traiter depuis la console Beta Art (/admin).</p>
</div>"""
    try:
        send_mail(to, f"Beta Art : {KIND_LABELS.get(payload['kind'], 'Nouvelle demande')}", body)
    except Exception as exc:  # noqa: BLE001
        logger.warning("[artfa] notification email impossible : %s", exc)


@router.post("/requests", status_code=201)
def create_request(
    body: RequestIn,
    request: Request,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
):
    if body.website:  # robot : on fait semblant d'accepter
        return {"ok": True}
    _check_send_rate(_client_ip(request))

    email = body.email.strip()
    phone = re.sub(r"[^\d+ ]", "", body.phone).strip()
    if not email and not phone:
        raise HTTPException(422, "Laisse un email ou un numéro pour qu'on puisse te répondre.")
    if email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise HTTPException(422, "Cet email ne semble pas valide.")
    if phone and len(re.sub(r"\D", "", phone)) < 8:
        raise HTTPException(422, "Ce numéro ne semble pas complet.")

    kind = body.kind if body.kind in REQUEST_KINDS else "autre"
    artwork_id, artwork_title = None, ""
    if body.artwork_slug:
        a = db.execute(select(artworks.c.id, artworks.c.title).where(artworks.c.slug == body.artwork_slug)).first()
        if a:
            artwork_id, artwork_title = a.id, a.title

    # On borne la taille des réponses libres.
    answers = {str(k)[:60]: (v[:2000] if isinstance(v, str) else v) for k, v in list(body.answers.items())[:30]}
    values = dict(
        kind=kind,
        answers=answers,
        artwork_id=artwork_id,
        artwork_title=artwork_title,
        name=body.name.strip()[:120],
        email=email,
        phone=phone,
        contact_pref=body.contact_pref if body.contact_pref in CONTACT_PREFS else "email",
        status="nouvelle",
        created_at=_now(),
        updated_at=_now(),
    )
    new_id = db.execute(insert(requests).values(**values)).inserted_primary_key[0]
    db.commit()

    to = NOTIFY_EMAIL or (_load_site(db).get("brand") or {}).get("email") or ""
    if to:
        background.add_task(_notify, to, values)
    return {"ok": True, "id": new_id}


# ════════════════════════════════════════════════════════════════════════
# Console d'administration
# ════════════════════════════════════════════════════════════════════════

admin = APIRouter(prefix="/admin", dependencies=[Depends(require_admin)])


@admin.post("/login")
def admin_login():
    return {"ok": True}


@admin.get("/stats")
def admin_stats(db: Session = Depends(get_db)):
    def count(table, *where):
        return db.execute(select(func.count()).select_from(table).where(*where)).scalar() or 0

    return {
        "artworks": count(artworks),
        "available": count(artworks, artworks.c.status == "disponible"),
        "preorders": count(artworks, artworks.c.status == "precommande"),
        "posts": count(posts),
        "requests_new": count(requests, requests.c.status == "nouvelle"),
        "requests_total": count(requests),
    }


# ── Demandes ───────────────────────────────────────────────────────────
@admin.get("/requests")
def admin_requests(status: str = Query(default=""), db: Session = Depends(get_db)):
    q = select(requests).order_by(requests.c.created_at.desc(), requests.c.id.desc())
    if status:
        q = q.where(requests.c.status == status)
    return [_row(r) for r in db.execute(q).all()]


@admin.patch("/requests/{rid}")
def admin_patch_request(rid: int, body: RequestPatch, db: Session = Depends(get_db)):
    vals: dict[str, Any] = {"updated_at": _now()}
    if body.status is not None:
        if body.status not in REQUEST_STATUSES:
            raise HTTPException(422, "Statut inconnu.")
        vals["status"] = body.status
    if body.admin_note is not None:
        vals["admin_note"] = body.admin_note[:4000]
    res = db.execute(update(requests).where(requests.c.id == rid).values(**vals))
    db.commit()
    if not res.rowcount:
        raise HTTPException(404, "Demande introuvable.")
    return _row(db.execute(select(requests).where(requests.c.id == rid)).first())


@admin.delete("/requests/{rid}")
def admin_delete_request(rid: int, db: Session = Depends(get_db)):
    db.execute(delete(requests).where(requests.c.id == rid))
    db.commit()
    return {"ok": True}


# ── Œuvres ─────────────────────────────────────────────────────────────
def _artwork_values(body: ArtworkIn) -> dict:
    data = _dump(body)
    if data["status"] not in ARTWORK_STATUSES:
        raise HTTPException(422, "Statut d'œuvre inconnu.")
    data["energies"] = _clean_energies(data["energies"])
    data["images"] = host_images(_clean_images(data["images"]))
    data["title"] = data["title"].strip()
    return data


@admin.get("/artworks")
def admin_artworks(db: Session = Depends(get_db)):
    q = select(artworks).order_by(artworks.c.position.desc(), artworks.c.created_at.desc(), artworks.c.id.desc())
    return [_row(r) for r in db.execute(q).all()]


@admin.post("/artworks", status_code=201)
def admin_create_artwork(body: ArtworkIn, db: Session = Depends(get_db)):
    vals = _artwork_values(body)
    vals.update(slug=_unique_slug(db, artworks, vals["title"]), created_at=_now(), updated_at=_now())
    new_id = db.execute(insert(artworks).values(**vals)).inserted_primary_key[0]
    db.commit()
    return _row(db.execute(select(artworks).where(artworks.c.id == new_id)).first())


@admin.put("/artworks/{aid}")
def admin_update_artwork(aid: int, body: ArtworkIn, db: Session = Depends(get_db)):
    vals = _artwork_values(body)
    vals.update(slug=_unique_slug(db, artworks, vals["title"], exclude_id=aid), updated_at=_now())
    res = db.execute(update(artworks).where(artworks.c.id == aid).values(**vals))
    db.commit()
    if not res.rowcount:
        raise HTTPException(404, "Œuvre introuvable.")
    return _row(db.execute(select(artworks).where(artworks.c.id == aid)).first())


@admin.delete("/artworks/{aid}")
def admin_delete_artwork(aid: int, db: Session = Depends(get_db)):
    db.execute(delete(artworks).where(artworks.c.id == aid))
    db.commit()
    return {"ok": True}


# ── Articles ───────────────────────────────────────────────────────────
def _post_values(body: PostIn) -> dict:
    data = _dump(body)
    data["energies"] = _clean_energies(data["energies"])
    data["cover"] = host_image((_clean_images([data["cover"]]) or [""])[0]) if data["cover"] else ""
    data["title"] = data["title"].strip()
    if not data.get("published_at"):
        data.pop("published_at", None)
    return data


@admin.get("/posts")
def admin_posts(db: Session = Depends(get_db)):
    q = select(posts).order_by(posts.c.published_at.desc(), posts.c.id.desc())
    return [_row(r) for r in db.execute(q).all()]


@admin.post("/posts", status_code=201)
def admin_create_post(body: PostIn, db: Session = Depends(get_db)):
    vals = _post_values(body)
    vals.setdefault("published_at", _now())
    vals.update(slug=_unique_slug(db, posts, vals["title"]), created_at=_now(), updated_at=_now())
    new_id = db.execute(insert(posts).values(**vals)).inserted_primary_key[0]
    db.commit()
    return _row(db.execute(select(posts).where(posts.c.id == new_id)).first())


@admin.put("/posts/{pid}")
def admin_update_post(pid: int, body: PostIn, db: Session = Depends(get_db)):
    vals = _post_values(body)
    vals.update(slug=_unique_slug(db, posts, vals["title"], exclude_id=pid), updated_at=_now())
    res = db.execute(update(posts).where(posts.c.id == pid).values(**vals))
    db.commit()
    if not res.rowcount:
        raise HTTPException(404, "Article introuvable.")
    return _row(db.execute(select(posts).where(posts.c.id == pid)).first())


@admin.delete("/posts/{pid}")
def admin_delete_post(pid: int, db: Session = Depends(get_db)):
    db.execute(delete(posts).where(posts.c.id == pid))
    db.commit()
    return {"ok": True}


# ── Réglages du site ───────────────────────────────────────────────────
@admin.put("/site")
def admin_save_site(body: SiteIn, db: Session = Depends(get_db)):
    site = host_in(site_with_defaults(body.site))
    for s in site.get("sections", []):
        s["visible"] = bool(s.get("visible", True))
    exists = db.execute(select(settings.c.key).where(settings.c.key == "site")).first()
    if exists:
        db.execute(update(settings).where(settings.c.key == "site").values(value=site, updated_at=_now()))
    else:
        db.execute(insert(settings).values(key="site", value=site, updated_at=_now()))
    db.commit()
    return site


router.include_router(admin)


# ════════════════════════════════════════════════════════════════════════
# Contenu de démonstration (premier démarrage)
# ════════════════════════════════════════════════════════════════════════

_DEFAULTS_FLAG = "default_artworks_v1"


def seed_artfa_defaults() -> None:
    """Insère les œuvres par défaut une seule fois (repère dans artfa_settings) : une œuvre
    supprimée par l'artiste ne revient jamais. Rien si des œuvres existent déjà. Ne lève jamais."""
    try:
        from app.db.database import SessionLocal

        with SessionLocal() as db:
            if db.execute(select(settings.c.key).where(settings.c.key == _DEFAULTS_FLAG)).first():
                return
            if not db.execute(select(func.count()).select_from(artworks)).scalar():
                for a in DEFAULT_ARTWORKS:
                    vals = {"description": "", "technique": "", "dimensions": "", "preorder_note": "",
                            "images": [], "featured": False, "published": True, "position": 0, **a}
                    vals.update(slug=_unique_slug(db, artworks, a["title"]), created_at=_now(), updated_at=_now())
                    db.execute(insert(artworks).values(**vals))
            db.execute(insert(settings).values(key=_DEFAULTS_FLAG, value={"done": True}, updated_at=_now()))
            db.commit()
    except Exception as exc:  # noqa: BLE001
        logger.error("[artfa] œuvres par défaut non insérées : %s", exc)


def seed_artfa_demo() -> None:
    """Contenu de démonstration, seulement si ARTFA_SEED_DEMO=1 et tables vides. Ne lève jamais."""
    if os.getenv("ARTFA_SEED_DEMO", "0") != "1":
        return
    try:
        from app.db.database import SessionLocal  # type: ignore
    except Exception:  # noqa: BLE001
        SessionLocal = None  # noqa: N806
    try:
        if SessionLocal is None:
            from app.db.database import engine
            db = Session(engine)
        else:
            db = SessionLocal()
        try:
            if not db.execute(select(func.count()).select_from(artworks)).scalar():
                for i, a in enumerate(DEMO_ARTWORKS):
                    vals = {"description": "", "technique": "", "dimensions": "", "preorder_note": "",
                            "images": [], "featured": False, "published": True, "position": 0, **a}
                    vals.update(slug=_unique_slug(db, artworks, a["title"]), created_at=_now(), updated_at=_now())
                    db.execute(insert(artworks).values(**vals))
                    db.commit()
            if not db.execute(select(func.count()).select_from(posts)).scalar():
                for p in DEMO_POSTS:
                    vals = {"cover": "", "published": True, **p}
                    vals.update(slug=_unique_slug(db, posts, p["title"]), published_at=_now(),
                                created_at=_now(), updated_at=_now())
                    db.execute(insert(posts).values(**vals))
                    db.commit()
        finally:
            db.close()
    except Exception as exc:  # noqa: BLE001
        logger.error("[artfa] contenu de démonstration non inséré : %s", exc)
