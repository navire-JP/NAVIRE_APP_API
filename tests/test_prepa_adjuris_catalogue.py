"""
Catalogue Prép'AdJuris piloté par la console : création d'un cours (produit
et Prices Stripe, séances de la période), offre publique, devis borné par la
période, fermeture, suppression. Faux Stripe, base SQLite.
"""

import os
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

ADMIN = {"X-Admin-Code": os.environ["ADMIN_CODE"]}


class FauxStripeCatalogue:
    def __init__(self):
        self.produits, self.prices, self.modifs = [], [], []
        self.refuser = False

    def produit(self, idempotency_key=None, **kw):
        import stripe
        if self.refuser:
            raise stripe.InvalidRequestError("Stripe indisponible", None)
        self.produits.append(kw)
        return {"id": f"prod_{len(self.produits)}"}

    def price(self, idempotency_key=None, **kw):
        self.prices.append(kw)
        return {"id": f"price_{len(self.prices)}"}

    def modifier(self, pid, **kw):
        self.modifs.append((pid, kw))
        return {"id": pid, **kw}


@pytest.fixture()
def env():
    import stripe
    import app.main as main
    from app.db.database import Base, SessionLocal, engine
    from app.db.models import PrepaAdjurisClasse, PrepaAdjurisMatiere, PrepaAdjurisSeance
    from app.services import prepa_adjuris_catalogue as catalogue

    Base.metadata.create_all(bind=engine)
    faux = FauxStripeCatalogue()
    mp = pytest.MonkeyPatch()
    mp.setattr(stripe.Product, "create", staticmethod(faux.produit))
    mp.setattr(stripe.Product, "modify", staticmethod(faux.modifier))
    mp.setattr(stripe.Price, "create", staticmethod(faux.price))

    def nettoyer():
        db = SessionLocal()
        cles = [k for (k,) in db.query(PrepaAdjurisMatiere.key).all()]
        db.query(PrepaAdjurisSeance).filter(PrepaAdjurisSeance.matiere_key.in_(cles)).delete(synchronize_session=False)
        db.query(PrepaAdjurisClasse).filter(PrepaAdjurisClasse.matiere_key.in_(cles)).delete(synchronize_session=False)
        db.query(PrepaAdjurisMatiere).delete()
        db.commit()
        catalogue.charger(db)
        db.close()

    nettoyer()
    yield main, faux, TestClient(main.app), SessionLocal
    nettoyer()
    mp.undo()
    # La base SQLite est partagée avec d'autres modules (le parcours la
    # supprime et la recrée) : pas de connexion gardée dans le pool.
    engine.dispose()


def _cours(**extra):
    debut = date.today() + timedelta(days=20)
    return {
        "niveau": "L3", "nom": "Droit de l'environnement", "semestre": "S2",
        "annee": f"{debut.year}-{debut.year + 1}",
        "date_debut": debut.isoformat(), "date_fin": (debut + timedelta(days=62)).isoformat(),
        "jour_semaine": 1, "heure": "21:00", "description": "Cours hebdomadaire",
        **extra,
    }


def test_creation_cours_et_offre(env):
    _main, faux, c, _S = env
    r = c.post("/prepa/adjuris/admin/catalogue", json=_cours(), headers=ADMIN)
    assert r.status_code == 200, r.text
    data = r.json()
    item = data["item"]
    assert data["stripe_ok"] is True
    assert item["key"].startswith("L3_droit_environnement_s2_")
    assert item["etat"] == "ouvert"
    assert item["stripe"]["product_id"] == "prod_1"
    assert item["stripe"]["dashboard_url"].endswith("/test/products/prod_1")
    assert item["lien_inscription"].endswith(f"/subscribe?matiere={item['key']}")
    # 9 mardis dans une période de 63 jours
    assert data["seances_creees"] == 9 == item["nb_seances"]
    # Produit Stripe : mensuel + inscription à 20 €
    assert "Droit de l'environnement (S2" in faux.produits[0]["name"]
    assert {p.get("recurring", {}).get("interval") for p in faux.prices} == {"month", None}
    assert all(p["unit_amount"] == 2000 for p in faux.prices)

    pub = c.get("/prepa/adjuris/catalogue").json()
    mine = [m for m in pub["matieres"] if m["key"] == item["key"]]
    assert mine and mine[0]["semestre"] == "S2" and mine[0]["periode"].startswith("S2 ")
    assert "L3" in pub["niveaux"] and any(m["key"] == item["key"] for m in pub["par_niveau"]["L3"])
    assert mine[0]["prochaine_seance"]
    assert pub["libelles"][item["key"]] == "L3 Droit de l'environnement (S2)"
    assert "L1_droit_constit" in pub["libelles"]

    # Devis : 9 séances, une prépayée, rien au-delà du mois de fin.
    devis = c.get(f"/prepa/adjuris/echeancier?matieres={item['key']}").json()
    assert devis["inscription"]["total_cents"] == 2000
    assert sum(p["seances"] for p in devis["prelevements"]) == 8
    fin = date.fromisoformat(item["date_fin"])
    assert max(p["mois"] for p in devis["prelevements"]) == f"{fin.year:04d}-{fin.month:02d}"


def test_seances_hors_periode_non_facturees(env):
    _main, _faux, c, Session = env
    from app.db.models import PrepaAdjurisSeance
    item = c.post("/prepa/adjuris/admin/catalogue", json=_cours(), headers=ADMIN).json()["item"]
    db = Session()
    apres = datetime.fromisoformat(item["date_fin"]).replace(tzinfo=timezone.utc) + timedelta(days=3, hours=20)
    db.add(PrepaAdjurisSeance(niveau="L3", matiere_key=item["key"], titre="", date_debut=apres,
                              duree_minutes=60, lien="", statut="prevue"))
    db.commit()
    db.close()
    devis = c.get(f"/prepa/adjuris/echeancier?matieres={item['key']}").json()
    assert sum(p["seances"] for p in devis["prelevements"]) == 8


def test_fermer_puis_supprimer(env):
    _main, faux, c, _S = env
    key = c.post("/prepa/adjuris/admin/catalogue", json=_cours(), headers=ADMIN).json()["item"]["key"]

    r = c.patch(f"/prepa/adjuris/admin/catalogue/{key}", json={"ouvert": False, "nom": "Droit de l'environnement approfondi"}, headers=ADMIN)
    assert r.status_code == 200 and r.json()["item"]["etat"] == "ferme"
    assert faux.modifs and "approfondi" in faux.modifs[-1][1]["name"]
    assert all(m["key"] != key for m in c.get("/prepa/adjuris/catalogue").json()["matieres"])
    r = c.get(f"/prepa/adjuris/echeancier?matieres={key}")
    assert r.status_code == 400 and r.json()["detail"]["code"] == "MATIERE_FERMEE"

    r = c.delete(f"/prepa/adjuris/admin/catalogue/{key}", headers=ADMIN)
    assert r.status_code == 200
    keys = [i["key"] for i in c.get("/prepa/adjuris/admin/catalogue", headers=ADMIN).json()["items"]]
    assert key not in keys
    assert faux.modifs[-1] == ("prod_1", {"active": False})


def test_stripe_en_echec_puis_relance(env):
    _main, faux, c, _S = env
    faux.refuser = True
    data = c.post("/prepa/adjuris/admin/catalogue", json=_cours(generer_seances=False), headers=ADMIN).json()
    assert data["stripe_ok"] is False
    assert data["item"]["etat"] == "stripe_manquant" and data["item"]["stripe"]["erreur"]
    key = data["item"]["key"]
    assert all(m["key"] != key for m in c.get("/prepa/adjuris/catalogue").json()["matieres"])

    faux.refuser = False
    r = c.post(f"/prepa/adjuris/admin/catalogue/{key}/stripe", headers=ADMIN)
    assert r.status_code == 200 and r.json()["item"]["etat"] == "ouvert"

    r = c.post(f"/prepa/adjuris/admin/catalogue/{key}/seances", json={}, headers=ADMIN)
    assert r.json()["crees"] == 9
    assert c.post(f"/prepa/adjuris/admin/catalogue/{key}/seances", json={}, headers=ADMIN).json()["ignores"] == 9


def test_validations(env):
    _main, _faux, c, _S = env
    assert c.post("/prepa/adjuris/admin/catalogue", json=_cours(niveau="D1"), headers=ADMIN).status_code == 400
    assert c.post("/prepa/adjuris/admin/catalogue", json=_cours(semestre="S3"), headers=ADMIN).status_code == 400
    mauvais = _cours()
    mauvais["date_fin"] = (date.today()).isoformat()
    assert c.post("/prepa/adjuris/admin/catalogue", json=mauvais, headers=ADMIN).status_code == 400
    assert c.post("/prepa/adjuris/admin/catalogue", json=_cours(heure=None), headers=ADMIN).status_code == 400
    assert c.post("/prepa/adjuris/admin/catalogue", json=_cours()).status_code == 401
    # M2 accepté
    r = c.post("/prepa/adjuris/admin/catalogue", json=_cours(niveau="M2", nom="Droit fiscal des affaires"), headers=ADMIN)
    assert r.status_code == 200 and r.json()["item"]["niveau"] == "M2"


def test_fin_matiere_et_periode_txt():
    from app.core import prepa_adjuris_config as cfg
    cfg.appliquer_catalogue([{
        "key": "M2_test_x", "nom": "Test", "semestre": "S1", "annee": "2027-2028",
        "date_debut": date(2027, 9, 1), "date_fin": date(2028, 1, 15), "ouvert": True,
        "price_recurring": "p1", "price_one_time": "p2",
    }])
    try:
        assert cfg.fin_matiere("M2_test_x") == (2028, 1)
        assert cfg.periode_txt("M2_test_x") == "S1 2027-2028 · du 1er sept. 2027 au 15 janv. 2028"
        assert "M2_test_x" in cfg.PREPA_PRICES and "L1_droit_constit" in cfg.PREPA_PRICES
        assert cfg.matiere_ouverte("M2_test_x", datetime(2027, 10, 1, tzinfo=timezone.utc))
        assert not cfg.matiere_ouverte("M2_test_x", datetime(2028, 2, 1, tzinfo=timezone.utc))
    finally:
        cfg.appliquer_catalogue([])
    assert "M2_test_x" not in cfg.PREPA_PRICES


def test_checkout_public_sur_cours_console(env):
    import stripe
    from types import SimpleNamespace
    _main, _faux, c, _S = env
    item = c.post("/prepa/adjuris/admin/catalogue", json=_cours(), headers=ADMIN).json()["item"]
    sessions = []
    mp = pytest.MonkeyPatch()
    mp.setattr(stripe.checkout.Session, "create",
               staticmethod(lambda **p: sessions.append(p) or SimpleNamespace(url="https://checkout.test/s", id="cs")))
    try:
        r = c.post("/prepa/adjuris/checkout", json={
            "prenom": "Ana", "nom": "Lys", "email": "ana-catalogue@test.fr",
            "niveau": "L3", "matieres": [item["key"]],
        })
    finally:
        mp.undo()
    assert r.status_code == 200, r.text
    p = sessions[0]
    assert p["line_items"] == [{"price": item["stripe"]["price_one_time"], "quantity": 1}]
    assert p["metadata"]["matiere_keys"] == item["key"]
    assert "Droit de l" not in p["metadata"]["echeancier"]  # devis compact, clé technique


def test_cours_particuliers_droit_et_eco(env):
    """Un cours d'économie a sa discipline, sa clé, son produit Stripe ; l'offre
    publique sépare droit et économie, les matières historiques restent en droit."""
    _main, faux, c, _S = env
    r = c.post("/prepa/adjuris/admin/catalogue",
               json=_cours(niveau="L1", nom="Microéconomie", discipline="eco"), headers=ADMIN)
    assert r.status_code == 200, r.text
    item = r.json()["item"]
    assert item["key"].startswith("L1_eco_microeconomie_s2_")
    assert item["discipline"] == "eco" and item["discipline_nom"] == "Économie"
    assert faux.produits[0]["name"].startswith("Cours particuliers Économie - L1 Microéconomie")
    assert faux.produits[0]["metadata"]["discipline"] == "eco"

    adm = c.get("/prepa/adjuris/admin/catalogue", headers=ADMIN).json()
    assert {d["key"] for d in adm["disciplines"]} == {"droit", "eco"}
    assert adm["suggestions"]["eco"]["L1"] and all(adm["suggestions"]["eco"][n] for n in ("L1", "L2", "L3", "M1", "M2"))
    assert next(i for i in adm["items"] if i["key"] == "L1_droit_constit")["discipline"] == "droit"

    pub = c.get("/prepa/adjuris/catalogue").json()
    assert pub["offre"] == "Cours particuliers"
    eco = next(d for d in pub["disciplines"] if d["key"] == "eco")
    assert eco["ouverte"] and eco["niveaux"] == ["L1"]
    assert next(m for m in pub["matieres"] if m["key"] == item["key"])["discipline"] == "eco"

    # Discipline invalide refusée ; changement de discipline en édition.
    r = c.post("/prepa/adjuris/admin/catalogue", json=_cours(discipline="medecine"), headers=ADMIN)
    assert r.status_code == 400
    r = c.patch(f"/prepa/adjuris/admin/catalogue/{item['key']}", json={"discipline": "droit"}, headers=ADMIN)
    assert r.status_code == 200 and r.json()["item"]["discipline"] == "droit"
    assert faux.modifs and faux.modifs[-1][1]["name"].startswith("Cours particuliers Droit")
