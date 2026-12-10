"""
MEOLES — prise de rendez-vous (app/meoles_site/rdv_routes.py).

Lancer : pytest tests/test_meoles_rdv.py
"""

import os
from datetime import date, timedelta

import pytest

for k, v in {
    "OPENAI_API_KEY": "x", "BREVO_API_KEY_MEOLES": "x",
    "STRIPE_SECRET_KEY_MEOLES": "x", "STRIPE_WEBHOOK_SECRET_MEOLES": "x",
    "STRIPE_SECRET_KEY": "sk_test_x", "STRIPE_WEBHOOK_SECRET": "whsec_x",
    "DATABASE_URL": "sqlite:///./test_prepa_adjuris.db",
}.items():
    os.environ.setdefault(k, v)

from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture(scope="module")
def client():
    import app.main as main
    return TestClient(main.app)


@pytest.fixture(autouse=True)
def sent(monkeypatch):
    from app.meoles_site import rdv_routes
    out = []
    monkeypatch.setattr(rdv_routes, "_brevo_send", out.append)
    rdv_routes._hits.clear()
    return out


def _body(**kw):
    b = {
        "prenom": "Léa", "nom": "Martin", "email": "lea@example.com", "telephone": "0600000000",
        "motif": "Création sur-mesure", "mode": "Atelier",
        "date": (date.today() + timedelta(days=3)).isoformat(), "creneau": "Après-midi",
        "message": "Une bague <b>gravée</b>", "consent": True,
    }
    b.update(kw)
    return b


def test_submit_sends_admin_and_client_mail(client, sent):
    r = client.post("/meoles/rdv/submit", json=_body())
    assert r.status_code == 200 and r.json()["ref"].startswith("RDV-")
    assert len(sent) == 2
    admin, cli = sent
    assert admin["to"][0]["email"] == "meoles.shop@gmail.com"
    assert admin["replyTo"]["email"] == "lea@example.com"
    assert "&lt;b&gt;gravée&lt;/b&gt;" in admin["htmlContent"]  # échappé
    assert cli["to"][0]["email"] == "lea@example.com"


@pytest.mark.parametrize("kw,err", [
    ({"email": "pas-un-mail"}, "Email invalide"),
    ({"consent": False}, "Consentement requis"),
    ({"motif": "Hack"}, "Motif invalide"),
    ({"date": "2000-01-01"}, "La date est passée"),
    ({"prenom": "  "}, "Prénom manquant"),
])
def test_validation(client, sent, kw, err):
    r = client.post("/meoles/rdv/submit", json=_body(**kw))
    assert r.status_code == 400 and r.json()["error"] == err
    assert sent == []


def test_honeypot_silently_ignored(client, sent):
    r = client.post("/meoles/rdv/submit", json=_body(website="spam"))
    assert r.status_code == 200 and sent == []


def test_rate_limit(client):
    codes = [client.post("/meoles/rdv/submit", json=_body()).status_code for _ in range(6)]
    assert codes[:5] == [200] * 5 and codes[5] == 429


def test_cors_carrd_allowed_other_refused(client):
    h = {"Origin": "https://meoles.carrd.co", "Access-Control-Request-Method": "POST",
         "Access-Control-Request-Headers": "content-type"}
    r = client.options("/meoles/rdv/submit", headers=h)
    assert r.headers.get("access-control-allow-origin") == "https://meoles.carrd.co"
    r = client.options("/meoles/rdv/submit", headers={**h, "Origin": "https://evil.example"})
    assert r.headers.get("access-control-allow-origin") is None
