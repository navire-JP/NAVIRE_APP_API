"""
Hub Gestion de la console : pixel interne (collecte, durée, robots, domaines),
statistiques de visites, échéances et CA URSSAF (Stripe simulé), droits admin.

Lancer : pytest tests/test_gestion.py
"""

import json
import os
import uuid
from datetime import date, datetime, timedelta, timezone

import pytest

for k, v in {
    "OPENAI_API_KEY": "x", "BREVO_API_KEY_MEOLES": "x",
    "STRIPE_SECRET_KEY_MEOLES": "x", "STRIPE_WEBHOOK_SECRET_MEOLES": "x",
    "STRIPE_SECRET_KEY": "sk_test_x", "STRIPE_WEBHOOK_SECRET": "whsec_x",
    "DATABASE_URL": "sqlite:///./test_prepa_adjuris.db",
}.items():
    os.environ.setdefault(k, v)

from fastapi.testclient import TestClient  # noqa: E402

UA_CHROME = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
             "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
UA_IPHONE = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 "
             "(KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1")


@pytest.fixture(scope="module")
def env():
    import app.main as main
    from app.db.database import Base, engine

    engine.dispose()
    Base.metadata.create_all(bind=engine)
    yield main
    engine.dispose()


def _user(db, username, admin=False):
    from app.db.models import User
    u = User(email=f"{username}-{uuid.uuid4().hex[:8]}@test.fr", username=f"{username}{uuid.uuid4().hex[:4]}",
             is_admin=admin)
    db.add(u)
    db.commit()
    db.refresh(u)
    db.expunge(u)
    return u


def _headers(user):
    from app.core.security import create_access_token
    return {"Authorization": f"Bearer {create_access_token(str(user.id))}"}


@pytest.fixture()
def monde(env):
    from app.db.database import SessionLocal
    from app.db.gestion_models import GestionPageView, GestionSetting

    db = SessionLocal()
    db.query(GestionPageView).delete()
    db.query(GestionSetting).delete()
    db.commit()
    admin, eleve = _user(db, "admin", admin=True), _user(db, "eleve")
    db.close()
    return {"c": TestClient(env.app), "A": _headers(admin), "E": _headers(eleve)}


def _pv(c, url, pid, sid="s1", ua=UA_CHROME, ref="", logged=0):
    body = json.dumps({"t": "pv", "pid": pid, "sid": sid, "u": url, "r": ref, "l": logged})
    return c.post("/t/collect", content=body, headers={"Content-Type": "text/plain", "User-Agent": ua})


def _views():
    from app.db.database import SessionLocal
    from app.db.gestion_models import GestionPageView
    db = SessionLocal()
    rows = db.query(GestionPageView).order_by(GestionPageView.id).all()
    db.close()
    return rows


def test_reserve_aux_admins(monde):
    c = monde["c"]
    for path in ("/admin/gestion/visites", "/admin/gestion/urssaf", "/admin/gestion/api"):
        assert c.get(path, headers=monde["E"]).status_code == 403
        assert c.get(path).status_code in (401, 403)


def test_script_servi(monde):
    r = monde["c"].get("/t/navire.js")
    assert r.status_code == 200
    assert "javascript" in r.headers["content-type"]
    assert "/t/collect" in r.text and "__API__" not in r.text


def test_collecte_page_vue_et_duree(monde):
    c = monde["c"]
    assert _pv(c, "https://navire-ai.com/lib/droit-civil/?utm_source=insta#plan", "p1",
               ref="https://www.google.com/search?q=navire", logged=1).status_code == 204
    rows = _views()
    assert len(rows) == 1
    v = rows[0]
    assert v.path == "/lib/droit-civil"            # sans requête, ancre ni / final
    assert v.referrer_host == "google.com"
    assert v.utm_source == "insta"
    assert v.device == "desktop" and v.browser == "Chrome" and v.os == "macOS"
    assert v.logged is True
    assert len(v.visitor) == 16

    # Durée : la plus longue reçue est gardée, plafonnée à 30 min.
    for d in (4000, 2500):
        c.post("/t/collect", content=json.dumps({"t": "leave", "pid": "p1", "d": d}),
               headers={"User-Agent": UA_CHROME})
    assert _views()[0].duration_ms == 4000
    c.post("/t/collect", content=json.dumps({"t": "leave", "pid": "p1", "d": 10**9}), headers={"User-Agent": UA_CHROME})
    assert _views()[0].duration_ms == 30 * 60 * 1000


def test_collecte_ignore_robots_domaines_console(monde):
    c = monde["c"]
    _pv(c, "https://navire-ai.com/", "b1", ua="Mozilla/5.0 (compatible; Googlebot/2.1)")
    _pv(c, "https://autre-site.com/", "b2")
    _pv(c, "https://navire-ai.com/console", "b3")
    _pv(c, "https://navire-ai.com/console/x", "b4")
    c.post("/t/collect", content="pas du json", headers={"User-Agent": UA_CHROME})
    assert _views() == []
    # La page interne ne compte pas comme source.
    _pv(c, "https://navire-ai.com/actus", "b5", ref="https://navire-ai.com/")
    assert _views()[0].referrer_host == ""


def test_statistiques_visites(monde):
    c = monde["c"]
    _pv(c, "https://navire-ai.com/", "a1", sid="S1", ref="https://instagram.com/")
    _pv(c, "https://navire-ai.com/lib", "a2", sid="S1")
    _pv(c, "https://navire-ai.com/", "a3", sid="S2", ua=UA_IPHONE)
    c.post("/t/collect", content=json.dumps({"t": "leave", "pid": "a1", "d": 20000}), headers={"User-Agent": UA_CHROME})

    r = c.get("/admin/gestion/visites?days=7", headers=monde["A"])
    assert r.status_code == 200
    d = r.json()
    s = d["summary"]
    assert s["views"] == 3
    assert s["visitors"] == 2                     # deux navigateurs différents
    assert s["sessions"] == 2
    assert s["bounce_rate"] == 50.0               # S2 n'a vu qu'une page
    assert s["avg_duration_s"] == 20
    assert len(d["series"]) == 7 and d["series"][-1]["views"] == 3
    home = next(p for p in d["pages"] if p["path"] == "/")
    assert home["views"] == 2 and home["entries"] == 2
    assert {x["label"] for x in d["referrers"]} == {"instagram.com", "(direct)"}
    assert {x["label"] for x in d["devices"]} == {"desktop", "mobile"}
    assert d["live"]["visitors"] == 2

    p = c.get("/admin/gestion/visites/page?path=/lib&days=7", headers=monde["A"]).json()
    assert p["summary"]["views"] == 1


def test_periodes_urssaf():
    from app.services.gestion import periods_for_year

    t = periods_for_year(2026, "trimestrielle")
    assert [p["key"] for p in t] == ["2026-T1", "2026-T2", "2026-T3", "2026-T4"]
    assert t[0]["due"] == date(2026, 4, 30)
    assert t[1]["end"] == date(2026, 6, 30) and t[1]["due"] == date(2026, 7, 31)
    assert t[3]["due"] == date(2027, 1, 31)
    m = periods_for_year(2026, "mensuelle")
    assert len(m) == 12
    assert m[1]["end"] == date(2026, 2, 28) and m[1]["due"] == date(2026, 3, 31)
    assert m[11]["due"] == date(2027, 1, 31)


def test_urssaf_ca_stripe_et_suivi(monde, monkeypatch):
    import app.services.gestion as g

    year = datetime.now(g.PARIS).year

    def ts(m, d):
        return int(datetime(year, m, d, 12, tzinfo=g.PARIS).timestamp())

    fake = [
        {"created": ts(1, 10), "amount": 10000, "fee": 300, "net": 9700, "type": "charge", "category": "charge", "currency": "eur"},
        {"created": ts(2, 5), "amount": 5000, "fee": 150, "net": 4850, "type": "charge", "category": "charge", "currency": "eur"},
        {"created": ts(2, 6), "amount": -2000, "fee": 0, "net": -2000, "type": "refund", "category": "refund", "currency": "eur"},
        {"created": ts(2, 7), "amount": -8000, "fee": 0, "net": -8000, "type": "payout", "category": "payout", "currency": "eur"},
        {"created": ts(4, 2), "amount": 7000, "fee": 200, "net": 6800, "type": "charge", "category": "charge", "currency": "eur"},
    ]
    monkeypatch.setattr(g, "balance_transactions", lambda since, fresh=False: fake)
    c, A = monde["c"], monde["A"]

    d = c.get(f"/admin/gestion/urssaf?year={year}", headers=A).json()
    t1 = d["periods"][0]
    assert t1["key"] == f"{year}-T1"
    # Première ouverture : le suivi commence aujourd'hui, rien d'antérieur n'est « en retard ».
    assert d["config"]["suivi_depuis"] == datetime.now(g.PARIS).date().isoformat()
    assert all(p["status"] != "en_retard" for p in d["periods"])
    assert t1["ca_stripe"] == 13000               # 100 + 50 − 20 € ; le virement ne compte pas
    assert d["periods"][1]["ca_stripe"] == 7000
    assert d["ca_year"] == 20000
    assert d["taux_total"] == pytest.approx(26.3)  # BNC 26,1 % + CFP 0,2 %
    assert t1["cotisations"] == round(13000 * 26.3 / 100)
    assert d["monthly"][1]["ca"] == 3000

    # Ajustement hors Stripe, puis période déclarée.
    r = c.put(f"/admin/gestion/urssaf/periodes/{year}-T1", json={"ajustement": 5000, "declare": True}, headers=A)
    assert r.status_code == 200 and r.json()["declare_le"]
    t1 = c.get(f"/admin/gestion/urssaf?year={year}", headers=A).json()["periods"][0]
    assert t1["ca"] == 18000 and t1["status"] == "declare"
    assert c.put("/admin/gestion/urssaf/periodes/2026-T9", json={}, headers=A).status_code == 400

    # Suivi depuis le 1er janvier : une échéance passée non déclarée est en retard.
    c.put("/admin/gestion/urssaf/config", json={"suivi_depuis": f"{year}-01-01"}, headers=A)
    p2 = c.get(f"/admin/gestion/urssaf?year={year}", headers=A).json()["periods"][1]
    today = datetime.now(g.PARIS).date()
    if today > date.fromisoformat(p2["due"]):
        assert p2["status"] == "en_retard"

    # Activité et périodicité : taux par défaut de la nouvelle activité.
    cfg = c.put("/admin/gestion/urssaf/config", json={"activite": "vente", "periodicite": "mensuelle"}, headers=A).json()
    assert cfg["taux"] == 12.3 and cfg["periodicite"] == "mensuelle"
    d = c.get(f"/admin/gestion/urssaf?year={year}", headers=A).json()
    assert len(d["periods"]) == 12
    cfg = c.put("/admin/gestion/urssaf/config", json={"taux": 13.0}, headers=A).json()
    assert cfg["taux"] == 13.0 and cfg["activite"] == "vente"


def test_api_sante(monde):
    d = monde["c"].get("/admin/gestion/api", headers=monde["A"]).json()
    assert d["db"]["ok"] is True
    assert any(e["key"] == "STRIPE_SECRET_KEY" and e["ok"] for e in d["env"])


def test_sites_et_ua():
    from app.routers.tracking import parse_ua
    from app.services.gestion import parse_sites

    s = parse_sites("NAVIRE|https://navire-ai.com, https://x.fr")
    assert s == [{"name": "NAVIRE", "url": "https://navire-ai.com"}, {"name": "x.fr", "url": "https://x.fr"}]
    assert parse_ua(UA_IPHONE) == ("mobile", "Safari", "iOS")


def test_carte_stripe_simulee(monkeypatch):
    """MRR (mensuel + annuel ramené au mois), encaissé 30 j, échecs, impayés, litiges."""
    import types

    import app.services.gestion as g

    now = int(datetime.now(timezone.utc).timestamp())

    class L(list):
        def auto_paging_iter(self):
            return iter(self)

    def sub(price_id, amount, interval, created=now - 86400 * 90, **kw):
        return {"created": created, "items": {"data": [{"quantity": 1, "price": {
            "id": price_id, "unit_amount": amount, "recurring": {"interval": interval, "interval_count": 1}}}]}, **kw}

    subs = {
        "active": L([sub("price_m", 990, "month"), sub("price_a", 12000, "year", created=now - 3600)]),
        "trialing": L([]),
        "past_due": L([sub("price_m", 990, "month")]),
        "canceled": L([{"canceled_at": now - 86400 * 3}, {"canceled_at": now - 86400 * 60}]),
    }
    fake = types.SimpleNamespace(
        Balance=types.SimpleNamespace(retrieve=lambda **k: {
            "available": [{"amount": 4200, "currency": "eur"}, {"amount": 99, "currency": "usd"}],
            "pending": [{"amount": 1000, "currency": "eur"}]}),
        Subscription=types.SimpleNamespace(list=lambda status, **k: subs[status]),
        Charge=types.SimpleNamespace(list=lambda **k: L([
            {"id": "ch_1", "amount": 990, "status": "succeeded", "created": now - 60, "billing_details": {"email": "a@b.fr"}},
            {"id": "ch_2", "amount": 990, "status": "failed", "created": now - 120, "failure_message": "Carte refusée",
             "billing_details": {}},
        ])),
        Payout=types.SimpleNamespace(list=lambda **k: {"data": [{"amount": 5000, "status": "in_transit", "arrival_date": now}]}),
        Dispute=types.SimpleNamespace(list=lambda **k: {"data": [
            {"id": "dp_1", "amount": 990, "status": "needs_response", "reason": "fraudulent",
             "evidence_details": {"due_by": now + 86400}},
            {"id": "dp_2", "amount": 990, "status": "won"}]}),
        Invoice=types.SimpleNamespace(list=lambda **k: {"data": [
            {"due_date": now - 10, "amount_remaining": 990}, {"due_date": now + 9999, "attempt_count": 0, "amount_remaining": 5}]}),
    )
    monkeypatch.setattr(g, "_stripe_mod", lambda: fake)
    monkeypatch.setattr(g, "STRIPE_SECRET_KEY", "sk_test_x")
    monkeypatch.setattr(g, "balance_transactions", lambda since, fresh=False: [
        {"created": now - 60, "amount": 990, "fee": 40, "net": 950, "type": "charge", "category": "charge", "currency": "eur"},
        {"created": now - 30, "amount": -500, "fee": 0, "net": -500, "type": "refund", "category": "refund", "currency": "eur"},
        {"created": now - 86400 * 40, "amount": 777, "fee": 0, "net": 777, "type": "charge", "category": "charge", "currency": "eur"},
    ])

    d = g._stripe(fresh=True)
    assert d["errors"] == []
    assert d["balance"] == {"available": 4200, "pending": 1000}
    s = d["subscriptions"]
    assert s["active"] == 2 and s["past_due"] == 1
    assert s["mrr"] == 990 + 1000 + 990            # 120 €/an = 10 €/mois
    assert s["new_30d"] == 1 and s["canceled_30d"] == 1
    assert d["revenue_30d"]["gross"] == 490 and d["revenue_30d"]["refunds"] == 500
    assert d["failed_30d"] == 1 and d["recent"][0]["id"] == "ch_1"
    assert len(d["disputes"]) == 1
    assert d["unpaid_invoices"] == {"count": 1, "amount": 990}


def test_navire_only_sites_and_render_services(monkeypatch):
    from app.services import gestion as g

    names = [s["name"] for s in g.parse_sites(g.DEFAULT_SITES)]
    assert names == ["NAVIRE", "API NAVIRE"]

    assert g.is_navire_service({"id": "srv-1", "name": "navire-app-api"})
    assert not g.is_navire_service({"id": "srv-2", "name": "meoles-worker"})
    assert g.is_navire_service({"id": "srv-3", "name": "api"}, current_id="srv-3")
    assert g.is_navire_service({"id": "srv-2", "name": "meoles-worker"}, wanted="srv-2")
    assert not g.is_navire_service({"id": "srv-1", "name": "navire-app-api"}, wanted="srv-9, autre")

    # Les services d'autres projets du compte Render ne remontent pas, et
    # ne peuvent pas être redéployés depuis la console.
    monkeypatch.setattr(g, "RENDER_API_KEY", "rnd_x")
    monkeypatch.setattr(g, "RENDER_SERVICES", "")

    def fake_get(path, params=None):
        if path == "/services":
            return [{"service": {"id": "srv-1", "name": "navire-app-api"}}, {"service": {"id": "srv-2", "name": "meoles-worker"}}]
        return []

    monkeypatch.setattr(g, "_render_get", fake_get)
    g._cache.pop("render", None)
    out = g.render_overview(fresh=True)
    assert [s["name"] for s in out["services"]] == ["navire-app-api"]
    with pytest.raises(PermissionError):
        g.render_deploy("srv-2")
    g._cache.pop("render", None)
