"""
Onglet Prépa : copie .docx mise en forme par NAVIRE, révisions et
commentaires du correcteur (visibles par l'étudiant une fois la correction
rendue), exports .docx (révisions Word) et .pdf ; cours Lib suivis ; séance
déplacée par la console.

Lancer : pytest tests/test_copies.py
"""

import io
import os
import zipfile
from datetime import datetime, timedelta, timezone

import pytest

from tests.test_lib_prepa import MATIERE, _headers, base_propre, env, monde  # noqa: F401


def _docx() -> bytes:
    import docx

    d = docx.Document()
    d.add_paragraph("La cause en droit des contrats")
    d.add_paragraph("Introduction").runs[0].bold = True
    p = d.add_paragraph("La cause a été supprimée par  l'ordonnance de 2016. ")
    p.add_run("Elle subsiste").italic = True
    p.add_run(" pourtant dans le Code civil.")
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


@pytest.fixture()
def copie(monde):
    c, alice = monde["c"], _headers(monde["alice"])
    r = c.post("/lib/prepa/devoirs", headers=alice, data={"matiere_key": MATIERE, "titre": "Dissertation"},
               files={"file": ("copie.docx", _docx(), "application/octet-stream")})
    assert r.status_code == 200, r.text
    return r.json()["id"]


def test_copie_mise_en_forme_et_corrigee(monde, copie):
    c, P, alice = monde["c"], _headers(monde["prof"]), _headers(monde["alice"])

    v = c.get(f"/professeurs/devoirs/{copie}/copie", headers=P).json()
    blocs = {b["t"]: b for b in v["blocs"]}
    assert blocs["titre"]["text"] == "La cause en droit des contrats"
    assert blocs["h"]["text"] == "Introduction"
    p = blocs["p"]
    assert p["text"] == "La cause a été supprimée par l'ordonnance de 2016. Elle subsiste pourtant dans le Code civil."
    assert "".join(r[0] for r in p["runs"]) == p["text"] and [r[2] for r in p["runs"]] == [False, True, False]

    t = p["text"]
    i = t.index("supprimée")
    post = lambda **k: c.post(f"/professeurs/devoirs/{copie}/annotations", headers=P, json=k)  # noqa: E731
    r = post(type="correction", bloc=p["id"], debut=i, fin=i + len("supprimée"), texte="abandonnée")
    assert r.status_code == 200 and r.json()["citation"] == "supprimée" and r.json()["auteur"] == "prof"
    assert "auteur_avatar" in r.json()        # photo de profil du correcteur, sur ses commentaires
    # Une seconde correction sur le même passage est refusée
    assert post(type="correction", bloc=p["id"], debut=i + 2, fin=i + 4, texte="x").status_code == 409
    j = t.index("Elle subsiste")
    com = post(type="commentaire", bloc=p["id"], debut=j, fin=j + 13, texte="Par l'objet et le but.").json()
    assert post(type="surligne", bloc=p["id"], debut=0, fin=8).status_code == 200
    k = t.index("2016") + 4
    assert post(type="correction", bloc=p["id"], debut=k, fin=k, texte=" (n° 2016-131)").status_code == 200
    assert post(type="commentaire", bloc=p["id"], debut=0, fin=4, texte="").status_code == 400
    assert post(type="commentaire", bloc=p["id"], debut=0, fin=999, texte="x").status_code == 400
    assert c.patch(f"/professeurs/annotations/{com['id']}", headers=P,
                   json={"texte": "Par l'objet, le but et le contenu."}).json()["texte"].endswith("contenu.")

    # Avant la correction rendue : l'étudiant ne voit que sa copie
    eleve = c.get(f"/lib/prepa/devoirs/{copie}/copie", headers=alice).json()
    assert eleve["annotations"] == [] and eleve["blocs"]
    assert c.get(f"/lib/prepa/devoirs/{copie}/copie", headers=_headers(monde["zoe"])).status_code == 404

    assert c.patch(f"/professeurs/devoirs/{copie}", headers=P,
                   json={"note": "15/20", "commentaire": "Bonne copie.", "statut": "corrige"}).status_code == 200
    eleve = c.get(f"/lib/prepa/devoirs/{copie}/copie", headers=alice).json()
    assert sorted(a["type"] for a in eleve["annotations"]) == ["commentaire", "correction", "correction", "surligne"]
    assert eleve["devoir"]["note"] == "15/20"

    # Export Word : révisions et commentaires natifs
    r = c.get(f"/lib/prepa/devoirs/{copie}/export?format=docx", headers=alice)
    assert r.status_code == 200 and "corrig" in r.headers["content-disposition"]
    z = zipfile.ZipFile(io.BytesIO(r.content))
    xml = z.read("word/document.xml").decode()
    assert "<w:del " in xml and "<w:delText" in xml and "supprimée" in xml
    assert "<w:ins " in xml and "abandonnée" in xml and "(n° 2016-131)" in xml
    assert "w:commentReference" in xml and 'w:highlight w:val="yellow"' in xml
    assert "15/20" in xml and "Bonne copie." in xml
    assert "contenu." in z.read("word/comments.xml").decode()

    # Export PDF
    r = c.get(f"/lib/prepa/devoirs/{copie}/export?format=pdf", headers=alice)
    assert r.status_code == 200 and r.content[:4] == b"%PDF"
    import fitz
    texte = "".join(pg.get_text() for pg in fitz.open(stream=r.content, filetype="pdf"))
    assert "abandonnée" in texte and "Commentaires du correcteur" in texte
    assert c.get(f"/lib/prepa/devoirs/{copie}/export?format=odt", headers=alice).status_code == 400

    # Retrait d'une annotation ; un autre étudiant ne peut rien
    assert c.delete(f"/professeurs/annotations/{com['id']}", headers=P).status_code == 200
    assert c.delete(f"/professeurs/annotations/{com['id']}", headers=P).status_code == 404
    assert c.post(f"/professeurs/devoirs/{copie}/annotations", headers=alice,
                  json={"type": "surligne", "bloc": p["id"], "debut": 0, "fin": 3}).status_code == 403


def test_cours_suivis_et_seance_deplacee(monde):
    from app.db.database import SessionLocal
    from app.db.models import LibDocument, PrepaAdjurisSeance

    c, alice, zoe = monde["c"], _headers(monde["alice"]), _headers(monde["zoe"])
    A = {"X-Admin-Code": os.environ["ADMIN_CODE"]}
    db = SessionLocal()
    doc = db.query(LibDocument).filter_by(titre="Droit des obligations").one().id
    s = db.query(PrepaAdjurisSeance).filter_by(titre="Les sources").one()
    sid, avant = s.id, s.date_debut
    db.close()

    assert c.post(f"/lib/prepa/suivis/{doc}", headers=zoe).status_code == 403
    assert c.post(f"/lib/prepa/suivis/{doc}", headers=alice).json()["suivi"] is True
    assert c.post(f"/lib/prepa/suivis/{doc}", headers=alice).status_code == 200  # idempotent
    v = c.get("/lib/prepa", headers=alice).json()
    assert [d["titre"] for d in v["suivis"]] == ["Droit des obligations"]
    assert c.get(f"/lib/documents/{doc}?mode=lib", headers=alice).json()["suivi_prepa"] is True
    assert "suivi_prepa" not in c.get(f"/lib/documents/{doc}?mode=lib", headers=zoe).json()
    assert c.delete(f"/lib/prepa/suivis/{doc}", headers=alice).json()["suivi"] is False
    assert c.get("/lib/prepa", headers=alice).json()["suivis"] == []

    # Déplacée par la console : l'emploi du temps garde la date d'origine
    nouvelle = (datetime.now(timezone.utc) + timedelta(days=6)).replace(microsecond=0)
    r = c.patch(f"/prepa/adjuris/admin/agenda/seances/{sid}", headers=A, json={"date_debut": nouvelle.isoformat()})
    assert r.status_code == 200, r.text
    seance = next(x for x in c.get("/lib/prepa", headers=alice).json()["seances"] if x["id"] == sid)
    assert seance["date_initiale"] is not None and seance["en_cours"] is False
    assert datetime.fromisoformat(seance["date_initiale"]).replace(microsecond=0) == avant.replace(
        tzinfo=timezone.utc, microsecond=0)
    # Remise à sa date : plus de trace du déplacement
    c.patch(f"/prepa/adjuris/admin/agenda/seances/{sid}", headers=A,
            json={"date_debut": avant.replace(tzinfo=timezone.utc).isoformat()})
    seance = next(x for x in c.get("/lib/prepa", headers=alice).json()["seances"] if x["id"] == sid)
    assert seance["date_initiale"] is None
    assert v["facturation"][0]["matiere_key"] == MATIERE


def test_copie_saisie_et_mode_suggestion(monde):
    """Copie rédigée dans NAVIRE (sans fichier), corrigée en mode suggestion
    (le professeur écrit dans la copie), visible dans Mes copies (Fichiers)."""
    c, P, alice = monde["c"], _headers(monde["prof"]), _headers(monde["alice"])
    blocs = [
        {"t": "h", "runs": [["Introduction", True, False]]},
        {"t": "p", "runs": [["La coutume  est ", False, False], ["une source", False, True], [" du droit.", False, False]]},
        {"t": "p", "runs": [["   ", False, False]]},
    ]
    assert c.post("/lib/prepa/devoirs/texte", headers=alice, json={"matiere_key": MATIERE, "blocs": []}).status_code == 422
    assert c.post("/lib/prepa/devoirs/texte", headers=alice,
                  json={"matiere_key": "L1_droit_constit", "blocs": blocs}).status_code == 403
    r = c.post("/lib/prepa/devoirs/texte", headers=alice, json={"matiere_key": MATIERE, "titre": "Galop", "blocs": blocs})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["titre"] == "Galop" and d["filename_original"].endswith(".docx")

    v = c.get(f"/professeurs/devoirs/{d['id']}/copie", headers=P).json()
    assert [b["t"] for b in v["blocs"]] == ["h", "p"]
    p = v["blocs"][1]
    assert p["text"] == "La coutume est une source du droit."
    # Le fichier original (.docx) se télécharge comme une copie déposée
    assert c.get(f"/professeurs/devoirs/{d['id']}/download", headers=P).status_code == 200

    # Mode suggestion : les corrections d'un paragraphe remplacées d'un coup
    i = p["text"].index("une source")
    put = lambda corr: c.put(f"/professeurs/devoirs/{d['id']}/corrections", headers=P,  # noqa: E731
                             json={"bloc": p["id"], "corrections": corr})
    assert put([{"debut": 0, "fin": 5, "texte": ""}, {"debut": 3, "fin": 8, "texte": ""}]).status_code == 409
    r = put([{"debut": i, "fin": i + 3, "texte": "la"}, {"debut": len(p["text"]), "fin": len(p["text"]), "texte": " Toujours ?"}])
    assert r.status_code == 200, r.text
    assert [(x["citation"], x["texte"]) for x in r.json()["corrections"]] == [("une", "la"), ("", " Toujours ?")]
    # Un commentaire n'est pas touché par le remplacement des corrections
    assert c.post(f"/professeurs/devoirs/{d['id']}/annotations", headers=P,
                  json={"type": "commentaire", "bloc": p["id"], "debut": 0, "fin": 10, "texte": "Définis."}).status_code == 200
    assert put([{"debut": i, "fin": i + 3, "texte": "la"}]).status_code == 200
    anns = c.get(f"/professeurs/devoirs/{d['id']}/copie", headers=P).json()["annotations"]
    assert sorted(a["type"] for a in anns) == ["commentaire", "correction"]

    # Rien pour l'étudiant avant la correction rendue ; ensuite, la copie
    # corrigée est dans Mes copies (Fichiers), en PDF avec les révisions.
    assert c.get(f"/lib/prepa/devoirs/{d['id']}/copie", headers=alice).json()["annotations"] == []
    assert c.patch(f"/professeurs/devoirs/{d['id']}", headers=P, json={"statut": "corrige", "note": "13/20"}).status_code == 200
    assert len(c.get(f"/lib/prepa/devoirs/{d['id']}/copie", headers=alice).json()["annotations"]) == 2
    secs = {s["id"]: s for s in c.get("/files/explorer", headers=alice).json()["sections"]}
    items = [x for f in secs["devoirs"]["items"] for x in f["children"]]
    item = next(x for x in items if x["id"] == f"d-{d['id']}")
    assert item["label"] == "Galop (corrigée)" and item["src"].endswith("/export?format=pdf")
    pdf = c.get(item["src"], headers=alice)
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"


def test_professeur_ajoute_la_copie_d_un_etudiant(monde):
    """Copie rendue hors NAVIRE (mail, papier scanné) : le professeur la dépose
    au nom d'un étudiant de son groupe ; elle se corrige comme les autres et la
    correction arrive dans l'espace Prépa de l'étudiant."""
    c, P, alice, zoe = monde["c"], _headers(monde["prof"]), _headers(monde["alice"]), _headers(monde["zoe"])
    fichier = {"file": ("copie_ynes.docx", _docx(), "application/octet-stream")}
    url = f"/professeurs/classes/{monde['g1']}/copies"

    # Réservé aux professeurs du groupe, pour un étudiant du groupe
    assert c.post(url, headers=zoe, data={"user_id": monde["alice"].id}, files=fichier).status_code == 403
    assert c.post(f"/professeurs/classes/{monde['g2']}/copies", headers=P, data={"user_id": monde["alice"].id},
                  files=fichier).status_code == 404
    assert c.post(url, headers=P, data={"user_id": monde["zoe"].id}, files=fichier).status_code == 404

    r = c.post(url, headers=P, data={"user_id": monde["alice"].id, "message": "Reçue par mail."}, files=fichier)
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["titre"] == "copie_ynes" and d["statut"] == "depose" and d["classe_id"] == monde["g1"]
    assert d["etudiant"]["user_id"] == monde["alice"].id
    assert d["message"].startswith("Copie transmise par prof") and d["message"].endswith("Reçue par mail.")

    # Dans « À corriger » du professeur, mise en forme, et chez l'étudiante
    assert any(x["id"] == d["id"] for x in c.get("/professeurs/me/devoirs", headers=P).json()["items"])
    assert c.get(f"/professeurs/devoirs/{d['id']}/copie", headers=P).json()["blocs"]
    assert c.patch(f"/professeurs/devoirs/{d['id']}", headers=P, json={"note": "14/20", "statut": "corrige"}).status_code == 200
    mes = c.get("/lib/prepa", headers=alice).json()["devoirs"]
    assert any(x["id"] == d["id"] and x["note"] == "14/20" for x in mes)

    # Fichier illisible : refusé
    assert c.post(url, headers=P, data={"user_id": monde["alice"].id},
                  files={"file": ("x.pdf", b"pas un pdf", "application/pdf")}).status_code in (400, 422)


def _pdf_scanne() -> bytes:
    """Un PDF sans texte, comme une copie papier passée au scanner."""
    import fitz

    doc = fitz.open()
    page = doc.new_page()
    page.draw_rect(fitz.Rect(50, 50, 500, 700), color=(0, 0, 0), fill=(0.9, 0.9, 0.9))
    return doc.tobytes()


def test_professeur_ajoute_une_copie_papier_scannee(monde):
    """PDF scanné (aucun texte) : refusé au dépôt étudiant, accepté au dépôt du
    professeur ; il se corrige par appréciation, note et PDF annoté."""
    c, P, alice = monde["c"], _headers(monde["prof"]), _headers(monde["alice"])
    scan = ("copie_papier.pdf", _pdf_scanne(), "application/pdf")
    assert c.post("/lib/prepa/devoirs", headers=alice, data={"matiere_key": MATIERE},
                  files={"file": scan}).status_code == 422

    r = c.post(f"/professeurs/classes/{monde['g1']}/copies", headers=P, data={"user_id": monde["alice"].id},
               files={"file": scan})
    assert r.status_code == 200, r.text
    d = r.json()["id"]
    v = c.get(f"/professeurs/devoirs/{d}/copie", headers=P).json()
    assert v["scan"] is True and v["blocs"] == []
    assert c.get(f"/professeurs/devoirs/{d}/download", headers=P).content[:4] == b"%PDF"
    assert c.get(f"/professeurs/devoirs/{d}/export?format=pdf", headers=P).content[:4] == b"%PDF"

    # Correction : PDF annoté joint, appréciation et note ; l'étudiante voit tout
    assert c.post(f"/professeurs/devoirs/{d}/correction", headers=P,
                  files={"file": ("corrige.pdf", _pdf_scanne(), "application/pdf")}).status_code == 200
    assert c.patch(f"/professeurs/devoirs/{d}", headers=P,
                   json={"commentaire": "Bon plan.", "note": "13/20", "statut": "corrige"}).status_code == 200
    e = c.get(f"/lib/prepa/devoirs/{d}/copie", headers=alice).json()
    assert e["scan"] is True and e["devoir"]["note"] == "13/20" and e["devoir"]["correction"] is True
    assert c.get(f"/lib/prepa/devoirs/{d}/fichier", headers=alice).content[:4] == b"%PDF"
    assert c.get(f"/lib/prepa/devoirs/{d}/correction", headers=alice).status_code == 200
