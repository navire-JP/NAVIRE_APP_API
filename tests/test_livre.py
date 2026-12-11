"""
Livre de recettes : synchro Stripe (simulée), numérotation, remboursements,
lignes saisies, et surtout les mêmes données dans la console, l'export Excel
et la feuille Google Sheet.

Lancer : pytest tests/test_livre.py
"""

import io
import os
import types
import uuid
from datetime import datetime, timezone

import pytest

for k, v in {
    "OPENAI_API_KEY": "x", "BREVO_API_KEY_MEOLES": "x",
    "STRIPE_SECRET_KEY_MEOLES": "x", "STRIPE_WEBHOOK_SECRET_MEOLES": "x",
    "STRIPE_SECRET_KEY": "sk_test_x", "STRIPE_WEBHOOK_SECRET": "whsec_x",
    "DATABASE_URL": "sqlite:///./test_prepa_adjuris.db",
}.items():
    os.environ.setdefault(k, v)

from fastapi.testclient import TestClient  # noqa: E402

from app.services.livre import PARIS  # noqa: E402

YEAR = datetime.now(PARIS).year


def _t(month, day, hour=10):
    return int(datetime(YEAR, month, day, hour, tzinfo=PARIS).timestamp())


class L(list):
    def auto_paging_iter(self):
        return iter(self)


def _charge(cid, pi, *, invoice=None, name="", email="", brand="visa", last4="4242", meta=None):
    return {
        "id": cid, "object": "charge", "payment_intent": pi, "invoice": invoice,
        "billing_details": {"name": name, "email": email}, "receipt_email": None,
        "description": None, "metadata": meta or {}, "receipt_number": None,
        "payment_method_details": {"type": "card", "card": {"brand": brand, "last4": last4}},
    }


def fake_stripe(calls=None):
    """Compte Stripe simulé : abonnement facturé, Prép'AdJuris en Checkout,
    un remboursement, et des mouvements hors chiffre d'affaires."""
    ch_sub = _charge("ch_sub", "pi_sub", invoice="in_1", name="Carte Jeanne")
    ch_prepa = _charge("ch_prepa", "pi_prepa", brand="mastercard", last4="4444",
                       meta={"matiere_keys": "civil"})
    bts = L([
        {"id": "txn_3", "created": _t(2, 12), "amount": -990, "fee": 0, "net": -990, "currency": "eur",
         "type": "refund", "reporting_category": "refund",
         "source": {"id": "re_1", "object": "refund", "charge": "ch_sub"}},
        {"id": "txn_1", "created": _t(1, 5), "amount": 990, "fee": 40, "net": 950, "currency": "eur",
         "type": "charge", "reporting_category": "charge", "source": ch_sub},
        {"id": "txn_2", "created": _t(2, 10), "amount": 15000, "fee": 235, "net": 14765, "currency": "eur",
         "type": "payment", "reporting_category": "charge", "source": ch_prepa},
        {"id": "txn_po", "created": _t(2, 15), "amount": -10000, "fee": 0, "net": -10000, "currency": "eur",
         "type": "payout", "reporting_category": "payout", "source": "po_1"},
        {"id": "txn_fee", "created": _t(2, 16), "amount": -100, "fee": 0, "net": -100, "currency": "eur",
         "type": "stripe_fee", "reporting_category": "fee", "source": None},
    ])
    invoices = L([{
        "id": "in_1", "number": "NAVIRE-0001", "charge": "ch_sub", "payment_intent": "pi_sub",
        "customer_name": "Jeanne Martin", "customer_email": "jeanne@test.fr",
        "lines": {"data": [{"description": "1 × NAVIRE Membre (at €9.90 / month)"}]},
    }])
    sessions = L([{
        "payment_intent": "pi_prepa",
        "customer_details": {"name": "Paul Durand", "email": "paul@test.fr"},
        "line_items": {"data": [{"description": "Prép'AdJuris — Droit civil"}]},
    }])

    def bt_list(**k):
        if calls is not None:
            calls.append(k)
        return bts

    return types.SimpleNamespace(
        BalanceTransaction=types.SimpleNamespace(list=bt_list),
        Invoice=types.SimpleNamespace(list=lambda **k: invoices,
                                      retrieve=lambda *a, **k: pytest.fail("facture déjà listée")),
        checkout=types.SimpleNamespace(Session=types.SimpleNamespace(list=lambda **k: sessions)),
        Charge=types.SimpleNamespace(retrieve=lambda *a, **k: pytest.fail("paiement déjà connu")),
        Refund=types.SimpleNamespace(retrieve=lambda *a, **k: pytest.fail("remboursement développé")),
        Dispute=types.SimpleNamespace(retrieve=lambda *a, **k: None),
    )


@pytest.fixture(scope="module")
def env():
    import app.main as main
    from app.db.database import Base, engine

    engine.dispose()
    Base.metadata.create_all(bind=engine)
    yield main
    engine.dispose()


@pytest.fixture()
def db(env, monkeypatch):
    import app.services.gestion as g
    import app.services.livre as lv
    from app.db.database import SessionLocal
    from app.db.gestion_models import GestionLivre, GestionSetting

    s = SessionLocal()
    s.query(GestionLivre).delete()
    s.query(GestionSetting).delete()
    s.commit()
    monkeypatch.setattr(lv, "STRIPE_SECRET_KEY", "sk_test_x")
    monkeypatch.setattr(g, "_stripe_mod", lambda: fake_stripe())
    yield s
    s.close()


def _headers(db, admin):
    from app.core.security import create_access_token
    from app.db.models import User

    u = User(email=f"u-{uuid.uuid4().hex[:8]}@test.fr", username=f"u{uuid.uuid4().hex[:6]}", is_admin=admin)
    db.add(u)
    db.commit()
    return {"Authorization": f"Bearer {create_access_token(str(u.id))}"}


def test_nettoyage_et_mode():
    from app.services.livre import clean_line, payment_mode

    assert clean_line("1 × NAVIRE Membre (at €9.90 / month)") == "NAVIRE Membre"
    assert clean_line("Remaining time on Membre+ after 3 Feb 2026") == "Remaining time on Membre+ after 3 Feb 2026"
    assert payment_mode({"payment_method_details": {"type": "card", "card": {"brand": "visa", "last4": "4242"}}}) \
        == "Carte Visa •••• 4242"
    assert payment_mode({"payment_method_details": {"type": "sepa_debit"}}) == "Prélèvement SEPA"


def test_synchro_stripe(db):
    from app.db.gestion_models import GestionLivre
    from app.services import livre as lv

    res = lv.sync_livre(db)
    assert res["added"] == 3 and res["seen"] == 3          # virement et frais exclus

    d = lv.livre(db, YEAR, sync=False)
    rows = d["rows"]
    assert [r["n"] for r in rows] == [1, 2, 3]
    assert [r["id"] for r in rows] == ["txn_1", "txn_2", "txn_3"]   # ordre chronologique

    sub, prepa, remb = rows
    assert (sub["client"], sub["email"], sub["nature"], sub["reference"], sub["mode"]) == (
        "Jeanne Martin", "jeanne@test.fr", "NAVIRE Membre", "NAVIRE-0001", "Carte Visa •••• 4242")
    assert (sub["montant"], sub["frais"], sub["net"], sub["type"], sub["origine"]) == (990, 40, 950, "Paiement", "Stripe")
    assert sub["date"] == f"{YEAR}-01-05"
    assert (prepa["client"], prepa["nature"], prepa["mode"]) == (
        "Paul Durand", "Prép'AdJuris — Droit civil", "Carte Mastercard •••• 4444")
    # Le remboursement reprend le client et la facture du paiement d'origine.
    assert (remb["client"], remb["reference"], remb["montant"], remb["type"]) == (
        "Jeanne Martin", "NAVIRE-0001", -990, "Remboursement")

    assert d["totals"] == {"encaisse": 15990, "rembourse": 990, "total": 15000, "frais": 275, "net": 14725, "nb": 3}
    assert d["recap"][0]["total"] == 990 and d["recap"][1]["total"] == 14010
    assert sum(m["total"] for m in d["recap"]) == d["totals"]["total"]

    # Filtrer un mois garde la numérotation de l'année.
    fev = lv.livre(db, YEAR, 2, sync=False)
    assert [r["n"] for r in fev["rows"]] == [2, 3] and fev["totals"]["total"] == 14010

    # Une note survit à la synchro suivante ; aucune ligne en double.
    lv.update_row(db, "txn_1", {"note": "Facture envoyée"})
    res = lv.sync_livre(db)
    assert res["added"] == 0 and res["updated"] == 0
    assert db.get(GestionLivre, "txn_1").note == "Facture envoyée"
    assert db.query(GestionLivre).count() == 3

    with pytest.raises(PermissionError):
        lv.update_row(db, "txn_1", {"amount": 1})
    with pytest.raises(PermissionError):
        lv.delete_manual(db, "txn_1")


def test_synchro_incrementale(db, monkeypatch):
    import app.services.gestion as g
    from app.services import livre as lv

    calls = []
    monkeypatch.setattr(g, "_stripe_mod", lambda: fake_stripe(calls))
    lv.sync_livre(db)
    lv.sync_livre(db)
    first, second = calls[0]["created"]["gte"], calls[1]["created"]["gte"]
    assert first == int(datetime(YEAR - 1, 1, 1, tzinfo=PARIS).timestamp())
    assert second == _t(2, 12) - lv.SYNC_OVERLAP           # dernier mouvement − 3 jours
    assert calls[0]["expand"] == ["data.source"]


def test_console_excel_et_sheet_identiques(db, env):
    from openpyxl import load_workbook

    from app.services import livre as lv

    c = TestClient(env.app)
    A, E = _headers(db, True), _headers(db, False)
    assert c.get("/admin/gestion/livre", headers=E).status_code == 403
    assert len(c.get(f"/admin/gestion/livre?year={YEAR}", headers=A).json()["rows"]) == 3   # synchro auto

    # Saisie d'un virement, puis correction.
    r = c.post("/admin/gestion/livre/lignes", headers=A, json={
        "date": f"{YEAR}-01-20", "montant": 30000, "client": "Cabinet X", "nature": "Atelier méthodo",
        "mode": "Virement", "reference": "F-2026-07"})
    assert r.status_code == 200
    man = r.json()["id"]
    assert c.put(f"/admin/gestion/livre/lignes/{man}", headers=A, json={"montant": 32000}).status_code == 200
    assert c.put("/admin/gestion/livre/lignes/txn_2", headers=A, json={"montant": 1}).status_code == 403
    assert c.put("/admin/gestion/livre/lignes/txn_2", headers=A, json={"note": "AdJuris"}).status_code == 200

    view = c.get(f"/admin/gestion/livre?year={YEAR}", headers=A).json()
    assert [r["id"] for r in view["rows"]] == ["txn_1", man, "txn_2", "txn_3"]
    assert view["rows"][1]["origine"] == "Saisie" and view["rows"][1]["montant"] == 32000
    assert [col["label"] for col in view["columns"]][:3] == ["N°", "Date d'encaissement", "Client"]

    # Excel : mêmes colonnes, mêmes lignes, mêmes montants.
    x = c.get(f"/admin/gestion/livre.xlsx?year={YEAR}", headers=A)
    assert x.status_code == 200 and "NAVIRE_livre_recettes" in x.headers["content-disposition"]
    wb = load_workbook(io.BytesIO(x.content))
    ws = wb[f"Recettes {YEAR}"]
    # (une cellule texte vide se relit None : on la compare à "")
    grid = [["" if v is None else v for v in r] for r in ws.iter_rows(values_only=True)]
    assert grid[0] == [col["label"] for col in view["columns"]]
    for line, row in zip(grid[1:1 + len(view["rows"])], view["rows"]):
        assert line[0] == row["n"]
        assert line[1].date().isoformat() == row["date"]
        assert line[2:7] == [row["client"], row["email"], row["nature"], row["reference"], row["mode"]]
        assert line[7:10] == [row["montant"] / 100, row["frais"] / 100, row["net"] / 100]
        assert line[10:] == [row["type"], row["origine"], row["note"]]
    assert grid[len(view["rows"]) + 1][:1] == ["Total"] and grid[len(view["rows"]) + 1][7] == "=SUM(H2:H5)"
    assert f"Récap {YEAR}" in wb.sheetnames

    # Excel d'un mois = la vue de ce mois.
    xf = load_workbook(io.BytesIO(c.get(f"/admin/gestion/livre.xlsx?year={YEAR}&month=2", headers=A).content))
    assert [r[0] for r in xf.active.iter_rows(min_row=2, max_row=3, values_only=True)] == [3, 4]

    # Google Sheet : jeton obligatoire, puis exactement la même table.
    g = c.get("/admin/gestion/livre/google", headers=A).json()
    assert g["url"].endswith("/gestion/livre/sheet") and g["token"] in g["script"]
    assert c.get(f"/gestion/livre/sheet?year={YEAR}").status_code == 401
    assert c.get(f"/gestion/livre/sheet?year={YEAR}", headers={"X-Navire-Token": "faux"}).status_code == 401
    sheet = c.get(f"/gestion/livre/sheet?year={YEAR}", headers={"X-Navire-Token": g["token"]}).json()
    assert sheet["columns"] == grid[0]
    assert sheet["rows"] == [[*line[:1], line[1].date().isoformat(), *line[2:]] for line in grid[1:5]]
    assert sheet == lv.table(lv.livre(db, YEAR, sync=False)) | {"synced_at": sheet["synced_at"]}

    # Chips : chaque colonne en chips existe, et toutes ses valeurs sont connues.
    for nom, valeurs in sheet["chips"].items():
        i = sheet["columns"].index(nom)
        assert {r[i] for r in sheet["rows"]} <= set(valeurs)
    assert "PASTE_DATA_VALIDATION" in g["script"] and "__TOKEN__" not in g["script"]

    # Nouveau jeton : l'ancien ne marche plus.
    g2 = c.post("/admin/gestion/livre/google/token", headers=A).json()
    assert g2["token"] != g["token"]
    assert c.get("/gestion/livre/sheet", headers={"X-Navire-Token": g["token"]}).status_code == 401

    assert c.delete("/admin/gestion/livre/lignes/txn_1", headers=A).status_code == 403
    assert c.delete(f"/admin/gestion/livre/lignes/{man}", headers=A).status_code == 200
