"""
Adresses lisibles des actus et des documents Lib (navire-ai.com/actus/<slug>,
navire-ai.com/lib/<slug>) : slug posé à la création, figé ensuite (sauf
brouillon Lib), rattrapage des anciennes lignes, flux /seo/* pour la
synchronisation Framer, résolution d'un slug par les embeds.

Lancer : pytest tests/test_seo.py
"""

import os
import uuid
from types import SimpleNamespace

import pytest

for k, v in {
    "OPENAI_API_KEY": "x", "BREVO_API_KEY_MEOLES": "x",
    "STRIPE_SECRET_KEY_MEOLES": "x", "STRIPE_WEBHOOK_SECRET_MEOLES": "x",
    "STRIPE_SECRET_KEY": "sk_test_x", "STRIPE_WEBHOOK_SECRET": "whsec_x",
    "DATABASE_URL": "sqlite:///./test_seo.db",
}.items():
    os.environ.setdefault(k, v)

from fastapi.testclient import TestClient  # noqa: E402

ADMIN = {"X-Admin-Code": "THORKISHERE"}


def _blocs(n_paras: int = 30) -> list[dict]:
    blocs, i = [], 0

    def add(t, text, **kw):
        nonlocal i
        blocs.append({"id": f"b{i}", "t": t, "text": text, "html": kw.pop("html", text), **kw})
        i += 1

    add("h1", "ÉTAPE 1. NOTIONS")
    add("h2", "TITRE 1. LA DISTRIBUTION")
    for k in range(n_paras // 2):
        add("p", f"Paragraphe {k} sur la distribution directe.",
            html=f'<strong class="nl-lead">{k}. Distribution.- </strong>Texte <span class="nl-art">art. 1240</span> numéro {k}.')
    add("pdp", "POINTS DE PASSAGE")
    add("h1", "ÉTAPE 2. CONTRATS")
    add("h2", "TITRE 1. LA FRANCHISE")
    for k in range(n_paras // 2):
        add("p", f"Suite secrète {k}.")
    return blocs


@pytest.fixture(scope="module")
def env():
    import app.main as main
    from app.db.database import Base, SessionLocal, engine

    engine.dispose()
    Base.metadata.create_all(bind=engine)
    ns = SimpleNamespace(c=TestClient(main.app), tag=uuid.uuid4().hex[:6], db=SessionLocal())
    yield ns
    ns.db.close()


def test_slugify():
    from app.services.seo import slugify

    # Adresses déjà publiées sur Framer : elles ne doivent pas changer.
    assert slugify("Imprévision : la Cour précise les conditions de l'article 1195") == \
        "imprevision-la-cour-precise-les-conditions-de-l-article-1195"
    assert slugify("Larzul 3 : la nullité des décisions de SAS prises en violation des statuts est absolue") == \
        "larzul-3-la-nullite-des-decisions-de-sas-prises-en-violation-des-statuts"
    assert slugify("Faute de la victime : l'organisateur qui n'a pas donné les consignes de sécurité engage sa responsabilité") == \
        "faute-de-la-victime-l-organisateur-qui-n-a-pas-donne-les-consignes"
    assert slugify("Droit des sociétés") == "droit-des-societes"
    assert slugify("Fiche d'arrêt PERREUX") == "fiche-d-arret-perreux"
    assert len(slugify("mot " * 60)) <= 75
    assert slugify("!!!") == ""


def test_slug_actu_a_la_creation(env):
    from app.db.models import VeilleItem

    titre = f"Garde à vue {env.tag} : notification immédiate du droit au silence"
    a = VeilleItem(external_id=f"seo-a-{env.tag}", title=titre, essentiel="E", impact="I", source_url="https://x.fr")
    b = VeilleItem(external_id=f"seo-b-{env.tag}", title=titre, essentiel="E", impact="", source_url="https://x.fr")
    env.db.add(a)
    env.db.commit()
    env.db.add(b)
    env.db.commit()
    assert a.slug == f"garde-a-vue-{env.tag}-notification-immediate-du-droit-au-silence"
    assert b.slug == f"{a.slug}-{b.id}"            # déjà pris : -<id>
    a.title = "Autre titre"
    env.db.commit()
    env.db.refresh(a)
    assert a.slug.startswith("garde-a-vue")        # figé après la création


def test_slug_lib_brouillon_puis_fige(env):
    from app.db.models import LibDocument

    doc = LibDocument(titre=f"Document importé {env.tag}", content={"blocks": _blocs()}, is_published=False)
    perso = LibDocument(titre=f"Mon PDF {env.tag}", kind="perso", owner_id=1, content={})
    env.db.add_all([doc, perso])
    env.db.commit()
    assert doc.slug == f"document-importe-{env.tag}"
    assert perso.slug is None                       # pas de page publique

    doc.titre = f"Droit de la distribution {env.tag}"
    env.db.commit()
    assert doc.slug == f"droit-de-la-distribution-{env.tag}"   # brouillon : suit le titre

    doc.titre = f"Droit de la distribution {env.tag} (2027)"
    doc.is_published = True
    env.db.commit()
    assert doc.slug == f"droit-de-la-distribution-{env.tag}-2027"  # publié dans le même geste

    doc.titre = "Nouveau titre"
    env.db.commit()
    assert doc.slug == f"droit-de-la-distribution-{env.tag}-2027"  # publié : figé
    env.db.refresh(doc)
    env.tag_doc = doc.id


def test_backfill(env):
    from sqlalchemy import update

    from app.db.models import VeilleItem
    from app.services import seo

    old = VeilleItem(external_id=f"seo-old-{env.tag}", title=f"Ancienne actu {env.tag} de la", essentiel="E",
                     impact="", source_url="https://x.fr")
    env.db.add(old)
    env.db.commit()
    env.db.execute(update(VeilleItem.__table__).where(VeilleItem.__table__.c.id == old.id).values(slug=None))
    env.db.commit()
    assert seo.backfill(env.db) >= 1
    env.db.refresh(old)
    assert old.slug == f"ancienne-actu-{env.tag}"   # mots vides de fin retirés


def test_flux_actus_et_resolution(env):
    from app.db.models import VeilleItem

    art = VeilleItem(
        external_id=f"seo-art-{env.tag}", kind="article", title=f"Mon article {env.tag}",
        essentiel="Extrait", impact="", source_url="https://navire-ai.com/actus/NA0", source_name="NAVIRE Articles",
        body_html="<h3>Intertitre<br></h3>Premier paragraphe.<br><br>Second paragraphe.<ul><li>point</li></ul>",
    )
    env.db.add(art)
    env.db.commit()

    items, offset = [], 0
    while True:
        page = env.c.get(f"/seo/actus?limit=100&offset={offset}").json()
        items += page["items"]
        offset += len(page["items"])
        if not page["has_more"]:
            break
    by_id = {i["navire_id"]: i for i in items}
    a = by_id[art.id]
    assert a["slug"] == f"mon-article-{env.tag}" and a["url"].endswith(f"/actus/mon-article-{env.tag}")
    assert a["type"] == "article" and a["source"] == "" and a["lien_source"] is None
    assert a["lien_navire"].endswith(f"/actus?actu=NA{art.id}")
    assert a["contenu_html"] == "<h3>Intertitre</h3><p>Premier paragraphe.</p><p>Second paragraphe.</p><ul><li>point</li></ul>"
    assert a["date_publication"].endswith("T00:00:00.000Z")

    actu = next(i for i in items if i["type"] == "actu" and i["titre"].startswith("Garde à vue"))
    assert actu["contenu_html"].startswith("<h3>L’essentiel</h3><p>E</p>")

    r = env.c.get(f"/veille/actus/par-slug/{a['slug']}").json()
    assert r["id"] == art.id and r["kind"] == "article"
    assert env.c.get("/veille/actus/par-slug/inconnu-xyz").status_code == 404
    hub = env.c.get(f"/veille/actus?q={env.tag}&kind=article").json()["items"][0]
    assert hub["slug"] == a["slug"] and hub["page_url"] == a["url"]


def test_flux_lib(env):
    from app.db.models import LibDocument

    plus = LibDocument(titre=f"Cours Lib+ {env.tag}", is_plus=True, is_published=True, niveau="L3",
                       content={"blocks": _blocs()})
    brouillon = LibDocument(titre=f"Brouillon {env.tag}", content={"blocks": _blocs()})
    env.db.add_all([plus, brouillon])
    env.db.commit()

    items = {i["navire_id"]: i for i in env.c.get("/seo/lib").json()["items"]}
    assert brouillon.id not in items and plus.id in items
    pub = items[env.tag_doc]
    assert pub["url"].endswith(f"/lib/droit-de-la-distribution-{env.tag}-2027")
    assert pub["lien_navire"].endswith(f"/lib?doc={env.tag_doc}")
    html = pub["contenu_html"]
    assert "<h2>Au programme</h2><ul><li><p>Étape 1. Notions</p><ul><li><p>Titre 1. La distribution</p></li></ul></li>" in html
    assert "<h2>Extrait</h2><h3>Étape 1. Notions</h3>" in html
    assert "<strong>0. Distribution.- </strong>Texte art. 1240" in html   # gras gardé, surlignage retiré
    assert "Suite secrète" not in html and "POINTS DE PASSAGE" not in html  # jamais plus que l'aperçu visiteur
    assert pub["description"] and len(pub["description"]) <= 160
    # Lib+ : présentation et plan, sans extrait
    assert "<h2>Au programme</h2>" in items[plus.id]["contenu_html"]
    assert "Extrait" not in items[plus.id]["contenu_html"]

    r = env.c.get(f"/lib/par-slug/{pub['slug']}").json()
    assert r["id"] == env.tag_doc
    assert env.c.get(f"/lib/par-slug/{brouillon.slug}").status_code == 404
    cat = {i["id"]: i for i in env.c.get("/lib/catalogue").json()["items"]}
    assert cat[env.tag_doc]["page_url"] == pub["url"]


def test_admin_slug(env):
    other = env.c.get("/seo/lib").json()["items"]
    r = env.c.patch(f"/lib/admin/documents/{env.tag_doc}", headers=ADMIN, json={"slug": "Pas valide !"})
    assert r.status_code == 400
    taken = next(i["slug"] for i in other if i["navire_id"] != env.tag_doc)
    r = env.c.patch(f"/lib/admin/documents/{env.tag_doc}", headers=ADMIN, json={"slug": taken})
    assert r.status_code == 409
    r = env.c.patch(f"/lib/admin/documents/{env.tag_doc}", headers=ADMIN, json={"slug": f"droit-distribution-{env.tag}"})
    assert r.status_code == 200 and r.json()["slug"] == f"droit-distribution-{env.tag}"
