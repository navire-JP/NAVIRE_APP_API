"""
app/services/prepa_adjuris_catalogue.py
========================================
Catalogue des cours particuliers (droit, économie… ; anciennement
Prép'AdJuris) piloté depuis la console.

  - charger(db)            : relit la table prepa_adjuris_matieres et la
                             fusionne dans le registre de prepa_adjuris_config
                             (démarrage, après chaque modification, et toutes
                             les minutes par le scheduler pour les autres
                             processus) ;
  - creer_stripe(db, row)  : crée le produit Stripe du cours et ses deux
                             Prices (20 € mensuel à quantité variable + 20 €
                             d'inscription). C'est ce qui rend le cours
                             payable : le checkout, le webhook et les
                             échéanciers existants s'appliquent ensuite tels
                             quels ;
  - public(db)             : l'offre telle que la lisent les embeds (matières
                             ouvertes, semestre, période, prochaine séance).
"""

from __future__ import annotations

import logging
import re
import unicodedata
from datetime import date, datetime, timedelta, timezone

import stripe
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import FRONTEND_URL, STRIPE_SECRET_KEY
from app.core import prepa_adjuris_config as cfg
from app.db.models import PrepaAdjurisMatiere, PrepaAdjurisSeance

logger = logging.getLogger(__name__)

SEMESTRES = ("S1", "S2")


# ============================================================
# Registre
# ============================================================

def charger(db: Session) -> int:
    """Fusionne les cours de la console dans le registre. Retourne le
    nombre de lignes lues. Ne lève jamais : un échec garde le registre
    actuel (les matières historiques restent toujours disponibles)."""
    try:
        rows = db.execute(
            select(PrepaAdjurisMatiere).order_by(PrepaAdjurisMatiere.ordre, PrepaAdjurisMatiere.id)
        ).scalars().all()
        lignes = [r.vers_registre() for r in rows]
    except Exception:  # noqa: BLE001
        logger.exception("Catalogue AdJuris : lecture impossible, registre inchangé.")
        try:
            db.rollback()
        except Exception:  # noqa: BLE001
            pass
        return 0
    cfg.appliquer_catalogue(lignes)
    _roles_discord(lignes)
    return len(lignes)


def _roles_discord(lignes: list[dict]) -> None:
    """Rôle Discord saisi dans la console : ajouté aux rôles des matières."""
    try:
        from app.bot_discord.config import PREPA_ADJURIS_ROLE_IDS
    except Exception:  # noqa: BLE001
        return
    for l in lignes:
        rid = (l.get("discord_role_id") or "").strip()
        if rid.isdigit():
            PREPA_ADJURIS_ROLE_IDS[l["key"]] = int(rid)


def job_rafraichir() -> None:
    """Job du scheduler : garde le registre à jour dans chaque processus."""
    from app.db.database import SessionLocal
    db = SessionLocal()
    try:
        charger(db)
    finally:
        db.close()


# ============================================================
# Clé technique
# ============================================================

def _slug(texte: str, n: int = 34) -> str:
    t = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode().lower()
    t = re.sub(r"[^a-z0-9]+", "_", t).strip("_")
    # Mots vides en tête de mot (« droit_de_l_environnement » → « droit_environnement »)
    mots = [m for m in t.split("_") if m not in {"de", "du", "des", "la", "le", "les", "l", "d", "et", "a", "au", "aux"}]
    return "_".join(mots)[:n].strip("_") or "cours"


def nouvelle_cle(db: Session, niveau: str, nom: str, semestre: str | None, annee: str | None,
                 discipline: str = cfg.PREPA_DISCIPLINE_DEFAUT) -> str:
    """« L3_droit_environnement_s2_2026 », « L1_eco_microeconomie_s2_2027 » :
    unique, figée ensuite. Le niveau reste en tête (matiere_niveau)."""
    prefixe = "" if discipline == cfg.PREPA_DISCIPLINE_DEFAUT else f"{discipline}_"
    base = f"{niveau}_{prefixe}{_slug(nom)}"
    if semestre:
        base += f"_{semestre.lower()}"
    if annee:
        base += f"_{annee[:4]}"
    base = base[:60]
    prises = set(cfg.PREPA_PRICES) | set(db.execute(select(PrepaAdjurisMatiere.key)).scalars().all())
    cle, i = base, 2
    while cle in prises:
        cle = f"{base[:58]}_{i}"
        i += 1
    return cle


# ============================================================
# Stripe
# ============================================================

def _cle_stripe() -> None:
    """Force la clé NAVIRE : MEOLES écrase stripe.api_key au démarrage."""
    stripe.api_key = STRIPE_SECRET_KEY


def nom_produit(row: PrepaAdjurisMatiere) -> str:
    periode = " ".join(x for x in (row.semestre, row.annee) if x)
    disc = cfg.discipline_nom(row.discipline)
    return (f"{cfg.PREPA_OFFRE_NOM} {disc} - {row.niveau} {row.nom}"
            + (f" ({periode})" if periode else "") + " by NAVIRE")


def creer_stripe(db: Session, row: PrepaAdjurisMatiere) -> bool:
    """
    Crée (ou complète) le produit Stripe du cours et ses deux Prices :
      - recurring mensuel à PREPA_PRIX_SEANCE_CENTS : la quantité de chaque
        mois = nombre de séances du mois (phases de l'échéancier) ;
      - one_time à PREPA_PRIX_SEANCE_CENTS : l'inscription (prochaine séance).
    Idempotent (clés d'idempotence sur la clé du cours). En cas d'échec,
    l'erreur est gardée dans stripe_erreur et le cours reste fermé au
    paiement ; « Créer sur Stripe » dans la console relance.
    """
    _cle_stripe()
    meta = {"matiere_key": row.key, "origine": "prepa_adjuris", "niveau": row.niveau,
            "discipline": row.discipline or cfg.PREPA_DISCIPLINE_DEFAUT}
    try:
        if not row.stripe_product_id:
            produit = stripe.Product.create(
                name=nom_produit(row), metadata=meta,
                idempotency_key=f"adjuris-produit-{row.key}",
            )
            row.stripe_product_id = produit["id"]
        if not row.price_recurring:
            p = stripe.Price.create(
                product=row.stripe_product_id, currency="eur",
                unit_amount=cfg.PREPA_PRIX_SEANCE_CENTS,
                recurring={"interval": "month"},
                nickname=f"{row.key} — séance (mensuel)", metadata=meta,
                idempotency_key=f"adjuris-mensuel-{row.key}",
            )
            row.price_recurring = p["id"]
        if not row.price_one_time:
            p = stripe.Price.create(
                product=row.stripe_product_id, currency="eur",
                unit_amount=cfg.PREPA_PRIX_SEANCE_CENTS,
                nickname=f"{row.key} — inscription", metadata=meta,
                idempotency_key=f"adjuris-inscription-{row.key}",
            )
            row.price_one_time = p["id"]
        row.stripe_erreur = None
        db.commit()
        return True
    except stripe.StripeError as e:
        db.rollback()
        row = db.get(PrepaAdjurisMatiere, row.id) or row
        row.stripe_erreur = str(getattr(e, "user_message", None) or e)[:500]
        db.commit()
        logger.error("Catalogue AdJuris : Stripe a refusé %s (%s)", row.key, e)
        return False


def renommer_stripe(row: PrepaAdjurisMatiere) -> None:
    """Le nom du produit suit le cours (factures, page de paiement)."""
    if not row.stripe_product_id:
        return
    _cle_stripe()
    try:
        stripe.Product.modify(row.stripe_product_id, name=nom_produit(row))
    except stripe.StripeError as e:
        logger.warning("Catalogue AdJuris : produit %s non renommé (%s)", row.stripe_product_id, e)


def url_dashboard(product_id: str | None) -> str | None:
    if not product_id:
        return None
    test = (STRIPE_SECRET_KEY or "").startswith(("sk_test", "rk_test"))
    return f"https://dashboard.stripe.com/{'test/' if test else ''}products/{product_id}"


def lien_inscription(key: str) -> str:
    return f"{FRONTEND_URL}/subscribe?matiere={key}"


# ============================================================
# Séances de la période
# ============================================================

def dates_periode(row: PrepaAdjurisMatiere, sauf: list[date] | None = None) -> list[date]:
    """Jours du créneau hebdomadaire dans la période du cours."""
    if row.jour_semaine is None or not row.date_debut or not row.date_fin:
        return []
    exclues = set(sauf or [])
    d = row.date_debut + timedelta(days=(row.jour_semaine - row.date_debut.weekday()) % 7)
    jours = []
    while d <= row.date_fin:
        if d not in exclues:
            jours.append(d)
        d += timedelta(days=7)
    return jours


# ============================================================
# Sérialisation
# ============================================================

def _iso(d) -> str | None:
    return d.isoformat() if d else None


def _prochaine_seance(db: Session, key: str, maintenant: datetime) -> datetime | None:
    d = db.execute(
        select(PrepaAdjurisSeance.date_debut).where(
            PrepaAdjurisSeance.matiere_key == key,
            PrepaAdjurisSeance.statut == "prevue",
            PrepaAdjurisSeance.date_debut > maintenant,
        ).order_by(PrepaAdjurisSeance.date_debut).limit(1)
    ).scalar_one_or_none()
    if d is None:
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def _nb_seances(db: Session, key: str) -> int:
    return len(db.execute(
        select(PrepaAdjurisSeance.id).where(
            PrepaAdjurisSeance.matiere_key == key, PrepaAdjurisSeance.statut == "prevue",
        )
    ).all())


def item_public(db: Session, key: str, maintenant: datetime) -> dict:
    m = cfg.meta_matiere(key)
    creneau = cfg.creneau_matiere(key)
    prochaine = _prochaine_seance(db, key, maintenant)
    debut, _fin = cfg.bornes_matiere(key)
    discipline = cfg.matiere_discipline(key)
    return {
        "key": key,
        "discipline": discipline,
        "discipline_nom": cfg.discipline_nom(discipline),
        "niveau": cfg.matiere_niveau(key),
        "nom": cfg.PREPA_MATIERE_NAMES.get(key, key),
        "label": cfg.matiere_label(key),
        "description": m.get("description") or "",
        "semestre": m.get("semestre"),
        "annee": m.get("annee"),
        "date_debut": _iso(m.get("date_debut")),
        "date_fin": _iso(m.get("date_fin")),
        "periode": cfg.periode_txt(key),
        "a_venir": bool(debut and debut > maintenant),
        "creneau": (
            {"jour_semaine": creneau[0], "heure": creneau[1], "duree_minutes": creneau[2]}
            if creneau else None
        ),
        "prochaine_seance": prochaine.isoformat() if prochaine else None,
    }


def public(db: Session) -> dict:
    """Offre du site : matières ouvertes, groupées par niveau."""
    maintenant = datetime.now(timezone.utc)
    items = [item_public(db, k, maintenant) for k in cfg.PREPA_PRICES if cfg.matiere_ouverte(k, maintenant)]
    niveaux = [n for n in cfg.PREPA_NIVEAUX if any(i["niveau"] == n for i in items)]
    semestres = sorted({i["semestre"] for i in items if i["semestre"]})
    return {
        "offre": cfg.PREPA_OFFRE_NOM,
        "prix_seance_cents": cfg.PREPA_PRIX_SEANCE_CENTS,
        # Toutes les disciplines, dans l'ordre de la config : celles sans
        # cours ouvert sont renvoyées avec ouverte = False (« bientôt »).
        "disciplines": disciplines_public(items),
        "niveaux": niveaux,
        "tous_niveaux": list(cfg.PREPA_NIVEAUX),
        "semestres": semestres,
        "matieres": items,
        "par_niveau": {n: [i for i in items if i["niveau"] == n] for n in niveaux},
        # Libellé court de TOUTES les matières connues (ouvertes, fermées ou
        # terminées) : listes de filleuls, groupes, etc. dans la console.
        "libelles": {k: libelle_court(k) for k in cfg.PREPA_PRICES},
        "ouvertes": [i["key"] for i in items],
    }


def disciplines_public(items: list[dict]) -> list[dict]:
    out = []
    for k, d in cfg.PREPA_DISCIPLINES.items():
        siens = [i for i in items if i["discipline"] == k]
        out.append({
            "key": k, "nom": d["nom"], "court": d["court"], "de": d["de"],
            "encadrement": d["encadrement"], "intervenants": d.get("intervenants", ""),
            "ouverte": bool(siens),
            "niveaux": [n for n in cfg.PREPA_NIVEAUX if any(i["niveau"] == n for i in siens)],
        })
    return out


def libelle_court(key: str) -> str:
    """« L3 Droit de l'environnement (S2) »."""
    sem = cfg.meta_matiere(key).get("semestre")
    return f"{cfg.matiere_niveau(key)} {cfg.PREPA_MATIERE_NAMES.get(key, key)}" + (f" ({sem})" if sem else "")


def item_admin(db: Session, key: str, row: PrepaAdjurisMatiere | None, inscrits: int) -> dict:
    maintenant = datetime.now(timezone.utc)
    base = item_public(db, key, maintenant)
    m = cfg.meta_matiere(key)
    prices = cfg.PREPA_PRICES.get(key, {})
    if cfg.matiere_ouverte(key, maintenant):
        etat = "ouvert"
    elif cfg.matiere_terminee(key, maintenant):
        etat = "termine"
    elif not cfg.prices_configures(key):
        etat = "stripe_manquant"
    else:
        etat = "ferme"
    return {
        **base,
        "id": row.id if row else None,
        "origine": m.get("origine"),
        "modifiable": True,
        "ouvert": bool(m.get("ouvert", True)),
        "etat": etat,
        "ordre": row.ordre if row else m.get("ordre", 0),
        "inscrits": inscrits,
        "nb_seances": _nb_seances(db, key),
        "stripe": {
            "product_id": m.get("stripe_product_id") or (row.stripe_product_id if row else None),
            "price_recurring": prices.get("recurring") or None,
            "price_one_time": prices.get("one_time") or None,
            "erreur": row.stripe_erreur if row else None,
            "dashboard_url": url_dashboard(m.get("stripe_product_id") or (row.stripe_product_id if row else None)),
        },
        "discord_role_id": row.discord_role_id if row else None,
        "lien_inscription": lien_inscription(key),
    }
