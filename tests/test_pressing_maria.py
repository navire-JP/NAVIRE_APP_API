"""
Pressing Maria — catalogue, créneaux, rendez-vous, suivi, devis, console admin, CORS.

Lancer : pytest tests/test_pressing_maria.py
"""

import os
from datetime import date, datetime, timedelta

import pytest

for k, v in {
    "OPENAI_API_KEY": "x", "BREVO_API_KEY_MEOLES": "x",
    "STRIPE_SECRET_KEY_MEOLES": "x", "STRIPE_WEBHOOK_SECRET_MEOLES": "x",
    "STRIPE_SECRET_KEY": "sk_test_x", "STRIPE_WEBHOOK_SECRET": "whsec_x",
    "DATABASE_URL": "sqlite:///./test_prepa_adjuris.db",
}.items():
    os.environ.setdefault(k, v)

from fastapi.testclient import TestClient  # noqa: E402

PWD = "maria-secret"


@pytest.fixture(scope="module")
def client():
    import app.main as main
    from app.db.database import Base, SessionLocal, engine
    from app.pressing_maria import config
    from app.pressing_maria.agenda import seed
    from app.pressing_maria.models import PressingAppointment, PressingQuote, PressingSetting

    engine.dispose()
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        db.query(PressingAppointment).delete()
        db.query(PressingQuote).delete()
        db.query(PressingSetting).delete()
        db.commit()
        seed(db)
    config.ADMIN_PASSWORD = PWD
    yield TestClient(main.app)
    engine.dispose()


@pytest.fixture(autouse=True)
def _isolation(monkeypatch):
    from app.pressing_maria import emails, security

    sent = []
    monkeypatch.setattr(emails, "send", lambda to, subject, html, reply_to=None: sent.append((to, subject)) or True)
    monkeypatch.setattr(emails.config, "NOTIFY_EMAILS", ["maria@example.com"])
    security._FAILS.clear()
    yield sent


def _admin(client) -> dict:
    r = client.post("/pressing-maria/admin/login", json={"password": PWD})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def _next_open_slot(client, kind="depot"):
    data = client.get("/pressing-maria/creneaux", params={"kind": kind, "days": 14}).json()
    for d in data["days"]:
        for s in d["slots"]:
            if s["available"]:
                return d["date"], s["time"]
    raise AssertionError("aucun créneau libre")


def _service_ids(client):
    cats = client.get("/pressing-maria/catalogue").json()["categories"]
    priced = [s for c in cats for s in c["services"] if not s["on_quote"]]
    quoted = [s for c in cats for s in c["services"] if s["on_quote"]]
    return priced, quoted


def _book(client, **extra):
    day, time = _next_open_slot(client, extra.get("kind", "depot"))
    priced, _ = _service_ids(client)
    body = {
        "date": day, "time": time, "name": "Claire Dupont", "email": "claire@example.com",
        "phone": "06 12 34 56 78", "items": [{"service_id": priced[0]["id"], "qty": 3}],
    }
    body.update(extra)
    return client.post("/pressing-maria/rendez-vous", json=body)


def test_info_et_catalogue(client):
    info = client.get("/pressing-maria/info").json()
    assert info["boutique"]["name"] == "Pressing Maria"
    assert len(info["horaires"]) == 7 and info["horaires"][6]["ranges"] == []
    cats = client.get("/pressing-maria/catalogue").json()["categories"]
    assert len(cats) >= 5
    priced, quoted = _service_ids(client)
    assert priced and quoted
    assert all(s["price_cents"] is None for s in quoted)


def test_creneaux_respectent_les_horaires(client):
    data = client.get("/pressing-maria/creneaux", params={"days": 14}).json()
    assert data["capacity"] == 3
    for d in data["days"]:
        if d["weekday"] == "Dimanche":
            assert not d["open"] and d["slots"] == []
        for s in d["slots"]:
            assert "08:30" <= s["time"] < "19:30"
            assert not ("13:00" <= s["time"] < "14:30")


def test_reservation_suivi_et_annulation(client, _isolation):
    r = _book(client, notes="Tache de vin sur la manche")
    assert r.status_code == 201, r.text
    appt = r.json()
    assert appt["status"] == "en_attente"
    assert appt["ref"].startswith("PM-")
    priced, _ = _service_ids(client)
    assert appt["estimated_cents"] == priced[0]["price_cents"] * 3
    subjects = [s for _, s in _isolation]
    assert any("Demande de rendez-vous reçue" in s for s in subjects)
    assert any(to == "maria@example.com" for to, _ in _isolation)

    # Suivi : jeton obligatoire.
    assert client.get(f"/pressing-maria/rendez-vous/{appt['ref']}").status_code == 404
    assert client.get(f"/pressing-maria/rendez-vous/{appt['ref']}", params={"t": "faux"}).status_code == 404
    r = client.get(f"/pressing-maria/rendez-vous/{appt['ref']}", params={"t": appt["token"]})
    assert r.status_code == 200 and r.json()["can_cancel"] is True
    assert "customer_email" not in r.json()

    r = client.post(f"/pressing-maria/rendez-vous/{appt['ref']}/annuler", params={"t": appt["token"]})
    assert r.status_code == 200 and r.json()["status"] == "annule"
    r = client.post(f"/pressing-maria/rendez-vous/{appt['ref']}/annuler", params={"t": appt["token"]})
    assert r.status_code == 409


def test_capacite_du_creneau(client):
    from app.db.database import SessionLocal
    from app.pressing_maria.agenda import get_setting, put_setting

    with SessionLocal() as db:
        agenda = get_setting(db, "agenda")
        agenda["capacity"] = {"depot": 1, "collecte": 1}
        put_setting(db, "agenda", agenda)
    try:
        day, time = _next_open_slot(client)
        body = {"date": day, "time": time, "name": "A B", "email": "a@example.com", "phone": "0612345678"}
        assert client.post("/pressing-maria/rendez-vous", json=body).status_code == 201
        r = client.post("/pressing-maria/rendez-vous", json={**body, "email": "b@example.com"})
        assert r.status_code == 409
        slots = client.get("/pressing-maria/creneaux", params={"from": day, "days": 1}).json()["days"][0]["slots"]
        assert next(s for s in slots if s["time"] == time)["available"] is False
    finally:
        with SessionLocal() as db:
            agenda = get_setting(db, "agenda")
            agenda["capacity"] = {"depot": 3, "collecte": 1}
            put_setting(db, "agenda", agenda)


def test_refus_creneaux_invalides(client):
    body = {"name": "A B", "email": "a@example.com", "phone": "0612345678"}
    # Un dimanche : fermé.
    d = date.today() + timedelta(days=1)
    while d.weekday() != 6:
        d += timedelta(days=1)
    assert client.post("/pressing-maria/rendez-vous", json={**body, "date": d.isoformat(), "time": "10:00"}).status_code == 409
    # Passé.
    past = (date.today() - timedelta(days=2)).isoformat()
    assert client.post("/pressing-maria/rendez-vous", json={**body, "date": past, "time": "10:00"}).status_code == 409
    # Heure mal formée.
    assert client.post("/pressing-maria/rendez-vous", json={**body, "date": past, "time": "9h"}).status_code == 422
    # Robot (champ piège).
    day, time = _next_open_slot(client)
    r = client.post("/pressing-maria/rendez-vous", json={**body, "date": day, "time": time, "website": "spam"})
    assert r.status_code == 400


def test_collecte_ajoute_les_frais_et_exige_une_adresse(client):
    assert _book(client, kind="collecte").status_code == 422
    r = _book(client, kind="collecte", address="5 avenue des Lilas, 75011 Paris")
    assert r.status_code == 201, r.text
    assert any(i["name"] == "Collecte à domicile" and i["unit_price_cents"] == 500 for i in r.json()["items"])


def test_admin_connexion(client):
    assert client.get("/pressing-maria/admin/rendez-vous").status_code == 401
    assert client.post("/pressing-maria/admin/login", json={"password": "non"}).status_code == 401
    # Un jeton NAVIRE (autre clé, autre audience) est refusé.
    import jwt
    from app.core.config import JWT_SECRET
    fake = jwt.encode({"sub": "1"}, JWT_SECRET or "x", algorithm="HS256")
    r = client.get("/pressing-maria/admin/rendez-vous", headers={"Authorization": f"Bearer {fake}"})
    assert r.status_code == 401
    for _ in range(5):
        client.post("/pressing-maria/admin/login", json={"password": "non"})
    assert client.post("/pressing-maria/admin/login", json={"password": PWD}).status_code == 429


def test_admin_traitement_d_un_rendez_vous(client, _isolation):
    appt = _book(client).json()
    h = _admin(client)
    stats = client.get("/pressing-maria/admin/stats", headers=h).json()
    assert stats["a_confirmer"] >= 1

    items = client.get("/pressing-maria/admin/rendez-vous", params={"status": "en_attente"}, headers=h).json()["items"]
    row = next(i for i in items if i["ref"] == appt["ref"])
    assert row["customer_email"] == "claire@example.com"

    _isolation.clear()
    r = client.patch(f"/pressing-maria/admin/rendez-vous/{row['id']}", headers=h,
                     json={"status": "confirme", "message_client": "À demain !"})
    assert r.status_code == 200 and r.json()["status"] == "confirme"
    assert any("Rendez-vous confirmé" in s for _, s in _isolation)

    r = client.patch(f"/pressing-maria/admin/rendez-vous/{row['id']}", headers=h,
                     json={"status": "pret", "final_cents": 1290, "ticket": "A-42", "admin_note": "Détachage OK"})
    body = r.json()
    assert body["status"] == "pret" and body["final_cents"] == 1290 and body["ticket"] == "A-42"
    assert [x["status"] for x in body["history"]] == ["en_attente", "confirme", "pret"]

    # Recherche par n° de ticket.
    found = client.get("/pressing-maria/admin/rendez-vous", params={"q": "a-42"}, headers=h).json()["items"]
    assert [i["ref"] for i in found] == [appt["ref"]]

    # Le client ne voit jamais la note interne.
    pub = client.get(f"/pressing-maria/rendez-vous/{appt['ref']}", params={"t": appt["token"]}).json()
    assert "admin_note" not in pub and pub["message_client"] == "À demain !"

    assert client.patch(f"/pressing-maria/admin/rendez-vous/{row['id']}", headers=h,
                        json={"status": "inconnu"}).status_code == 422


def test_admin_deplacer_un_rendez_vous(client):
    appt = _book(client).json()
    h = _admin(client)
    row = next(i for i in client.get("/pressing-maria/admin/rendez-vous", headers=h).json()["items"]
               if i["ref"] == appt["ref"])
    r = client.patch(f"/pressing-maria/admin/rendez-vous/{row['id']}", headers=h, json={"time": "23:00"})
    assert r.status_code == 409
    days = client.get("/pressing-maria/creneaux", params={"days": 14}).json()["days"]
    target = next(s["time"] for d in days if d["date"] == appt["date"] for s in d["slots"]
                  if s["available"] and s["time"] != appt["time"])
    r = client.patch(f"/pressing-maria/admin/rendez-vous/{row['id']}", headers=h, json={"time": target})
    assert r.status_code == 200 and r.json()["time"] == target


def test_devis(client, _isolation):
    _, quoted = _service_ids(client)
    r = client.post("/pressing-maria/devis", json={
        "name": "Paul Martin", "email": "paul@example.com", "category": quoted[0]["category"],
        "service_id": quoted[0]["id"], "description": "Robe de mariée en soie avec traîne, à nettoyer avant juin.",
    })
    assert r.status_code == 201 and r.json()["ref"].startswith("DV-")
    assert client.post("/pressing-maria/devis", json={"name": "P M", "email": "p@example.com",
                                                      "description": "court"}).status_code == 422
    h = _admin(client)
    items = client.get("/pressing-maria/admin/devis", params={"status": "nouveau"}, headers=h).json()["items"]
    q = items[0]
    assert client.patch(f"/pressing-maria/admin/devis/{q['id']}", headers=h, json={"send": True}).status_code == 422
    _isolation.clear()
    r = client.patch(f"/pressing-maria/admin/devis/{q['id']}", headers=h,
                     json={"price_cents": 6500, "reply": "Comptez 10 jours.", "send": True})
    assert r.json()["status"] == "repondu" and r.json()["price_cents"] == 6500
    assert any(to == "paul@example.com" for to, _ in _isolation)


def test_admin_catalogue_et_reglages(client):
    h = _admin(client)
    r = client.post("/pressing-maria/admin/catalogue", headers=h, json={
        "category": "Chemises & hauts", "name": "Chemise lin", "price_cents": 550})
    assert r.status_code == 201
    sid = r.json()["id"]
    r = client.patch(f"/pressing-maria/admin/catalogue/{sid}", headers=h, json={
        "category": "Chemises & hauts", "name": "Chemise lin", "price_cents": 590, "active": False})
    assert r.json()["price_cents"] == 590
    names = [s["name"] for c in client.get("/pressing-maria/catalogue").json()["categories"] for s in c["services"]]
    assert "Chemise lin" not in names
    assert client.delete(f"/pressing-maria/admin/catalogue/{sid}", headers=h).json() == {"ok": True}

    # Horaires : les plages invalides sont écartées.
    r = client.put("/pressing-maria/admin/reglages/horaires", headers=h, json={
        "0": [["09:00", "12:00"], ["18:00", "10:00"], ["bad", "12:00"]], "6": [["10:00", "12:00"]]})
    assert r.json()["0"] == [["09:00", "12:00"]] and r.json()["6"] == [["10:00", "12:00"]]
    # Jour fermé exceptionnellement.
    day, _ = _next_open_slot(client)
    r = client.put("/pressing-maria/admin/reglages/agenda", headers=h, json={"closed_dates": [day, "pas-une-date"]})
    assert r.json()["closed_dates"] == [day]
    d0 = client.get("/pressing-maria/creneaux", params={"from": day, "days": 1}).json()["days"][0]
    assert d0["open"] is False
    # Remise en l'état.
    from app.pressing_maria.defaults import SETTINGS
    client.put("/pressing-maria/admin/reglages/horaires", headers=h, json=SETTINGS["horaires"])
    client.put("/pressing-maria/admin/reglages/agenda", headers=h, json={"closed_dates": []})


def test_cors_separe(client):
    origin = "https://pressing-maria.framer.website"
    r = client.options("/pressing-maria/catalogue", headers={
        "Origin": origin, "Access-Control-Request-Method": "GET"})
    assert r.status_code == 200
    assert r.headers.get("access-control-allow-origin") == origin
    # Aperçu de l'éditeur Framer.
    r = client.get("/pressing-maria/info", headers={"Origin": "https://abc123.framercanvas.com"})
    assert r.headers.get("access-control-allow-origin") == "https://abc123.framercanvas.com"
    # Le site du pressing n'ouvre pas les routes NAVIRE.
    r = client.options("/auth/login", headers={"Origin": origin, "Access-Control-Request-Method": "POST"})
    assert r.headers.get("access-control-allow-origin") != origin
    # Un site quelconque n'a pas accès.
    r = client.get("/pressing-maria/info", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in r.headers
