"""
app/routers/subscriptions.py
=============================
Router abonnements — Phase 2 (Stripe).

Endpoints utilisateur :
  GET  /subscriptions/me               → plan actuel + limites
  POST /subscriptions/checkout         → crée une Stripe Checkout Session
  POST /subscriptions/cancel           → résilie via Stripe
  POST /subscriptions/reactivate       → annule une résiliation programmée
  POST /subscriptions/portal           → ouvre le Stripe Customer Portal
  GET  /subscriptions/billing          → paramètres : abonnements, cartes,
                                         prochains prélèvements, factures
  POST /subscriptions/payment-method   → page Stripe pour changer de carte
  POST /subscriptions/adjuris/{id}/cancel     → résilie un abonnement
                                         Prép'AdJuris (engagement compris)
  POST /subscriptions/adjuris/{id}/reactivate → annule cette résiliation
  GET  /subscriptions/promo/{code}     → valide un code promo

Cycle de vie d'un abonnement (exemple mensuel) :
  15 janvier   paiement    → plan=membre, status=active, période →15 février
  15 juillet   reconduction→ invoice.payment_succeeded, période →15 août
  15 août      reconduction→ période →15 septembre
  31 août      résiliation → status=cancelled, plan CONSERVÉ (accès payé)
  15 septembre fin période → customer.subscription.deleted → plan=free
Le grade n'est donc jamais retiré avant current_period_end. Si Stripe ne
livre pas l'event de fin, le filet de sécurité est double : check_expired_
subscriptions (job horaire) et _sync_expired_plan (à la lecture de /me).

Endpoints Stripe :
  POST /subscriptions/webhook          → reçoit les events Stripe

Endpoints admin :
  GET    /subscriptions/admin/prices
  GET    /subscriptions/admin/list
  POST   /subscriptions/admin/set-plan/{user_id}
  GET    /subscriptions/admin/promo
  POST   /subscriptions/admin/promo
  PATCH  /subscriptions/admin/promo/{promo_id}
  DELETE /subscriptions/admin/promo/{promo_id}
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Literal
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import stripe
from fastapi import APIRouter, Body, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import select, desc, and_, or_

from app.db.database import get_db
from app.db.models import (
    User,
    Subscription,
    PromoCode,
    PromoRedemption,
    PendingSubscription,
    PrepaAdjurisEnrollment,
    PrepaAdjurisInscription,
    DiscordLinkCode,
)
from app.routers.auth import get_current_user
from app.core.limits import get_user_limits
from app.core.config import (
    STRIPE_SECRET_KEY,
    STRIPE_WEBHOOK_SECRET,
    STRIPE_PRICES,
    STRIPE_SUCCESS_URL,
    STRIPE_CANCEL_URL,
    STRIPE_ACCOUNT_RETURN_URL,
    FRONTEND_URL,
    CORS_ORIGINS,
)
from app.core.prepa_adjuris_config import (
    PREPA_PRICES,
    matiere_label,
    matiere_niveau,
)
from app.core.navire_plans import (
    PriceUnavailable,
    catalog_overview,
    plan_from_price_id,
    plan_label,
    resolve_price_id,
)
from app.services.email import (
    send_mail,
    mail_pending_subscription,
    mail_prepa_adjuris_link_code,
    mail_discord_link_code,
    mail_ambassador_commission,
    mail_parrainage_recompense,
    mail_parrainage_filleul,
)
from app.services.discord_link import (
    PURCHASE_TTL_DAYS,
    SOURCE_PURCHASE,
    active_codes,
    issue_code,
)
from app.bot_discord.role_sync import assign_adjuris_role_sync
from app.services.prepa_adjuris_billing import (
    TZ as PARIS,
    date_prelevement,
    dernier_jour_engagement,
    fin_engagement,
    devis_depuis_metadata,
    parse_mois,
    prelevements,
    recalculer,
)
from app.services import prepa_adjuris_facturation as facturation_adjuris
from app.services import prof_profils

logger = logging.getLogger(__name__)

# NE PAS setter stripe.api_key globalement ici — MEOLES l'écrase au démarrage.
# La clé est forcée dans chaque fonction qui appelle Stripe.

router = APIRouter(prefix="/subscriptions", tags=["subscriptions"])


# ============================================================
# Helpers internes
# ============================================================

def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _stripe() -> None:
    """Force la clé NAVIRE avant tout appel Stripe."""
    stripe.api_key = STRIPE_SECRET_KEY


def require_admin(user: User = Depends(get_current_user)) -> User:
    if not getattr(user, "is_admin", False):
        raise HTTPException(status_code=403, detail="Admin only")
    return user


def get_or_create_subscription(db: Session, user: User) -> Subscription:
    """Retourne la subscription de l'user, ou en crée une free si absente."""
    sub = db.execute(
        select(Subscription).where(Subscription.user_id == user.id)
    ).scalar_one_or_none()

    if not sub:
        sub = Subscription(
            user_id=user.id,
            plan="free",
            billing_cycle=None,
            status="active",
        )
        db.add(sub)
        db.commit()
        db.refresh(sub)

    return sub


def _sync_user_plan(db: Session, user: User, plan: str) -> None:
    """Cache User.plan — toujours appeler après un changement de plan."""
    user.plan = plan
    db.commit()


def _get_or_create_stripe_customer(user: User, sub: Subscription, db: Session) -> str:
    """
    Retourne le stripe_customer_id existant ou en crée un nouveau.
    Stocke l'id en base pour les prochains appels.
    """
    if sub.stripe_customer_id:
        return sub.stripe_customer_id

    _stripe()
    customer = stripe.Customer.create(
        email=user.email,
        name=user.username,
        metadata={"user_id": str(user.id)},
    )
    sub.stripe_customer_id = customer.id
    db.commit()
    return customer.id


def _downgrade_to_free(db: Session, user: User, sub: Subscription, status: str = "cancelled") -> None:
    """Repasse l'user en free. Utilisé par le webhook et le endpoint cancel."""
    sub.plan = "free"
    sub.billing_cycle = None
    sub.status = status
    sub.cancelled_at = utcnow()
    sub.current_period_end = None
    sub.stripe_subscription_id = None
    db.commit()
    _sync_user_plan(db, user, "free")


def _stripe_period(stripe_sub) -> tuple[datetime | None, datetime | None]:
    """
    (début, fin) de la période en cours d'un abonnement Stripe.

    Stripe a déplacé current_period_start/end de l'abonnement vers ses items à
    partir de l'API 2025-04 : on lit l'emplacement historique, et on retombe
    sur le premier item si l'objet ne le porte plus. Sans ça, la fin de période
    resterait NULL et le grade ne s'éteindrait jamais tout seul.
    """
    def _ts(value) -> datetime | None:
        return datetime.fromtimestamp(value, tz=timezone.utc) if value else None

    start = _ts(stripe_sub.get("current_period_start"))
    end = _ts(stripe_sub.get("current_period_end"))
    if start and end:
        return start, end

    items = ((stripe_sub.get("items") or {}).get("data") or [])
    if items:
        first = items[0]
        start = start or _ts(first.get("current_period_start"))
        end = end or _ts(first.get("current_period_end"))
    return start, end


def _paid_access_until(sub: Subscription) -> datetime | None:
    """
    Date jusqu'à laquelle l'accès payé court encore, ou None s'il est terminé.
    Un abonnement résilié le 31 août dont la période va au 15 septembre rend
    bien le 15 septembre : l'élève garde son grade jusque-là.
    """
    if sub.plan == "free" or not sub.current_period_end:
        return None
    end = sub.current_period_end
    if end.tzinfo is None:
        end = end.replace(tzinfo=timezone.utc)
    return end if end > utcnow() else None


def _sync_expired_plan(db: Session, user: User, sub: Subscription) -> None:
    """
    Filet de sécurité à la lecture : un abonnement résilié dont la période est
    terminée repasse en free, même si l'event Stripe de fin de période s'est
    perdu. On ne touche PAS à un abonnement actif — sa période sera prolongée
    par invoice.payment_succeeded au moment du renouvellement, et un décalage
    de quelques minutes ne doit pas couper l'accès d'un élève qui paie.
    """
    if sub.plan == "free" or sub.status not in ("cancelled", "expired", "past_due"):
        return
    if not sub.current_period_end or _paid_access_until(sub):
        return
    if sub.status == "past_due":
        # Échec de paiement : Stripe retente pendant plusieurs jours et enverra
        # customer.subscription.deleted s'il abandonne. Rien à décider ici.
        return
    _downgrade_to_free(db, user, sub, status="expired")
    logger.info("Accès expiré : user %s repassé en free (fin de période).", user.id)


def _validate_promo(db: Session, user: User, code: str, billing_cycle: str) -> PromoCode:
    """Vérifie qu'un code promo est utilisable. Lève 400 sinon."""
    promo = db.execute(
        select(PromoCode).where(PromoCode.code == code.upper())
    ).scalar_one_or_none()

    if not promo:
        raise HTTPException(400, detail={"code": "PROMO_NOT_FOUND", "message": "Code promo introuvable."})
    if not promo.is_active:
        raise HTTPException(400, detail={"code": "PROMO_INACTIVE", "message": "Code promo inactif."})
    if promo.expires_at and promo.expires_at < utcnow():
        raise HTTPException(400, detail={"code": "PROMO_EXPIRED", "message": "Code promo expiré."})
    if promo.max_uses is not None and promo.uses_count >= promo.max_uses:
        raise HTTPException(400, detail={"code": "PROMO_EXHAUSTED", "message": "Code promo épuisé."})
    if promo.applies_to and promo.applies_to != "both" and promo.applies_to != billing_cycle:
        raise HTTPException(400, detail={
            "code": "PROMO_WRONG_CYCLE",
            "message": f"Ce code est valable uniquement pour l'abonnement '{promo.applies_to}'.",
        })

    already_used = db.execute(
        select(PromoRedemption).where(
            PromoRedemption.user_id == user.id,
            PromoRedemption.promo_code_id == promo.id,
        )
    ).scalar_one_or_none()

    if already_used:
        raise HTTPException(400, detail={"code": "PROMO_ALREADY_USED", "message": "Vous avez déjà utilisé ce code."})

    return promo


def _apply_promo(db: Session, user: User, promo: PromoCode) -> None:
    """Enregistre l'utilisation du code et incrémente uses_count."""
    db.add(PromoRedemption(user_id=user.id, promo_code_id=promo.id))
    promo.uses_count += 1
    db.commit()


# ============================================================
# Schemas
# ============================================================

class CheckoutIn(BaseModel):
    plan: Literal["membre", "membre+", "beta"]
    billing_cycle: Literal["monthly", "annual"]
    promo_code: str | None = None


class CheckoutPrepaIn(BaseModel):
    annee: Literal["L1", "L2", "L3"]


class PortalIn(BaseModel):
    # Adresse de la page profil, pour y revenir après Stripe (même domaine
    # que le site, sinon STRIPE_ACCOUNT_RETURN_URL).
    return_url: str | None = Field(None, max_length=2000)


class PaymentMethodIn(BaseModel):
    # "navire" : l'abonnement NAVIRE AI. Sinon, l'id d'un abonnement
    # Prép'AdJuris de l'élève, tel que renvoyé par GET /billing.
    target: str = Field("navire", max_length=100)
    return_url: str | None = Field(None, max_length=2000)


class SetPlanIn(BaseModel):
    plan: Literal["free", "membre", "membre+", "prepa"]
    billing_cycle: Literal["monthly", "annual"] | None = None
    note: str | None = None


class PromoCreateIn(BaseModel):
    code: str = Field(..., min_length=3, max_length=50)
    discount_type: Literal["percent", "fixed"]
    discount_value: float = Field(..., gt=0)
    applies_to: Literal["monthly", "annual", "both"] | None = None
    max_uses: int | None = Field(None, gt=0)
    expires_at: datetime | None = None


class PromoUpdateIn(BaseModel):
    is_active: bool | None = None
    max_uses: int | None = None
    expires_at: datetime | None = None
    discount_value: float | None = Field(None, gt=0)


# ============================================================
# Routes utilisateur
# ============================================================

@router.get("/me")
def get_my_subscription(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Plan actuel + statut + limites complètes.

    Lit aussi la fin de l'accès payé : après une résiliation, l'élève garde son
    grade jusqu'à `access_until`. Si cette date est passée sans que Stripe ait
    livré son event, le plan est remis à free ici même.
    """
    sub = get_or_create_subscription(db, user)
    _sync_expired_plan(db, user, sub)
    limits = get_user_limits(user)
    access_until = _paid_access_until(sub)

    return {
        "plan": user.plan,
        "plan_label": plan_label(user.plan),
        "status": sub.status,
        "billing_cycle": sub.billing_cycle,
        "current_period_end": sub.current_period_end,
        "cancelled_at": sub.cancelled_at,
        # Résilié mais encore payé : le grade tient jusqu'à cette date.
        "access_until": access_until,
        "renews": sub.status == "active" and user.plan != "free",
        "limits": {
            "qcm_per_day": limits["qcm_per_day"],
            "flashcards_total": limits["flashcards_total"],
            "files_total": limits["files_total"],
            "file_ttl_hours": limits["file_ttl_hours"],
        },
    }


@router.post("/checkout")
def create_checkout_session(
    payload: CheckoutIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Crée une Stripe Checkout Session et retourne la checkout_url.
    Le front (embed d'offres) redirige l'user vers cette URL pour le paiement.
    Après paiement, Stripe envoie checkout.session.completed au webhook, qui
    pose le grade `membre` ou `membre+`.

    Le Price facturé vient de app/core/navire_plans.py : variable
    d'environnement si elle existe, sinon Price retrouvé (ou créé) dans le
    compte Stripe au tarif public. L'embed peut donc générer un lien de
    paiement sans qu'aucun price_id n'ait été posé à la main.
    """
    _stripe()  # force la clé NAVIRE

    sub = get_or_create_subscription(db, user)
    _sync_expired_plan(db, user, sub)

    # Bloquer si un accès payé court encore — y compris après une résiliation
    # programmée (status="cancelled" mais période non terminée). Sans ce
    # second cas, un élève ayant résilié le 31 août pouvait repayer aussitôt
    # et se retrouver avec deux abonnements Stripe en parallèle.
    if user.plan != "free":
        access_until = _paid_access_until(sub)
        if sub.status == "active":
            raise HTTPException(400, detail={
                "code": "ALREADY_SUBSCRIBED",
                "message": f"Abonnement actif ({plan_label(user.plan)}). Résiliez d'abord.",
            })
        if access_until:
            raise HTTPException(400, detail={
                "code": "CANCELLED_STILL_ACTIVE",
                "message": (
                    f"Votre abonnement {plan_label(user.plan)} reste actif jusqu'au "
                    f"{access_until.strftime('%d/%m/%Y')}. Réactivez-le depuis votre "
                    "profil plutôt que d'en souscrire un second."
                ),
                "access_until": access_until.isoformat(),
            })
        if sub.status == "past_due" and sub.stripe_subscription_id:
            # Prélèvement en échec : Stripe retente sur le même abonnement.
            # En ouvrir un second ferait payer deux fois le même élève dès que
            # sa carte repasse.
            raise HTTPException(400, detail={
                "code": "PAYMENT_PAST_DUE",
                "message": "Un prélèvement de votre abonnement a échoué. "
                           "Mettez votre moyen de paiement à jour depuis votre profil.",
            })

    # Price Stripe du couple (plan, cycle)
    try:
        price_id = resolve_price_id(payload.plan, payload.billing_cycle)
    except PriceUnavailable as exc:
        logger.error("Price Stripe indisponible (%s/%s) : %s",
                     payload.plan, payload.billing_cycle, exc)
        raise HTTPException(503, detail={
            "code": "PRICE_UNAVAILABLE",
            "message": "Le service de paiement est momentanément indisponible. "
                       "Réessaie dans quelques minutes.",
        })

    # Créer ou récupérer le customer Stripe
    customer_id = _get_or_create_stripe_customer(user, sub, db)

    # Validation code promo
    promo = None
    stripe_coupon_id = None
    if payload.promo_code:
        promo = _validate_promo(db, user, payload.promo_code, payload.billing_cycle)
        if promo.stripe_coupon_id:
            stripe_coupon_id = promo.stripe_coupon_id

    checkout_params: dict = {
        "customer": customer_id,
        "mode": "subscription",
        "client_reference_id": str(user.id),
        "line_items": [{"price": price_id, "quantity": 1}],
        "success_url": STRIPE_SUCCESS_URL,
        "cancel_url": STRIPE_CANCEL_URL,
        "metadata": {
            "user_id": str(user.id),
            "plan": payload.plan,
            "billing_cycle": payload.billing_cycle,
            "promo_code": payload.promo_code or "",
        },
        "subscription_data": {
            "metadata": {
                "user_id": str(user.id),
                "plan": payload.plan,
                "billing_cycle": payload.billing_cycle,
            }
        },
    }

    # Stripe refuse discounts et allow_promotion_codes ensemble : un code NAVIRE
    # adossé à un coupon Stripe fait sauter le champ « code promo » de la page
    # de paiement, sinon la session n'est pas créée du tout (502).
    if stripe_coupon_id:
        checkout_params["discounts"] = [{"coupon": stripe_coupon_id}]
    else:
        checkout_params["allow_promotion_codes"] = True

    try:
        session = stripe.checkout.Session.create(**checkout_params)
    except stripe.StripeError as e:
        raise HTTPException(502, detail=f"Erreur Stripe : {str(e)}")

    return {
        "checkout_url": session.url,
        "session_id": session.id,
    }


@router.post("/cancel")
def cancel_subscription(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Résilie en fin de période (cancel_at_period_end=True).
    L'user garde son accès jusqu'à current_period_end.
    Le downgrade effectif arrive via webhook customer.subscription.deleted.
    """
    _stripe()  # force la clé NAVIRE

    sub = get_or_create_subscription(db, user)

    if user.plan == "free":
        raise HTTPException(400, detail={
            "code": "ALREADY_FREE",
            "message": "Vous êtes déjà sur le plan gratuit.",
        })

    if not sub.stripe_subscription_id:
        # Plan forcé par admin → downgrade immédiat sans Stripe
        _downgrade_to_free(db, user, sub)
        return {"ok": True, "plan": "free", "message": "Abonnement résilié."}

    try:
        stripe.Subscription.modify(
            sub.stripe_subscription_id,
            cancel_at_period_end=True,
        )
    except stripe.StripeError as e:
        raise HTTPException(502, detail=f"Erreur Stripe : {str(e)}")

    sub.status = "cancelled"
    sub.cancelled_at = utcnow()
    db.commit()

    access_until = _paid_access_until(sub)
    if access_until:
        message = (
            "Résiliation programmée. Votre "
            f"{plan_label(sub.plan)} reste actif jusqu'au "
            f"{access_until.strftime('%d/%m/%Y')}."
        )
    else:
        message = "Résiliation programmée. Votre accès reste actif jusqu'à la fin de la période."

    return {
        "ok": True,
        "message": message,
        "current_period_end": sub.current_period_end,
        "access_until": access_until,
    }


@router.post("/reactivate")
def reactivate_subscription(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Annule une résiliation programmée, tant que la période payée court encore.

    Sans cet endpoint, un élève qui résilie le 31 août et change d'avis le
    5 septembre n'avait aucun moyen de revenir en arrière : /checkout refuse
    (accès encore actif) et il aurait fallu attendre le 15 septembre pour
    repayer, en perdant l'accès entre-temps.
    """
    _stripe()  # force la clé NAVIRE

    sub = get_or_create_subscription(db, user)
    _sync_expired_plan(db, user, sub)

    if user.plan == "free" or not _paid_access_until(sub):
        raise HTTPException(400, detail={
            "code": "NOTHING_TO_REACTIVATE",
            "message": "Aucun abonnement à réactiver — souscrivez une offre.",
        })

    if sub.status == "active":
        return {"ok": True, "message": "Votre abonnement est déjà actif.",
                "current_period_end": sub.current_period_end}

    if not sub.stripe_subscription_id:
        # Plan posé à la main par un admin : rien à rouvrir côté Stripe.
        sub.status = "active"
        sub.cancelled_at = None
        db.commit()
        return {"ok": True, "message": "Abonnement réactivé.",
                "current_period_end": sub.current_period_end}

    try:
        stripe.Subscription.modify(
            sub.stripe_subscription_id,
            cancel_at_period_end=False,
        )
    except stripe.StripeError as e:
        raise HTTPException(502, detail=f"Erreur Stripe : {str(e)}")

    sub.status = "active"
    sub.cancelled_at = None
    db.commit()

    return {
        "ok": True,
        "message": f"Abonnement {plan_label(sub.plan)} réactivé — il se renouvellera normalement.",
        "current_period_end": sub.current_period_end,
    }


@router.post("/portal")
def create_portal_session(
    payload: PortalIn | None = Body(default=None),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Stripe Customer Portal : l'user gère lui-même sa CB, ses factures, son abonnement.

    Le retour se fait sur la page profil (et non plus sur /login, l'adresse de
    retour d'un paiement). Le corps est facultatif : un appel sans corps
    garde le comportement d'avant.
    """
    _stripe()  # force la clé NAVIRE

    sub = get_or_create_subscription(db, user)

    if not sub.stripe_customer_id:
        raise HTTPException(400, detail={
            "code": "NO_STRIPE_CUSTOMER",
            "message": "Aucun compte de facturation trouvé.",
        })

    try:
        session = stripe.billing_portal.Session.create(
            customer=sub.stripe_customer_id,
            return_url=_url_retour(payload.return_url if payload else None, "portal"),
        )
    except stripe.StripeError as e:
        raise HTTPException(502, detail=f"Erreur Stripe : {str(e)}")

    return {"portal_url": session.url}


# ============================================================
# Paramètres de facturation (page profil)
# ============================================================
#
# Deux familles d'abonnements Stripe peuvent coexister pour un même élève :
#   - NAVIRE AI (Membre, Membre+) : une ligne Subscription, un client Stripe ;
#   - Prép'AdJuris : un abonnement par paiement, chacun sur SON client Stripe
#     (voir _creer_abonnement_adjuris), sa carte posée au niveau de
#     l'abonnement. Le Customer Portal ouvert sur le client NAVIRE ne les voit
#     donc pas : la page profil passe par les routes ci-dessous.

ADJURIS_STATUTS_SUIVIS = ("active", "payment_failed", "suspendu")


def _origines_autorisees() -> set[str]:
    origines = set()
    for url in [FRONTEND_URL, *CORS_ORIGINS]:
        parts = urlsplit((url or "").strip())
        if parts.scheme in ("http", "https") and parts.netloc:
            origines.add(f"{parts.scheme}://{parts.netloc}".lower())
    return origines


def _url_retour(demandee: str | None, etat: str) -> str:
    """
    Adresse de retour après Stripe, avec ?billing=<etat> pour que la page
    profil rouvre ses paramètres et affiche le résultat.

    L'adresse proposée par le front n'est retenue que sur un domaine du site :
    sans ce contrôle, la route servirait de redirection ouverte vers n'importe
    quel site, derrière une page Stripe d'apparence officielle.
    """
    base = STRIPE_ACCOUNT_RETURN_URL
    if demandee:
        parts = urlsplit(demandee.strip())
        if f"{parts.scheme}://{parts.netloc}".lower() in _origines_autorisees():
            base = demandee.strip()
    parts = urlsplit(base)
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if k != "billing"]
    query.append(("billing", etat))
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), ""))


def _abonnements_adjuris(db: Session, user: User) -> list[dict]:
    """
    Abonnements Prép'AdJuris payés de l'élève, regroupés par abonnement
    Stripe (plusieurs matières payées ensemble en partagent un). Les accès
    accordés à la main n'ont rien à facturer et n'y figurent pas.
    """
    lignes = db.execute(
        select(PrepaAdjurisEnrollment)
        .where(
            PrepaAdjurisEnrollment.user_id == user.id,
            PrepaAdjurisEnrollment.status.in_(ADJURIS_STATUTS_SUIVIS),
            PrepaAdjurisEnrollment.stripe_subscription_id.is_not(None),
        )
        .order_by(PrepaAdjurisEnrollment.id)
    ).scalars().all()

    groupes: dict[str, dict] = {}
    for e in lignes:
        g = groupes.setdefault(e.stripe_subscription_id, {
            "subscription_id": e.stripe_subscription_id,
            "customer_id": e.stripe_customer_id,
            "inscriptions": [],
        })
        g["customer_id"] = g["customer_id"] or e.stripe_customer_id
        g["inscriptions"].append(e)
    return list(groupes.values())


def _resiliation_adjuris(inscriptions: list) -> dict | None:
    """Résiliation enregistrée sur un abonnement Prép'AdJuris, ou None."""
    e = next((x for x in inscriptions if x.resiliation_demandee_le), None)
    if not e:
        return None
    return {"requested_at": e.resiliation_demandee_le, "effective_at": e.resiliation_effet_le}


def _etat_adjuris(groupe: dict) -> dict:
    inscriptions = groupe["inscriptions"]
    statuts = {e.status for e in inscriptions}
    # Le pire état l'emporte : une matière suspendue suffit à alerter.
    statut = next(s for s in ("suspendu", "payment_failed", "active") if s in statuts)
    depuis = [e.impaye_depuis for e in inscriptions if e.impaye_depuis]
    return {
        "subscription_id": groupe["subscription_id"],
        "label": "Cours particuliers",
        "matieres": [
            {"key": e.matiere_key, "label": matiere_label(e.matiere_key)} for e in inscriptions
        ],
        "status": statut,
        "unpaid_since": min(depuis) if depuis else None,
        # Résiliée : l'accès et les prélèvements s'arrêtent à effective_at.
        "cancellation": _resiliation_adjuris(inscriptions),
    }


def _engagement_adjuris(groupe: dict, maintenant: datetime) -> dict | None:
    """Engagement minimal de l'abonnement (None : inscription sans engagement)."""
    inscriptions = groupe["inscriptions"]
    mois = max((e.engagement_mois or 0) for e in inscriptions)
    debut = [e.inscrit_le or e.created_at for e in inscriptions if (e.inscrit_le or e.created_at)]
    if not mois or not debut:
        return None
    debut_max = max(d if d.tzinfo else d.replace(tzinfo=timezone.utc) for d in debut)
    fin = fin_engagement(debut_max, mois)
    return {
        "months": mois,
        "until": dernier_jour_engagement(debut_max, mois),
        "active": bool(fin and maintenant < fin),
    }


def billing_status(db: Session, user: User) -> dict:
    """
    État des abonnements lu en base seulement, sans appel Stripe : sert au
    résumé du profil (badge du plan, alerte d'impayé) à chaque chargement.
    """
    sub = get_or_create_subscription(db, user)
    _sync_expired_plan(db, user, sub)
    adjuris = [_etat_adjuris(g) for g in _abonnements_adjuris(db, user)]

    if sub.stripe_subscription_id:
        managed_by = "stripe"
    elif sub.plan != "free":
        managed_by = "manual"  # plan posé par un admin : rien à facturer
    else:
        managed_by = None

    return {
        "plan": user.plan,
        "plan_label": plan_label(user.plan),
        "navire": {
            "plan": sub.plan,
            "plan_label": plan_label(sub.plan),
            "status": sub.status,
            "billing_cycle": sub.billing_cycle,
            "current_period_end": sub.current_period_end,
            "access_until": _paid_access_until(sub),
            "cancelled_at": sub.cancelled_at,
            "renews": sub.status == "active" and sub.plan != "free",
            "managed_by": managed_by,
        },
        "adjuris": adjuris,
        "payment_issue": (
            (sub.status == "past_due" and sub.plan != "free")
            or any(a["status"] != "active" for a in adjuris)
        ),
    }


def _carte(pm) -> dict | None:
    """Moyen de paiement Stripe (déjà déplié) → ce que la page peut afficher."""
    if not pm or isinstance(pm, str):
        return None
    card = pm.get("card")
    if card:
        exp_month, exp_year = card.get("exp_month"), card.get("exp_year")
        expired = expires_soon = False
        if exp_month and exp_year:
            # Une carte reste valable jusqu'au dernier jour de son mois.
            fin = datetime(exp_year + (exp_month == 12), exp_month % 12 + 1, 1, tzinfo=timezone.utc)
            expired = fin <= utcnow()
            expires_soon = not expired and fin <= utcnow() + timedelta(days=45)
        return {
            "type": "card",
            "brand": card.get("brand"),
            "last4": card.get("last4"),
            "exp_month": exp_month,
            "exp_year": exp_year,
            "expired": expired,
            "expires_soon": expires_soon,
        }
    sepa = pm.get("sepa_debit")
    if sepa:
        return {"type": "sepa_debit", "brand": "sepa", "last4": sepa.get("last4"),
                "exp_month": None, "exp_year": None, "expired": False, "expires_soon": False}
    return {"type": pm.get("type"), "brand": pm.get("type"), "last4": None,
            "exp_month": None, "exp_year": None, "expired": False, "expires_soon": False}


def _abonnement_stripe(sub_id: str):
    """Abonnement Stripe avec sa carte et celle du client dépliées."""
    return stripe.Subscription.retrieve(
        sub_id,
        expand=["default_payment_method", "customer.invoice_settings.default_payment_method"],
    )


def _carte_abonnement(stripe_sub) -> dict | None:
    """Carte réellement débitée : celle de l'abonnement, sinon celle du client."""
    carte = _carte(stripe_sub.get("default_payment_method"))
    if carte:
        return carte
    client = stripe_sub.get("customer")
    if isinstance(client, str) or not client:
        return None
    return _carte((client.get("invoice_settings") or {}).get("default_payment_method"))


def _montant_prochaine_facture(stripe_sub) -> int | None:
    """Montant de la prochaine facture, remises comprises (aperçu Stripe),
    à défaut le prix catalogue des items."""
    try:
        apercu = stripe.Invoice.create_preview(subscription=stripe_sub["id"])
        return int(apercu.get("amount_due") or 0)
    except Exception as exc:  # noqa: BLE001
        logger.info("Aperçu de facture indisponible pour %s : %s", stripe_sub.get("id"), exc)
    items = ((stripe_sub.get("items") or {}).get("data") or [])
    if not items:
        return None
    return sum(
        int(((i.get("price") or {}).get("unit_amount") or 0)) * int(i.get("quantity") or 1)
        for i in items
    )


def _prochain_adjuris(groupe: dict) -> dict | None:
    """Prochain prélèvement Prép'AdJuris, lu dans l'échéancier (la source de
    vérité du montant, mois par mois)."""
    echeanciers = [
        x for x in (facturation_adjuris.echeancier_de(e) for e in groupe["inscriptions"]) if x
    ]
    maintenant = utcnow()
    for ligne in prelevements(echeanciers):
        quand = datetime.fromisoformat(ligne["date"])
        if quand > maintenant and ligne["montant_cents"] > 0:
            return {"date": quand, "amount_cents": ligne["montant_cents"], "currency": "eur",
                    "sessions": ligne["seances"]}
    return None


def _id_abonnement_facture(inv) -> str | None:
    """Abonnement d'une facture (champ déplacé sous parent à partir de l'API 2025-03)."""
    direct = inv.get("subscription")
    if direct:
        return direct if isinstance(direct, str) else direct.get("id")
    details = ((inv.get("parent") or {}).get("subscription_details") or {})
    return details.get("subscription")


@router.get("/billing")
def get_billing(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Tout ce qu'affichent les paramètres « Abonnement » et « Factures » du
    profil : chaque abonnement avec sa carte, son prochain prélèvement et ce
    qu'on peut y faire, puis les dernières factures, tous abonnements confondus.

    Stripe injoignable : la partie lue en base est quand même renvoyée,
    `stripe_ok` vaut false et la page l'indique au lieu d'échouer.
    """
    _stripe()  # force la clé NAVIRE

    etat = billing_status(db, user)
    sub = get_or_create_subscription(db, user)
    groupes = _abonnements_adjuris(db, user)
    stripe_ok = True

    # ── NAVIRE AI ─────────────────────────────────────────────
    navire = etat["navire"]
    navire.update({"card": None, "next_payment": None, "unpaid_invoice_url": None})
    if sub.stripe_subscription_id:
        try:
            s = _abonnement_stripe(sub.stripe_subscription_id)
            navire["card"] = _carte_abonnement(s)
            fin = _stripe_period(s)[1]
            if (
                not s.get("cancel_at_period_end")
                and s.get("status") in ("active", "trialing", "past_due")
                and fin
            ):
                navire["next_payment"] = {
                    "date": fin,
                    "amount_cents": _montant_prochaine_facture(s),
                    "currency": (s.get("currency") or "eur"),
                }
            if sub.status == "past_due":
                navire["unpaid_invoice_url"] = facturation_adjuris._url_facture_ouverte(sub.stripe_subscription_id)
        except stripe.StripeError as exc:
            stripe_ok = False
            logger.warning("Paramètres : abonnement %s illisible : %s", sub.stripe_subscription_id, exc)
    navire["actions"] = {
        "update_card": bool(sub.stripe_subscription_id and sub.stripe_customer_id),
        "cancel": sub.plan != "free" and sub.status in ("active", "past_due"),
        "reactivate": sub.plan != "free" and sub.status == "cancelled" and bool(navire["access_until"]),
        "portal": bool(sub.stripe_customer_id),
        "subscribe": sub.plan == "free",
    }

    # ── Prép'AdJuris ──────────────────────────────────────────
    adjuris = []
    maintenant = utcnow()
    for groupe, bloc in zip(groupes, etat["adjuris"]):
        resiliee = bloc["cancellation"]
        apercu = None if resiliee else facturation_adjuris.apercu_resiliation(groupe["inscriptions"], maintenant)
        if apercu:
            apercu.pop("_dernier_mois", None)
        effet = resiliee and resiliee["effective_at"]
        if effet and effet.tzinfo is None:
            effet = effet.replace(tzinfo=timezone.utc)
        bloc.update({
            "card": None,
            "next_payment": _prochain_adjuris(groupe),
            "unpaid_invoice_url": None,
            "engagement": _engagement_adjuris(groupe, maintenant),
            # Ce que donnerait une résiliation maintenant (affiché avant de
            # confirmer) ; None si déjà résilié ou résiliation manuelle.
            "cancel_preview": apercu,
            "actions": {
                "update_card": True,
                "cancel": not resiliee,
                "reactivate": bool(effet and effet > maintenant),
            },
        })
        try:
            s = _abonnement_stripe(groupe["subscription_id"])
            bloc["card"] = _carte_abonnement(s)
            if s.get("status") in ("canceled", "incomplete_expired"):
                bloc["next_payment"] = None
                bloc["actions"]["update_card"] = False
            if bloc["status"] != "active":
                bloc["unpaid_invoice_url"] = facturation_adjuris._url_facture_ouverte(groupe["subscription_id"])
        except stripe.StripeError as exc:
            stripe_ok = False
            logger.warning("Paramètres : abonnement %s illisible : %s", groupe["subscription_id"], exc)
        adjuris.append(bloc)

    # ── Factures ──────────────────────────────────────────────
    ids_adjuris = {g["subscription_id"] for g in groupes}
    clients = [c for c in dict.fromkeys(
        [sub.stripe_customer_id] + [g["customer_id"] for g in groupes]
    ) if c]
    factures = []
    for client in clients:
        try:
            for inv in stripe.Invoice.list(customer=client, limit=12).get("data", []):
                if inv.get("status") in ("draft", None):
                    continue
                abonnement = _id_abonnement_facture(inv)
                payee = inv.get("status") == "paid"
                factures.append({
                    "id": inv.get("id"),
                    "number": inv.get("number"),
                    "date": datetime.fromtimestamp(inv.get("created") or 0, tz=timezone.utc),
                    "amount_cents": int((inv.get("amount_paid") if payee else inv.get("amount_due")) or 0),
                    "currency": inv.get("currency") or "eur",
                    "status": inv.get("status"),
                    "label": "Cours particuliers" if abonnement in ids_adjuris else "NAVIRE AI",
                    "pdf_url": inv.get("invoice_pdf"),
                    "url": inv.get("hosted_invoice_url"),
                })
        except stripe.StripeError as exc:
            stripe_ok = False
            logger.warning("Paramètres : factures du client %s illisibles : %s", client, exc)
    factures.sort(key=lambda f: f["date"], reverse=True)

    return {
        "plan": etat["plan"],
        "plan_label": etat["plan_label"],
        "payment_issue": etat["payment_issue"],
        "navire": navire,
        "adjuris": adjuris,
        "invoices": factures[:12],
        "stripe_ok": stripe_ok,
    }


@router.post("/payment-method")
def create_payment_method_session(
    payload: PaymentMethodIn | None = Body(default=None),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Ouvre une page Stripe (Checkout en mode setup) où l'élève enregistre une
    nouvelle carte, sans rien payer. Au retour, le webhook en fait la carte
    de l'abonnement visé et représente aussitôt une facture restée impayée
    (voir _appliquer_nouvelle_carte).

    Passer par Checkout plutôt que par le Customer Portal : la carte d'un
    abonnement Prép'AdJuris est posée sur l'abonnement lui-même, sur un
    client Stripe à part, ce que le portail du client NAVIRE ne voit pas.
    Le chemin est le même pour les deux familles d'abonnements.
    """
    _stripe()  # force la clé NAVIRE
    payload = payload or PaymentMethodIn()
    target = (payload.target or "navire").strip()

    if target == "navire":
        sub = get_or_create_subscription(db, user)
        if not (sub.stripe_subscription_id and sub.stripe_customer_id):
            raise HTTPException(400, detail={
                "code": "NO_STRIPE_SUBSCRIPTION",
                "message": "Aucun abonnement payé par carte sur ce compte.",
            })
        customer_id, subscription_id = sub.stripe_customer_id, sub.stripe_subscription_id
    else:
        # Uniquement un abonnement de l'élève lui-même : l'id vient du front.
        groupe = next((g for g in _abonnements_adjuris(db, user) if g["subscription_id"] == target), None)
        if not groupe:
            raise HTTPException(404, detail={
                "code": "SUBSCRIPTION_NOT_FOUND",
                "message": "Abonnement introuvable sur ce compte.",
            })
        subscription_id = groupe["subscription_id"]
        customer_id = groupe["customer_id"]
        if not customer_id:
            try:
                client = stripe.Subscription.retrieve(subscription_id).get("customer")
            except stripe.StripeError as e:
                raise HTTPException(502, detail=f"Erreur Stripe : {str(e)}")
            customer_id = client if isinstance(client, str) else (client or {}).get("id")
        if not customer_id:
            raise HTTPException(400, detail={
                "code": "NO_STRIPE_CUSTOMER",
                "message": "Aucun compte de facturation trouvé.",
            })

    metadata = {
        "navire_action": "payment_method",
        "user_id": str(user.id),
        "subscription_ids": subscription_id,
    }
    try:
        session = stripe.checkout.Session.create(
            mode="setup",
            customer=customer_id,
            currency="eur",
            client_reference_id=str(user.id),
            success_url=_url_retour(payload.return_url, "card_updated"),
            cancel_url=_url_retour(payload.return_url, "card_cancelled"),
            metadata=metadata,
            setup_intent_data={"metadata": metadata},
        )
    except stripe.StripeError as e:
        raise HTTPException(502, detail=f"Erreur Stripe : {str(e)}")

    return {"checkout_url": session.url, "session_id": session.id}


# ============================================================
# Résiliation Prép'AdJuris (paramètres du profil)
# ============================================================

def _groupe_adjuris_de(db: Session, user: User, subscription_id: str) -> dict:
    """Abonnement Prép'AdJuris de l'élève lui-même (l'id vient du front)."""
    groupe = next(
        (g for g in _abonnements_adjuris(db, user) if g["subscription_id"] == subscription_id),
        None,
    )
    if not groupe:
        raise HTTPException(404, detail={
            "code": "SUBSCRIPTION_NOT_FOUND",
            "message": "Abonnement introuvable sur ce compte.",
        })
    return groupe


@router.post("/adjuris/{subscription_id}/cancel")
def cancel_adjuris_subscription(
    subscription_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Résilie un abonnement Prép'AdJuris (toutes les matières payées ensemble).

    Engagement : inscrit le 20 octobre pour 3 mois, l'élève qui résilie le
    5 novembre reste prélevé jusqu'au 31 janvier (fin du mois où
    l'engagement expire), puis plus rien. Engagement expiré : effet à la fin
    du mois en cours. L'accès court jusqu'au dernier prélèvement.
    """
    _stripe()  # force la clé NAVIRE
    _groupe_adjuris_de(db, user, subscription_id)
    try:
        r = facturation_adjuris.resilier_abonnement(db, subscription_id)
    except facturation_adjuris.ResiliationErreur as e:
        raise HTTPException(400, detail={"code": "CANCEL_REFUSED", "message": str(e)})

    effet = r["effective_at"]
    date_effet = effet.astimezone(PARIS).strftime("%d/%m/%Y") if effet else None
    if r.get("deja"):
        message = f"Résiliation déjà enregistrée : elle prend effet le {date_effet}."
    elif r.get("in_engagement"):
        message = (
            f"Résiliation enregistrée. Tu es engagé jusqu'au "
            f"{r['engagement_until'].astimezone(PARIS).strftime('%d/%m/%Y')} : les prélèvements "
            f"continuent jusqu'au {date_effet}, puis s'arrêtent. Tu gardes ton accès jusque-là."
        )
    else:
        message = (
            f"Résiliation enregistrée. Dernier prélèvement le {date_effet}, au titre des "
            "séances du mois ; tu gardes ton accès jusque-là."
        )
    return {
        "ok": True,
        "message": message,
        "effective_at": effet,
        "engagement_until": r.get("engagement_until"),
        "in_engagement": bool(r.get("in_engagement")),
        "remaining_payments": r.get("remaining_payments"),
        "remaining_amount_cents": r.get("remaining_amount_cents"),
    }


@router.post("/adjuris/{subscription_id}/reactivate")
def reactivate_adjuris_subscription(
    subscription_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Annule une résiliation Prép'AdJuris qui n'a pas encore pris effet."""
    _stripe()  # force la clé NAVIRE
    _groupe_adjuris_de(db, user, subscription_id)
    try:
        facturation_adjuris.annuler_resiliation(db, subscription_id)
    except facturation_adjuris.ResiliationErreur as e:
        raise HTTPException(400, detail={"code": "NOTHING_TO_REACTIVATE", "message": str(e)})
    return {"ok": True, "message": "Résiliation annulée : ton inscription continue jusqu'à la fin du cours."}


@router.get("/promo/{code}")
def validate_promo_code(
    code: str,
    billing_cycle: Literal["monthly", "annual"] = "monthly",
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Valide un code promo sans l'appliquer (affichage temps réel Framer)."""
    promo = _validate_promo(db, user, code, billing_cycle)
    return {
        "valid": True,
        "code": promo.code,
        "discount_type": promo.discount_type,
        "discount_value": promo.discount_value,
        "applies_to": promo.applies_to,
        "expires_at": promo.expires_at,
    }


@router.post("/checkout-prepa")
def create_checkout_prepa(
    payload: CheckoutPrepaIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Crée une Stripe Checkout Session en mode "payment" (paiement unique) pour
    le programme PREPASSERELLE.

    Le price_id est fixe (STRIPE_PRICES["prepa"]["onetime"]).
    L'année choisie (L1/L2/L3) est stockée en metadata pour l'activer au webhook.
    L'accès expire le 31 août 2026 (hardcodé pour le lancement juillet 2026).
    """
    _stripe()

    # Bloquer si déjà accès prepa actif
    from app.core.limits import has_active_prepa_access
    if has_active_prepa_access(user):
        raise HTTPException(400, detail={
            "code": "PREPA_ALREADY_ACTIVE",
            "message": "Vous avez déjà un accès PREPASSERELLE actif.",
        })

    price_id = STRIPE_PRICES.get("prepa", {}).get("onetime")
    if not price_id:
        raise HTTPException(500, detail="Configuration Stripe PREPASSERELLE manquante.")

    sub = get_or_create_subscription(db, user)
    customer_id = _get_or_create_stripe_customer(user, sub, db)

    try:
        session = stripe.checkout.Session.create(
            customer=customer_id,
            mode="payment",
            line_items=[{"price": price_id, "quantity": 1}],
            success_url=STRIPE_SUCCESS_URL,
            cancel_url=STRIPE_CANCEL_URL,
            metadata={
                "user_id": str(user.id),
                "plan": "prepa",
                "prepa_annee": payload.annee,
            },
        )
    except stripe.StripeError as e:
        raise HTTPException(502, detail=f"Erreur Stripe : {str(e)}")

    return {
        "checkout_url": session.url,
        "session_id": session.id,
    }


# ============================================================
# Prép'AdJuris — helpers webhook
# ============================================================

def _purchase_link_code(db: Session, user: User) -> DiscordLinkCode | None:
    """
    Code de liaison longue durée à envoyer après un achat. Réutilise celui déjà
    en circulation s'il en reste un valable, pour ne pas invalider le code d'un
    email précédent quand plusieurs achats se suivent.
    """
    for row in active_codes(db, user.id):
        if row.source == SOURCE_PURCHASE:
            return row
    try:
        return issue_code(db, user, SOURCE_PURCHASE, enforce_rate_limit=False)
    except RuntimeError:
        logger.error("Code de liaison Discord non généré pour user %s", user.id)
        return None


def send_discord_link_invite(db: Session, user: User, context_label: str = "") -> None:
    """
    Envoie par email le code permettant de lier le compte Discord après un
    achat. Sans effet si le compte est déjà lié : la synchronisation des rôles
    se fait alors toute seule (cogs/sync_account.py).

    L'élève peut toujours obtenir un code plus court depuis son profil : ce mail
    n'est qu'un raccourci pour ne pas l'obliger à repasser par le site.
    """
    if user.discord_id:
        return

    code_row = _purchase_link_code(db, user)
    if not code_row:
        return

    subject, html = mail_discord_link_code(
        user_id=user.id,
        email=user.email,
        code=code_row.code,
        validity_label=f"{PURCHASE_TTL_DAYS} jours",
        context_label=context_label,
    )
    send_mail(user.email, subject, html)


def send_adjuris_discord_invite(db: Session, user: User, matieres: list[str]) -> None:
    """
    Ouvre l'accès Discord après paiement : rôles directs si le compte est déjà
    lié, sinon un code de liaison à usage unique envoyé par email.
    Appelé par le webhook, et par auth.py au rattachement d'un paiement fait
    avant la création du compte.
    """
    if not matieres:
        return

    if user.discord_id:
        for key in matieres:
            assign_adjuris_role_sync(user.discord_id, key)
        return

    code_row = _purchase_link_code(db, user)
    if not code_row:
        return

    libelles = ", ".join(matiere_label(k) for k in matieres)
    subject, html = mail_prepa_adjuris_link_code(
        user.email, code_row.code, libelles, user_id=user.id
    )
    send_mail(user.email, subject, html)


def _moyen_de_paiement_checkout(session: dict) -> str | None:
    """Carte enregistrée par une Checkout Session en mode payment ou setup."""
    if session.get("mode") == "setup":
        intent_id = session.get("setup_intent")
        intent = stripe.SetupIntent.retrieve(intent_id) if intent_id else None
    else:
        intent_id = session.get("payment_intent")
        intent = stripe.PaymentIntent.retrieve(intent_id) if intent_id else None
    if not intent:
        return None
    pm = intent.get("payment_method")
    return pm if isinstance(pm, str) or pm is None else pm["id"]


def _appliquer_nouvelle_carte(session: dict) -> None:
    """
    checkout.session.completed d'un changement de carte (POST /payment-method).

    La carte devient celle du client ET de l'abonnement : un abonnement
    Prép'AdJuris porte sa propre carte, qui primerait sinon sur celle du
    client. Une facture restée impayée est représentée tout de suite : c'est
    le plus souvent pour ça que l'élève change de carte, et le paiement
    réussi déclenche invoice.payment_succeeded, qui rend l'accès.

    Un échec de Stripe sur la carte elle-même remonte (le webhook répond 500,
    Stripe relivre ; les écritures sont idempotentes). Un refus de la
    nouvelle carte sur la facture impayée, lui, est seulement journalisé.
    """
    meta = session.get("metadata") or {}
    customer = session.get("customer")
    pm = _moyen_de_paiement_checkout(session)
    if not customer or not pm:
        logger.error("Changement de carte %s sans client ou sans carte.", session.get("id"))
        return

    stripe.Customer.modify(customer, invoice_settings={"default_payment_method": pm})

    for sub_id in [x.strip() for x in (meta.get("subscription_ids") or "").split(",") if x.strip()]:
        stripe_sub = stripe.Subscription.modify(sub_id, default_payment_method=pm)

        # Abonnement piloté par un échéancier (Prép'AdJuris) : sa carte par
        # défaut suit aussi, pour qu'un changement de phase ne la remplace pas.
        schedule = stripe_sub.get("schedule") if stripe_sub else None
        schedule_id = schedule if isinstance(schedule, str) else (schedule or {}).get("id")
        if schedule_id:
            try:
                stripe.SubscriptionSchedule.modify(
                    schedule_id, default_settings={"default_payment_method": pm}
                )
            except stripe.StripeError as exc:
                logger.warning("Carte non posée sur l'échéancier %s : %s", schedule_id, exc)

        try:
            ouvertes = stripe.Invoice.list(subscription=sub_id, status="open", limit=5).get("data", [])
        except stripe.StripeError as exc:
            logger.warning("Factures ouvertes illisibles pour %s : %s", sub_id, exc)
            ouvertes = []
        for inv in ouvertes:
            try:
                stripe.Invoice.pay(inv["id"], payment_method=pm)
                logger.info("Facture %s réglée avec la nouvelle carte.", inv["id"])
            except stripe.StripeError as exc:
                logger.warning("Facture %s refusée sur la nouvelle carte : %s", inv["id"], exc)

    logger.info("Carte mise à jour pour user %s (%s).", meta.get("user_id"), meta.get("subscription_ids"))


def _creer_abonnement_adjuris(session: dict, devis: list, meta: dict) -> str:
    """
    Crée l'abonnement Stripe d'un paiement Prép'AdJuris (Checkout en mode
    payment ou setup) sur la carte enregistrée, et renvoie son id.

    Même abonnement que celui que Checkout créait en mode "subscription" :
    un item recurring par matière, premier prélèvement à la fin du premier
    mois facturé (billing_cycle_anchor), aucun prorata d'ici là. L'échéancier
    mois par mois est posé ensuite par pousser_echeancier_stripe.

    La clé d'idempotence (id de la session) garantit qu'une relivraison du
    webhook ne crée pas un second abonnement.
    """
    customer = session.get("customer")
    if not customer:
        raise ValueError("Checkout Prép'AdJuris sans client Stripe.")
    pm = _moyen_de_paiement_checkout(session)
    if not pm:
        raise ValueError("Checkout Prép'AdJuris sans carte enregistrée.")

    # Carte par défaut du client (neuf, propre à ce paiement) : c'est elle
    # que Stripe utilise pour les factures de l'échéancier.
    stripe.Customer.modify(customer, invoice_settings={"default_payment_method": pm})

    # Premier prélèvement : fin du premier mois facturé. Le lien expire avant
    # cette date ; si le webhook arrive malgré tout après (relivraison
    # tardive), on démarre au mois suivant plutôt que d'échouer : le mois
    # manqué n'est pas prélevé, et c'est journalisé.
    limite = utcnow() + timedelta(minutes=10)
    mois_possibles = [
        m for m in sorted(set().union(*(e.mois for e in devis)))
        if date_prelevement(parse_mois(m)) > limite
    ]
    if not mois_possibles:
        raise ValueError("Plus aucun prélèvement à venir pour ce paiement.")
    premier_mois = mois_possibles[0]
    if premier_mois != devis[0].depuis:
        logger.error(
            "Adjuris : session %s traitée après le prélèvement de %s — ce mois ne sera pas prélevé.",
            session.get("id"), devis[0].depuis,
        )
    ancre = int(date_prelevement(parse_mois(premier_mois)).timestamp())
    params = {
        "customer": customer,
        "items": [
            {
                "price": PREPA_PRICES[e.matiere_key]["recurring"],
                "quantity": max(1, e.mois.get(premier_mois, 0)),
            }
            for e in devis
        ],
        "default_payment_method": pm,
        "proration_behavior": "none",
        "metadata": {
            "matiere_keys": meta.get("matiere_keys", ""),
            "inscrit_le": meta.get("inscrit_le", ""),
        },
    }
    cle = f"adjuris-abonnement-{session.get('id')}"
    try:
        sub = stripe.Subscription.create(
            **params, billing_cycle_anchor=ancre, idempotency_key=cle
        )
    except stripe.InvalidRequestError as e:
        # Repli : un essai jusqu'à la même date donne le même résultat (rien
        # de prélevé avant la fin du mois).
        logger.error("Adjuris : ancrage refusé par Stripe (%s), repli sur trial_end.", e)
        sub = stripe.Subscription.create(
            **params, trial_end=ancre, idempotency_key=cle + "-essai"
        )
    return sub["id"]


def _engagement_checkout(meta: dict) -> int | None:
    """Engagement annoncé sur la page de paiement (metadata posée par
    prepa_adjuris.py). Absent : lien créé avant l'engagement, aucun."""
    try:
        mois = int(meta.get("engagement_mois") or 0)
    except (TypeError, ValueError):
        return None
    return mois if mois > 0 else None


def _champ_checkout(session: dict, cle: str) -> str:
    for champ in session.get("custom_fields") or []:
        if champ.get("key") == cle:
            return ((champ.get("text") or {}).get("value") or "").strip()
    return ""


def _enregistrer_identite_adjuris(db: Session, session: dict, email: str, matiere_keys: list[str]) -> None:
    """
    Prénom, nom et téléphone saisis sur la page Stripe → fiche d'inscription
    (celle qu'affiche la console). Crée la fiche si l'élève n'est pas passé
    par le formulaire du site (lien manuel, espace connecté). Ne remplace
    jamais une valeur connue par du vide.
    """
    if not email:
        return
    prenom = _champ_checkout(session, "prenom")[:80]
    nom = _champ_checkout(session, "nom")[:80]
    telephone = ((session.get("customer_details") or {}).get("phone") or "").strip()[:30]
    fiche = db.execute(
        select(PrepaAdjurisInscription).where(PrepaAdjurisInscription.email == email)
    ).scalar_one_or_none()
    if fiche is None:
        fiche = PrepaAdjurisInscription(
            prenom=prenom, nom=nom, email=email,
            niveau=matiere_niveau(matiere_keys[0]), matieres=list(matiere_keys),
        )
        db.add(fiche)
    else:
        fiche.prenom = prenom or fiche.prenom
        fiche.nom = nom or fiche.nom
        fiche.matieres = list(dict.fromkeys(list(fiche.matieres or []) + list(matiere_keys)))
    if telephone:
        fiche.telephone = telephone
    db.commit()


def _handle_prepa_adjuris_checkout(db: Session, session: dict, matiere_keys: list[str]) -> None:
    """
    Traite un checkout.session.completed Prép'AdJuris : enregistre une ligne par
    matière avec son échéancier, crée l'échéancier Stripe (une phase par mois
    facturé), attribue le grade, puis ouvre l'accès Discord.

    Le devis vient de la metadata de la Checkout Session (figé au moment où
    l'élève a vu les montants). À défaut (session créée avant cette version),
    il est recalculé depuis la date de création de la session.

    Un Checkout Session ne crée qu'UN abonnement : si plusieurs matières ont été
    payées, toutes les lignes partagent le même stripe_subscription_id, et
    l'abonnement porte un item recurring par matière, chacun avec ses quantités.

    Le paiement peut venir d'un email sans compte NAVIRE : dans ce cas les
    lignes sont créées sans user_id et rattachées à l'inscription (auth.py).
    """
    matiere_keys = [k for k in matiere_keys if k in PREPA_PRICES]
    if not matiere_keys:
        return

    meta = session.get("metadata") or {}
    sub_id = session.get("subscription")
    customer_id = session.get("customer")
    if not sub_id and session.get("mode") not in ("payment", "setup"):
        return

    # Idempotence : Stripe relivre le même event en cas de timeout. Depuis le
    # paiement simple, chaque Checkout a son propre client Stripe.
    if sub_id:
        cle = PrepaAdjurisEnrollment.stripe_subscription_id == sub_id
    elif customer_id:
        cle = PrepaAdjurisEnrollment.stripe_customer_id == customer_id
    else:
        cle = None
    if cle is not None and db.execute(select(PrepaAdjurisEnrollment).where(cle)).first():
        return
    email = (
        meta.get("email")
        or (session.get("customer_details") or {}).get("email")
        or session.get("customer_email")
        or ""
    ).strip().lower()

    user = None
    user_id_raw = session.get("client_reference_id")
    if user_id_raw:
        user = db.execute(select(User).where(User.id == int(user_id_raw))).scalar_one_or_none()
    if not user and email:
        user = db.execute(select(User).where(User.email == email)).scalar_one_or_none()

    if not user and not email:
        logger.error("Adjuris : paiement %s sans email ni compte — impossible à rattacher.", sub_id)
        return

    # ── Devis ─────────────────────────────────────────────────
    try:
        inscrit_le = datetime.fromisoformat(meta["inscrit_le"])
    except (KeyError, ValueError):
        inscrit_le = datetime.fromtimestamp(session.get("created") or utcnow().timestamp(), timezone.utc)
    devis = devis_depuis_metadata(meta.get("echeancier", ""), inscrit_le)
    if not devis:
        devis = facturation_adjuris.calculer_devis(db, matiere_keys, inscrit_le, facturable_apres=utcnow())
    else:
        # Agenda modifié entre l'ouverture du lien et le paiement (cours
        # déplacé, annulé…) : on facture l'agenda réel, comme pour un élève
        # déjà inscrit. Les mois couverts restent ceux du devis.
        devis = [recalculer(e, facturation_adjuris.dates_seances(db, e.matiere_key)) for e in devis]
    par_matiere = {e.matiere_key: e for e in devis}

    # ── Abonnement (paiement simple : créé ici, sur la carte enregistrée) ──
    # En cas d'échec, l'exception remonte : le webhook répond 500 et Stripe
    # relivre l'event. Rien n'a encore été écrit en base, et la clé
    # d'idempotence empêche un second abonnement.
    if not sub_id:
        devis_abonnement = [par_matiere[k] for k in matiere_keys if k in par_matiere and par_matiere[k].mois]
        if not devis_abonnement:
            logger.error("Adjuris : paiement %s sans mois à facturer — abonnement non créé.", session.get("id"))
            return
        sub_id = _creer_abonnement_adjuris(session, devis_abonnement, meta)

    # Inscription partie d'une fiche professeur : groupe et professeur retenus
    # au checkout (app/services/prof_profils.py).
    prof_id, groupes_prof = prof_profils.lire_metadata_prof(meta)
    for key in matiere_keys:
        ech = par_matiere.get(key)
        db.add(PrepaAdjurisEnrollment(
            classe_id=groupes_prof.get(key),
            professeur_ref_id=prof_id if key in groupes_prof else None,
            user_id=user.id if user else None,
            email=email or (user.email if user else None),
            matiere_key=key,
            stripe_subscription_id=sub_id,
            stripe_customer_id=session.get("customer"),
            status="active",
            source="stripe",
            inscrit_le=inscrit_le,
            echeancier=ech.to_dict() if ech else None,
            echeancier_statut="erreur",  # passe à "ok" une fois l'échéancier Stripe créé
            engagement_mois=_engagement_checkout(meta),
        ))
    db.commit()

    # ── Identité (prénom, nom, téléphone saisis sur la page Stripe) ──
    # Jamais bloquant : le paiement est déjà enregistré.
    try:
        _enregistrer_identite_adjuris(db, session, email or (user.email if user else ""), matiere_keys)
    except Exception as e:  # noqa: BLE001
        db.rollback()
        logger.error("Adjuris : identité non enregistrée pour %s : %s", sub_id, e)

    # ── Échéancier Stripe : une phase par mois facturé ────────
    # En cas d'échec, le statut reste "erreur" : la console l'affiche et le
    # job horaire réessaie (facturation_adjuris.job_facturation_adjuris).
    # Toute exception est absorbée : faire échouer le webhook ferait relivrer
    # l'event, qui serait alors ignoré (idempotence) sans grade ni Discord.
    try:
        facturation_adjuris.pousser_echeancier_stripe(db, sub_id)
    except Exception as e:  # noqa: BLE001
        db.rollback()
        logger.error("Adjuris : échec création de l'échéancier Stripe pour %s : %s", sub_id, e)

    # ── Grade NAVIRE : conservé tant que l'abonnement est actif ──
    if user:
        facturation_adjuris.attribuer_grade(user, matiere_keys, devis)
        db.commit()

    # ── Accès Discord ──────────────────────────────────────────
    if user:
        send_adjuris_discord_invite(db, user, matiere_keys)
    else:
        # Pas encore de compte NAVIRE : on invite à le créer, l'accès Discord
        # sera ouvert au moment de l'inscription (auth.py).
        subject, html = mail_pending_subscription(email, "prepa-adjuris", FRONTEND_URL)
        send_mail(email, subject, html)

    # ── Programme ambassadeur : commission si le payeur est un filleul ──
    _commission_ambassadeur(db, session, user, email or (user.email if user else ""), matiere_keys)

    # ── Parrainage étudiant : récompense (crédit Stripe) du parrain ──
    _recompense_parrainage(db, session, user, email or (user.email if user else ""), matiere_keys)


def _recompense_parrainage(db: Session, session: dict, user: User | None, email: str, matiere_keys: list[str]) -> None:
    """Crée la récompense du parrain (créditée sur son solde Stripe par le
    job horaire, après le délai de rétractation) et le prévient. Jamais
    bloquant, comme la commission ambassadeur."""
    from app.services import parrainage
    try:
        deja = db.execute(
            select(parrainage.ParrainageRecompense.id).where(
                parrainage.ParrainageRecompense.stripe_checkout_session_id == session.get("id")
            )
        ).first()
        if deja:
            return  # event relivré
        recompense = parrainage.record_reward(db, session, user, email, matiere_keys)
    except Exception:  # noqa: BLE001
        db.rollback()
        logger.exception("Parrainage : récompense non enregistrée pour %s", session.get("id"))
        return
    if recompense is None:
        return
    eur = lambda c: f"{c / 100:.2f} €".replace(".", ",")  # noqa: E731
    p = db.get(parrainage.Parrain, recompense.parrain_id)

    # Réduction de l'ami : créditée tout de suite sur son solde Stripe (le
    # job horaire réessaie en cas d'échec).
    try:
        red = parrainage.record_filleul_reduction(db, session, recompense)
        if red is not None and parrainage.crediter_filleul(db, red) and email:
            send_mail(email, *mail_parrainage_filleul(
                user.username if user else "", p.display_name if p else "ton parrain", eur(red.amount_cents)
            ))
    except Exception:  # noqa: BLE001
        db.rollback()
        logger.exception("Parrainage : réduction du filleul non créditée (%s)", session.get("id"))

    try:
        destinataire = db.get(User, p.user_id) if p else None
        if destinataire:
            filleul = user.username if user else "Ton ami"
            send_mail(destinataire.email, *mail_parrainage_recompense(
                p.display_name, filleul, eur(recompense.amount_cents), parrainage.DELAI_CREDIT_JOURS
            ))
    except Exception:  # noqa: BLE001
        logger.exception("Parrainage : email de récompense non envoyé")


def _commission_ambassadeur(db: Session, session: dict, user: User | None, email: str, matiere_keys: list[str]) -> None:
    """Crée la commission de l'ambassadeur et le prévient. Jamais bloquant :
    l'inscription est déjà enregistrée, un échec ici ne doit pas faire
    relivrer l'event (la commission se rattrape depuis la console)."""
    from app.services import ambassadors as parrainage
    try:
        deja = db.execute(
            select(parrainage.AmbassadorCommission.id).where(
                parrainage.AmbassadorCommission.stripe_checkout_session_id == session.get("id")
            )
        ).first()
        if deja:
            return  # event relivré : commission et email déjà faits
        commission = parrainage.record_commission(db, session, user, email, matiere_keys)
    except Exception:  # noqa: BLE001
        db.rollback()
        logger.exception("Ambassadeur : commission non enregistrée pour %s", session.get("id"))
        return
    if commission is None:
        return
    try:
        amb = db.get(parrainage.Ambassador, commission.ambassador_id)
        destinataire = db.get(User, amb.user_id) if amb else None
        if destinataire:
            filleul = user.username if user else "Un nouvel étudiant"
            montant = f"{commission.amount_cents / 100:.2f} €".replace(".", ",")
            send_mail(destinataire.email, *mail_ambassador_commission(amb.prenom, filleul, montant))
    except Exception:  # noqa: BLE001
        logger.exception("Ambassadeur : email de commission non envoyé")


# ============================================================
# Webhook Stripe
# ============================================================

@router.post("/webhook")
async def stripe_webhook(request: Request, db: Session = Depends(get_db)):
    """
    Reçoit et traite les events Stripe.

    Events gérés :
      checkout.session.completed      → activer le plan après paiement
                                        (ou poser la nouvelle carte, si la
                                        session vient de /payment-method)
      invoice.payment_succeeded       → renouvellement → prolonger la période
                                        (Prép'AdJuris : régularise un impayé)
      invoice.payment_failed          → passer en past_due
                                        (Prép'AdJuris : 7 jours de grâce)
      customer.subscription.deleted   → résiliation effective → downgrade free
      customer.subscription.updated   → mise à jour dates/statut
    """
    _stripe()  # force la clé NAVIRE

    payload = await request.body()
    sig_header = request.headers.get("stripe-signature", "")

    try:
        event = stripe.Webhook.construct_event(payload, sig_header, STRIPE_WEBHOOK_SECRET)
    except stripe.errors.SignatureVerificationError:
        raise HTTPException(400, detail="Signature Stripe invalide.")
    except Exception:
        raise HTTPException(400, detail="Payload webhook invalide.")

    event_type = event["type"]
    data = event["data"]["object"]

    # ── checkout.session.completed ─────────────────────────
    if event_type == "checkout.session.completed":
        meta = data.get("metadata") or {}

        # Changement de carte depuis le profil (mode setup, aucun paiement).
        if meta.get("navire_action") == "payment_method":
            _appliquer_nouvelle_carte(data)
            return {"ok": True}

        # Branche Prép'AdJuris — metadata dédiée, pas de "plan". Traitée à part
        # et en premier pour ne pas retomber dans la logique membre/membre+/prepa
        # ci-dessous (qui exige metadata["plan"]).
        # matiere_keys = formulaire public (N matières) ; matiere_key = ancien
        # checkout authentifié à une seule matière, conservé par compatibilité.
        matiere_keys_raw = meta.get("matiere_keys") or meta.get("matiere_key") or ""
        if matiere_keys_raw:
            keys = [k.strip() for k in matiere_keys_raw.split(",") if k.strip()]
            _handle_prepa_adjuris_checkout(db, data, keys)
            return {"ok": True}

        user_id = int(meta.get("user_id", 0))
        plan = meta.get("plan", "")
        billing_cycle = meta.get("billing_cycle", "")
        promo_code_str = meta.get("promo_code", "")
        stripe_sub_id = data.get("subscription")
        customer_email = data.get("customer_details", {}).get("email") or data.get("customer_email", "")

        if not plan:
            return {"ok": True}

        # ── Branche PREPASSERELLE (paiement unique) ─────────
        if plan == "prepa":
            prepa_annee = meta.get("prepa_annee", "")
            if not prepa_annee or not user_id:
                return {"ok": True}

            user = db.execute(select(User).where(User.id == user_id)).scalar_one_or_none()
            if not user:
                return {"ok": True}

            from datetime import date
            # Accès jusqu'au 31 août de l'année en cours (lancement été 2026).
            today = date.today()
            expiry = datetime(today.year, 8, 31, 23, 59, 59, tzinfo=timezone.utc)

            user.plan = "prepa"
            user.prepa_annee = prepa_annee
            user.prepa_expires_at = expiry
            db.commit()
            print(f"✅ PREPASSERELLE activé : user {user_id}, année {prepa_annee}, expire {expiry.date()}")
            send_discord_link_invite(db, user, context_label="PREPASSERELLE")
            return {"ok": True}

        # Récupérer les dates de période depuis Stripe. La fin de période est
        # ce qui garantit le grade jusqu'au bout du mois payé : sans elle,
        # ni /me ni le job horaire ne sauraient quand le retirer.
        period_start = period_end = None
        if stripe_sub_id:
            try:
                stripe_sub = stripe.Subscription.retrieve(stripe_sub_id)
                period_start, period_end = _stripe_period(stripe_sub)
            except Exception as exc:
                logger.warning("Période Stripe illisible pour %s : %s", stripe_sub_id, exc)

        user = db.execute(select(User).where(User.id == user_id)).scalar_one_or_none() if user_id else None

        # ── Cas : email inconnu (pas de compte NAVIRE) ──────
        if not user and customer_email:
            pending = db.execute(
                select(PendingSubscription).where(PendingSubscription.email == customer_email.lower())
            ).scalar_one_or_none()

            if pending:
                pending.plan = plan
                pending.billing_cycle = billing_cycle
                pending.stripe_subscription_id = stripe_sub_id
                pending.stripe_customer_id = data.get("customer") or pending.stripe_customer_id
                pending.current_period_start = period_start
                pending.current_period_end = period_end
            else:
                pending = PendingSubscription(
                    email=customer_email.lower(),
                    plan=plan,
                    billing_cycle=billing_cycle,
                    stripe_subscription_id=stripe_sub_id,
                    stripe_customer_id=data.get("customer"),
                    current_period_start=period_start,
                    current_period_end=period_end,
                )
                db.add(pending)

            db.flush()

            subject, html = mail_pending_subscription(customer_email, plan, FRONTEND_URL)
            mail_ok = send_mail(customer_email, subject, html)
            pending.mail_sent = mail_ok
            db.commit()

            return {"ok": True}

        if not user:
            return {"ok": True}

        sub = get_or_create_subscription(db, user)

        sub.plan = plan
        sub.billing_cycle = billing_cycle
        sub.status = "active"
        sub.stripe_subscription_id = stripe_sub_id
        sub.stripe_customer_id = data.get("customer") or sub.stripe_customer_id
        sub.current_period_start = period_start
        sub.current_period_end = period_end
        sub.cancelled_at = None
        db.commit()
        _sync_user_plan(db, user, plan)

        # Code de liaison Discord envoyé avec la confirmation d'achat, pour que
        # l'élève n'ait pas à repasser par son profil. Sans effet si déjà lié.
        send_discord_link_invite(
            db, user, context_label="NAVIRE AI+" if plan == "membre+" else "NAVIRE AI"
        )

        if promo_code_str:
            try:
                promo = db.execute(
                    select(PromoCode).where(PromoCode.code == promo_code_str.upper())
                ).scalar_one_or_none()
                if promo:
                    already = db.execute(
                        select(PromoRedemption).where(
                            PromoRedemption.user_id == user_id,
                            PromoRedemption.promo_code_id == promo.id,
                        )
                    ).scalar_one_or_none()
                    if not already:
                        _apply_promo(db, user, promo)
            except Exception:
                pass

    # ── invoice.payment_succeeded ──────────────────────────
    elif event_type == "invoice.payment_succeeded":
        stripe_sub_id = data.get("subscription")
        if stripe_sub_id:
            # Prép'AdJuris : un impayé réglé rend l'accès (grade et rôles).
            facturation_adjuris.regulariser(db, stripe_sub_id)

            sub = db.execute(
                select(Subscription).where(Subscription.stripe_subscription_id == stripe_sub_id)
            ).scalar_one_or_none()

            if sub:
                try:
                    stripe_sub = stripe.Subscription.retrieve(stripe_sub_id)
                    period_start, period_end = _stripe_period(stripe_sub)
                    if period_start:
                        sub.current_period_start = period_start
                    if period_end:
                        sub.current_period_end = period_end
                    # Une reconduction ne réactive pas un abonnement résilié :
                    # cancel_at_period_end reste vrai jusqu'à la dernière
                    # facture, et repasser en "active" ici rallumerait un
                    # renouvellement que l'élève a justement arrêté.
                    if not stripe_sub.get("cancel_at_period_end"):
                        sub.status = "active"
                    db.commit()
                    user = db.execute(select(User).where(User.id == sub.user_id)).scalar_one_or_none()
                    if user:
                        _sync_user_plan(db, user, sub.plan)
                except Exception as exc:
                    logger.warning("Renouvellement non enregistré pour %s : %s", stripe_sub_id, exc)

    # ── invoice.payment_failed ─────────────────────────────
    elif event_type == "invoice.payment_failed":
        stripe_sub_id = data.get("subscription")
        if stripe_sub_id:
            sub = db.execute(
                select(Subscription).where(Subscription.stripe_subscription_id == stripe_sub_id)
            ).scalar_one_or_none()
            if sub:
                sub.status = "past_due"
                db.commit()

            # Prép'AdJuris : accès conservé 7 jours, retiré ensuite par le
            # job horaire si rien n'est réglé (facturation_adjuris).
            facturation_adjuris.marquer_impaye(db, stripe_sub_id, data)

    # ── customer.subscription.deleted ─────────────────────
    elif event_type == "customer.subscription.deleted":
        stripe_sub_id = data.get("id")
        sub = db.execute(
            select(Subscription).where(Subscription.stripe_subscription_id == stripe_sub_id)
        ).scalar_one_or_none()

        if sub:
            user = db.execute(select(User).where(User.id == sub.user_id)).scalar_one_or_none()
            if user:
                _downgrade_to_free(db, user, sub, status="expired")

        facturation_adjuris.terminer_abonnement(db, stripe_sub_id)

    # ── customer.subscription.updated ─────────────────────
    elif event_type == "customer.subscription.updated":
        stripe_sub_id = data.get("id")
        stripe_status = data.get("status")

        sub = db.execute(
            select(Subscription).where(Subscription.stripe_subscription_id == stripe_sub_id)
        ).scalar_one_or_none()

        if sub:
            period_start, period_end = _stripe_period(data)
            if period_start:
                sub.current_period_start = period_start
            if period_end:
                sub.current_period_end = period_end

            cancel_at_period_end = data.get("cancel_at_period_end", False)

            if cancel_at_period_end:
                # L'user a demandé une résiliation → accès maintenu jusqu'à current_period_end
                sub.status = "cancelled"
                if not sub.cancelled_at:
                    sub.cancelled_at = utcnow()
            elif stripe_status == "active":
                sub.status = "active"
                sub.cancelled_at = None  # réactivation éventuelle
            elif stripe_status in ("past_due", "unpaid"):
                sub.status = "past_due"

            # Changement de formule fait depuis le Customer Portal (Membre →
            # Membre+, mensuel → annuel) : l'event ne porte aucune metadata
            # à jour, seul le Price dit la vérité. Sans cette relecture, l'élève
            # payait Membre+ en gardant les limites de Membre.
            items = ((data.get("items") or {}).get("data") or [])
            price_id = (items[0].get("price") or {}).get("id") if items else None
            mapping = plan_from_price_id(price_id) if price_id else None
            if mapping and stripe_status in ("active", "trialing", "past_due"):
                new_plan, new_cycle = mapping
                if new_plan != sub.plan or new_cycle != sub.billing_cycle:
                    logger.info(
                        "Changement de formule pour user %s : %s/%s → %s/%s",
                        sub.user_id, sub.plan, sub.billing_cycle, new_plan, new_cycle,
                    )
                    sub.plan = new_plan
                    sub.billing_cycle = new_cycle
                    user = db.execute(
                        select(User).where(User.id == sub.user_id)
                    ).scalar_one_or_none()
                    if user:
                        _sync_user_plan(db, user, new_plan)

            db.commit()

    # ── charge.refunded / charge.dispute.created ──────────
    # Programme ambassadeur et parrainage : un paiement remboursé ou contesté
    # annule la commission (ou la récompense) tant qu'elle n'est pas versée
    # (ou créditée).
    elif event_type in ("charge.refunded", "charge.dispute.created"):
        from app.services.ambassadors import cancel_for_refund
        motif = "Paiement remboursé" if event_type == "charge.refunded" else "Paiement contesté"
        try:
            cancel_for_refund(db, data.get("payment_intent"), motif)
        except Exception:  # noqa: BLE001
            db.rollback()
            logger.exception("Ambassadeur : annulation de commission impossible (%s)", data.get("id"))
        from app.services import parrainage
        try:
            parrainage.cancel_for_refund(db, data.get("payment_intent"), motif)
        except Exception:  # noqa: BLE001
            db.rollback()
            logger.exception("Parrainage : annulation de récompense impossible (%s)", data.get("id"))

    return {"ok": True}


# ============================================================
# Routes admin — abonnements
# ============================================================

@router.get("/admin/prices")
def admin_list_prices(
    provision: bool = False,
    admin: User = Depends(require_admin),
):
    """
    Prices Stripe utilisés par l'embed d'offres, plan par plan.

    Par défaut, lecture seule : on regarde ce que la prod résoudrait, sans rien
    créer. `?provision=true` force la création des Prices manquants au tarif du
    catalogue (même chose que ferait le premier checkout d'un élève) — pratique
    pour récupérer les price_id et les épingler ensuite en variables
    d'environnement sur Render.
    """
    _stripe()  # force la clé NAVIRE
    return {
        "stripe_key_configured": bool(STRIPE_SECRET_KEY),
        "provisioned": provision,
        "items": catalog_overview(allow_create=provision),
    }


@router.get("/admin/list")
def admin_list_subscriptions(
    plan: str | None = None,
    status: str | None = None,
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    limit = max(1, min(200, int(limit)))
    offset = max(0, int(offset))

    stmt = (
        select(Subscription, User.email, User.username)
        .join(User, Subscription.user_id == User.id)
        .order_by(desc(Subscription.updated_at))
        .limit(limit)
        .offset(offset)
    )
    if plan:
        stmt = stmt.where(Subscription.plan == plan)
    if status:
        stmt = stmt.where(Subscription.status == status)

    rows = db.execute(stmt).all()

    return {
        "items": [
            {
                "user_id": sub.user_id,
                "email": email,
                "username": username,
                "plan": sub.plan,
                "billing_cycle": sub.billing_cycle,
                "status": sub.status,
                "current_period_end": sub.current_period_end,
                "cancelled_at": sub.cancelled_at,
                "stripe_subscription_id": sub.stripe_subscription_id,
                "created_at": sub.created_at,
            }
            for sub, email, username in rows
        ],
        "limit": limit,
        "offset": offset,
    }


@router.post("/admin/set-plan/{user_id}")
def admin_set_plan(
    user_id: int,
    payload: SetPlanIn,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Forcer un plan sur un user (tests, offres commerciales, corrections)."""
    target = db.execute(select(User).where(User.id == user_id)).scalar_one_or_none()
    if not target:
        raise HTTPException(404, detail="Utilisateur introuvable.")

    sub = get_or_create_subscription(db, target)
    sub.plan = payload.plan
    sub.billing_cycle = payload.billing_cycle
    sub.status = "active"
    sub.cancelled_at = None if payload.plan != "free" else sub.cancelled_at
    db.commit()
    _sync_user_plan(db, target, payload.plan)

    return {
        "ok": True,
        "user_id": user_id,
        "plan": payload.plan,
        "billing_cycle": payload.billing_cycle,
        "set_by_admin": admin.id,
    }


# ============================================================
# Routes admin — codes promo
# ============================================================

@router.get("/admin/promo")
def admin_list_promos(
    active_only: bool = False,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    stmt = select(PromoCode).order_by(desc(PromoCode.created_at))
    if active_only:
        stmt = stmt.where(PromoCode.is_active == True)

    promos = db.execute(stmt).scalars().all()
    return {
        "items": [
            {
                "id": p.id,
                "code": p.code,
                "discount_type": p.discount_type,
                "discount_value": p.discount_value,
                "applies_to": p.applies_to,
                "max_uses": p.max_uses,
                "uses_count": p.uses_count,
                "expires_at": p.expires_at,
                "is_active": p.is_active,
                "stripe_coupon_id": p.stripe_coupon_id,
                "created_at": p.created_at,
            }
            for p in promos
        ]
    }


@router.post("/admin/promo")
def admin_create_promo(
    payload: PromoCreateIn,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    _stripe()  # force la clé NAVIRE

    existing = db.execute(
        select(PromoCode).where(PromoCode.code == payload.code.upper())
    ).scalar_one_or_none()

    if existing:
        raise HTTPException(400, detail={
            "code": "PROMO_CODE_EXISTS",
            "message": f"Le code '{payload.code.upper()}' existe déjà.",
        })

    stripe_coupon_id = None
    if STRIPE_SECRET_KEY:
        try:
            coupon_params: dict = {
                "id": payload.code.upper(),
                "currency": "eur",
                "duration": "once",
            }
            if payload.discount_type == "percent":
                coupon_params["percent_off"] = payload.discount_value
            else:
                coupon_params["amount_off"] = int(payload.discount_value * 100)

            if payload.max_uses:
                coupon_params["max_redemptions"] = payload.max_uses
            if payload.expires_at:
                coupon_params["redeem_by"] = int(payload.expires_at.timestamp())

            coupon = stripe.Coupon.create(**coupon_params)
            stripe_coupon_id = coupon.id
        except stripe.StripeError:
            pass

    promo = PromoCode(
        code=payload.code.upper(),
        discount_type=payload.discount_type,
        discount_value=payload.discount_value,
        applies_to=payload.applies_to,
        max_uses=payload.max_uses,
        expires_at=payload.expires_at,
        is_active=True,
        created_by=admin.id,
        stripe_coupon_id=stripe_coupon_id,
    )
    db.add(promo)
    db.commit()
    db.refresh(promo)

    return {
        "ok": True,
        "id": promo.id,
        "code": promo.code,
        "discount_type": promo.discount_type,
        "discount_value": promo.discount_value,
        "applies_to": promo.applies_to,
        "max_uses": promo.max_uses,
        "expires_at": promo.expires_at,
        "stripe_coupon_id": stripe_coupon_id,
    }


@router.patch("/admin/promo/{promo_id}")
def admin_update_promo(
    promo_id: int,
    payload: PromoUpdateIn,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    promo = db.execute(
        select(PromoCode).where(PromoCode.id == promo_id)
    ).scalar_one_or_none()
    if not promo:
        raise HTTPException(404, detail="Code promo introuvable.")

    if payload.is_active is not None:
        promo.is_active = payload.is_active
    if payload.max_uses is not None:
        promo.max_uses = payload.max_uses
    if payload.expires_at is not None:
        promo.expires_at = payload.expires_at
    if payload.discount_value is not None:
        promo.discount_value = payload.discount_value

    db.commit()
    return {"ok": True, "id": promo.id, "code": promo.code}


# ============================================================
# Job APScheduler — vérification périodique des abonnements
# ============================================================

def check_expired_subscriptions(db_factory) -> None:
    """
    Job horaire : repasse en free les abonnements dont current_period_end
    est dépassé et dont le statut Stripe est expiré/annulé.
    Gère aussi l'expiration des accès PREPASSERELLE (prepa_expires_at).
    """
    import logging
    logger = logging.getLogger(__name__)

    _stripe()  # force la clé NAVIRE

    db: Session = db_factory()
    try:
        now = datetime.now(timezone.utc)

        # ── Expiration PREPASSERELLE ───────────────────────
        expired_prepa = db.execute(
            select(User).where(
                User.plan == "prepa",
                User.prepa_expires_at < now,
            )
        ).scalars().all()

        for user in expired_prepa:
            user.plan = "free"
            db.commit()
            logger.info("PREPASSERELLE expiré : user %s repassé en free", user.id)
            print(f"🎓 PREPASSERELLE expiré : user {user.id} → free")

        # ── Expiration abonnements Stripe ──────────────────
        # Deux cas balayés :
        #   - période terminée (le grade doit tomber) ;
        #   - période inconnue alors qu'un abonnement Stripe existe : la
        #     lecture avait échoué au moment du paiement, on la répare ici
        #     plutôt que de laisser un grade sans date de fin.
        # Un plan posé à la main par un admin (aucun stripe_subscription_id,
        # aucune période) reste intouché — il n'expire pas.
        expired_subs = db.execute(
            select(Subscription).where(
                Subscription.plan != "free",
                or_(
                    Subscription.current_period_end < now,
                    and_(
                        Subscription.current_period_end.is_(None),
                        Subscription.stripe_subscription_id.is_not(None),
                    ),
                ),
            )
        ).scalars().all()

        for sub in expired_subs:
            if sub.stripe_subscription_id:
                try:
                    stripe_sub = stripe.Subscription.retrieve(sub.stripe_subscription_id)
                    stripe_status = stripe_sub.get("status", "")

                    if stripe_status in ("active", "trialing"):
                        _, new_end = _stripe_period(stripe_sub)
                        if new_end:
                            sub.current_period_end = new_end
                        # Un abonnement résilié en fin de période reste "active"
                        # côté Stripe jusqu'au dernier jour : on ne réécrit pas
                        # son statut local, sinon la résiliation serait perdue.
                        if not stripe_sub.get("cancel_at_period_end"):
                            sub.status = "active"
                        db.commit()
                        continue

                    if stripe_status in ("canceled", "unpaid", "incomplete_expired"):
                        user = db.execute(
                            select(User).where(User.id == sub.user_id)
                        ).scalar_one_or_none()
                        if user:
                            _downgrade_to_free(db, user, sub, status="expired")
                            logger.info("Downgraded user %s to free (stripe: %s)", user.id, stripe_status)

                except stripe.StripeError as e:
                    logger.warning("Stripe retrieve failed for sub %s: %s", sub.stripe_subscription_id, e)

            elif sub.current_period_end is not None:
                # Aucun abonnement Stripe rattaché et période dépassée :
                # rien à interroger, le grade tombe.
                user = db.execute(
                    select(User).where(User.id == sub.user_id)
                ).scalar_one_or_none()
                if user:
                    _downgrade_to_free(db, user, sub, status="expired")

        cutoff = now - timedelta(days=30)
        old_pending = db.execute(
            select(PendingSubscription).where(PendingSubscription.created_at < cutoff)
        ).scalars().all()
        for p in old_pending:
            db.delete(p)
        if old_pending:
            db.commit()
            logger.info("Purged %d expired PendingSubscriptions", len(old_pending))

    except Exception as exc:
        logger.error("check_expired_subscriptions error: %s", exc)
        db.rollback()
    finally:
        db.close()


@router.delete("/admin/promo/{promo_id}")
def admin_delete_promo(
    promo_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    _stripe()  # force la clé NAVIRE

    promo = db.execute(
        select(PromoCode).where(PromoCode.id == promo_id)
    ).scalar_one_or_none()
    if not promo:
        raise HTTPException(404, detail="Code promo introuvable.")

    if promo.stripe_coupon_id and STRIPE_SECRET_KEY:
        try:
            stripe.Coupon.delete(promo.stripe_coupon_id)
        except stripe.StripeError:
            pass

    db.delete(promo)
    db.commit()
    return {"ok": True, "deleted_code": promo.code}