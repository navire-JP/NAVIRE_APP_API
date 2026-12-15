"""
app/services/prepa_adjuris_facturation.py
==========================================
Facturation Prép'AdJuris : la partie qui touche la base et Stripe.

Le calcul lui-même est dans prepa_adjuris_billing.py (pur, testé). Ce module :
  - lit le calendrier des séances ;
  - crée l'échéancier Stripe d'un nouvel abonnement (webhook) ;
  - recalcule et pousse les échéanciers après une modification de l'agenda
    (avec un mode simulation pour l'aperçu de la console) ;
  - gère les impayés : 7 jours de grâce, relance à J+5, retrait à J+7 ;
  - attribue et retire le grade ;
  - résiliation par l'élève (paramètres du profil), engagement compris ;
  - fournit les vues de la console (facturation, alertes).

Appelé par : prepa_adjuris.py (checkout), subscriptions.py (webhook),
prepa_adjuris_agenda.py (console), prepa_adjuris_espace.py (anciens
endpoints de séances) et le job horaire (main.py).
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

import stripe
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import STRIPE_SECRET_KEY
from app.core.prepa_adjuris_config import (
    PREPA_CRENEAUX,
    PREPA_DELAI_IMPAYE_JOURS,
    PREPA_PRICES,
    PREPA_PRIX_SEANCE_CENTS,
    PREPA_RELANCE_IMPAYE_JOURS,
    bornes_matiere,
    creneau_matiere,
    dans_periode,
    fin_matiere,
    matiere_label,
    matiere_ouverte,
    matiere_terminee,
    matiere_niveau,
    prices_configures,
)
from app.db.models import PrepaAdjurisEnrollment, PrepaAdjurisSeance, User
from app.services.prepa_adjuris_billing import (
    TZ,
    mois_de,
    Echeancier,
    calculer_echeancier,
    comparer,
    date_fr,
    date_prelevement,
    dernier_jour_engagement,
    euros,
    fin_abonnement,
    fin_engagement,
    fin_programme,
    fusionner,
    mois_dernier_prelevement,
    parse_mois,
    phases_mensuelles,
    prelevements,
    prolonger,
    recalculer,
    seances_hebdomadaires,
    tronquer,
)

logger = logging.getLogger(__name__)

# Inscriptions dont la facturation court encore.
STATUTS_EN_COURS = ("active", "payment_failed", "suspendu")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _cle_stripe() -> None:
    """Force la clé NAVIRE : MEOLES écrase stripe.api_key au démarrage."""
    stripe.api_key = STRIPE_SECRET_KEY


def _aware(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


# ============================================================
# Calendrier et devis
# ============================================================

def dates_seances(db: Session, matiere_key: str) -> list[datetime]:
    """
    Début des séances prévues d'une matière. Les séances communes
    (matiere_key NULL, ex. 10 septembre) et les annulées ne comptent pas.
    Seules les séances comprises dans la période du cours (console, onglet
    Cours : du … au …) sont facturables.

    Filet de sécurité : tant que l'agenda ne contient AUCUNE séance à venir
    pour la matière (ni prévue, ni annulée), on utilise le créneau habituel
    du cours (ou de son niveau), une séance par semaine sur la période. Sans
    lui, une matière dont l'agenda n'est pas encore saisi refuserait toute
    inscription. Dès qu'une séance future est saisie, seul l'agenda compte.
    """
    lignes = db.execute(
        select(PrepaAdjurisSeance.date_debut, PrepaAdjurisSeance.statut).where(
            PrepaAdjurisSeance.matiere_key == matiere_key,
        )
    ).all()
    prevues = [
        _aware(d) for d, statut in lignes
        if statut == "prevue" and dans_periode(matiere_key, _aware(d))
    ]

    maintenant = utcnow()
    if any(_aware(d) > maintenant for d, _ in lignes):
        return prevues

    creneau = creneau_matiere(matiere_key)
    if not creneau:
        return prevues
    jour_semaine, heure, _duree = creneau
    debut, _fin = bornes_matiere(matiere_key)
    depart = max(maintenant, debut) if debut else maintenant
    logger.warning(
        "Agenda vide pour %s : calendrier de secours (créneau %s %s).",
        matiere_key, jour_semaine, heure,
    )
    secours = [
        d for d in seances_hebdomadaires(jour_semaine, heure, depart, fin=fin_matiere(matiere_key))
        if dans_periode(matiere_key, d)
    ]
    return prevues + secours


def calculer_devis(
    db: Session,
    matieres: list[str],
    inscrit_le: datetime,
    facturable_apres: datetime | None = None,
    seances_suivies: dict[str, list[datetime]] | None = None,
) -> list[Echeancier]:
    """Un échéancier par matière, pour une inscription à `inscrit_le`.
    seances_suivies : inscription en cours de route, cours déjà suivis par
    matière (réglés au paiement à la place des frais d'inscription)."""
    suivies = seances_suivies or {}
    return [
        calculer_echeancier(
            k, dates_seances(db, k), inscrit_le, facturable_apres,
            seances_suivies=suivies.get(k),
        )
        for k in matieres
    ]


def echeancier_de(enrollment: PrepaAdjurisEnrollment) -> Echeancier | None:
    if not enrollment.echeancier:
        return None
    try:
        return Echeancier.from_dict(enrollment.echeancier)
    except (KeyError, ValueError, TypeError):
        logger.error("Échéancier illisible pour l'inscription %s", enrollment.id)
        return None


def _inscriptions_abonnement(db: Session, sub_id: str) -> list[PrepaAdjurisEnrollment]:
    return list(db.execute(
        select(PrepaAdjurisEnrollment)
        .where(PrepaAdjurisEnrollment.stripe_subscription_id == sub_id)
        .order_by(PrepaAdjurisEnrollment.id)
    ).scalars().all())


# ============================================================
# Grade
# ============================================================

def attribuer_grade(user: User, matieres: list[str], echeanciers: list[Echeancier]) -> None:
    """
    Grade PREPA tant que l'abonnement est actif. prepa_expires_at sert de
    filet (has_active_prepa_access l'exige) : fin de l'abonnement + délai
    d'impayé. Le retrait réel suit les événements Stripe.
    """
    fin = fin_abonnement(echeanciers) or (utcnow() + timedelta(days=31))
    fin += timedelta(days=PREPA_DELAI_IMPAYE_JOURS)
    user.plan = "prepa"
    user.prepa_annee = matiere_niveau(matieres[0])
    actuelle = _aware(user.prepa_expires_at)
    if not actuelle or actuelle < fin:
        user.prepa_expires_at = fin


def retirer_grade_si_plus_actif(db: Session, user: User) -> bool:
    """Retire le grade si l'élève n'a plus aucune matière active (payée ou
    accordée à la main). Retourne True si le grade a été retiré."""
    encore_actif = db.execute(
        select(PrepaAdjurisEnrollment.id).where(
            PrepaAdjurisEnrollment.user_id == user.id,
            PrepaAdjurisEnrollment.status == "active",
        )
    ).first()
    if encore_actif or user.plan != "prepa":
        return False
    user.plan = "free"
    user.prepa_expires_at = utcnow()
    return True


def _roles(user: User | None, matieres: list[str], ajouter: bool) -> None:
    if not user or not user.discord_id:
        return
    from app.bot_discord.role_sync import assign_adjuris_role_sync, remove_adjuris_role_sync
    for key in matieres:
        (assign_adjuris_role_sync if ajouter else remove_adjuris_role_sync)(user.discord_id, key)


def _user_de(db: Session, enrollment: PrepaAdjurisEnrollment) -> User | None:
    if enrollment.user_id:
        return db.execute(select(User).where(User.id == enrollment.user_id)).scalar_one_or_none()
    if enrollment.email:
        return db.execute(select(User).where(User.email == enrollment.email)).scalar_one_or_none()
    return None


# ============================================================
# Échéancier Stripe
# ============================================================

def _price_id(item) -> str:
    price = item.get("price") if hasattr(item, "get") else item["price"]
    return price if isinstance(price, str) else price["id"]


def _phase_existante(phase) -> dict:
    """Phase déjà commencée, renvoyée telle quelle à Stripe (on ne modifie
    jamais ce qui a déjà été facturé)."""
    out = {
        "start_date": phase["start_date"],
        "end_date": phase["end_date"],
        "items": [{"price": _price_id(i), "quantity": i.get("quantity") or 0} for i in phase["items"]],
        "proration_behavior": "none",
    }
    if phase.get("billing_cycle_anchor") == "phase_start":
        out["billing_cycle_anchor"] = "phase_start"
    return out


def _phases_futures(echeanciers: list[Echeancier], apres: int) -> list[dict]:
    """Phases mensuelles qui commencent à partir de `apres` (timestamp).
    Stripe déduit le début d'une phase de la fin de la précédente : on ne
    transmet start_date que pour la première phase de la liste."""
    prices = {e.matiere_key: PREPA_PRICES[e.matiere_key]["recurring"] for e in echeanciers}
    futures = [p for p in phases_mensuelles(echeanciers, prices) if p["start_date"] >= apres]
    for p in futures:
        p.pop("start_date", None)
    return futures


def _schedule_id(sub_id: str, inscriptions: list[PrepaAdjurisEnrollment]) -> str | None:
    for e in inscriptions:
        if e.stripe_schedule_id:
            return e.stripe_schedule_id
    sub = stripe.Subscription.retrieve(sub_id)
    sched = sub.get("schedule")
    if sched:
        return sched if isinstance(sched, str) else sched["id"]
    return None


def pousser_echeancier_stripe(db: Session, sub_id: str) -> str | None:
    """
    Crée ou met à jour l'échéancier Stripe d'un abonnement à partir des
    échéanciers stockés en base (toutes ses matières). La phase en cours est
    conservée telle quelle ; seules les phases futures sont réécrites.
    Lève stripe.StripeError en cas d'échec (l'appelant marque le statut).
    """
    inscriptions = [
        e for e in _inscriptions_abonnement(db, sub_id)
        if e.echeancier and e.status in STATUTS_EN_COURS
    ]
    echeanciers = [x for x in (echeancier_de(e) for e in inscriptions) if x]
    if not echeanciers:
        return None

    _cle_stripe()
    schedule_id = _schedule_id(sub_id, inscriptions)
    if schedule_id:
        schedule = stripe.SubscriptionSchedule.retrieve(schedule_id)
        if schedule.get("status") not in ("active", "not_started"):
            logger.info("Échéancier %s inactif (%s) : rien à pousser.", schedule_id, schedule.get("status"))
            return schedule_id
    else:
        schedule = stripe.SubscriptionSchedule.create(from_subscription=sub_id)
        schedule_id = schedule["id"]

    courante = schedule.get("current_phase") or {}
    debut_courant = courante.get("start_date")
    phase_courante = next(
        (p for p in schedule["phases"] if p["start_date"] == debut_courant),
        schedule["phases"][0],
    )
    phases = [_phase_existante(phase_courante)] + _phases_futures(
        echeanciers, phase_courante["end_date"]
    )
    stripe.SubscriptionSchedule.modify(
        schedule_id, phases=phases, end_behavior="cancel", proration_behavior="none"
    )

    for e in inscriptions:
        e.stripe_schedule_id = schedule_id
        e.echeancier_statut = "ok"
    db.commit()
    return schedule_id


# ============================================================
# Recalcul après modification de l'agenda
# ============================================================

def _impact(e: PrepaAdjurisEnrollment, ecart) -> dict:
    return {
        "enrollment_id": e.id,
        "email": e.email,
        "matiere_key": e.matiere_key,
        "matiere_label": matiere_label(e.matiere_key),
        "mois": ecart.mois,
        "date_prelevement": date_prelevement(parse_mois(ecart.mois)).isoformat(),
        "avant": ecart.avant,
        "apres": ecart.apres,
        "delta_cents": ecart.delta_cents,
        "type": ecart.type,
    }


def synchroniser_abonnement(
    db: Session,
    sub_id: str,
    maintenant: datetime | None = None,
    simulation: bool = False,
    forcer_stripe: bool = False,
) -> list[dict]:
    """
    Recalcule les échéanciers d'un abonnement d'après l'agenda actuel.

      - mois pas encore prélevé : la quantité de la phase Stripe est ajustée ;
      - mois déjà prélevé, séance en moins : crédit de 20 € par séance sur le
        solde client Stripe, déduit automatiquement du prélèvement suivant ;
      - mois déjà prélevé, séance en plus : rien n'est facturé a posteriori.

    simulation=True : ne touche ni Stripe ni la base, renvoie seulement les
    écarts (aperçu de la console). En cas d'échec Stripe, l'inscription passe
    en "a_resynchroniser" et le job horaire réessaie.
    """
    maintenant = maintenant or utcnow()
    inscriptions = [
        e for e in _inscriptions_abonnement(db, sub_id)
        if e.echeancier and e.status in STATUTS_EN_COURS
    ]

    impacts: list[dict] = []
    calculs = []
    for e in inscriptions:
        ancien = echeancier_de(e)
        if not ancien:
            continue
        nouveau = recalculer(ancien, dates_seances(db, e.matiere_key))
        ecarts = comparer(ancien, nouveau, maintenant)
        impacts += [_impact(e, x) for x in ecarts]
        if ancien.seance_prepayee != nouveau.seance_prepayee:
            impacts.append({
                "enrollment_id": e.id,
                "email": e.email,
                "matiere_key": e.matiere_key,
                "matiere_label": matiere_label(e.matiere_key),
                "type": "seance_prepayee",
                "avant": ancien.seance_prepayee.isoformat() if ancien.seance_prepayee else None,
                "apres": nouveau.seance_prepayee.isoformat() if nouveau.seance_prepayee else None,
                "delta_cents": 0,
            })
        calculs.append((e, ancien, nouveau, ecarts))

    if simulation:
        return impacts

    a_pousser = forcer_stripe or any(
        e.echeancier_statut == "a_resynchroniser" for e in inscriptions
    )
    _cle_stripe()
    for e, ancien, nouveau, ecarts in calculs:
        # Crédits d'abord, et enregistrés aussitôt : un crédit ne doit jamais
        # être versé deux fois, même si la suite échoue.
        for x in ecarts:
            if x.type != "credit":
                continue
            if not e.stripe_customer_id:
                logger.error("Crédit impossible (pas de client Stripe) : inscription %s", e.id)
                continue
            try:
                stripe.Customer.create_balance_transaction(
                    e.stripe_customer_id,
                    amount=x.delta_cents,      # négatif = crédit
                    currency="eur",
                    description=(
                        f"Cours particuliers — {matiere_label(e.matiere_key)} : "
                        f"{x.avant - x.apres} séance(s) annulée(s) en {x.mois}"
                    ),
                )
            except stripe.StripeError as exc:
                logger.error("Crédit Stripe échoué pour l'inscription %s : %s", e.id, exc)
                e.echeancier_statut = "a_resynchroniser"
        e.echeancier = fusionner(ancien, nouveau, maintenant).to_dict()
        if any(not x.deja_preleve for x in ecarts):
            a_pousser = True
    db.commit()

    if a_pousser and inscriptions:
        try:
            pousser_echeancier_stripe(db, sub_id)
        except stripe.StripeError as exc:
            logger.error("Mise à jour de l'échéancier Stripe %s échouée : %s", sub_id, exc)
            for e in inscriptions:
                e.echeancier_statut = "a_resynchroniser"
            db.commit()
    return impacts


def abonnements_concernes(db: Session, matieres: list[str]) -> list[str]:
    """Abonnements dont la facturation dépend de ces matières."""
    return sorted(set(db.execute(
        select(PrepaAdjurisEnrollment.stripe_subscription_id).where(
            PrepaAdjurisEnrollment.matiere_key.in_(matieres),
            PrepaAdjurisEnrollment.status.in_(STATUTS_EN_COURS),
            PrepaAdjurisEnrollment.echeancier.isnot(None),
            PrepaAdjurisEnrollment.stripe_subscription_id.isnot(None),
        )
    ).scalars().all()))


def resynchroniser_matieres(
    db: Session, matieres: list[str], simulation: bool = False
) -> list[dict]:
    """Recalcule tous les abonnements concernés par une modification de
    l'agenda sur ces matières. Ne lève jamais : l'agenda est déjà enregistré,
    une erreur Stripe est rattrapée par le job horaire."""
    matieres = [m for m in dict.fromkeys(matieres) if m]
    impacts: list[dict] = []
    for sub_id in abonnements_concernes(db, matieres):
        try:
            impacts += synchroniser_abonnement(db, sub_id, simulation=simulation)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Recalcul de l'abonnement %s impossible : %s", sub_id, exc)
            if not simulation:
                db.rollback()
                for e in _inscriptions_abonnement(db, sub_id):
                    if e.echeancier:
                        e.echeancier_statut = "a_resynchroniser"
                db.commit()
    return impacts


# ============================================================
# Changement de matière (erreur d'inscription corrigée en console)
# ============================================================

class ChangementMatiereErreur(Exception):
    """Changement refusé, message affichable tel quel dans la console."""


def changer_matiere(
    db: Session,
    e: PrepaAdjurisEnrollment,
    nouvelle: str,
    simulation: bool = False,
) -> list[dict]:
    """
    Reporte une inscription sur une autre matière : l'élève inscrit par
    erreur en L1 Introduction au droit suit en fait M1 Distribution.

    L'échéancier est recalculé sur l'agenda de la nouvelle matière avec les
    règles d'une modification d'agenda : mois pas encore prélevés ajustés,
    séance en moins sur un mois déjà prélevé créditée, séance en plus jamais
    facturée a posteriori. Le groupe repasse au groupe par défaut de la
    matière et les rôles Discord suivent.

    simulation=True : rien n'est enregistré, renvoie seulement les écarts.
    """
    ancienne = e.matiere_key
    if nouvelle not in PREPA_PRICES:
        raise ChangementMatiereErreur("Matière inconnue.")
    if nouvelle == ancienne:
        raise ChangementMatiereErreur("L'élève est déjà inscrit dans cette matière.")
    if e.status not in STATUTS_EN_COURS:
        raise ChangementMatiereErreur("Cette inscription n'est plus en cours.")

    meme_eleve = (
        PrepaAdjurisEnrollment.user_id == e.user_id if e.user_id
        else PrepaAdjurisEnrollment.email == e.email
    )
    doublon = db.execute(
        select(PrepaAdjurisEnrollment.id).where(
            meme_eleve,
            PrepaAdjurisEnrollment.id != e.id,
            PrepaAdjurisEnrollment.matiere_key == nouvelle,
            PrepaAdjurisEnrollment.status.in_(STATUTS_EN_COURS),
        )
    ).first()
    if doublon:
        raise ChangementMatiereErreur(
            f"L'élève a déjà une inscription en cours en {matiere_label(nouvelle)}."
        )

    facture = bool(e.stripe_subscription_id and e.echeancier)
    if facture and not prices_configures(nouvelle):
        raise ChangementMatiereErreur(
            f"Les prix Stripe de {matiere_label(nouvelle)} ne sont pas configurés : "
            "la facturation ne peut pas être reportée sur cette matière."
        )

    e.matiere_key = nouvelle
    e.classe_id = None
    if e.echeancier:
        e.echeancier = {**e.echeancier, "matiere_key": nouvelle}

    impacts = (
        synchroniser_abonnement(
            db, e.stripe_subscription_id, simulation=simulation, forcer_stripe=True
        )
        if facture else []
    )
    if simulation:
        db.rollback()
        return impacts

    user = _user_de(db, e)
    if user and user.plan == "prepa":
        niveaux = {
            matiere_niveau(k) for k in db.execute(
                select(PrepaAdjurisEnrollment.matiere_key).where(
                    PrepaAdjurisEnrollment.user_id == user.id,
                    PrepaAdjurisEnrollment.status == "active",
                )
            ).scalars().all()
        }
        if niveaux == {matiere_niveau(nouvelle)}:
            user.prepa_annee = matiere_niveau(nouvelle)
    db.commit()
    _roles(user, [ancienne], ajouter=False)
    _roles(user, [nouvelle], ajouter=True)
    logger.info("Inscription %s : %s -> %s", e.id, ancienne, nouvelle)
    return impacts


# ============================================================
# Impayés
# ============================================================

def _matieres_txt(inscriptions: list[PrepaAdjurisEnrollment]) -> str:
    return ", ".join(matiere_label(e.matiere_key) for e in inscriptions)


def _url_facture_ouverte(sub_id: str) -> str | None:
    try:
        _cle_stripe()
        factures = stripe.Invoice.list(subscription=sub_id, status="open", limit=1)
        for f in factures.get("data", []):
            return f.get("hosted_invoice_url")
    except stripe.StripeError as exc:
        logger.warning("Factures ouvertes illisibles pour %s : %s", sub_id, exc)
    return None


def _envoyer(email: str | None, sujet_html: tuple[str, str]) -> None:
    if not email:
        return
    from app.services.email import send_mail
    send_mail(email, *sujet_html)


def marquer_impaye(db: Session, sub_id: str, facture: dict | None = None) -> None:
    """
    invoice.payment_failed : l'accès est CONSERVÉ pendant 7 jours. Les
    rôles et le grade ne sont retirés que par traiter_impayes(). Stripe
    relivre cet événement à chaque nouvelle tentative : le mail ne part
    qu'au premier échec.
    """
    inscriptions = [
        e for e in _inscriptions_abonnement(db, sub_id)
        if e.status in ("active", "payment_failed")
    ]
    if not inscriptions:
        return
    premier_echec = any(e.impaye_depuis is None for e in inscriptions)
    maintenant = utcnow()
    for e in inscriptions:
        e.status = "payment_failed"
        e.impaye_depuis = e.impaye_depuis or maintenant
    db.commit()

    if premier_echec:
        from app.services.email import mail_prepa_adjuris_impaye
        url = (facture or {}).get("hosted_invoice_url")
        _envoyer(
            inscriptions[0].email,
            mail_prepa_adjuris_impaye("echec", _matieres_txt(inscriptions), url),
        )


def regulariser(db: Session, sub_id: str) -> None:
    """
    invoice.paid : si plus aucune facture de l'abonnement n'est ouverte, les
    inscriptions en impayé repassent actives ; grade et rôles sont rendus
    s'ils avaient été retirés.
    """
    inscriptions = [
        e for e in _inscriptions_abonnement(db, sub_id)
        if e.status in ("payment_failed", "suspendu")
    ]
    if not inscriptions:
        return
    if _url_facture_ouverte(sub_id):
        return  # un paiement à 0 € ne solde pas une ancienne facture impayée

    suspendues = [e for e in inscriptions if e.status == "suspendu"]
    for e in inscriptions:
        e.status = "active"
        e.impaye_depuis = None
        e.impaye_relance_le = None
    db.commit()

    if suspendues:
        user = _user_de(db, suspendues[0])
        if user:
            echeanciers = [x for x in (echeancier_de(e) for e in inscriptions) if x]
            attribuer_grade(user, [e.matiere_key for e in inscriptions], echeanciers)
            db.commit()
            _roles(user, [e.matiere_key for e in suspendues], ajouter=True)


def traiter_impayes(db: Session, maintenant: datetime | None = None) -> dict:
    """Job horaire : relance à J+5, retrait du grade et des rôles à J+7."""
    from app.services.email import mail_prepa_adjuris_impaye

    maintenant = maintenant or utcnow()
    en_impaye = db.execute(
        select(PrepaAdjurisEnrollment).where(
            PrepaAdjurisEnrollment.status == "payment_failed",
            PrepaAdjurisEnrollment.impaye_depuis.isnot(None),
        )
    ).scalars().all()

    par_abonnement: dict[str, list[PrepaAdjurisEnrollment]] = {}
    for e in en_impaye:
        par_abonnement.setdefault(e.stripe_subscription_id or f"#{e.id}", []).append(e)

    relances = suspensions = 0
    for sub_id, groupe in par_abonnement.items():
        depuis = min(_aware(e.impaye_depuis) for e in groupe)
        limite = depuis + timedelta(days=PREPA_DELAI_IMPAYE_JOURS)
        url = _url_facture_ouverte(sub_id) if not sub_id.startswith("#") else None

        if maintenant >= limite:
            for e in groupe:
                e.status = "suspendu"
            db.commit()
            user = _user_de(db, groupe[0])
            _roles(user, [e.matiere_key for e in groupe], ajouter=False)
            if user and retirer_grade_si_plus_actif(db, user):
                db.commit()
            _envoyer(groupe[0].email, mail_prepa_adjuris_impaye("suspendu", _matieres_txt(groupe), url))
            suspensions += 1
            logger.info("Adjuris : accès suspendu pour impayé (%s)", groupe[0].email)
        elif (
            maintenant >= depuis + timedelta(days=PREPA_RELANCE_IMPAYE_JOURS)
            and all(e.impaye_relance_le is None for e in groupe)
        ):
            for e in groupe:
                e.impaye_relance_le = maintenant
            db.commit()
            _envoyer(
                groupe[0].email,
                mail_prepa_adjuris_impaye(
                    "relance", _matieres_txt(groupe), url, date_retrait=f"le {date_fr(limite)}"
                ),
            )
            relances += 1
    return {"relances": relances, "suspensions": suspensions}


def terminer_abonnement(db: Session, sub_id: str) -> None:
    """customer.subscription.deleted : fin de programme ou résiliation.
    Rôles retirés immédiatement, grade retiré s'il ne reste aucune matière."""
    inscriptions = [
        e for e in _inscriptions_abonnement(db, sub_id)
        if e.status not in ("cancelled", "expired")
    ]
    if not inscriptions:
        return
    for e in inscriptions:
        e.status = "cancelled"
    db.commit()

    user = _user_de(db, inscriptions[0])
    _roles(user, [e.matiere_key for e in inscriptions], ajouter=False)
    if user and retirer_grade_si_plus_actif(db, user):
        db.commit()


# ============================================================
# Résiliation par l'élève (paramètres du profil)
# ============================================================
#
# L'élève résilie à tout moment ; la résiliation prend effet à la fin du mois
# au cours duquel expire son engagement (3 mois de date à date pour les
# inscriptions qui l'ont accepté), ou du mois en cours s'il a déjà expiré.
#
# Concrètement : l'échéancier stocké est arrêté au dernier mois dû et poussé
# vers Stripe (les phases suivantes disparaissent, rien n'est plus prélevé).
# L'accès court jusqu'au dernier prélèvement ; le job horaire le retire
# ensuite (appliquer_resiliations), une marge laissant à Stripe le temps
# d'encaisser cette dernière facture. L'abonnement Stripe s'éteint de
# lui-même à la fin de sa dernière phase (customer.subscription.deleted).

# Délai après le dernier prélèvement avant de retirer l'accès : Stripe ne
# tente le paiement qu'environ une heure après avoir émis la facture. Un
# échec passe l'inscription en payment_failed, et le circuit d'impayé
# habituel prend le relais.
RESILIATION_MARGE = timedelta(hours=24)


def _date_longue(dt: datetime) -> str:
    """« 31 janvier 2027 » (heure de Paris)."""
    return f"{date_fr(dt)} {_aware(dt).astimezone(TZ).year}"


class ResiliationErreur(Exception):
    """Résiliation refusée, message affichable tel quel à l'élève."""


def _engagement(inscriptions: list[PrepaAdjurisEnrollment]) -> int | None:
    mois = max((e.engagement_mois or 0) for e in inscriptions) if inscriptions else 0
    return mois or None


def apercu_resiliation(
    inscriptions: list[PrepaAdjurisEnrollment], maintenant: datetime | None = None
) -> dict | None:
    """
    Ce que donnerait une résiliation demandée maintenant : date d'effet,
    engagement, prélèvements restant dus. None pour un abonnement sans
    échéancier (inscription historique) : résiliation manuelle.
    """
    maintenant = maintenant or utcnow()
    paires = [(e, echeancier_de(e)) for e in inscriptions]
    if not paires or any(ech is None for _e, ech in paires):
        return None

    inscrit_le = max(ech.inscrit_le for _e, ech in paires)
    engagement = _engagement(inscriptions)
    fin_eng = fin_engagement(inscrit_le, engagement)
    dernier = mois_dernier_prelevement(inscrit_le, engagement, maintenant)
    tronques = [tronquer(ech, dernier) for _e, ech in paires]

    cles = sorted(set().union(*(t.mois.keys() for t in tronques)))
    effet = date_prelevement(parse_mois(cles[-1])) if cles else maintenant
    restants = [
        p for p in prelevements(tronques)
        if datetime.fromisoformat(p["date"]) > maintenant and p["montant_cents"] > 0
    ]
    return {
        "engagement_months": engagement,
        "engagement_until": dernier_jour_engagement(inscrit_le, engagement),
        "in_engagement": bool(fin_eng and maintenant < fin_eng),
        "effective_at": effet,
        "remaining_payments": len(restants),
        "remaining_amount_cents": sum(p["montant_cents"] for p in restants),
        "last_payment_at": datetime.fromisoformat(restants[-1]["date"]) if restants else None,
        "_dernier_mois": dernier,
    }


def _en_cours(db: Session, sub_id: str) -> list[PrepaAdjurisEnrollment]:
    return [e for e in _inscriptions_abonnement(db, sub_id) if e.status in STATUTS_EN_COURS]


def resilier_abonnement(db: Session, sub_id: str, maintenant: datetime | None = None) -> dict:
    """
    Résilie un abonnement Prép'AdJuris (toutes ses matières). Idempotent :
    une seconde demande renvoie la résiliation déjà enregistrée.
    Lève ResiliationErreur si l'abonnement ne peut pas être résilié ici.
    """
    maintenant = maintenant or utcnow()
    inscriptions = _en_cours(db, sub_id)
    if not inscriptions:
        raise ResiliationErreur("Cet abonnement est déjà terminé.")
    deja = next((e for e in inscriptions if e.resiliation_demandee_le), None)
    if deja:
        return {
            "deja": True,
            "effective_at": _aware(deja.resiliation_effet_le),
            "requested_at": _aware(deja.resiliation_demandee_le),
        }

    apercu = apercu_resiliation(inscriptions, maintenant)
    if apercu is None:
        raise ResiliationErreur(
            "Cet abonnement ne peut pas être résilié en ligne. Écris-nous à "
            "navire.contact@gmail.com : la résiliation sera traitée sous 48 h."
        )

    dernier = apercu.pop("_dernier_mois")
    for e in inscriptions:
        e.echeancier = tronquer(echeancier_de(e), dernier).to_dict()
        e.resiliation_demandee_le = maintenant
        e.resiliation_effet_le = apercu["effective_at"]
    db.commit()

    # Stripe : les phases au-delà du dernier mois dû disparaissent. En cas
    # d'échec, l'échéancier stocké est déjà arrêté : le job horaire repousse.
    try:
        pousser_echeancier_stripe(db, sub_id)
    except stripe.StripeError as exc:
        logger.error("Résiliation %s : échéancier Stripe non mis à jour : %s", sub_id, exc)
        for e in inscriptions:
            e.echeancier_statut = "a_resynchroniser"
        db.commit()

    try:
        from app.services.email import mail_prepa_adjuris_resiliation
        _envoyer(inscriptions[0].email, mail_prepa_adjuris_resiliation(
            _matieres_txt(inscriptions),
            date_effet=_date_longue(apercu["effective_at"]),
            engagement_jusquau=(
                _date_longue(apercu["engagement_until"]) if apercu["in_engagement"] else ""
            ),
            restant=(
                f"{apercu['remaining_payments']} prélèvement"
                f"{'s' if apercu['remaining_payments'] > 1 else ''} "
                f"pour un total de {euros(apercu['remaining_amount_cents'])}"
                if apercu["remaining_payments"] else ""
            ),
        ))
    except Exception as exc:  # noqa: BLE001 — le mail ne bloque jamais
        logger.warning("Résiliation %s : mail de confirmation non envoyé : %s", sub_id, exc)

    logger.info("Adjuris : résiliation de %s, effet le %s.", sub_id, apercu["effective_at"])
    return {"deja": False, "requested_at": maintenant, **apercu}


def annuler_resiliation(db: Session, sub_id: str, maintenant: datetime | None = None) -> None:
    """
    L'élève revient sur sa résiliation tant qu'elle n'a pas pris effet :
    l'échéancier est rétabli jusqu'à la fin du cours et recalculé sur
    l'agenda, puis poussé vers Stripe.
    """
    maintenant = maintenant or utcnow()
    inscriptions = [e for e in _en_cours(db, sub_id) if e.resiliation_demandee_le]
    if not inscriptions:
        raise ResiliationErreur("Aucune résiliation en cours sur cet abonnement.")
    if any(_aware(e.resiliation_effet_le) <= maintenant for e in inscriptions):
        raise ResiliationErreur(
            "La résiliation a déjà pris effet : inscris-toi de nouveau depuis la page Cours particuliers."
        )
    for e in inscriptions:
        ech = echeancier_de(e)
        if ech:
            e.echeancier = prolonger(ech, fin_matiere(e.matiere_key)).to_dict()
        e.resiliation_demandee_le = None
        e.resiliation_effet_le = None
    db.commit()
    synchroniser_abonnement(db, sub_id, maintenant=maintenant, forcer_stripe=True)
    logger.info("Adjuris : résiliation de %s annulée.", sub_id)


def appliquer_resiliations(db: Session, maintenant: datetime | None = None) -> int:
    """
    Job horaire : retire l'accès des inscriptions résiliées dont le dernier
    prélèvement est passé (plus la marge). Une inscription en impayé suit le
    circuit d'impayé ; elle est traitée ici une fois régularisée.
    """
    maintenant = maintenant or utcnow()
    echues = db.execute(
        select(PrepaAdjurisEnrollment).where(
            PrepaAdjurisEnrollment.status == "active",
            PrepaAdjurisEnrollment.resiliation_effet_le.isnot(None),
            PrepaAdjurisEnrollment.resiliation_effet_le <= maintenant - RESILIATION_MARGE,
        )
    ).scalars().all()

    par_abonnement: dict[str, list[PrepaAdjurisEnrollment]] = {}
    for e in echues:
        par_abonnement.setdefault(e.stripe_subscription_id or f"#{e.id}", []).append(e)
    for groupe in par_abonnement.values():
        for e in groupe:
            e.status = "cancelled"
        db.commit()
        user = _user_de(db, groupe[0])
        _roles(user, [e.matiere_key for e in groupe], ajouter=False)
        if user and retirer_grade_si_plus_actif(db, user):
            db.commit()
        logger.info("Adjuris : résiliation appliquée (%s).", groupe[0].email)
    return len(par_abonnement)


# ============================================================
# Job horaire
# ============================================================

def job_facturation_adjuris(db_factory) -> None:
    """
    Toutes les heures :
      1. réessaie les échéanciers Stripe non créés ou non mis à jour ;
      2. traite les impayés (relance J+5, suspension J+7) ;
      3. retire l'accès des inscriptions résiliées arrivées à échéance.
    Ne lève jamais.
    """
    db: Session = db_factory()
    try:
        a_reprendre = db.execute(
            select(PrepaAdjurisEnrollment.stripe_subscription_id, PrepaAdjurisEnrollment.echeancier_statut)
            .where(
                PrepaAdjurisEnrollment.echeancier_statut.in_(("erreur", "a_resynchroniser")),
                PrepaAdjurisEnrollment.status.in_(STATUTS_EN_COURS),
                PrepaAdjurisEnrollment.stripe_subscription_id.isnot(None),
            )
        ).all()
        for sub_id in sorted({r[0] for r in a_reprendre}):
            try:
                synchroniser_abonnement(db, sub_id, forcer_stripe=True)
            except Exception as exc:  # noqa: BLE001
                db.rollback()
                logger.error("Reprise de l'échéancier %s impossible : %s", sub_id, exc)

        bilan = traiter_impayes(db)
        if bilan["relances"] or bilan["suspensions"]:
            logger.info("Adjuris impayés : %s", bilan)

        appliquer_resiliations(db)
    except Exception as exc:  # noqa: BLE001
        logger.exception("job_facturation_adjuris : %s", exc)
        db.rollback()
    finally:
        db.close()


# ============================================================
# Vues console
# ============================================================

def statut_prelevement(e: PrepaAdjurisEnrollment, cle: str, maintenant: datetime | None = None) -> str:
    """État du prélèvement d'un mois pour une inscription :
    a_venir | preleve | impaye. Un impayé (webhook invoice.payment_failed,
    impaye_depuis) touche le prélèvement qui a échoué et les suivants ; il
    est levé à la régularisation. Le prélèvement de fin de mois échoue au
    plus tôt à sa date : marge de 3 jours pour les relances Stripe."""
    maintenant = maintenant or utcnow()
    quand = date_prelevement(parse_mois(cle))
    if quand > maintenant:
        return "a_venir"
    depuis = _aware(e.impaye_depuis)
    if depuis is not None and quand >= depuis - timedelta(days=3):
        return "impaye"
    return "preleve"


def resume_facturation(e: PrepaAdjurisEnrollment, maintenant: datetime | None = None) -> dict:
    """Échéancier d'une inscription, prêt à afficher."""
    maintenant = maintenant or utcnow()
    ech = echeancier_de(e)
    base = {
        "enrollment_id": e.id,
        "email": e.email,
        "user_id": e.user_id,
        "matiere_key": e.matiere_key,
        "matiere_label": matiere_label(e.matiere_key),
        "niveau": matiere_niveau(e.matiere_key),
        "status": e.status,
        "source": e.source,
        "echeancier_statut": e.echeancier_statut,
        "stripe_subscription_id": e.stripe_subscription_id,
        "stripe_schedule_id": e.stripe_schedule_id,
        "inscrit_le": _aware(e.inscrit_le).isoformat() if e.inscrit_le else None,
        "impaye_depuis": _aware(e.impaye_depuis).isoformat() if e.impaye_depuis else None,
        "engagement_mois": e.engagement_mois,
        "resiliation_demandee_le": (
            _aware(e.resiliation_demandee_le).isoformat() if e.resiliation_demandee_le else None
        ),
        "resiliation_effet_le": (
            _aware(e.resiliation_effet_le).isoformat() if e.resiliation_effet_le else None
        ),
        "historique": ech is None,
    }
    if not ech:
        return {**base, "seance_prepayee": None, "mois": [], "prochain_prelevement": None}

    lignes = []
    for k, q in ech.mois.items():
        quand = date_prelevement(parse_mois(k))
        statut = statut_prelevement(e, k, maintenant)
        lignes.append({
            "mois": k,
            "date": quand.isoformat(),
            "seances": q,
            "montant_cents": q * PREPA_PRIX_SEANCE_CENTS,
            "credits": ech.credits.get(k, 0),
            # Prélevé avec succès (un impayé n'est pas « prélevé »).
            "preleve": statut == "preleve",
            "statut": statut,
        })
    prochain = next((l for l in lignes if l["statut"] == "a_venir"), None)
    return {
        **base,
        "seance_prepayee": ech.seance_prepayee.isoformat() if ech.seance_prepayee else None,
        "mois": lignes,
        "prochain_prelevement": prochain,
    }


def alertes(db: Session, maintenant: datetime | None = None) -> list[dict]:
    """Ce qui demande une action dans la console."""
    maintenant = maintenant or utcnow()
    sorties: list[dict] = []
    # Matières sans séance à venir alors que leur période continue. Un cours
    # fermé dans la console, terminé ou qui ne commence pas avant un mois
    # n'est pas signalé.
    horizon = maintenant + timedelta(days=14)
    for key in PREPA_PRICES:
        if not matiere_ouverte(key, maintenant) or matiere_terminee(key, maintenant):
            continue
        debut, _fin = bornes_matiere(key)
        if debut and debut > maintenant + timedelta(days=31):
            continue
        prochaine = db.execute(
            select(PrepaAdjurisSeance.date_debut).where(
                PrepaAdjurisSeance.matiere_key == key,
                PrepaAdjurisSeance.statut == "prevue",
                PrepaAdjurisSeance.date_debut > maintenant,
            ).order_by(PrepaAdjurisSeance.date_debut).limit(1)
        ).scalar_one_or_none()
        if prochaine is None:
            sorties.append({
                "niveau": "erreur", "type": "aucune_seance", "matiere_key": key,
                "message": f"{matiere_label(key)} : aucune séance à venir dans l'agenda. "
                           "Les nouvelles inscriptions sont refusées et rien n'est facturé.",
            })
        elif _aware(prochaine) > horizon:
            sorties.append({
                "niveau": "info", "type": "trou_agenda", "matiere_key": key,
                "message": f"{matiere_label(key)} : prochaine séance le "
                           f"{date_fr(prochaine, avec_jour=True)}, rien dans les 14 jours.",
            })

    for key in PREPA_PRICES:
        if not prices_configures(key) and not matiere_terminee(key, maintenant):
            sorties.append({
                "niveau": "erreur", "type": "prix_stripe", "matiere_key": key,
                "message": f"{matiere_label(key)} : Prices Stripe non configurés, "
                           "le paiement de cette matière est refusé.",
            })

    inscriptions = db.execute(
        select(PrepaAdjurisEnrollment).where(
            PrepaAdjurisEnrollment.status.in_(STATUTS_EN_COURS)
        )
    ).scalars().all()
    for e in inscriptions:
        if e.echeancier_statut in ("erreur", "a_resynchroniser"):
            sorties.append({
                "niveau": "erreur", "type": "echeancier", "enrollment_id": e.id,
                "matiere_key": e.matiere_key,
                "message": f"{e.email} — {matiere_label(e.matiere_key)} : échéancier Stripe "
                           f"{'non créé' if e.echeancier_statut == 'erreur' else 'à mettre à jour'} "
                           "(nouvelle tentative automatique toutes les heures).",
            })
        if e.status in ("payment_failed", "suspendu"):
            sorties.append({
                "niveau": "alerte", "type": "impaye", "enrollment_id": e.id,
                "matiere_key": e.matiere_key,
                "message": f"{e.email} — {matiere_label(e.matiere_key)} : "
                           + ("accès suspendu pour impayé." if e.status == "suspendu"
                              else f"impayé depuis le {date_fr(e.impaye_depuis)}."),
            })
        ech = echeancier_de(e)
        if ech and ech.mois:
            dernier = max(ech.mois)
            if ech.credits.get(dernier):
                sorties.append({
                    "niveau": "alerte", "type": "a_rembourser", "enrollment_id": e.id,
                    "matiere_key": e.matiere_key,
                    "message": f"{e.email} — {matiere_label(e.matiere_key)} : "
                               f"{ech.credits[dernier] * PREPA_PRIX_SEANCE_CENTS // 100} € crédités "
                               "après le dernier prélèvement, à rembourser depuis Stripe.",
                })

    # Mois à venir facturés pour plus de séances que l'agenda n'en prévoit
    # (séances supprimées, matière sans agenda) : l'élève serait prélevé pour
    # des cours qui n'existent pas.
    agenda: dict[str, dict[str, int]] = {}
    for e in inscriptions:
        ech = echeancier_de(e)
        if not ech:
            continue
        if e.matiere_key not in agenda:
            par_mois: dict[str, int] = {}
            for (d,) in db.execute(
                select(PrepaAdjurisSeance.date_debut).where(
                    PrepaAdjurisSeance.matiere_key == e.matiere_key,
                    PrepaAdjurisSeance.statut == "prevue",
                )
            ):
                k = f"{mois_de(_aware(d))[0]:04d}-{mois_de(_aware(d))[1]:02d}"
                par_mois[k] = par_mois.get(k, 0) + 1
            agenda[e.matiere_key] = par_mois
        for k, q in sorted(ech.mois.items()):
            if q <= 0 or date_prelevement(parse_mois(k)) <= maintenant:
                continue
            prevues = agenda[e.matiere_key].get(k, 0)
            if q > prevues:
                sorties.append({
                    "niveau": "erreur", "type": "facture_sans_seance", "enrollment_id": e.id,
                    "matiere_key": e.matiere_key,
                    "message": f"{e.email} — {matiere_label(e.matiere_key)} : {q} séance(s) facturée(s) "
                               f"en {k} pour {prevues} à l'agenda. Corriger l'agenda puis resynchroniser "
                               "avant le prélèvement.",
                })
    return sorties
