"""
Résiliation Prép'AdJuris depuis les paramètres du profil, engagement de
3 mois compris : calcul pur (date d'effet, troncature de l'échéancier),
puis parcours complet contre une base SQLite et un faux Stripe
(GET /subscriptions/billing → résiliation → annulation → nouvelle
résiliation → retrait de l'accès par le job horaire).

Lancer : pytest tests/test_prepa_adjuris_resiliation.py
"""

import os
import uuid
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest

for k, v in {
    "OPENAI_API_KEY": "x", "BREVO_API_KEY_MEOLES": "x",
    "STRIPE_SECRET_KEY_MEOLES": "x", "STRIPE_WEBHOOK_SECRET_MEOLES": "x",
    "STRIPE_SECRET_KEY": "sk_test_x", "STRIPE_WEBHOOK_SECRET": "whsec_x",
    "DATABASE_URL": "sqlite:///./test_prepa_adjuris.db",
}.items():
    os.environ.setdefault(k, v)

from app.services.prepa_adjuris_billing import (  # noqa: E402
    Echeancier,
    cle_mois,
    date_prelevement,
    dernier_jour_engagement,
    fin_engagement,
    mois_de,
    mois_dernier_prelevement,
    mois_suivant,
    phrase_engagement,
    prolonger,
    tronquer,
)

PARIS = ZoneInfo("Europe/Paris")
MATIERE = "L3_droit_des_societes"


def paris(*args) -> datetime:
    return datetime(*args, tzinfo=PARIS)


# ── Calcul pur ───────────────────────────────────────────────

def test_fin_engagement_de_date_a_date():
    # Inscrit le 20 octobre : engagé jusqu'au 19 janvier inclus.
    assert fin_engagement(paris(2026, 10, 20, 14, 0), 3) == paris(2027, 1, 20, 0, 0)
    assert dernier_jour_engagement(paris(2026, 10, 20, 14, 0), 3).astimezone(PARIS).day == 19
    # 30 novembre + 3 mois : pas de 30 février, ramené au 28.
    assert fin_engagement(paris(2026, 11, 30, 9, 0), 3) == paris(2027, 2, 28, 0, 0)
    assert fin_engagement(paris(2026, 10, 20), None) is None
    assert fin_engagement(paris(2026, 10, 20), 0) is None


def test_dernier_mois_preleve_selon_l_engagement():
    # Pendant l'engagement : fin du mois où il expire.
    assert mois_dernier_prelevement(paris(2026, 10, 20, 14), 3, paris(2026, 11, 5)) == (2027, 1)
    # Inscrit le 1er : engagement jusqu'au 31 décembre, décembre est le dernier mois.
    assert mois_dernier_prelevement(paris(2026, 10, 1, 10), 3, paris(2026, 10, 15)) == (2026, 12)
    # Engagement expiré : fin du mois en cours.
    assert mois_dernier_prelevement(paris(2026, 10, 1, 10), 3, paris(2027, 2, 10)) == (2027, 2)
    # Sans engagement (inscription antérieure) : fin du mois en cours.
    assert mois_dernier_prelevement(paris(2026, 10, 20), None, paris(2026, 11, 5)) == (2026, 11)


def test_tronquer_puis_prolonger():
    ech = Echeancier(
        matiere_key=MATIERE, inscrit_le=paris(2026, 10, 20), seance_prepayee=None,
        mois={"2026-10": 1, "2026-11": 4, "2026-12": 3, "2027-01": 4, "2027-02": 4},
        depuis="2026-10", credits={"2026-11": 1, "2027-02": 1},
    )
    t = tronquer(ech, (2026, 12))
    assert list(t.mois) == ["2026-10", "2026-11", "2026-12"]
    assert t.credits == {"2026-11": 1}
    p = prolonger(t, (2027, 2))
    assert p.mois == {"2026-10": 1, "2026-11": 4, "2026-12": 3, "2027-01": 0, "2027-02": 0}


def test_engagement_annonce_avant_le_paiement():
    assert "Engagement de 3 mois" in phrase_engagement(3)
    assert "Engagement" not in phrase_engagement(0)


# ── Parcours complet ─────────────────────────────────────────

class FauxStripe:
    def __init__(self):
        self.abonnements = {}
        self.schedules = []

    def retrieve_subscription(self, sid, expand=None):
        return self.abonnements[sid]

    def retrieve_schedule(self, sid):
        debut = int(datetime.now(timezone.utc).timestamp()) - 86400
        return {
            "id": sid, "status": "active", "current_phase": {"start_date": debut},
            "phases": [{"start_date": debut, "end_date": debut + 30 * 86400,
                        "items": [{"price": "price_rec", "quantity": 2}]}],
        }


@pytest.fixture(scope="module")
def env():
    import stripe
    import app.main as main
    import app.services.prepa_adjuris_facturation as facturation
    from app.db.database import Base, engine, SessionLocal
    from fastapi.testclient import TestClient

    engine.dispose()
    Base.metadata.create_all(bind=engine)

    faux = FauxStripe()
    mails = []
    mp = pytest.MonkeyPatch()
    mp.setattr(stripe.Subscription, "retrieve", staticmethod(faux.retrieve_subscription))
    mp.setattr(stripe.SubscriptionSchedule, "retrieve", staticmethod(faux.retrieve_schedule))
    mp.setattr(stripe.SubscriptionSchedule, "modify",
               staticmethod(lambda sid, **kw: faux.schedules.append((sid, kw))))
    mp.setattr(stripe.Invoice, "list", staticmethod(lambda **kw: {"data": []}))
    mp.setattr(facturation, "_envoyer", lambda email, sujet_html: mails.append((email, sujet_html[0])))
    # Pas de rôles Discord en test.
    mp.setattr(facturation, "_roles", lambda *a, **k: None)
    yield SimpleNamespace(client=TestClient(main.app), faux=faux, Session=SessionLocal,
                          mp=mp, facturation=facturation, mails=mails)
    mp.undo()
    engine.dispose()


def _headers(user):
    from app.core.security import create_access_token
    return {"Authorization": f"Bearer {create_access_token(str(user.id))}"}


def _user(db, username, **champs):
    from app.db.models import User
    u = User(email=f"{username}-{uuid.uuid4().hex[:8]}@test.fr", username=username, **champs)
    db.add(u)
    db.commit()
    db.refresh(u)
    db.expunge(u)
    return u


def _inscription(env, inscrit_le, engagement_mois=3, nb_mois=5):
    """Élève inscrit à `inscrit_le`, 4 séances par mois sur `nb_mois` mois."""
    from app.db.models import PrepaAdjurisEnrollment
    db = env.Session()
    tag = uuid.uuid4().hex[:6]
    eleve = _user(db, f"adj{tag}", plan="prepa")
    m, mois = mois_de(inscrit_le), {}
    for _ in range(nb_mois):
        mois[cle_mois(m)] = 4
        m = mois_suivant(m)
    ech = Echeancier(matiere_key=MATIERE, inscrit_le=inscrit_le, seance_prepayee=None,
                     mois=mois, depuis=next(iter(mois)))
    db.add(PrepaAdjurisEnrollment(
        user_id=eleve.id, email=eleve.email, matiere_key=MATIERE,
        stripe_subscription_id=f"sub_{tag}", stripe_customer_id=f"cus_{tag}",
        stripe_schedule_id=f"sched_{tag}", status="active", source="stripe",
        inscrit_le=inscrit_le, echeancier=ech.to_dict(), echeancier_statut="ok",
        engagement_mois=engagement_mois,
    ))
    db.commit()
    db.close()
    env.faux.abonnements[f"sub_{tag}"] = {
        "id": f"sub_{tag}", "status": "active", "schedule": f"sched_{tag}",
        "default_payment_method": None,
        "customer": {"id": f"cus_{tag}", "invoice_settings": {"default_payment_method": None}},
    }
    return eleve, f"sub_{tag}"


def _inscriptions(env, sub_id):
    from app.db.models import PrepaAdjurisEnrollment
    db = env.Session()
    rows = db.query(PrepaAdjurisEnrollment).filter_by(stripe_subscription_id=sub_id).all()
    for r in rows:
        db.expunge(r)
    db.close()
    return rows


def test_resiliation_pendant_l_engagement(env):
    maintenant = datetime.now(timezone.utc)
    inscrit = maintenant - timedelta(days=10)
    eleve, sub_id = _inscription(env, inscrit)
    c, h = env.client, _headers(eleve)

    attendu = mois_dernier_prelevement(inscrit, 3, maintenant)
    effet = date_prelevement(attendu)

    # Les paramètres annoncent l'engagement et la date d'effet avant de confirmer
    b = c.get("/subscriptions/billing", headers=h).json()
    bloc = b["adjuris"][0]
    assert bloc["engagement"]["months"] == 3 and bloc["engagement"]["active"] is True
    assert bloc["actions"]["cancel"] is True and bloc["actions"]["reactivate"] is False
    apercu = bloc["cancel_preview"]
    assert apercu["in_engagement"] is True
    assert datetime.fromisoformat(apercu["effective_at"]) == effet
    assert apercu["remaining_amount_cents"] == apercu["remaining_payments"] * 4 * 2000
    assert bloc["cancellation"] is None

    # Un autre compte ne peut pas résilier cet abonnement
    db = env.Session()
    autre = _user(db, f"autre{uuid.uuid4().hex[:6]}")
    db.close()
    assert c.post(f"/subscriptions/adjuris/{sub_id}/cancel", headers=_headers(autre)).status_code == 404

    r = c.post(f"/subscriptions/adjuris/{sub_id}/cancel", headers=h)
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["in_engagement"] is True
    assert datetime.fromisoformat(d["effective_at"]) == effet
    assert "engagé jusqu'au" in d["message"]

    # Échéancier arrêté au dernier mois dû, et poussé vers Stripe
    e = _inscriptions(env, sub_id)[0]
    assert max(e.echeancier["mois"]) == cle_mois(attendu)
    assert e.resiliation_demandee_le is not None and e.status == "active"
    sid, kw = env.faux.schedules[-1]
    assert sid == f"sched_{sub_id[4:]}" and kw["end_behavior"] == "cancel"
    # Phase en cours + phases futures, la dernière s'arrêtant un mois après
    # le dernier prélèvement dû (aucune facture au-delà)
    dernier = int(date_prelevement(mois_suivant(attendu)).timestamp())
    assert kw["phases"][-1]["end_date"] == dernier
    assert env.mails and "résiliation" in env.mails[-1][1]

    # Deuxième demande : idempotente
    r = c.post(f"/subscriptions/adjuris/{sub_id}/cancel", headers=h)
    assert r.status_code == 200 and "déjà enregistrée" in r.json()["message"]

    b = c.get("/subscriptions/billing", headers=h).json()
    bloc = b["adjuris"][0]
    assert bloc["cancellation"] is not None
    assert bloc["actions"] == {"update_card": True, "cancel": False, "reactivate": True}
    assert bloc["cancel_preview"] is None


def test_annulation_puis_retrait_de_l_acces(env):
    maintenant = datetime.now(timezone.utc)
    inscrit = maintenant - timedelta(days=5)
    eleve, sub_id = _inscription(env, inscrit)
    c, h = env.client, _headers(eleve)
    fin_cours = mois_de(inscrit)
    for _ in range(4):
        fin_cours = mois_suivant(fin_cours)
    env.mp.setattr(env.facturation, "fin_matiere", lambda key: fin_cours)
    env.mp.setattr(env.facturation, "dates_seances", lambda db, key: [
        maintenant + timedelta(days=7 * i) for i in range(1, 20)
    ])

    assert c.post(f"/subscriptions/adjuris/{sub_id}/cancel", headers=h).status_code == 200
    tronque = _inscriptions(env, sub_id)[0].echeancier["mois"]

    # Annulation : l'échéancier repart jusqu'à la fin du cours
    r = c.post(f"/subscriptions/adjuris/{sub_id}/reactivate", headers=h)
    assert r.status_code == 200, r.text
    e = _inscriptions(env, sub_id)[0]
    assert e.resiliation_demandee_le is None and e.resiliation_effet_le is None
    assert max(e.echeancier["mois"]) == cle_mois(fin_cours)
    assert len(e.echeancier["mois"]) >= len(tronque)
    # Rien à annuler une seconde fois
    assert c.post(f"/subscriptions/adjuris/{sub_id}/reactivate", headers=h).status_code == 400

    # Nouvelle résiliation, puis le job horaire une fois la date d'effet passée
    assert c.post(f"/subscriptions/adjuris/{sub_id}/cancel", headers=h).status_code == 200
    effet = _inscriptions(env, sub_id)[0].resiliation_effet_le
    effet = effet if effet.tzinfo else effet.replace(tzinfo=timezone.utc)

    # Marge de 24 h après le dernier prélèvement, le temps que Stripe l'encaisse
    db = env.Session()
    env.facturation.appliquer_resiliations(db, maintenant=effet + timedelta(hours=1))
    assert _inscriptions(env, sub_id)[0].status == "active"
    assert env.facturation.appliquer_resiliations(db, maintenant=effet + timedelta(hours=25)) >= 1
    db.close()

    e = _inscriptions(env, sub_id)[0]
    assert e.status == "cancelled"
    from app.db.models import User
    db = env.Session()
    assert db.get(User, eleve.id).plan == "free"
    db.close()
    # Plus d'abonnement Prép'AdJuris suivi dans les paramètres
    assert c.get("/subscriptions/billing", headers=h).json()["adjuris"] == []


def test_resiliation_apres_l_engagement_et_sans_engagement(env):
    maintenant = datetime.now(timezone.utc)
    c = env.client

    # Engagement expiré : effet à la fin du mois en cours
    inscrit = maintenant - timedelta(days=120)
    eleve, sub_id = _inscription(env, inscrit, nb_mois=7)
    d = c.post(f"/subscriptions/adjuris/{sub_id}/cancel", headers=_headers(eleve)).json()
    assert d["in_engagement"] is False
    assert datetime.fromisoformat(d["effective_at"]) == date_prelevement(mois_de(maintenant))

    # Inscription antérieure à l'engagement : même règle, sans engagement affiché
    eleve2, sub2 = _inscription(env, maintenant - timedelta(days=3), engagement_mois=None)
    bloc = c.get("/subscriptions/billing", headers=_headers(eleve2)).json()["adjuris"][0]
    assert bloc["engagement"] is None
    assert bloc["cancel_preview"]["in_engagement"] is False
    assert datetime.fromisoformat(bloc["cancel_preview"]["effective_at"]) == date_prelevement(mois_de(maintenant))


def test_engagement_fige_au_paiement():
    from app.routers.subscriptions import _engagement_checkout
    assert _engagement_checkout({"engagement_mois": "3"}) == 3
    assert _engagement_checkout({}) is None
    assert _engagement_checkout({"engagement_mois": "x"}) is None
