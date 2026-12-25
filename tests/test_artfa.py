"""
ArtFa : site public, console (code d'accès), formulaire de demande, CORS.

Lancer : pytest tests/test_artfa.py
"""

import os

import pytest

for k, v in {
    "OPENAI_API_KEY": "x", "BREVO_API_KEY_MEOLES": "x",
    "STRIPE_SECRET_KEY_MEOLES": "x", "STRIPE_WEBHOOK_SECRET_MEOLES": "x",
    "STRIPE_SECRET_KEY": "sk_test_x", "STRIPE_WEBHOOK_SECRET": "whsec_x",
    "DATABASE_URL": "sqlite:///./test_prepa_adjuris.db",
}.items():
    os.environ.setdefault(k, v)

from fastapi.testclient import TestClient  # noqa: E402

H = {"X-ArtFa-Code": os.environ["ARTFA_ADMIN_CODE"].lower()}  # le code n'est pas sensible à la casse


@pytest.fixture(scope="module")
def client():
    import app.main as main
    from sqlalchemy import delete

    from app.artfa import ensure_artfa_tables
    from app.artfa.tables import artworks, posts, requests, settings
    from app.db.database import engine

    engine.dispose()
    ensure_artfa_tables()
    with engine.begin() as conn:
        for t in (requests, artworks, posts, settings):
            conn.execute(delete(t))
    yield TestClient(main.app)
    engine.dispose()


@pytest.fixture(autouse=True)
def _isolation(monkeypatch):
    from app.artfa import router
    from app.services import email

    sent = []
    monkeypatch.setattr(email, "send_mail", lambda to, subject, html: sent.append((to, subject)) or True)
    monkeypatch.setattr(router, "NOTIFY_EMAIL", "atelier@example.com")
    router._failed.clear()
    router._sent.clear()
    yield sent


def test_site_vide_par_defaut(client):
    r = client.get("/artfa/site")
    assert r.status_code == 200
    assert r.json()["sections"][0]["id"] == "hero"
    assert r.json()["brand"]["name"] == "Beta Art"
    assert client.get("/artfa/artworks").json() == []  # aucun contenu de démo en production
    assert client.get("/artfa/posts").json() == []


def test_code_console(client):
    assert client.post("/artfa/admin/login").status_code == 401
    assert client.post("/artfa/admin/login", headers={"X-ArtFa-Code": "faux"}).status_code == 401
    assert client.post("/artfa/admin/login", headers=H).status_code == 200
    assert client.get("/artfa/admin/requests").status_code == 401


def test_oeuvres_et_articles(client):
    r = client.post("/artfa/admin/artworks", headers=H, json={
        "title": "Souffle d'azur", "energies": ["lapis", "x"], "price_cents": 120000,
        "status": "disponible", "dimensions": "80 × 80 cm", "images": ["https://ex.com/a.jpg"], "published": False,
    })
    assert r.status_code == 201, r.text
    a = r.json()
    assert a["slug"] == "souffle-d-azur" and a["energies"] == ["lapis"]
    assert client.get("/artfa/artworks").json() == []  # brouillon invisible
    r = client.put(f"/artfa/admin/artworks/{a['id']}", headers=H, json={
        **{k: a[k] for k in ("title", "energies", "price_cents", "status", "images")}, "published": True,
    })
    assert r.status_code == 200
    pub = client.get("/artfa/artworks").json()
    assert [x["slug"] for x in pub] == ["souffle-d-azur"]
    assert client.get("/artfa/artworks?energy=soleil").json() == []
    assert client.get("/artfa/artworks/souffle-d-azur").status_code == 200
    assert client.post("/artfa/admin/artworks", headers=H, json={"title": "x", "images": ["javascript:1"]}).status_code == 422
    assert client.post("/artfa/admin/artworks", headers=H, json={"title": "x", "status": "zz"}).status_code == 422

    r = client.post("/artfa/admin/posts", headers=H, json={"title": "Mon article", "body": "Bonjour", "published": True})
    assert r.status_code == 201
    assert [p["slug"] for p in client.get("/artfa/posts").json()] == ["mon-article"]


def test_reglages_du_site(client):
    site = client.get("/artfa/site").json()
    site["sections"][1]["visible"] = False
    site["hero"]["title"] = "Titre modifié"
    assert client.put("/artfa/admin/site", headers=H, json={"site": site}).status_code == 200
    s2 = client.get("/artfa/site").json()
    assert s2["hero"]["title"] == "Titre modifié" and s2["sections"][1]["visible"] is False


def test_demandes(client, _isolation):
    assert client.post("/artfa/requests", json={"kind": "seance"}).status_code == 422
    assert client.post("/artfa/requests", json={"kind": "seance", "email": "pas-un-mail"}).status_code == 422
    r = client.post("/artfa/requests", json={
        "kind": "precommande", "artwork_slug": "souffle-d-azur", "answers": {"format": "visio"},
        "name": "Léa", "email": "lea@example.com", "contact_pref": "email",
    })
    assert r.status_code == 201
    assert client.post("/artfa/requests", json={"kind": "sur_mesure", "phone": "06 12 34 56 78"}).status_code == 201
    assert client.post("/artfa/requests", json={"website": "spam", "email": "a@b.co"}).status_code == 201  # pot de miel
    reqs = client.get("/artfa/admin/requests", headers=H).json()
    assert len(reqs) == 2
    assert any(x["artwork_title"] == "Souffle d'azur" for x in reqs)
    assert len(_isolation) == 2 and _isolation[0][0] == "atelier@example.com"
    rid = reqs[0]["id"]
    assert client.patch(f"/artfa/admin/requests/{rid}", headers=H, json={"status": "en_cours", "admin_note": "rappeler"}).status_code == 200
    assert len(client.get("/artfa/admin/requests?status=nouvelle", headers=H).json()) == 1
    stats = client.get("/artfa/admin/stats", headers=H).json()
    assert stats["requests_total"] == 2


def test_limites(client):
    for _ in range(6):
        client.post("/artfa/requests", json={"email": "a@b.co"})
    assert client.post("/artfa/requests", json={"email": "a@b.co"}).status_code == 429
    for _ in range(10):
        client.post("/artfa/admin/login", headers={"X-ArtFa-Code": "mauvais"})
    assert client.post("/artfa/admin/login", headers=H).status_code == 429


def test_cors_separe(client):
    for origin in ("https://main-football-812037.framer.app", "https://abc123.framercanvas.com"):
        r = client.options("/artfa/admin/login", headers={
            "Origin": origin, "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "x-artfa-code"})
        assert r.status_code == 200 and r.headers.get("access-control-allow-origin") == origin
    r = client.get("/artfa/site", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in r.headers
    # les routes NAVIRE ne s'ouvrent pas au site ArtFa
    r = client.options("/auth/login", headers={"Origin": "https://main-football-812037.framer.app", "Access-Control-Request-Method": "POST"})
    assert r.headers.get("access-control-allow-origin") != "https://main-football-812037.framer.app"


def test_images_hebergees(monkeypatch):
    import sys
    import types

    from app.artfa import media

    calls = []
    uploader = types.SimpleNamespace(upload=lambda data, **kw: calls.append(kw) or {"secure_url": "https://res.cloudinary.com/x/artfa/a.jpg"})
    monkeypatch.setitem(sys.modules, "cloudinary", types.SimpleNamespace(uploader=uploader))
    monkeypatch.setitem(sys.modules, "cloudinary.uploader", uploader)
    monkeypatch.delenv("ARTFA_CLOUDINARY_URL", raising=False)
    monkeypatch.delenv("CLOUDINARY_URL", raising=False)
    data = "data:image/jpeg;base64,AAAA"
    assert media.host_image(data) == data  # sans Cloudinary : image gardée telle quelle
    monkeypatch.setenv("ARTFA_CLOUDINARY_URL", "cloudinary://key:secret@demo")
    site = {"hero": {"image": data}, "stones": [{"image": "https://ex.com/a.jpg"}], "n": 3}
    out = media.host_in(site)
    assert out["hero"]["image"].startswith("https://res.cloudinary.com/")
    assert out["stones"][0]["image"] == "https://ex.com/a.jpg" and out["n"] == 3
    assert calls[0]["folder"] == "artfa" and calls[0]["cloud_name"] == "demo"


def test_oeuvres_par_defaut(client):
    from sqlalchemy import delete

    from app.artfa.router import seed_artfa_defaults
    from app.artfa.tables import artworks, settings
    from app.db.database import engine

    with engine.begin() as conn:
        conn.execute(delete(artworks))
        conn.execute(delete(settings))
    seed_artfa_defaults()
    pub = client.get("/artfa/artworks").json()
    assert [a["title"] for a in pub] == ["Souffle d'encre", "Élan"]
    assert all(a["images"] and a["images"][0].startswith("https://") for a in pub)
    seed_artfa_defaults()  # second démarrage : rien de plus
    assert len(client.get("/artfa/artworks").json()) == 2
    with engine.begin() as conn:
        conn.execute(delete(artworks))
    seed_artfa_defaults()  # supprimées par l'artiste : elles ne reviennent pas
    assert client.get("/artfa/artworks").json() == []
