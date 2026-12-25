"""
MEOLES — commandes côté admin (app/meoles_site/admin_routes.py), Stripe simulé.

Lancer : pytest tests/test_meoles_admin.py
"""

import os
import uuid

import pytest

for k, v in {
    "OPENAI_API_KEY": "x", "BREVO_API_KEY_MEOLES": "x",
    "STRIPE_SECRET_KEY_MEOLES": "x", "STRIPE_WEBHOOK_SECRET_MEOLES": "x",
    "STRIPE_SECRET_KEY": "sk_test_x", "STRIPE_WEBHOOK_SECRET": "whsec_x",
    "DATABASE_URL": "sqlite:///./test_prepa_adjuris.db",
}.items():
    os.environ.setdefault(k, v)

import stripe  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

ROUTES = ["/meoles/admin/orders", "/meoles/admin/orders/cs_test_1"]


@pytest.fixture(scope="module")
def client():
    import app.main as main
    from app.db.database import Base, engine

    engine.dispose()
    Base.metadata.create_all(bind=engine)
    yield TestClient(main.app)
    engine.dispose()


def _headers(admin: bool) -> dict:
    from app.core.security import create_access_token
    from app.db.database import SessionLocal
    from app.db.models import User

    tag = uuid.uuid4().hex[:8]
    db = SessionLocal()
    try:
        u = User(email=f"meoles-{tag}@test.fr", username=f"meoles{tag}", is_admin=admin)
        db.add(u)
        db.commit()
        return {"Authorization": f"Bearer {create_access_token(str(u.id))}"}
    finally:
        db.close()


def _session(sid="cs_test_1", status="paid"):
    return {
        "id": sid, "object": "checkout.session", "created": 1700000000,
        "payment_status": status, "amount_total": 4500, "currency": "eur",
        "customer_details": {"name": "Cliente Test", "email": "cliente@example.com"},
        "shipping_details": {"address": {"city": "Lyon", "country": "FR"}},
        "line_items": {"object": "list", "data": [{
            "object": "item", "description": "Bague", "quantity": 1,
            "price": {"id": "price_inconnu", "object": "price", "unit_amount": 4500},
        }]},
    }


@pytest.fixture(autouse=True)
def stripe_calls(monkeypatch):
    """Remplace les appels Stripe et note ceux qui ont lieu."""
    calls = []

    def fake_list(**kw):
        calls.append(("list", kw))
        return stripe.ListObject.construct_from({
            "object": "list", "has_more": False,
            "data": [_session(), _session("cs_test_2", status="unpaid")],
        }, "x")

    def fake_retrieve(sid, **kw):
        calls.append(("retrieve", sid))
        return stripe.checkout.Session.construct_from(_session(sid), "x")

    monkeypatch.setattr(stripe.checkout.Session, "list", fake_list)
    monkeypatch.setattr(stripe.checkout.Session, "retrieve", fake_retrieve)
    return calls


@pytest.mark.parametrize("url", ROUTES)
@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer jeton-invalide"}])
def test_anonyme_refuse(client, stripe_calls, url, headers):
    assert client.get(url, headers=headers).status_code == 401
    assert stripe_calls == []


@pytest.mark.parametrize("url", ROUTES)
def test_compte_ordinaire_refuse(client, stripe_calls, url):
    assert client.get(url, headers=_headers(admin=False)).status_code == 403
    assert stripe_calls == []


def test_admin_liste(client, stripe_calls):
    r = client.get("/meoles/admin/orders?limit=5", headers=_headers(admin=True))
    assert r.status_code == 200
    body = r.json()
    assert body["count"] == 1 and body["has_more"] is False  # la session impayée est écartée
    order = body["orders"][0]
    assert order["stripe_session_id"] == "cs_test_1"
    assert order["customer_email"] == "cliente@example.com"
    assert order["shipping_city"] == "Lyon" and order["amount_total"] == 45
    assert stripe_calls[0][1]["limit"] == 5


def test_admin_detail(client, stripe_calls):
    r = client.get("/meoles/admin/orders/cs_test_1", headers=_headers(admin=True))
    assert r.status_code == 200 and r.json()["customer_name"] == "Cliente Test"
    assert stripe_calls == [("retrieve", "cs_test_1")]
