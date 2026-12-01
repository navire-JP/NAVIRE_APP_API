"""
Accueil de l'élève (GET /home/dashboard) : compte, Discord, dernière actu,
dernier cours, dernier article, fichiers, calendrier, devoir à faire (ou offre
Prép'AdJuris), annonces ; et les annonces / événements de la console.

Lancer : pytest tests/test_home.py
"""

import uuid
from datetime import datetime, timedelta, timezone

import pytest

from tests.test_lib_prepa import MATIERE, TAG, _headers, base_propre, env, monde  # noqa: F401


@pytest.fixture()
def propre(monde):
    from app.db.database import SessionLocal
    from app.db.models import HomeAnnonce, HomeEvenement, PrepaEpreuve, PrepaEpreuveSession

    def vider():
        with SessionLocal() as db:
            for m in (PrepaEpreuveSession, PrepaEpreuve, HomeAnnonce, HomeEvenement):
                db.query(m).delete()
            db.commit()

    vider()
    yield monde
    vider()


def _veille(db, title, kind="actu", jours=0):
    from app.db.models import VeilleItem

    it = VeilleItem(external_id=f"t-{uuid.uuid4().hex}", title=title, essentiel="e", impact="i",
                    category="civil", source_url="https://x.fr", kind=kind,
                    published_at=datetime.now(timezone.utc) + timedelta(days=jours, minutes=5))
    db.add(it)
    db.commit()
    return it.id


def test_reserve_aux_connectes(env):
    from fastapi.testclient import TestClient

    assert TestClient(env.app).get("/home/dashboard").status_code == 401


def test_dashboard_eleve_prepa(propre):
    from app.db.database import SessionLocal
    from app.db.models import File, LibDocument, PrepaEpreuve, VeilleItem

    c, alice = propre["c"], _headers(propre["alice"])
    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        actu = _veille(db, "Actu du jour", jours=1)
        article = _veille(db, "Article NAVIRE", kind="article", jours=1)
        db.add(LibDocument(titre="Cours tout neuf", matiere="Droit civil", niveau="L1", kicker=TAG,
                           is_published=True, content={"blocks": [], "stats": {"minutes": 12}},
                           created_at=now + timedelta(days=1)))
        db.add(LibDocument(titre="Brouillon récent", kicker=TAG, is_published=False, content={},
                           created_at=now + timedelta(days=2)))
        for i in range(6):
            db.add(File(user_id=propre["alice"].id, filename_original=f"f{i}.pdf", filename_stored=f"s{i}",
                        path=f"/tmp/nope{i}", size_bytes=10, created_at=now - timedelta(minutes=i),
                        expires_at=now + timedelta(days=30)))
        db.add_all([
            PrepaEpreuve(classe_id=propre["g1"], type="dissertation", titre="Galop 1", duree_minutes=180,
                         ouvre_le=now - timedelta(hours=1), ferme_le=now + timedelta(days=1)),
            PrepaEpreuve(classe_id=propre["g1"], type="fiche_arret", titre="Galop 2", duree_minutes=75,
                         ouvre_le=now + timedelta(days=2), ferme_le=now + timedelta(days=3)),
            PrepaEpreuve(classe_id=propre["g2"], type="dissertation", titre="Autre groupe", duree_minutes=180,
                         ouvre_le=now - timedelta(hours=1), ferme_le=now + timedelta(days=1)),
        ])
        db.commit()

    r = c.get("/home/dashboard", headers=alice)
    assert r.status_code == 200, r.text
    d = r.json()
    try:
        assert d["user"]["username"] == "alice" and d["user"]["avatar_url"]
        assert d["prepa"] == {"inscrit": True, "niveau": "L1", "matieres": ["Introduction au droit"]}
        assert d["discord"]["linked"] is False and d["discord"]["invite_url"]
        assert d["actu"]["title"] == "Actu du jour" and d["actu"]["kind"] == "actu"
        assert d["article"]["title"] == "Article NAVIRE" and d["article"]["url"]
        assert d["cours"]["titre"] == "Cours tout neuf" and d["cours"]["minutes"] == 12
        assert d["fichiers"]["total"] == 6 and [f["name"] for f in d["fichiers"]["items"]] == ["f0.pdf", "f1.pdf", "f2.pdf", "f3.pdf"]

        # Calendrier : séances de sa matière + communes de son niveau, épreuves de son groupe
        cal = [(e["type"], e["titre"]) for e in d["calendrier"]]
        assert ("cours", "Les sources") in cal and ("cours", "Méthodo") in cal
        assert ("devoir", "Galop 2") in cal and ("devoir", "Autre groupe") not in cal
        assert all(e["sous_titre"] != "Introduction au droit constitutionnel" for e in d["calendrier"])

        # Devoir : l'épreuve ouverte d'abord, puis celle à venir
        dv = d["devoir"]
        assert dv["mode"] == "prepa" and dv["nb_a_faire"] == 2
        assert [(x["titre"], x["etat"]) for x in dv["a_faire"]] == [("Galop 1", "ouverte"), ("Galop 2", "a_venir")]
        assert dv["a_faire"][0]["matiere"] == "Introduction au droit"
    finally:
        with SessionLocal() as db:
            db.query(VeilleItem).filter(VeilleItem.id.in_([actu, article])).delete(synchronize_session=False)
            db.query(File).filter(File.user_id == propre["alice"].id).delete()
            db.commit()


def test_dashboard_sans_prepa_et_discord_lie(propre):
    from app.db.database import SessionLocal
    from app.db.models import User

    c, zoe = propre["c"], _headers(propre["zoe"])
    with SessionLocal() as db:
        db.get(User, propre["zoe"].id).discord_id = f"9{uuid.uuid4().int % 10**12}"
        db.commit()
    d = c.get("/home/dashboard", headers=zoe).json()
    assert d["prepa"]["inscrit"] is False
    assert d["devoir"] == {"mode": "promo"}
    assert d["discord"]["linked"] is True and d["discord"]["code"] is None
    # Pas inscrit Prép'AdJuris : le serveur, pas de salon des cours
    assert d["discord"]["server_url"].startswith("https://discord.com/channels/") and d["discord"]["cours_url"] is None
    assert all(e["type"] != "cours" for e in d["calendrier"])


def test_annonces_console(propre):
    c, A = propre["c"], propre["A"]
    alice, zoe = _headers(propre["alice"]), _headers(propre["zoe"])
    now = datetime.now(timezone.utc)

    # Réservé aux admins
    assert c.get("/admin/home/annonces", headers=zoe).status_code == 403
    assert c.post("/admin/home/annonces", headers=zoe, json={"titre": "x"}).status_code == 403

    # Un bouton a un texte et un lien ; les liens sont en https
    assert c.post("/admin/home/annonces", headers=A, json={"titre": "x", "bouton_label": "Go"}).status_code == 400
    assert c.post("/admin/home/annonces", headers=A,
                  json={"titre": "x", "bouton_label": "Go", "bouton_url": "javascript:alert(1)"}).status_code == 400

    tous = c.post("/admin/home/annonces", headers=A, json={
        "titre": "  Soirée   révisions ", "image_url": "https://img.test/a.jpg",
        "bouton_label": "Je m'inscris", "bouton_url": "https://navire-ai.com/live"}).json()
    assert tous["titre"] == "Soirée révisions" and tous["active"] and tous["audience"] == "tous"
    prepa = c.post("/admin/home/annonces", headers=A, json={"titre": "Pour la Prépa", "audience": "prepa"}).json()
    c.post("/admin/home/annonces", headers=A, json={"titre": "Pour les autres", "audience": "non_prepa"})
    c.post("/admin/home/annonces", headers=A, json={"titre": "Plus tard", "debut": (now + timedelta(days=2)).isoformat()})
    c.post("/admin/home/annonces", headers=A, json={"titre": "Finie", "fin": (now - timedelta(days=1)).isoformat()})
    masquee = c.post("/admin/home/annonces", headers=A, json={"titre": "Masquée"}).json()
    c.patch(f"/admin/home/annonces/{masquee['id']}", headers=A, json={"active": False})

    titres = lambda h: [a["titre"] for a in c.get("/home/dashboard", headers=h).json()["annonces"]]  # noqa: E731
    assert titres(alice) == ["Soirée révisions", "Pour la Prépa"]
    assert titres(zoe) == ["Soirée révisions", "Pour les autres"]
    a0 = c.get("/home/dashboard", headers=alice).json()["annonces"][0]
    assert a0["image_url"] == "https://img.test/a.jpg" and a0["bouton_url"] == "https://navire-ai.com/live"

    # Ordre et suppression
    c.patch(f"/admin/home/annonces/{prepa['id']}", headers=A, json={"position": 0})
    assert titres(alice) == ["Pour la Prépa", "Soirée révisions"]
    assert c.delete(f"/admin/home/annonces/{prepa['id']}", headers=A).status_code == 200
    assert len(c.get("/admin/home/annonces", headers=A).json()["items"]) == 5


def test_evenements_console(propre):
    c, A = propre["c"], propre["A"]
    alice, zoe = _headers(propre["alice"]), _headers(propre["zoe"])
    demain = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()

    assert c.post("/admin/home/evenements", headers=zoe, json={"titre": "x", "date_debut": demain}).status_code == 403
    c.post("/admin/home/evenements", headers=A, json={"titre": "Conférence", "date_debut": demain, "lien": "https://x.fr"})
    c.post("/admin/home/evenements", headers=A, json={"titre": "Live L1", "date_debut": demain, "niveau": "L1"})
    c.post("/admin/home/evenements", headers=A, json={"titre": "Live L2", "date_debut": demain, "niveau": "L2"})
    off = c.post("/admin/home/evenements", headers=A, json={"titre": "Off", "date_debut": demain}).json()
    c.patch(f"/admin/home/evenements/{off['id']}", headers=A, json={"active": False})

    evts = lambda h: {e["titre"] for e in c.get("/home/dashboard", headers=h).json()["calendrier"] if e["type"] == "evenement"}  # noqa: E731
    assert evts(alice) == {"Conférence", "Live L1"}      # niveau Prépa : L1
    assert evts(zoe) == {"Conférence"}                    # pas de niveau connu
    assert c.delete(f"/admin/home/evenements/{off['id']}", headers=A).status_code == 200


def test_discord_salon_des_cours(propre, monkeypatch):
    """Inscrit Prép'AdJuris : l'encart Discord mène au salon principal des cours, s'il est configuré."""
    import app.routers.home as home

    c, alice = propre["c"], _headers(propre["alice"])
    assert c.get("/home/dashboard", headers=alice).json()["discord"]["cours_url"] is None  # salon non configuré
    monkeypatch.setattr(home, "DISCORD_PREPA_ADJURIS_CHANNEL_ID", 4242)
    d = c.get("/home/dashboard", headers=alice).json()["discord"]
    assert d["cours_url"] == f"https://discord.com/channels/{home.DISCORD_GUILD_ID}/4242"


def test_fil_accueil(propre):
    """Fil : posts, actus, articles et cours mélangés, du plus récent au plus ancien, page par page."""
    from app.db.database import SessionLocal
    from app.db.models import LibDocument, UserPost, VeilleItem

    c, alice = propre["c"], _headers(propre["alice"])
    futur = datetime.now(timezone.utc) + timedelta(days=30)   # devant tout ce que la base contient déjà
    with SessionLocal() as db:
        post = UserPost(author_id=propre["zoe"].id, text="Mon devoir de TD", created_at=futur + timedelta(hours=4))
        actu = VeilleItem(external_id=f"t-{uuid.uuid4().hex}", title="Actu du fil", essentiel="e", impact="i",
                          category="civil", source_url="https://x.fr", kind="actu", published_at=futur + timedelta(hours=3))
        article = VeilleItem(external_id=f"t-{uuid.uuid4().hex}", title="Article du fil", essentiel="e", impact="",
                             category="public", source_url="", kind="article", published_at=futur + timedelta(hours=2))
        cours = LibDocument(titre="Cours du fil", kicker=TAG, is_published=True, content={"stats": {"minutes": 9}},
                            created_at=futur + timedelta(hours=1))
        brouillon = LibDocument(titre="Brouillon du fil", kicker=TAG, is_published=False, content={},
                                created_at=futur + timedelta(hours=5))
        db.add_all([post, actu, article, cours, brouillon])
        db.commit()
        ids = {"post": post.id, "veille": [actu.id, article.id], "lib": [cours.id, brouillon.id]}
    try:
        r = c.get("/home/feed?limit=4", headers=alice)
        assert r.status_code == 200, r.text
        d = r.json()
        assert [(i["type"], i["title"] or i["text"]) for i in d["items"]] == [
            ("post", "Mon devoir de TD"), ("actu", "Actu du fil"), ("article", "Article du fil"), ("cours", "Cours du fil"),
        ]
        assert d["items"][0]["author"]["id"] == propre["zoe"].id and d["items"][2]["url"]
        assert d["items"][3]["minutes"] == 9
        assert all(i["title"] != "Brouillon du fil" for i in d["items"])   # brouillons exclus

        p2 = c.get("/home/feed?offset=2&limit=2", headers=alice).json()
        assert [i["type"] for i in p2["items"]] == ["article", "cours"] and p2["offset"] == 2
        assert "is_saved" in d["items"][0] and "saves_count" in d["items"][0]
        assert d["items"][1]["category_label"] and "is_saved" in d["items"][1]
        seuls = c.get("/home/feed?type=article&limit=1", headers=alice).json()["items"]
        assert [i["type"] for i in seuls] == ["article"]
        assert c.get("/home/feed?type=x", headers=alice).status_code == 400
        assert c.get("/home/feed").status_code in (401, 403)   # connecté seulement
        assert "can_publish_articles" in c.get("/home/dashboard", headers=alice).json()["user"]
    finally:
        with SessionLocal() as db:
            db.query(UserPost).filter(UserPost.id == ids["post"]).delete()
            db.query(VeilleItem).filter(VeilleItem.id.in_(ids["veille"])).delete(synchronize_session=False)
            db.query(LibDocument).filter(LibDocument.id.in_(ids["lib"])).delete(synchronize_session=False)
            db.commit()
