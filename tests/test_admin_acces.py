"""
Accès admin : personne ne se promeut soi-même, l'ancien code écrit en dur est
refusé, le jeton d'un compte is_admin suffit, une variable absente ferme l'accès.

Lancer : pytest tests/test_admin_acces.py
"""

import os
import uuid
from pathlib import Path

import pytest

for k, v in {
    "OPENAI_API_KEY": "x", "BREVO_API_KEY_MEOLES": "x",
    "STRIPE_SECRET_KEY_MEOLES": "x", "STRIPE_WEBHOOK_SECRET_MEOLES": "x",
    "STRIPE_SECRET_KEY": "sk_test_x", "STRIPE_WEBHOOK_SECRET": "whsec_x",
    "DATABASE_URL": "sqlite:///./test_prepa_adjuris.db",
}.items():
    os.environ.setdefault(k, v)

from fastapi.testclient import TestClient  # noqa: E402

# Anciennes valeurs, publiques dans l'historique du dépôt : jamais réutilisables.
ANCIEN_CODE = "THORKISHERE"
ANCIEN_CODE_ARTFA = "NAWRES"


@pytest.fixture(scope="module")
def client():
    import app.main as main
    from app.db.database import Base, engine

    engine.dispose()
    Base.metadata.create_all(engine)
    yield TestClient(main.app)
    engine.dispose()


def _compte(admin=False):
    """(id, email, en-têtes) d'un compte neuf."""
    from app.core.security import create_access_token
    from app.db.database import SessionLocal
    from app.db.models import User

    tag = uuid.uuid4().hex[:8]
    with SessionLocal() as db:
        u = User(email=f"acces-{tag}@test.fr", username=f"acces_{tag}", is_admin=admin)
        db.add(u)
        db.commit()
        return u.id, u.email, {"Authorization": f"Bearer {create_access_token(str(u.id))}"}


def _is_admin(uid):
    from app.db.database import SessionLocal
    from app.db.models import User

    with SessionLocal() as db:
        return db.get(User, uid).is_admin


def _routes_gardees():
    """Toutes les routes protégées par verify_admin_code : (méthode, chemin)."""
    import app.main as main
    from app.routers.admin import verify_admin_code

    def depend(d):
        return any(s.call is verify_admin_code or depend(s) for s in d.dependencies)

    return [
        (m, r.path)
        for r in main.app.routes if hasattr(r, "dependant") and depend(r.dependant)
        for m in r.methods
    ]


# ── Promotion ──

def test_un_compte_ordinaire_ne_peut_pas_se_promouvoir(client):
    uid, _, h = _compte()
    url = f"/admin/users/{uid}/set-admin"
    assert client.post(url, json={"is_admin": True}).status_code == 401
    assert client.post(url, json={"is_admin": True}, headers=h).status_code == 403
    for code in (ANCIEN_CODE, os.environ["ADMIN_CODE"]):  # le code n'ouvre pas la promotion
        r = client.post(url, json={"is_admin": True}, headers={**h, "X-Admin-Code": code})
        assert r.status_code == 403
    assert _is_admin(uid) is False


def test_un_compte_ordinaire_ne_peut_promouvoir_personne(client):
    _, _, h = _compte()
    autre, _, _ = _compte()
    assert client.post(f"/admin/users/{autre}/set-admin", json={"is_admin": True}, headers=h).status_code == 403
    assert _is_admin(autre) is False


def test_un_admin_promeut_et_revoque(client):
    _, _, admin = _compte(admin=True)
    uid, _, _ = _compte()
    url = f"/admin/users/{uid}/set-admin"
    assert client.post(url, json={"is_admin": True}, headers=admin).status_code == 200
    assert _is_admin(uid) is True
    assert client.post(url, json={"is_admin": False}, headers=admin).status_code == 200
    assert _is_admin(uid) is False


def test_amorcage_du_premier_admin_par_api_key(client, monkeypatch):
    uid, email, _ = _compte()

    def appel(cle):
        return client.post("/admin/make-admin", params={"email": email}, headers={"X-Api-Key": cle}).status_code

    monkeypatch.delenv("API_KEY", raising=False)
    assert appel("") == 401
    monkeypatch.setenv("API_KEY", "cle-de-test")
    assert appel("fausse") == 401
    assert _is_admin(uid) is False
    assert appel("cle-de-test") == 200
    assert _is_admin(uid) is True


# ── Code admin ──

def test_toutes_les_routes_refusent_l_ancien_code_et_un_compte_ordinaire(client):
    _, _, h = _compte()
    routes = _routes_gardees()
    chemins = {p for _, p in routes}
    assert {"/admin/users", "/admin/set-subscription", "/admin/set-prepa", "/navire/admin/ingest/lib",
            "/navire/admin/index-status", "/prepa/adjuris/admin/etudiants", "/lib/admin/documents"} <= chemins
    for methode, chemin in routes:
        url = chemin.replace("{", "").replace("}", "")
        assert client.request(methode, url).status_code == 401, (methode, chemin)
        assert client.request(methode, url, headers={"X-Admin-Code": ANCIEN_CODE}).status_code == 401, (methode, chemin)
        assert client.request(methode, url, headers={**h, "X-Admin-Code": ANCIEN_CODE}).status_code == 403, (methode, chemin)


def test_jeton_admin_suffit_meme_avec_l_ancien_code(client):
    """La console Framer déjà publiée envoie encore l'ancien en-tête : le jeton prime."""
    _, _, admin = _compte(admin=True)
    assert client.get("/admin/users", headers=admin).status_code == 200
    assert client.get("/admin/users", headers={**admin, "X-Admin-Code": ANCIEN_CODE}).status_code == 200
    assert client.get("/navire/admin/index-status", headers=admin).status_code == 200


def test_code_lu_dans_l_environnement(client, monkeypatch):
    def appel(code):
        return client.get("/admin/users", headers={"X-Admin-Code": code}).status_code

    monkeypatch.setenv("ADMIN_CODE", "nouvelle-valeur")
    assert appel("nouvelle-valeur") == 200
    assert appel(ANCIEN_CODE) == 401
    assert appel("é".encode("latin-1")) == 401  # pas d'erreur 500 hors ASCII
    for vide in ("", "   "):
        monkeypatch.setenv("ADMIN_CODE", vide)
        assert appel(vide) == 401
        assert appel(ANCIEN_CODE) == 401
    monkeypatch.delenv("ADMIN_CODE")
    assert appel("") == 401
    assert appel(ANCIEN_CODE) == 401


# ── Beta Art ──

def test_artfa_sans_code_par_defaut(client, monkeypatch):
    from app.artfa import router

    def appel(code):
        router._failed.clear()
        return client.post("/artfa/admin/login", headers={"X-ArtFa-Code": code}).status_code

    assert appel(ANCIEN_CODE_ARTFA) == 401
    assert appel("é".encode("latin-1")) == 401
    assert appel(os.environ["ARTFA_ADMIN_CODE"]) == 200
    monkeypatch.delenv("ARTFA_ADMIN_CODE")
    assert appel(ANCIEN_CODE_ARTFA) == 503
    assert appel("") == 503


# ── Le dépôt est public ──

def test_aucun_code_en_clair_dans_le_depot():
    racine = Path(__file__).resolve().parent.parent
    for dossier in ("app", "embeds", "bot_discord"):
        for f in (racine / dossier).rglob("*"):
            if f.suffix in {".py", ".tsx", ".html", ".js", ".md"}:
                texte = f.read_text(encoding="utf-8", errors="ignore")
                assert ANCIEN_CODE not in texte and ANCIEN_CODE_ARTFA not in texte, f
