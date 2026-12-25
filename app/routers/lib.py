"""
app/routers/lib.py
==================
NAVIRE Lib : bibliothèque de cours, dissertations et fiches, lue dans l'embed
(embeds/lib.html), en deux modes :

- Lib (tout compte) : simple consultation, le document entier, sans point de
  passage ni Elo. Les documents Lib+ n'y figurent pas.
- Lib+ (abonnés NAVIRE AI, NAVIRE AI+ ou AdJuris) : tous les documents, et des
  points de passage dans le cours. Chacun pose une seule question ; tant
  qu'elle n'est pas réussie, la suite reste floutée. Chaque essai tire une
  autre question de la réserve du point de passage ; après LIB_ESSAIS_MAX
  échecs, l'élève peut passer à la suite (sans Elo). Un chat NAVIRE AI, nourri
  de l'extrait lu, suit chaque point de passage.

Mes fichiers : les PDF que l'élève a déposés dans « Mes fichiers » apparaissent
dans sa bibliothèque (kind "perso", visibles par lui seul). Lus à la première
ouverture ; en Lib+, des points de passage s'y placent tout seuls (structure
du document, sinon tous les LIB_PERSO_MOTS mots) et leurs questions sont
rédigées par l'IA quand l'élève y arrive. Sans Elo à gagner ni à avoir.

Prépa : les PDF de l'espace Prép'AdJuris (matières, méthodo, dépôts des
chargés de TD) sont aussi des documents Lib (kind "prepa", pastille Prépa),
lus comme un cours, sans PDF à ouvrir. Un document par ressource
(prepa_ressource_id), visible des seuls étudiants qui ont accès à la
ressource ; lu à la première ouverture, points de passage comme Mes fichiers.

Visiteur (sans compte) : la bibliothèque Lib se parcourt, et chaque document
s'ouvre en aperçu (LIB_VISITEUR_PCT % des blocs, LIB_VISITEUR_MIN au moins) ;
la suite, floutée, demande de créer un compte (gate « compte »). Lib+ exige
un compte.

Pass admin (User.is_admin) : Lib+ ouvert, aucun verrou d'Elo, chaque point de
passage peut être passé sans répondre, et les brouillons s'ouvrent en aperçu.

Étudiant (auth NAVIRE) :
  GET  /lib/catalogue                     → documents publiés + progression
  GET  /lib/documents/{id}?mode=lib|plus  → plan, blocs lisibles, verrou suivant
  GET  /lib/checkpoints/{id}/question     → la question de l'essai (sans réponse)
  POST /lib/checkpoints/{id}/submit       → correction, progression, Elo
  POST /lib/checkpoints/{id}/passer       → suite ouverte après les échecs
  POST /lib/chat                          → question à NAVIRE AI sur le cours
  GET  /lib/adjuris                       → PDF Prép'AdJuris de l'étudiant (dont ceux du chargé de TD)
  GET  /lib/prepa                         → vue Prépa (app/routers/lib_prepa.py)
  GET  /lib/embed                         → page d'embed servie par l'API

Admin (jeton d'un compte is_admin, ou X-Admin-Code) :
  GET    /lib/admin/documents
  POST   /lib/admin/documents                       (import .docx / .pdf)
  GET    /lib/admin/documents/{id}                  (blocs + réponses)
  PATCH  /lib/admin/documents/{id}
  DELETE /lib/admin/documents/{id}
  POST   /lib/admin/documents/{id}/fichier          (nouvelle version du fichier)
  POST   /lib/admin/documents/{id}/image            (image de l'encart, Cloudinary)
  DELETE /lib/admin/documents/{id}/image
  POST   /lib/admin/documents/{id}/detecter         (replace les points de passage)
  GET    /lib/admin/documents/{id}/source           (fichier d'origine)
  POST   /lib/admin/documents/{id}/checkpoints      (point de passage manuel)
  PATCH  /lib/admin/checkpoints/{id}
  DELETE /lib/admin/checkpoints/{id}
  POST   /lib/admin/checkpoints/{id}/generer-ia     (questions par OpenAI)

Le contenu verrouillé n'est jamais envoyé : l'API ne renvoie que les blocs
jusqu'au point de passage ouvert, plus quelques blocs d'aperçu que l'embed
affiche floutés.
"""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, File as FastAPIFile, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, Field
from sqlalchemy import case, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import STORAGE_PATH
from app.core.lib_cover import lib_image_url
from app.db.database import get_db
from app.core.limits import check_navire_daily_limit
from app.core.prepa_adjuris_config import matiere_label
from app.db.models import (
    File,
    LibCheckpoint,
    LibDocument,
    LibFavori,
    LibProgress,
    PrepaAdjurisEnrollment,
    PrepaAdjurisRessource,
    User,
)
from app.routers.admin import verify_admin_code
from app.routers.auth import get_current_user, get_current_user_optional
from app.services import lib_parser as parser
from app.services import seo
from app.services.elo import apply_elo_delta, tier_from_elo

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/lib", tags=["lib"])

LIB_DIR = Path(STORAGE_PATH) / "Lib"
LIB_MAX_BYTES = 50 * 1024 * 1024

# Réglages par défaut des points de passage détectés : le k-ième (k = 0, 1…)
# exige k × PALIER Elo et en rapporte RECOMPENSE. Un élève qui valide tout
# le cours gagne donc exactement l'Elo du verrou suivant ; l'Elo des QCM
# NAVIRE lui donne de l'avance.
ELO_PALIER = int(os.getenv("LIB_ELO_PALIER", "10"))
RECOMPENSE = int(os.getenv("LIB_RECOMPENSE_ELO", "10"))
SEUIL_PCT = int(os.getenv("LIB_SEUIL_PCT", "60"))
ESSAIS_MAX = int(os.getenv("LIB_ESSAIS_MAX", "3"))
PERSO_MOTS = int(os.getenv("LIB_PERSO_MOTS", "1200"))  # Mes fichiers : un point de passage tous les N mots
TEASER_BLOCKS = 4
# Visiteur sur un document « compte » : part du document envoyée (le début ;
# l'embed floute la page au bout de quelques secondes et propose un compte).
VISITEUR_PCT = int(os.getenv("LIB_VISITEUR_PCT", "15"))
VISITEUR_MIN = int(os.getenv("LIB_VISITEUR_MIN", "4"))

ELO_ADMIN = 10**9                   # pass admin : aucun verrou d'Elo
PLANS_PLUS = ("membre", "membre+")  # NAVIRE AI, NAVIRE AI+
REFUS_PLUS = "NAVIRE Lib+ est réservé aux abonnés NAVIRE AI, NAVIRE AI+ et les cours particuliers."

KINDS = ("cours", "fiche", "fiche_arret", "commentaire", "dissertation", "cas_pratique")

# Accès d'un document de la bibliothèque, réglé dans la console :
#   libre  → gratuit, lisible en entier sans compte ;
#   compte → gratuit avec un compte (visiteur : le début, puis la page se
#            floute et une fenêtre propose de créer un compte) ;
#   membre → Lib+ : abonnés NAVIRE AI / NAVIRE AI+ et inscrits Prép'AdJuris.
ACCES = ("libre", "compte", "membre")


def acces_doc(doc: LibDocument) -> str:
    if doc.is_plus:
        return "membre"
    return "libre" if doc.sans_compte else "compte"


def _set_acces(doc: LibDocument, acces: str) -> None:
    doc.is_plus = acces == "membre"
    doc.sans_compte = acces == "libre"


# ============================================================
# Outils
# ============================================================

def has_plus(db: Session, user: User | None) -> bool:
    """Lib+ : admin, abonné NAVIRE AI / NAVIRE AI+, ou inscrit AdJuris actif."""
    if not user:
        return False
    if user.is_admin or (user.plan or "free") in PLANS_PLUS:
        return True
    return db.execute(
        select(PrepaAdjurisEnrollment.id).where(
            PrepaAdjurisEnrollment.user_id == user.id, PrepaAdjurisEnrollment.status == "active"
        ).limit(1)
    ).first() is not None


def _require_plus(db: Session, user: User) -> None:
    if not has_plus(db, user):
        raise HTTPException(403, detail=REFUS_PLUS)


def _blocks(doc: LibDocument) -> list[dict]:
    return (doc.content or {}).get("blocks") or []


def _active(doc: LibDocument) -> list[LibCheckpoint]:
    return sorted((c for c in doc.checkpoints if c.is_active), key=lambda c: (c.anchor_block, c.id))


def _progress_map(db: Session, user: User | None, doc_ids: list[int]) -> dict[int, LibProgress]:
    if not user or not doc_ids:
        return {}
    rows = db.execute(
        select(LibProgress).where(LibProgress.user_id == user.id, LibProgress.document_id.in_(doc_ids))
    ).scalars().all()
    return {p.checkpoint_id: p for p in rows}


def _total_points(c: LibCheckpoint) -> int:
    return sum(int(q.get("points", 1)) for q in (c.questions or []))


def _is_admin(user: User | None) -> bool:
    return bool(user and user.is_admin)


def _elo(user: User | None) -> int:
    """Elo pris en compte pour les verrous : le pass admin les ouvre tous."""
    if not user:
        return 0
    return ELO_ADMIN if user.is_admin else int(user.elo or 0)


def _state(doc: LibDocument, prog: dict[int, LibProgress], elo: int, admin: bool = False) -> dict:
    """
    Où en est l'élève : premier point de passage non validé (le verrou), état
    de chaque point de passage, index du dernier bloc lisible. Avec le pass
    admin, chaque point de passage peut être passé sans répondre.
    """
    blocks = _blocks(doc)
    cps = _active(doc)
    gate = None
    items = []
    for c in cps:
        p = prog.get(c.id)
        passed = bool(p and p.passed)
        final = not parser.locks_content(blocks, c.anchor_block)
        if passed:
            status = "passed"
        elif gate is None:
            status = "elo" if elo < c.elo_requis else "open"
            gate = c
        else:
            status = "locked"
        items.append({
            "id": c.id,
            "anchor": c.anchor_block,
            "anchor_id": f"b{c.anchor_block}",
            "titre": c.titre,
            "elo_requis": c.elo_requis,
            "seuil_pct": c.seuil_pct,
            "recompense_elo": c.recompense_elo,
            "final": final,
            "status": status,
            "passed": passed,
            "skipped": bool(p and p.skipped),
            "best_score_pct": p.best_score_pct if p else 0,
            "attempts": p.attempts if p else 0,
            "essais_max": ESSAIS_MAX,
            "peut_passer": not passed and (admin or (bool(p) and p.attempts >= ESSAIS_MAX)),
        })
    gate_final = gate is not None and not parser.locks_content(blocks, gate.anchor_block)
    last = len(blocks) - 1 if gate is None or gate_final else gate.anchor_block
    return {"gate": gate, "items": items, "last_visible": last}


def _user_card(user: User | None, plus: bool = False) -> dict | None:
    if not user:
        return None
    elo = int(user.elo or 0)
    return {
        "id": user.id, "username": user.username, "elo": elo, "acces_plus": plus,
        "admin": bool(user.is_admin), **tier_from_elo(elo),
    }


def _summary(doc: LibDocument, prog: dict[int, LibProgress] | None = None, elo: int = 0) -> dict:
    cps = _active(doc)
    passed = sum(1 for c in cps if prog and prog.get(c.id) and prog[c.id].passed)
    stats = (doc.content or {}).get("stats") or {}
    return {
        "id": doc.id,
        "kind": doc.kind,
        "niveau": doc.niveau,
        "matiere": doc.matiere,
        "titre": doc.titre,
        "sous_titre": doc.sous_titre,
        "kicker": doc.kicker,
        "maj": doc.maj,
        "description": doc.description,
        "image_url": lib_image_url(doc),
        "plus": doc.is_plus,
        "acces": acces_doc(doc),
        "perso": doc.owner_id is not None,
        "prepa": doc.prepa_ressource_id is not None,
        "elo_requis": doc.elo_requis,
        "verrouille": elo < doc.elo_requis,
        "nb_etapes": sum(1 for b in _blocks(doc) if b.get("t") == "h1" and not parser.is_free_title(b.get("text", ""))),
        "nb_points_passage": len(cps),
        "valides": passed,
        "progression_pct": round(100 * passed / len(cps)) if cps else 0,
        "minutes": stats.get("minutes"),
        "mots": stats.get("words"),
        "updated_at": doc.updated_at.isoformat() if doc.updated_at else None,
        # Page publique du document : navire-ai.com/lib/<slug> (app/services/seo.py)
        "slug": doc.slug,
        "page_url": seo.lib_page_url(doc.slug) if doc.is_published else None,
    }


def _get_published(db: Session, doc_id: int, user: User | None = None) -> LibDocument:
    """
    Document publié ; le pass admin ouvre aussi les brouillons (aperçu). Un
    document de « Mes fichiers » n'est ouvert qu'à son propriétaire, et lu
    à la première ouverture.
    """
    doc = db.get(LibDocument, doc_id)
    if doc and doc.owner_id is not None:
        if not user or doc.owner_id != user.id:
            raise HTTPException(404, detail="Document introuvable.")
        _prepare_perso(db, doc)
        return doc
    if doc and doc.prepa_ressource_id is not None:
        from app.routers.lib_prepa import ressource_accessible

        r = db.get(PrepaAdjurisRessource, doc.prepa_ressource_id)
        if not user or not r or not ressource_accessible(db, user, r):
            raise HTTPException(404, detail="Document introuvable.")
        _prepare_perso(db, doc)
        return doc
    if not doc or not (doc.is_published or _is_admin(user)):
        raise HTTPException(404, detail="Document introuvable.")
    return doc


# ============================================================
# Mes fichiers
# ============================================================

def _titre_fichier(name: str) -> str:
    t = Path(name or "Document").stem if (name or "").lower().endswith(".pdf") else (name or "Document")
    return (t.replace("_", " ").strip() or "Document")[:200]


def _delete_doc(db: Session, doc: LibDocument) -> None:
    # SQLite n'applique pas ON DELETE CASCADE : on nettoie à la main.
    db.query(LibProgress).filter(LibProgress.document_id == doc.id).delete(synchronize_session=False)
    db.delete(doc)


def _sync_perso(db: Session, user: User) -> None:
    """
    Un document Lib par PDF de « Mes fichiers » : créé vide (lu à la première
    ouverture), renommé avec le fichier, supprimé avec lui.
    """
    from app.routers.files import purge_expired_files  # import local : évite un cycle

    purge_expired_files(db, user)
    files = db.execute(select(File).where(File.user_id == user.id)).scalars().all()
    docs = db.execute(select(LibDocument).where(LibDocument.owner_id == user.id)).scalars().all()
    ids = {f.id for f in files}
    par_fichier = {d.source_file_id: d for d in docs}
    change = False
    for d in docs:
        if d.source_file_id not in ids:
            _delete_doc(db, d)
            change = True
    for f in files:
        titre = _titre_fichier(f.filename_original)
        d = par_fichier.get(f.id)
        if d is None:
            db.add(LibDocument(
                kind="perso", titre=titre, owner_id=user.id, source_file_id=f.id,
                source_filename=(f.filename_original or "")[:255], size_bytes=int(f.size_bytes or 0),
                content={}, is_published=False,
            ))
            change = True
        elif d.titre != titre:
            d.titre = titre
            change = True
    if change:
        try:
            db.commit()
        except IntegrityError:  # deux synchronisations en même temps
            db.rollback()


def _source_auto(db: Session, doc: LibDocument) -> str | None:
    """Chemin du PDF d'un document lu à l'ouverture (Mes fichiers ou Prépa)."""
    if doc.prepa_ressource_id is not None:
        r = db.get(PrepaAdjurisRessource, doc.prepa_ressource_id)
        return r.path if r else None
    f = db.get(File, doc.source_file_id) if doc.source_file_id else None
    return f.path if f else None


def _auto(doc: LibDocument) -> bool:
    """Document lu à l'ouverture, questions rédigées par l'IA, sans Elo."""
    return doc.owner_id is not None or doc.prepa_ressource_id is not None


def _prepare_perso(db: Session, doc: LibDocument) -> None:
    """Première ouverture (Mes fichiers, Prépa) : lecture du PDF, plan, points
    de passage (sans Elo)."""
    if "blocks" in (doc.content or {}):
        return
    path = _source_auto(db, doc)
    if not path or not Path(path).exists():
        raise HTTPException(404, detail="Fichier introuvable : il a peut-être expiré.")
    parsed = _parse(Path(path).read_bytes(), "document.pdf")
    doc.content = {k: parsed[k] for k in ("blocks", "plan", "stats")}
    if not doc.sous_titre:
        doc.sous_titre = (parsed["meta"].get("sous_titre") or "")[:400]
    blocks = parsed["blocks"]
    found = parser.detect_checkpoints(blocks, seed=doc.id or 0) or [
        {"anchor": a, "titre": t, "questions": [], "source": "perso"}
        for a, t in parser.anchors_perso(blocks, mots=PERSO_MOTS)
    ]
    for f_cp in found:
        doc.checkpoints.append(LibCheckpoint(
            anchor_block=f_cp["anchor"], titre=f_cp["titre"], questions=f_cp["questions"],
            source=f_cp["source"], elo_requis=0, recompense_elo=0, seuil_pct=SEUIL_PCT,
        ))
    db.commit()
    db.refresh(doc)


def _section_blocks(doc: LibDocument, cp: LibCheckpoint) -> list[dict]:
    """Blocs entre le point de passage précédent et celui-ci."""
    prev = max([x.anchor_block for x in doc.checkpoints if x.anchor_block < cp.anchor_block], default=-1)
    return _blocks(doc)[prev + 1: cp.anchor_block + 1]


def _fill_perso(db: Session, doc: LibDocument, cp: LibCheckpoint) -> None:
    """
    Questions d'un point de passage de « Mes fichiers », rédigées par l'IA
    quand l'élève y arrive (sinon tirées des paragraphes). Si rien n'est
    possible, le point de passage disparaît : il ne bloque pas la lecture.
    """
    section = _section_blocks(doc, cp)
    texte = "\n".join(b.get("text", "") for b in section)
    qs: list[dict] = []
    if len(texte) >= 200:
        try:
            qs = generer_questions_ia(texte, n_qcm=4, n_courte=1)
        except Exception:
            logger.exception("lib: questions IA impossibles (document perso %s)", doc.id)
    if not qs:
        qs = parser.questions_from_paragraphs(section, seed=cp.id)
    if qs:
        cp.questions, cp.source = qs, "ia"
        db.commit()
        return
    cp.is_active = False
    db.commit()
    raise HTTPException(409, detail="Pas de question possible sur ce passage : la suite est ouverte.")


def _checkpoint_for_user(db: Session, cp_id: int, user: User) -> tuple[LibCheckpoint, dict, dict]:
    """Point de passage accessible à l'élève, ou 403 avec la raison."""
    _require_plus(db, user)
    cp = db.get(LibCheckpoint, cp_id)
    if not cp or not cp.is_active:
        raise HTTPException(404, detail="Point de passage introuvable.")
    doc = _get_published(db, cp.document_id, user)
    elo = _elo(user)
    if elo < doc.elo_requis:
        raise HTTPException(403, detail=f"Ce document demande {doc.elo_requis} Elo.")
    prog = _progress_map(db, user, [doc.id])
    st = _state(doc, prog, elo, _is_admin(user))
    item = next(i for i in st["items"] if i["id"] == cp.id)
    if item["status"] == "locked":
        raise HTTPException(403, detail="Valide d'abord les points de passage précédents.")
    if item["status"] == "elo":
        raise HTTPException(403, detail=f"Il te faut {cp.elo_requis} Elo pour ce point de passage (tu en as {elo}).")
    return cp, item, {"doc": doc, "prog": prog}


# ============================================================
# Étudiant
# ============================================================

@router.get("/catalogue")
def catalogue(
    voir_comme: str | None = None,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_current_user_optional),
):
    """
    Bibliothèque de l'élève. `prepa` (carte user) : niveau Prép'AdJuris de
    l'élève, qui ouvre la vue Prépa de l'embed. Aperçu admin (`voir_comme=L1`,
    comptes admin seulement) : la bibliothèque d'un étudiant de ce niveau,
    sans les brouillons.
    """
    from app.routers.lib_prepa import apercu_valide, niveau_prepa

    from app.routers.lib_prepa import docs_prepa_visibles

    apercu = apercu_valide(user, voir_comme)
    q = select(LibDocument).where(
        LibDocument.owner_id.is_(None), LibDocument.prepa_ressource_id.is_(None)
    ).order_by(LibDocument.ordre, LibDocument.id)
    if apercu or not _is_admin(user):
        q = q.where(LibDocument.is_published.is_(True))
    docs = db.execute(q).scalars().all()
    if user:
        # Mes fichiers en tête, du plus récent au plus ancien.
        _sync_perso(db, user)
        # Puis les documents Prépa (inscrits Prép'AdJuris, ou aperçu admin).
        docs = db.execute(
            select(LibDocument).where(LibDocument.owner_id == user.id).order_by(LibDocument.id.desc())
        ).scalars().all() + docs_prepa_visibles(db, user, apercu) + docs
    prog = _progress_map(db, user, [d.id for d in docs])
    favs = _favoris(db, user)
    elo = _elo(user)
    card = _user_card(user, has_plus(db, user))
    if card is not None:
        card["prepa"] = apercu or niveau_prepa(db, user)
        card["apercu"] = apercu
    return {
        "items": [
            {**_summary(d, prog, elo), "brouillon": not d.is_published and not _auto(d), "favori": d.id in favs}
            for d in docs
        ],
        "user": card,
    }


def _favoris(db: Session, user: User | None) -> set[int]:
    if not user:
        return set()
    return set(db.execute(select(LibFavori.document_id).where(LibFavori.user_id == user.id)).scalars())


def _doc_visible(db: Session, doc_id: int, user: User) -> LibDocument:
    """Document que l'élève voit dans sa bibliothèque (sans effet de bord, contrairement à _get_published)."""
    doc = db.get(LibDocument, doc_id)
    if not doc:
        raise HTTPException(404, detail="Document introuvable.")
    if doc.owner_id is not None:
        if doc.owner_id != user.id:
            raise HTTPException(404, detail="Document introuvable.")
    elif doc.prepa_ressource_id is not None:
        from app.routers.lib_prepa import ressource_accessible

        r = db.get(PrepaAdjurisRessource, doc.prepa_ressource_id)
        if not r or not ressource_accessible(db, user, r):
            raise HTTPException(404, detail="Document introuvable.")
    elif not (doc.is_published or _is_admin(user)):
        raise HTTPException(404, detail="Document introuvable.")
    return doc


@router.put("/documents/{doc_id}/favori")
def favori_ajouter(doc_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Met le document en favori : il est épinglé en tête de la bibliothèque. Idempotent."""
    _doc_visible(db, doc_id, user)
    exists = db.execute(
        select(LibFavori.id).where(LibFavori.user_id == user.id, LibFavori.document_id == doc_id)
    ).scalar()
    if not exists:
        db.add(LibFavori(user_id=user.id, document_id=doc_id))
        try:
            db.commit()
        except IntegrityError:   # double clic : l'autre requête l'a déjà ajouté
            db.rollback()
    return {"id": doc_id, "favori": True}


@router.delete("/documents/{doc_id}/favori")
def favori_retirer(doc_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Retire le document des favoris. Idempotent."""
    fav = db.execute(
        select(LibFavori).where(LibFavori.user_id == user.id, LibFavori.document_id == doc_id)
    ).scalar()
    if fav:
        db.delete(fav)
        db.commit()
    return {"id": doc_id, "favori": False}


@router.get("/adjuris")
def adjuris(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """
    Section « Prép'AdJuris » de la bibliothèque : les PDF des matières de
    l'étudiant, dont ceux déposés par son chargé de TD (pour son groupe).
    Le PDF se lit par GET /prepa/adjuris/ressources/{id}/download.
    """
    from app.services.professeurs import groupes_de_l_etudiant, ressource_visible

    actives = set(db.execute(
        select(PrepaAdjurisEnrollment.matiere_key).where(
            PrepaAdjurisEnrollment.user_id == user.id, PrepaAdjurisEnrollment.status == "active"
        )
    ).scalars().all())
    if not actives:
        return {"items": []}
    groupes = groupes_de_l_etudiant(db, user.id)
    rows = db.execute(
        select(PrepaAdjurisRessource)
        .where(
            PrepaAdjurisRessource.matiere_key.in_(actives),
            PrepaAdjurisRessource.is_published.is_(True),
        )
        .order_by(PrepaAdjurisRessource.created_at.desc(), PrepaAdjurisRessource.id.desc())
    ).scalars().all()
    return {
        "items": [
            {
                "id": r.id,
                "matiere_key": r.matiere_key,
                "matiere_label": matiere_label(r.matiere_key),
                "titre": r.titre,
                "description": r.description,
                "size_bytes": r.size_bytes,
                "professeur": r.uploaded_by_id is not None,
                "created_at": r.created_at.isoformat() if r.created_at else None,
                "url": f"/prepa/adjuris/ressources/{r.id}/download",
            }
            for r in rows if ressource_visible(r, groupes)
        ]
    }


@router.get("/par-slug/{slug}")
def document_par_slug(slug: str, db: Session = Depends(get_db)):
    """
    Document publié de la bibliothèque commune d'après son slug : l'embed
    ouvre ainsi /lib?doc=<slug> (lien d'une page /lib/<slug> pas encore créée
    sur Framer, renvoyée par la page 404).
    """
    doc = db.execute(
        select(LibDocument).where(LibDocument.slug == (slug or "").strip().lower())
    ).scalar_one_or_none()
    if not doc or not doc.is_published or not seo.lib_public(doc):
        raise HTTPException(404, detail="Document introuvable.")
    return {"id": doc.id, "slug": doc.slug, "page_url": seo.lib_page_url(doc.slug)}


@router.get("/documents/{doc_id}")
def document(
    doc_id: int,
    mode: Literal["lib", "plus"] = "plus",
    db: Session = Depends(get_db),
    user: User | None = Depends(get_current_user_optional),
):
    res = _document(doc_id, mode, db, user)
    # « Suivre dans Prépa » : cours Lib suivis dans l'onglet Prépa (inscrits).
    if user is not None and not res["document"].get("prepa") and not res["document"].get("perso"):
        from app.routers.lib_prepa import niveau_prepa, suivis_ids

        if niveau_prepa(db, user):
            res["suivi_prepa"] = doc_id in suivis_ids(db, user)
    return res


def _document(doc_id: int, mode: str, db: Session, user: User | None) -> dict:
    if user is None:
        return _document_visiteur(db, doc_id, mode)
    doc = _get_published(db, doc_id, user)
    plus = has_plus(db, user)
    elo = _elo(user)
    blocks = _blocks(doc)
    plan_all = (doc.content or {}).get("plan") or parser.build_plan(blocks)

    if mode == "lib":
        # Consultation : le document entier, sans point de passage ni Elo.
        if doc.is_plus:
            raise HTTPException(403, detail="Ce document est réservé à NAVIRE Lib+.")
        return {
            "mode": "lib",
            "document": _summary(doc),
            "plan": [{**h, "locked": False} for h in plan_all],
            "blocks": blocks,
            "teaser": [],
            "checkpoints": [],
            "gate": None,
            "user": _user_card(user, plus),
        }

    _require_plus(db, user)
    prog = _progress_map(db, user, [doc.id])
    summary = _summary(doc, prog, elo)
    if elo < doc.elo_requis:
        return {
            "mode": "plus",
            "document": summary,
            "plan": [{**h, "locked": True} for h in plan_all],
            "blocks": [],
            "teaser": blocks[:TEASER_BLOCKS],
            "checkpoints": [],
            "gate": {"type": "document", "elo_requis": doc.elo_requis, "elo": elo},
            "user": _user_card(user, plus),
        }

    st = _state(doc, prog, elo, _is_admin(user))
    last = st["last_visible"]
    gate = st["gate"]
    gate_item = next((i for i in st["items"] if gate and i["id"] == gate.id), None)
    locks = gate_item is not None and not gate_item["final"]
    return {
        "mode": "plus",
        "document": summary,
        "plan": [{**h, "locked": int(h["id"][1:]) > last} for h in plan_all],
        "blocks": blocks[: last + 1],
        "teaser": blocks[last + 1: last + 1 + TEASER_BLOCKS] if locks else [],
        "checkpoints": st["items"],
        "gate": ({"type": "checkpoint", **gate_item, "elo": elo} if gate_item else None),
        "user": _user_card(user, plus),
    }


def _coupe_visiteur(blocks: list[dict]) -> int:
    """Nombre de blocs lisibles sans compte : un aperçu, jamais tout le document."""
    n = len(blocks)
    if n <= 2:
        return 1 if n == 2 else n
    k = max(VISITEUR_MIN, -(-n * VISITEUR_PCT // 100))
    return max(1, min(k, n - 2, -(-n // 2) if n < 2 * VISITEUR_MIN else n))


def _document_visiteur(db: Session, doc_id: int, mode: str) -> dict:
    """Visiteur : aperçu du document en Lib, la suite demande un compte."""
    if mode != "lib":
        raise HTTPException(401, detail="Crée ton compte pour accéder à NAVIRE Lib+.")
    doc = _get_published(db, doc_id, None)
    if doc.is_plus:
        raise HTTPException(403, detail="Ce document est réservé à NAVIRE Lib+.")
    blocks = _blocks(doc)
    plan_all = (doc.content or {}).get("plan") or parser.build_plan(blocks)
    if doc.sans_compte:
        # Accès « libre » : tout le document, sans compte.
        return {
            "mode": "lib",
            "document": _summary(doc),
            "plan": [{**h, "locked": False} for h in plan_all],
            "blocks": blocks,
            "teaser": [],
            "checkpoints": [],
            "gate": None,
            "user": None,
        }
    k = _coupe_visiteur(blocks)
    return {
        "mode": "lib",
        "document": _summary(doc),
        "plan": [{**h, "locked": int(h["id"][1:]) >= k} for h in plan_all],
        "blocks": blocks[:k],
        "teaser": blocks[k: k + TEASER_BLOCKS],
        "checkpoints": [],
        "gate": {"type": "compte", "lus": k, "total": len(blocks)},
        "user": None,
    }


def _current_question(cp: LibCheckpoint, item: dict) -> dict:
    """
    La question de l'essai en cours : chaque essai tire la suivante de la
    réserve du point de passage (un nouvel essai n'est pas la même question).
    """
    pool = cp.questions or []
    if not pool:
        raise HTTPException(409, detail="Ce point de passage n'a pas encore de question.")
    return pool[int(item["attempts"]) % len(pool)]


@router.get("/checkpoints/{cp_id}/question")
def question(cp_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    cp, item, ctx = _checkpoint_for_user(db, cp_id, user)
    if not cp.questions and _auto(ctx["doc"]):
        _fill_perso(db, ctx["doc"], cp)
    return {"checkpoint": item, "question": parser.public_question(_current_question(cp, item))}


class SubmitIn(BaseModel):
    question_id: str = Field(..., min_length=1, max_length=20)
    answer: int | str | None = None


@router.post("/checkpoints/{cp_id}/submit")
def submit(cp_id: int, payload: SubmitIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    cp, item, ctx = _checkpoint_for_user(db, cp_id, user)
    q = _current_question(cp, item)
    if q["id"] != payload.question_id:
        raise HTTPException(409, detail="La question a changé : recharge le point de passage.")
    result = parser.grade([q], {q["id"]: payload.answer})
    reussi = result["corrections"][0]["correct"]

    now = datetime.now(timezone.utc)
    p = ctx["prog"].get(cp.id)
    if p is None:
        p = LibProgress(user_id=user.id, document_id=cp.document_id, checkpoint_id=cp.id)
        db.add(p)
    deja = bool(p.passed)
    p.attempts = int(p.attempts or 0) + 1
    p.last_score_pct = result["score_pct"]
    p.best_score_pct = max(int(p.best_score_pct or 0), result["score_pct"])
    p.last_attempt_at = now
    gain = 0
    if reussi and not deja:
        p.passed = True
        p.passed_at = now
        gain = int(cp.recompense_elo or 0)
        p.elo_gagne = gain
    db.commit()

    elo = int(user.elo or 0)
    if gain:
        # Idempotent : un seul EloEvent par (élève, point de passage).
        elo = apply_elo_delta(
            db, user_id=user.id, delta=gain, source="lib",
            session_id=f"lib-cp-{cp.id}", question_index=0,
            meta={"document_id": cp.document_id, "score_pct": result["score_pct"]},
        )
    passed = reussi or deja
    peut_passer = not passed and p.attempts >= ESSAIS_MAX
    # Tant que l'élève peut encore retenter, la réponse attendue reste cachée.
    correction = result["corrections"][0] if passed or peut_passer else \
        {"id": q["id"], "correct": False, "points": 0, "max": result["total"], "explication": ""}
    return {
        "correction": correction,
        "passed": passed,
        "reussi": reussi,
        "deja_valide": deja,
        "elo_gagne": gain,
        "elo": elo,
        "unlocked": reussi and not deja and not item["final"],
        "essais": p.attempts,
        "essais_max": ESSAIS_MAX,
        "essais_restants": 0 if passed else max(0, ESSAIS_MAX - p.attempts),
        "peut_passer": peut_passer,
    }


@router.post("/checkpoints/{cp_id}/passer")
def passer(cp_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Après ESSAIS_MAX échecs, la suite s'ouvre quand même, sans Elo."""
    cp, item, ctx = _checkpoint_for_user(db, cp_id, user)
    p = ctx["prog"].get(cp.id)
    if p and p.passed:
        return {"passed": True, "unlocked": False}
    if not item["peut_passer"]:
        raise HTTPException(403, detail=f"Encore {ESSAIS_MAX - item['attempts']} essai(s) avant de pouvoir passer.")
    if p is None:  # pass admin : passé sans aucun essai
        p = LibProgress(user_id=user.id, document_id=cp.document_id, checkpoint_id=cp.id)
        db.add(p)
    p.passed = True
    p.skipped = True
    p.passed_at = datetime.now(timezone.utc)
    db.commit()
    return {"passed": True, "unlocked": not item["final"]}


# ============================================================
# Chat NAVIRE AI sur le cours (Lib+)
# ============================================================

class ChatIn(BaseModel):
    document_id: int
    message: str = Field(..., min_length=1, max_length=2000)
    checkpoint_id: int | None = None
    conversation_id: int | None = None


def _extrait(doc: LibDocument, prog: dict, elo: int, cp_id: int | None) -> tuple[str, str]:
    """Section lue (jusqu'au point de passage, ou jusqu'au verrou) : (titre, texte)."""
    blocks = _blocks(doc)
    st = _state(doc, prog, elo)
    fin = st["last_visible"]
    cps = _active(doc)
    if cp_id is not None:
        cp = next((c for c in cps if c.id == cp_id), None)
        if cp is not None:
            fin = min(fin, cp.anchor_block)
    debut = max([c.anchor_block for c in cps if c.anchor_block < fin], default=-1) + 1
    texte = "\n".join(b.get("text", "") for b in blocks[debut: fin + 1])
    return parser._section_title(blocks, fin) if blocks else "", texte[-12000:]


@router.post("/chat")
def chat(payload: ChatIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _require_plus(db, user)
    doc = _get_published(db, payload.document_id, user)
    elo = _elo(user)
    if elo < doc.elo_requis:
        raise HTTPException(403, detail=f"Ce document demande {doc.elo_requis} Elo.")
    check_navire_daily_limit(user, db)
    section, texte = _extrait(doc, _progress_map(db, user, [doc.id]), elo, payload.checkpoint_id)
    context = (
        f"CONTEXTE NAVIRE LIB+ : l'étudiant lit « {doc.titre} »"
        + (f", partie « {section} »" if section else "")
        + ". Il vient de répondre au point de passage et pose une question sur ce passage. "
        "Réponds d'abord à partir de l'extrait ci-dessous, de façon brève et pédagogique, "
        "sans tiret cadratin (—).\n\n"
        f"EXTRAIT DU COURS :\n{texte}"
    )
    from app.services.navire_chat import send_message  # import local : client OpenAI

    try:
        r = send_message(
            db=db, user=user, conversation_id=payload.conversation_id,
            user_message=payload.message, mode="chat", context=context,
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("lib: chat NAVIRE AI impossible")
        raise HTTPException(502, detail=f"NAVIRE AI ne répond pas : {e}")
    return {"conversation_id": r["conversation_id"], "reply": r["reply"], "sources": r.get("sources", [])}


_EMBED = Path(__file__).resolve().parents[2] / "embeds" / "lib.html"


@router.get("/embed", response_class=HTMLResponse, include_in_schema=False)
def embed():
    contenu = _EMBED.read_text(encoding="utf-8")
    contenu = contenu.replace('API: "https://navire-app-api.onrender.com"', 'API: ""')
    return HTMLResponse(
        '<!DOCTYPE html><html lang="fr"><head><meta charset="UTF-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<title>NAVIRE Lib</title></head>'
        f'<body style="margin:0;background:transparent">{contenu}</body></html>'
    )


# ============================================================
# Admin
# ============================================================

def _admin_cp(c: LibCheckpoint, blocks: list[dict], stats: dict | None = None) -> dict:
    anchor = blocks[c.anchor_block] if 0 <= c.anchor_block < len(blocks) else None
    return {
        "id": c.id,
        "anchor_block": c.anchor_block,
        "anchor_text": (anchor or {}).get("text", "")[:140],
        "section": parser._section_title(blocks, c.anchor_block) if blocks else "",
        "titre": c.titre,
        "elo_requis": c.elo_requis,
        "seuil_pct": c.seuil_pct,
        "recompense_elo": c.recompense_elo,
        "questions": c.questions or [],
        "source": c.source,
        "is_active": c.is_active,
        "final": not parser.locks_content(blocks, c.anchor_block),
        "total_points": _total_points(c),
        **(stats or {"tentatives": 0, "valides": 0}),
    }


def _admin_doc(db: Session, doc: LibDocument, *, full: bool = False) -> dict:
    blocks = _blocks(doc)
    rows = db.execute(
        select(LibProgress.checkpoint_id, func.count(), func.sum(case((LibProgress.passed.is_(True), 1), else_=0)))
        .where(LibProgress.document_id == doc.id)
        .group_by(LibProgress.checkpoint_id)
    ).all()
    per_cp = {r[0]: {"tentatives": int(r[1] or 0), "valides": int(r[2] or 0)} for r in rows}
    lecteurs = db.execute(
        select(func.count(func.distinct(LibProgress.user_id))).where(LibProgress.document_id == doc.id)
    ).scalar_one()
    out = {
        **_summary(doc),
        "is_published": doc.is_published,
        "ordre": doc.ordre,
        "source_filename": doc.source_filename,
        "size_bytes": doc.size_bytes,
        "created_at": doc.created_at.isoformat() if doc.created_at else None,
        "lecteurs": int(lecteurs or 0),
        "nb_blocs": len(blocks),
        "is_plus": doc.is_plus,
        "checkpoints": [_admin_cp(c, blocks, per_cp.get(c.id)) for c in sorted(doc.checkpoints, key=lambda c: c.anchor_block)],
    }
    if full:
        out["blocks"] = blocks
        out["plan"] = (doc.content or {}).get("plan") or []
    return out


def _reindex_lib(doc_id: int) -> None:
    """NAVIRE AI lit les cours Lib publiés : on (ré)indexe en tâche de fond."""
    try:
        from app.services.navire_ingest import reindex_in_background
        reindex_in_background("lib", doc_id)
    except Exception as e:  # jamais bloquant pour la console
        print(f"⚠️ NAVIRE reindex lib#{doc_id} : {e}")


def _admin_get(db: Session, doc_id: int) -> LibDocument:
    doc = db.get(LibDocument, doc_id)
    if not doc:
        raise HTTPException(404, detail="Document introuvable.")
    return doc


async def _read_upload(file: UploadFile) -> bytes:
    name = (file.filename or "").lower()
    if not name.endswith((".docx", ".pdf")):
        raise HTTPException(400, detail="Dépose un fichier .docx ou .pdf.")
    data = await file.read(LIB_MAX_BYTES + 1)
    if len(data) > LIB_MAX_BYTES:
        raise HTTPException(413, detail="Fichier trop lourd (50 Mo max).")
    if not data:
        raise HTTPException(400, detail="Fichier vide.")
    return data


def _store(data: bytes, filename: str) -> str:
    LIB_DIR.mkdir(parents=True, exist_ok=True)
    ext = ".docx" if filename.lower().endswith(".docx") else ".pdf"
    path = LIB_DIR / f"{uuid4().hex}{ext}"
    path.write_bytes(data)
    return str(path)


def _parse(data: bytes, filename: str) -> dict:
    try:
        return parser.parse_document(data, filename)
    except ValueError as e:
        raise HTTPException(400, detail=str(e))
    except Exception as e:  # fichier corrompu, PDF chiffré…
        logger.exception("lib: import impossible")
        raise HTTPException(400, detail=f"Lecture du fichier impossible : {e}")


def _apply_detection(db: Session, doc: LibDocument, *, palier: int, recompense: int, keep_existing: bool) -> int:
    """
    Place les points de passage détectés. Avec keep_existing, les points
    existants sont réutilisés dans l'ordre (la progression des élèves est
    conservée) : seules leur position et, s'ils viennent de la détection, leurs
    questions sont mises à jour. Renvoie le nombre de points de passage.
    """
    found = parser.detect_checkpoints(_blocks(doc), seed=doc.id or 0)
    old = sorted(doc.checkpoints, key=lambda c: c.anchor_block) if keep_existing else []
    if not keep_existing:
        _delete_checkpoints(db, list(doc.checkpoints))
    for k, f in enumerate(found):
        if k < len(old):
            c = old[k]
            c.anchor_block = f["anchor"]
            if c.source not in ("ia", "manuel"):
                c.questions = f["questions"]
                c.titre = f["titre"]
                c.source = f["source"]
        else:
            doc.checkpoints.append(LibCheckpoint(
                anchor_block=f["anchor"],
                titre=f["titre"],
                questions=f["questions"],
                source=f["source"],
                elo_requis=k * palier,
                recompense_elo=recompense,
                seuil_pct=SEUIL_PCT,
            ))
    if keep_existing:
        _delete_checkpoints(db, old[len(found):])
    return len(found)


def _delete_checkpoints(db: Session, cps: list[LibCheckpoint]) -> None:
    ids = [c.id for c in cps if c.id]
    if ids:
        # SQLite n'applique pas ON DELETE CASCADE : on nettoie à la main.
        db.query(LibProgress).filter(LibProgress.checkpoint_id.in_(ids)).delete(synchronize_session=False)
    for c in cps:
        if c.document is not None and c in c.document.checkpoints:
            c.document.checkpoints.remove(c)
        elif c.id:
            db.delete(c)


@router.get("/admin/documents", dependencies=[Depends(verify_admin_code)])
def admin_list(db: Session = Depends(get_db)):
    docs = db.execute(
        select(LibDocument)
        .where(LibDocument.owner_id.is_(None), LibDocument.prepa_ressource_id.is_(None))
        .order_by(LibDocument.ordre, LibDocument.id)
    ).scalars().all()
    return {"items": [_admin_doc(db, d) for d in docs]}


@router.post("/admin/documents", dependencies=[Depends(verify_admin_code)])
async def admin_import(
    file: UploadFile = FastAPIFile(...),
    kind: str = Form("cours"),
    niveau: str = Form(""),
    matiere: str = Form(""),
    titre: str = Form(""),
    description: str = Form(""),
    auto: bool = Form(True),
    elo_palier: int = Form(ELO_PALIER),
    recompense_elo: int = Form(RECOMPENSE),
    publier: bool = Form(False),
    plus: bool = Form(False),
    acces: str = Form(""),
    db: Session = Depends(get_db),
):
    if kind not in KINDS:
        raise HTTPException(400, detail=f"Type inconnu : {kind}.")
    acces = (acces or "").strip() or ("membre" if plus else "compte")
    if acces not in ACCES:
        raise HTTPException(400, detail=f"Accès inconnu : {acces}.")
    data = await _read_upload(file)
    parsed = _parse(data, file.filename or "")
    meta = parsed["meta"]
    count = db.execute(select(func.count()).select_from(LibDocument).where(LibDocument.owner_id.is_(None))).scalar_one()
    doc = LibDocument(
        kind=kind,
        niveau=niveau.strip()[:10],
        matiere=matiere.strip()[:120],
        titre=(titre.strip() or _titre_case(meta.get("titre")) or Path(file.filename or "Document").stem)[:200],
        sous_titre=(meta.get("sous_titre") or "")[:400],
        kicker=(meta.get("kicker") or "")[:120],
        maj=(meta.get("maj") or "")[:120],
        description=description.strip(),
        content={k: parsed[k] for k in ("blocks", "plan", "stats")},
        source_filename=(file.filename or "")[:255],
        source_path=_store(data, file.filename or ""),
        size_bytes=len(data),
        ordre=int(count or 0) + 1,
        is_published=publier,
        is_plus=acces == "membre",
        sans_compte=acces == "libre",
    )
    db.add(doc)
    db.flush()
    n = _apply_detection(db, doc, palier=elo_palier, recompense=recompense_elo, keep_existing=False) if auto else 0
    db.commit()
    db.refresh(doc)
    _reindex_lib(doc.id)
    return {**_admin_doc(db, doc), "detection": {"points_passage": n, **parsed["stats"]}}


def _titre_case(t: str | None) -> str:
    t = (t or "").strip()
    return t[:1] + t[1:].lower() if t.isupper() else t


@router.get("/admin/documents/{doc_id}", dependencies=[Depends(verify_admin_code)])
def admin_get(doc_id: int, db: Session = Depends(get_db)):
    return _admin_doc(db, _admin_get(db, doc_id), full=True)


class DocPatch(BaseModel):
    titre: str | None = Field(None, max_length=200)
    sous_titre: str | None = Field(None, max_length=400)
    kicker: str | None = Field(None, max_length=120)
    maj: str | None = Field(None, max_length=120)
    description: str | None = None
    kind: Literal["cours", "fiche", "fiche_arret", "commentaire", "dissertation", "cas_pratique"] | None = None
    niveau: str | None = Field(None, max_length=10)
    matiere: str | None = Field(None, max_length=120)
    elo_requis: int | None = Field(None, ge=0, le=100000)
    ordre: int | None = None
    is_published: bool | None = None
    is_plus: bool | None = None
    # libre (sans compte) | compte (gratuit avec compte) | membre (Lib+ :
    # Prép'AdJuris, NAVIRE AI, NAVIRE AI+). Prend le pas sur is_plus.
    acces: Literal["libre", "compte", "membre"] | None = None
    # Fin de l'adresse navire-ai.com/lib/<slug>. À changer avec prudence une
    # fois le document publié : l'ancienne adresse ne mènera plus nulle part.
    slug: str | None = Field(None, max_length=120)


@router.patch("/admin/documents/{doc_id}", dependencies=[Depends(verify_admin_code)])
def admin_patch(doc_id: int, payload: DocPatch, db: Session = Depends(get_db)):
    doc = _admin_get(db, doc_id)
    data = payload.model_dump(exclude_unset=True)
    if data.get("slug") is not None:
        slug = data["slug"].strip().lower()
        if not seo.slug_valide(slug):
            raise HTTPException(400, detail="Adresse invalide : lettres minuscules, chiffres et tirets seulement.")
        if not seo.slug_disponible(db, LibDocument, slug, doc.id):
            raise HTTPException(409, detail="Cette adresse est déjà prise par un autre document.")
        data["slug"] = slug
    acces = data.pop("acces", None)
    for k, v in data.items():
        if v is not None:
            setattr(doc, k, v.strip() if isinstance(v, str) else v)
    if acces:
        _set_acces(doc, acces)
    db.commit()
    db.refresh(doc)
    _reindex_lib(doc.id)   # publication, dépublication, titre, Lib+…
    return _admin_doc(db, doc)


@router.post("/admin/documents/{doc_id}/image", dependencies=[Depends(verify_admin_code)])
async def admin_image(doc_id: int, file: UploadFile = FastAPIFile(...), db: Session = Depends(get_db)):
    """Image de l'encart dans la bibliothèque : envoyée sur Cloudinary, l'adresse est gardée sur le document."""
    from app.core.cloudinary_client import MAX_AVATAR_BYTES, is_allowed_image, upload_lib_image

    doc = _admin_get(db, doc_id)
    if not is_allowed_image(file.content_type):
        raise HTTPException(400, detail="Image JPG, PNG ou WebP uniquement.")
    data = await file.read()
    if not data:
        raise HTTPException(400, detail="Fichier vide.")
    if len(data) > MAX_AVATAR_BYTES:
        raise HTTPException(413, detail="Image trop lourde (8 Mo au plus).")
    try:
        doc.image_url = upload_lib_image(data, doc.id, uuid4().hex[:10])
    except Exception:
        logger.exception("Lib : envoi de l'image du document %s impossible", doc_id)
        raise HTTPException(502, detail="Envoi de l'image impossible. Réessaie.")
    db.commit()
    db.refresh(doc)
    return _admin_doc(db, doc)


@router.delete("/admin/documents/{doc_id}/image", dependencies=[Depends(verify_admin_code)])
def admin_image_delete(doc_id: int, db: Session = Depends(get_db)):
    doc = _admin_get(db, doc_id)
    doc.image_url = ""
    db.commit()
    db.refresh(doc)
    return _admin_doc(db, doc)


@router.delete("/admin/documents/{doc_id}", dependencies=[Depends(verify_admin_code)])
def admin_delete(doc_id: int, db: Session = Depends(get_db)):
    doc = _admin_get(db, doc_id)
    path = doc.source_path
    db.query(LibProgress).filter(LibProgress.document_id == doc.id).delete(synchronize_session=False)
    doc_id = doc.id
    db.delete(doc)
    db.commit()
    _reindex_lib(doc_id)   # retire le cours de l'index de NAVIRE AI
    try:
        if path:
            Path(path).unlink(missing_ok=True)
    except OSError:
        pass
    return {"ok": True}


@router.post("/admin/documents/{doc_id}/fichier", dependencies=[Depends(verify_admin_code)])
async def admin_reimport(doc_id: int, file: UploadFile = FastAPIFile(...), db: Session = Depends(get_db)):
    """Nouvelle version du cours : blocs remplacés, progression conservée."""
    doc = _admin_get(db, doc_id)
    data = await _read_upload(file)
    parsed = _parse(data, file.filename or "")
    old_path = doc.source_path
    doc.content = {k: parsed[k] for k in ("blocks", "plan", "stats")}
    doc.maj = (parsed["meta"].get("maj") or doc.maj)[:120]
    doc.source_filename = (file.filename or "")[:255]
    doc.source_path = _store(data, file.filename or "")
    doc.size_bytes = len(data)
    n = _apply_detection(db, doc, palier=ELO_PALIER, recompense=RECOMPENSE, keep_existing=True)
    db.commit()
    db.refresh(doc)
    try:
        if old_path and old_path != doc.source_path:
            Path(old_path).unlink(missing_ok=True)
    except OSError:
        pass
    _reindex_lib(doc.id)
    return {**_admin_doc(db, doc), "detection": {"points_passage": n, **parsed["stats"]}}


class DetectIn(BaseModel):
    elo_palier: int = Field(ELO_PALIER, ge=0, le=10000)
    recompense_elo: int = Field(RECOMPENSE, ge=0, le=1000)


@router.post("/admin/documents/{doc_id}/detecter", dependencies=[Depends(verify_admin_code)])
def admin_detect(doc_id: int, payload: DetectIn | None = None, db: Session = Depends(get_db)):
    """Remplace tous les points de passage (la progression des élèves est perdue)."""
    payload = payload or DetectIn()
    doc = _admin_get(db, doc_id)
    n = _apply_detection(db, doc, palier=payload.elo_palier, recompense=payload.recompense_elo, keep_existing=False)
    db.commit()
    db.refresh(doc)
    return {**_admin_doc(db, doc), "detection": {"points_passage": n}}


@router.get("/admin/documents/{doc_id}/source", dependencies=[Depends(verify_admin_code)])
def admin_source(doc_id: int, db: Session = Depends(get_db)):
    doc = _admin_get(db, doc_id)
    if not doc.source_path or not Path(doc.source_path).exists():
        raise HTTPException(404, detail="Fichier d'origine introuvable.")
    media = "application/pdf" if doc.source_path.endswith(".pdf") else \
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    return FileResponse(doc.source_path, media_type=media, filename=doc.source_filename or Path(doc.source_path).name)


class QuestionIn(BaseModel):
    id: str = Field(..., min_length=1, max_length=20)
    type: Literal["qcm", "courte"]
    question: str = Field(..., min_length=3, max_length=2000)
    choices: list[str] | None = None
    answer: int | None = None
    accepted: list[str] | None = None
    points: int = Field(1, ge=1, le=20)
    explication: str = Field("", max_length=2000)


def _check_questions(qs: list[QuestionIn]) -> list[dict]:
    out, seen = [], set()
    for q in qs:
        if q.id in seen:
            raise HTTPException(400, detail=f"Identifiant de question en double : {q.id}.")
        seen.add(q.id)
        d = q.model_dump()
        if q.type == "qcm":
            ch = [c.strip() for c in (q.choices or []) if c and c.strip()]
            if len(ch) < 2 or q.answer is None or not (0 <= q.answer < len(ch)):
                raise HTTPException(400, detail=f"{q.id} : un QCM demande 2 choix ou plus et une bonne réponse.")
            d["choices"] = ch
            d.pop("accepted", None)
        else:
            acc = [a.strip() for a in (q.accepted or []) if a and a.strip()]
            if not acc:
                raise HTTPException(400, detail=f"{q.id} : indique au moins une réponse acceptée.")
            d["accepted"] = acc
            d.pop("choices", None)
            d.pop("answer", None)
        out.append(d)
    return out


class CheckpointIn(BaseModel):
    anchor_block: int = Field(..., ge=0)
    titre: str = Field("Point de passage", max_length=200)
    elo_requis: int = Field(0, ge=0, le=100000)
    seuil_pct: int = Field(SEUIL_PCT, ge=0, le=100)
    recompense_elo: int = Field(RECOMPENSE, ge=0, le=1000)
    questions: list[QuestionIn] = Field(default_factory=list)


class CheckpointPatch(BaseModel):
    anchor_block: int | None = Field(None, ge=0)
    titre: str | None = Field(None, max_length=200)
    elo_requis: int | None = Field(None, ge=0, le=100000)
    seuil_pct: int | None = Field(None, ge=0, le=100)
    recompense_elo: int | None = Field(None, ge=0, le=1000)
    questions: list[QuestionIn] | None = None
    is_active: bool | None = None


def _check_anchor(doc: LibDocument, anchor: int) -> None:
    if not 0 <= anchor < len(_blocks(doc)):
        raise HTTPException(400, detail="Position hors du document.")


@router.post("/admin/documents/{doc_id}/checkpoints", dependencies=[Depends(verify_admin_code)])
def admin_add_checkpoint(doc_id: int, payload: CheckpointIn, db: Session = Depends(get_db)):
    doc = _admin_get(db, doc_id)
    _check_anchor(doc, payload.anchor_block)
    questions = _check_questions(payload.questions)
    if not questions:
        # Sans questions fournies : celles des paragraphes qui précèdent.
        blocks = _blocks(doc)
        prev = max([c.anchor_block for c in doc.checkpoints if c.anchor_block < payload.anchor_block], default=-1)
        questions = parser.questions_from_paragraphs(blocks[prev + 1: payload.anchor_block + 1], seed=payload.anchor_block)
    c = LibCheckpoint(
        anchor_block=payload.anchor_block, titre=payload.titre.strip() or "Point de passage",
        elo_requis=payload.elo_requis, seuil_pct=payload.seuil_pct, recompense_elo=payload.recompense_elo,
        questions=questions, source="manuel",
    )
    doc.checkpoints.append(c)
    db.commit()
    db.refresh(c)
    return _admin_cp(c, _blocks(doc))


@router.patch("/admin/checkpoints/{cp_id}", dependencies=[Depends(verify_admin_code)])
def admin_patch_checkpoint(cp_id: int, payload: CheckpointPatch, db: Session = Depends(get_db)):
    c = db.get(LibCheckpoint, cp_id)
    if not c:
        raise HTTPException(404, detail="Point de passage introuvable.")
    data = payload.model_dump(exclude_unset=True)
    if data.get("anchor_block") is not None:
        _check_anchor(c.document, data["anchor_block"])
    if payload.questions is not None:
        c.questions = _check_questions(payload.questions)
        c.source = "manuel"
        data.pop("questions")
    for k, v in data.items():
        if v is not None:
            setattr(c, k, v.strip() if isinstance(v, str) else v)
    db.commit()
    db.refresh(c)
    return _admin_cp(c, _blocks(c.document))


@router.delete("/admin/checkpoints/{cp_id}", dependencies=[Depends(verify_admin_code)])
def admin_delete_checkpoint(cp_id: int, db: Session = Depends(get_db)):
    c = db.get(LibCheckpoint, cp_id)
    if not c:
        raise HTTPException(404, detail="Point de passage introuvable.")
    _delete_checkpoints(db, [c])
    db.commit()
    return {"ok": True}


# ============================================================
# Questions générées par l'IA
# ============================================================

_IA_PROMPT = """Tu es enseignant en droit. À partir de l'extrait de cours ci-dessous, rédige {n} questions
pour vérifier qu'un étudiant l'a compris avant de passer à la suite.
- {n_qcm} QCM à 4 choix, une seule bonne réponse, leurres plausibles tirés du cours ;
- {n_courte} questions à réponse courte (un mot ou une référence : notion, article, arrêt),
  avec les variantes de réponse acceptables.
Chaque question porte sur le contenu de l'extrait, jamais sur des connaissances extérieures.
Chaque question doit se suffire à elle-même : l'étudiant n'en verra qu'une à la fois.
N'utilise jamais de tiret cadratin (—) : préfère la virgule, les deux-points ou les parenthèses.

Réponds UNIQUEMENT en JSON :
{{"questions": [
  {{"type": "qcm", "question": "...", "choices": ["...", "...", "...", "..."], "answer": 0, "explication": "..."}},
  {{"type": "courte", "question": "...", "accepted": ["...", "..."], "explication": "..."}}
]}}

EXTRAIT :
{texte}
"""


def generer_questions_ia(texte: str, n_qcm: int = 5, n_courte: int = 2) -> list[dict]:
    from openai import OpenAI  # import local : l'API démarre sans clé OpenAI

    client = OpenAI(timeout=float(os.getenv("OPENAI_TIMEOUT_SEC", "40")))
    rep = client.chat.completions.create(
        model=os.getenv("OPENAI_MODEL_LIB", os.getenv("OPENAI_MODEL", "gpt-4o-mini")),
        messages=[
            {"role": "system", "content": "Tu réponds en JSON valide, en français."},
            {"role": "user", "content": _IA_PROMPT.format(
                n=n_qcm + n_courte, n_qcm=n_qcm, n_courte=n_courte, texte=texte[:14000])},
        ],
        response_format={"type": "json_object"},
        temperature=0.4,
    )
    data = json.loads(rep.choices[0].message.content or "{}")
    out = []
    for q in data.get("questions") or []:
        t = q.get("type")
        if t == "qcm" and len(q.get("choices") or []) >= 2 and isinstance(q.get("answer"), int) \
                and 0 <= q["answer"] < len(q["choices"]):
            out.append({"type": "qcm", "question": str(q["question"]), "choices": [str(c) for c in q["choices"]],
                        "answer": q["answer"], "points": 1, "explication": str(q.get("explication", ""))})
        elif t == "courte" and q.get("accepted"):
            out.append({"type": "courte", "question": str(q["question"]),
                        "accepted": [str(a) for a in q["accepted"]], "points": 3,
                        "explication": str(q.get("explication", ""))})
    for k, q in enumerate(out):
        q["id"] = f"q{k + 1}"
    return out


@router.post("/admin/checkpoints/{cp_id}/generer-ia", dependencies=[Depends(verify_admin_code)])
def admin_generate(cp_id: int, db: Session = Depends(get_db)):
    c = db.get(LibCheckpoint, cp_id)
    if not c:
        raise HTTPException(404, detail="Point de passage introuvable.")
    blocks = _blocks(c.document)
    texte = "\n".join(b.get("text", "") for b in _section_blocks(c.document, c))
    if len(texte) < 200:
        raise HTTPException(400, detail="Extrait trop court pour générer des questions.")
    try:
        qs = generer_questions_ia(texte)
    except Exception as e:
        logger.exception("lib: génération IA impossible")
        raise HTTPException(502, detail=f"Génération impossible : {e}")
    if not qs:
        raise HTTPException(502, detail="L'IA n'a renvoyé aucune question exploitable, réessaie.")
    c.questions = qs
    c.source = "ia"
    db.commit()
    db.refresh(c)
    return _admin_cp(c, blocks)
