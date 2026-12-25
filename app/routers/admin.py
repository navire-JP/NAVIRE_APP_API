import hmac
import os
from datetime import datetime, timezone

from fastapi import APIRouter, Header, HTTPException, Depends
from sqlalchemy.orm import Session
from sqlalchemy import select, desc

from app.db.database import get_db
from app.db import models
from app.routers.auth import get_current_user_optional

router = APIRouter(prefix="/admin", tags=["admin"])


def _secret_ok(received: str | None, env_name: str) -> bool:
    """
    Compare un secret reçu à une variable d'environnement, en temps constant.
    Variable absente ou vide : toujours refusé. Aucune valeur par défaut ici,
    le dépôt est public.
    """
    expected = os.getenv(env_name, "").strip()
    if not expected or not received:
        return False
    return hmac.compare_digest(received.strip().encode(), expected.encode())


def verify_admin_code(
    x_admin_code: str | None = Header(default=None),
    user: models.User | None = Depends(get_current_user_optional),
) -> None:
    """
    Garde des routes admin. Laisse passer :
    - un compte `is_admin` (Authorization: Bearer …) : c'est ce qu'envoie la console ;
    - à défaut, l'en-tête X-Admin-Code égal à la variable d'environnement
      ADMIN_CODE (scripts). Variable non définie : seul le jeton est accepté.
    """
    if user is not None and user.is_admin:
        return
    if _secret_ok(x_admin_code, "ADMIN_CODE"):
        return
    if user is not None:
        raise HTTPException(status_code=403, detail="Admin only")
    raise HTTPException(status_code=401, detail="Invalid admin code")


@router.post("/make-admin")
def make_admin(
    email: str,
    x_api_key: str | None = Header(default=None),
):
    """Amorçage du premier admin : en-tête X-Api-Key = variable API_KEY."""
    if not _secret_ok(x_api_key, "API_KEY"):
        raise HTTPException(status_code=401, detail="Unauthorized")

    from app.db.database import SessionLocal

    db = SessionLocal()
    try:
        u = db.query(models.User).filter(models.User.email == email).first()
        if not u:
            raise HTTPException(status_code=404, detail="User not found")
        u.is_admin = True
        db.commit()
        return {"ok": True, "email": email, "is_admin": True}
    finally:
        db.close()


@router.get("/users")
def get_all_users(
    db: Session = Depends(get_db),
    _: None = Depends(verify_admin_code),
):
    """
    Liste tous les utilisateurs avec leurs infos d'abonnement.
    Réservé aux admins (voir verify_admin_code).
    """
    users = (
        db.execute(
            select(models.User).order_by(desc(models.User.created_at))
        )
        .scalars()
        .all()
    )

    result = []
    for u in users:
        sub = (
            db.execute(
                select(models.Subscription).where(models.Subscription.user_id == u.id)
            )
            .scalar_one_or_none()
        )

        plan = u.plan or "free"
        is_manual = False
        sub_status = None

        if sub:
            sub_status = sub.status
            if plan != "free" and not sub.stripe_subscription_id:
                is_manual = True

        result.append({
            "id": u.id,
            "username": u.username,
            "email": u.email,
            "elo": u.elo or 0,
            "universite": getattr(u, "university", None) or getattr(u, "universite", None),
            "created_at": u.created_at.isoformat() if u.created_at else None,
            "subscription_tier": plan,
            "subscription_status": sub_status,
            "is_manual_subscription": is_manual,
        })

    return {
        "users": result,
        "total": len(result),
    }


@router.get("/users/{user_id}")
def get_user_detail(
    user_id: int,
    db: Session = Depends(get_db),
    _: None = Depends(verify_admin_code),
):
    """
    Fiche d'un utilisateur. La console appelait déjà cette route sans qu'elle
    existe : d'où les 404 sur /admin/users/{id} alors que /admin/users
    répondait 200, et le bloc « Prépa temporaire » qui restait à « … ».
    """
    u = db.execute(
        select(models.User).where(models.User.id == user_id)
    ).scalar_one_or_none()

    if not u:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable")

    return {
        "id": u.id,
        "username": u.username,
        "email": u.email,
        "university": getattr(u, "university", None),
        "study_level": getattr(u, "study_level", None),
        "elo": u.elo or 0,
        "plan": u.plan or "free",
        "is_admin": bool(u.is_admin),
        "created_at": u.created_at,
        "last_login_at": u.last_login_at,
        "email_verified": bool(u.email_verified),
        "oauth_provider": u.oauth_provider,
        "discord_id": u.discord_id,
        "discord_linked": bool(u.discord_id),
        "prepa_annee": getattr(u, "prepa_annee", None),
        "prepa_expires_at": getattr(u, "prepa_expires_at", None),
    }


@router.get("/users/{user_id}/plan")
def get_user_plan(
    user_id: int,
    db: Session = Depends(get_db),
    _: None = Depends(verify_admin_code),
):
    """
    État d'abonnement détaillé : ce que dit la base, et ce que dit Stripe.

    Les deux peuvent diverger (paiement échoué, annulation en fin de période,
    abonnement supprimé côté Stripe) ; les afficher côte à côte évite de
    corriger un plan à la main sur une base qui n'était pas la bonne source.
    L'appel Stripe ne fait jamais échouer la route : son erreur est rendue
    dans le bloc `stripe`.
    """
    u = db.execute(
        select(models.User).where(models.User.id == user_id)
    ).scalar_one_or_none()

    if not u:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable")

    sub = db.execute(
        select(models.Subscription).where(models.Subscription.user_id == u.id)
    ).scalar_one_or_none()

    plan = u.plan or "free"
    stripe_sub_id = getattr(sub, "stripe_subscription_id", None) if sub else None

    stripe_block = None
    if stripe_sub_id:
        try:
            import stripe as stripe_sdk
            from app.core.config import STRIPE_SECRET_KEY

            stripe_sdk.api_key = STRIPE_SECRET_KEY
            remote = stripe_sdk.Subscription.retrieve(stripe_sub_id)
            period_end = remote.get("current_period_end")
            stripe_block = {
                "status": remote.get("status"),
                "current_period_end": (
                    datetime.fromtimestamp(period_end, tz=timezone.utc).isoformat()
                    if period_end
                    else None
                ),
                "cancel_at_period_end": bool(remote.get("cancel_at_period_end")),
            }
        except Exception as exc:
            stripe_block = {"error": str(exc)[:200]}

    return {
        "plan": plan,
        "billing_cycle": getattr(sub, "billing_cycle", None) if sub else None,
        "status": getattr(sub, "status", None) if sub else "none",
        # Manuel = un plan payant sans abonnement Stripe derrière, donc posé
        # à la main depuis cette console.
        "is_manual": bool(plan != "free" and not stripe_sub_id),
        "current_period_end": getattr(sub, "current_period_end", None) if sub else None,
        "stripe_subscription_id": stripe_sub_id,
        "stripe_customer_id": getattr(sub, "stripe_customer_id", None) if sub else None,
        "stripe": stripe_block,
    }


@router.get("/users/{user_id}/stats")
def get_user_stats(
    user_id: int,
    tz_offset: int = 0,
    db: Session = Depends(get_db),
    _: None = Depends(verify_admin_code),
):
    """
    Stats complètes d'un utilisateur pour la console admin.
    Inclut streaks, performance, sessions, fichiers.
    """
    user = db.execute(
        select(models.User).where(models.User.id == user_id)
    ).scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable")

    # Import local pour éviter les imports circulaires
    from app.routers.stats import (
        _get_user_history,
        _compute_streaks,
        _compute_success_rate,
        _compute_session_counts,
        _compute_file_stats,
    )

    history = _get_user_history(db, user_id)

    # Fichiers actifs
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)
    files_rows = db.execute(
        select(models.File).where(
            models.File.user_id == user_id,
            (models.File.expires_at.is_(None)) | (models.File.expires_at > now),
        ).order_by(desc(models.File.created_at))
    ).scalars().all()

    files_list = [
        {
            "id": f.id,
            "filename_original": f.filename_original,
            "size_bytes": f.size_bytes,
            "created_at": f.created_at.isoformat() if f.created_at else None,
            "expires_at": f.expires_at.isoformat() if f.expires_at else None,
        }
        for f in files_rows
    ]

    return {
        **_compute_streaks(history, tz_offset),
        **_compute_success_rate(history),
        **_compute_session_counts(history),
        "qcm_files": _compute_file_stats(history),
        "files": files_list,
        "files_count": len(files_list),
    }


@router.delete("/users/{user_id}")
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    _: None = Depends(verify_admin_code),
):
    from sqlalchemy import delete as sql_delete
    from sqlalchemy import select as sql_select
    from app.db.models import QcmSession, QcmQuestion, PromoRedemption

    user = db.execute(
        select(models.User).where(models.User.id == user_id)
    ).scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable")

    # QcmQuestion référence QcmSession → supprimer d'abord les questions
    db.execute(
        sql_delete(QcmQuestion).where(
            QcmQuestion.session_id.in_(
                sql_select(QcmSession.id).where(QcmSession.user_id == user_id)
            )
        )
    )
    db.execute(sql_delete(QcmSession).where(QcmSession.user_id == user_id))
    db.execute(sql_delete(PromoRedemption).where(PromoRedemption.user_id == user_id))
    db.flush()

    # Tout le reste cascade automatiquement avec le user
    db.delete(user)
    db.commit()
    return {"ok": True, "deleted_id": user_id}


@router.post("/users/{user_id}/elo/add")
def elo_add(
    user_id: int,
    payload: dict,
    db: Session = Depends(get_db),
    _: None = Depends(verify_admin_code),
):
    user = db.execute(
        select(models.User).where(models.User.id == user_id)
    ).scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable")

    delta = payload.get("delta", 0)
    user.elo = (user.elo or 0) + delta
    db.commit()
    return {"ok": True, "new_elo": user.elo}


@router.post("/users/{user_id}/elo/set")
def elo_set(
    user_id: int,
    payload: dict,
    db: Session = Depends(get_db),
    _: None = Depends(verify_admin_code),
):
    user = db.execute(
        select(models.User).where(models.User.id == user_id)
    ).scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable")

    value = payload.get("value", 0)
    user.elo = value
    db.commit()
    return {"ok": True, "new_elo": user.elo}


@router.post("/set-subscription")
def set_manual_subscription(
    email: str,
    plan: str,
    db: Session = Depends(get_db),
    _: None = Depends(verify_admin_code),
):
    """
    Attribue manuellement un abonnement à un utilisateur.
    Plans valides: free, membre, membre+
    """
    if plan not in ["free", "membre", "membre+"]:
        raise HTTPException(status_code=400, detail="Invalid plan. Use: free, membre, membre+")

    user = db.execute(
        select(models.User).where(models.User.email == email)
    ).scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    sub = db.execute(
        select(models.Subscription).where(models.Subscription.user_id == user.id)
    ).scalar_one_or_none()

    if plan == "free":
        if sub:
            sub.plan = "free"
            sub.status = "cancelled"
            sub.billing_cycle = None
            sub.stripe_subscription_id = None
        user.plan = "free"
        db.commit()
        return {"ok": True, "email": email, "plan": "free", "is_manual": False}

    if sub:
        sub.plan = plan
        sub.status = "active"
        sub.billing_cycle = None
    else:
        sub = models.Subscription(
            user_id=user.id,
            plan=plan,
            status="active",
            billing_cycle=None,
            stripe_subscription_id=None,
        )
        db.add(sub)

    user.plan = plan
    db.commit()

    return {"ok": True, "email": email, "plan": plan, "is_manual": True}

@router.post("/set-prepa")
def set_prepa_access(
    email: str,
    annee: str,
    expires_at: str | None = None,
    db: Session = Depends(get_db),
    _: None = Depends(verify_admin_code),
):
    """
    Donne (ou met à jour) un accès PREPASSERELLE à un utilisateur, sans Stripe.
    Pour les ventes closées à la main (high ticket) et les tests.

    Query params :
      - email      : email du compte cible
      - annee      : L1 | L2 | L3
      - expires_at : ISO 8601 optionnel (ex 2026-08-31T23:59:59).
                     Par défaut : 31 août de l'année en cours.
    Réservé aux admins (voir verify_admin_code).

    Pour RÉVOQUER un accès prepa : appeler /admin/set-subscription avec plan=free
    (l'accès prepa tombe dès que plan != "prepa").
    """
    if annee not in ("L1", "L2", "L3"):
        raise HTTPException(status_code=400, detail="annee invalide (L1, L2 ou L3)")

    from datetime import datetime, timezone

    if expires_at:
        try:
            expiry = datetime.fromisoformat(expires_at)
        except ValueError:
            raise HTTPException(status_code=400, detail="expires_at invalide (format ISO attendu)")
        if expiry.tzinfo is None:
            expiry = expiry.replace(tzinfo=timezone.utc)
    else:
        today = datetime.now(timezone.utc)
        expiry = datetime(today.year, 8, 31, 23, 59, 59, tzinfo=timezone.utc)

    user = db.execute(
        select(models.User).where(models.User.email == email)
    ).scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.plan = "prepa"
    user.prepa_annee = annee
    user.prepa_expires_at = expiry
    db.commit()

    return {
        "ok": True,
        "email": email,
        "plan": "prepa",
        "prepa_annee": annee,
        "prepa_expires_at": expiry.isoformat(),
    }


@router.post("/fix-complete-sessions")
def fix_complete_sessions(
    db: Session = Depends(get_db),
    _: None = Depends(verify_admin_code),
):
    """
    One-shot patch : marque is_complete=True sur toutes les sessions
    qui ont >= 5 réponses données mais is_complete=False (bug historique).
    À supprimer après usage.
    """
    from sqlalchemy import update
    from app.db.models import QcmSessionHistory

    result = db.execute(
        update(QcmSessionHistory)
        .where(QcmSessionHistory.is_complete == False)
        .where(
            (QcmSessionHistory.correct_answers + QcmSessionHistory.wrong_answers) >= 5
        )
        .values(is_complete=True)
    )
    db.commit()
    return {"patched": result.rowcount}

# ============================================================
# Emails — catalogue et envoi de test
# ============================================================
# Le rendu réel d'un mail ne se vérifie que dans une vraie boîte : le logo
# passe par une URL publique, et chaque client (Gmail, Outlook, Apple Mail)
# applique ses propres règles. D'où ces deux routes, pilotées depuis la
# commande `/mails` du terminal de la console admin.

@router.get("/emails")
def list_emails(_: None = Depends(verify_admin_code)):
    """
    Liste les emails que l'application sait envoyer, avec leur objet, et
    l'état de la configuration d'envoi (clé Brevo présente, expéditeur, logo).
    """
    from app.services.email import catalog, mail_config

    return {"items": catalog(), "config": mail_config()}


@router.get("/emails/diagnostic")
def diagnose_emails(_: None = Depends(verify_admin_code)):
    """
    Interroge Brevo pour dire si la clé est valide et si l'expéditeur configuré
    est bien validé chez eux.

    C'est le point aveugle du reste : un expéditeur non validé fait accepter
    l'appel par Brevo (donc « envoyé » côté NAVIRE) sans jamais rien délivrer.
    Seule cette route permet de le voir sans ouvrir le tableau de bord Brevo.
    """
    from app.services.email import brevo_diagnostic, mail_config

    return {"config": mail_config(), "brevo": brevo_diagnostic()}


@router.post("/emails/test")
def send_test_email(
    key: str = "all",
    to: str | None = None,
    db: Session = Depends(get_db),
    _: None = Depends(verify_admin_code),
):
    """
    Envoie un email de test rempli de données fictives.

    - `key` : clé du catalogue, ou "all" pour les envoyer tous ;
    - `to`  : destinataire ; par défaut l'adresse d'un compte admin, pour que
      la commande console marche sans avoir à retaper son email.

    L'objet est préfixé « [TEST] » : ces messages ne doivent jamais être
    confondus avec un envoi réel s'ils atterrissent dans la mauvaise boîte.
    Aucune écriture en base : rien n'est créé, aucun code n'est émis.
    """
    from app.services.email import (
        EMAIL_CATALOG,
        mail_config,
        render_sample,
        send_mail_result,
    )

    destination = (to or "").strip()
    if not destination:
        admin = db.execute(
            select(models.User)
            .where(models.User.is_admin == True)  # noqa: E712
            .order_by(models.User.id)
        ).scalars().first()
        if not admin:
            raise HTTPException(
                status_code=400,
                detail="Aucun compte admin trouvé — précise une adresse (to=…).",
            )
        destination = admin.email

    if "@" not in destination:
        raise HTTPException(status_code=400, detail="Adresse email invalide.")

    keys = list(EMAIL_CATALOG.keys()) if key == "all" else [key]
    unknown = [k for k in keys if k not in EMAIL_CATALOG]
    if unknown:
        raise HTTPException(
            status_code=404,
            detail=f"Email inconnu : {', '.join(unknown)}. "
                   f"Disponibles : {', '.join(EMAIL_CATALOG)}.",
        )

    results = []
    for k in keys:
        subject, html = render_sample(k)
        outcome = send_mail_result(destination, f"[TEST] {subject}", html)
        # Trace visible dans les logs Render : sans elle, un envoi de test ne
        # laisse aucune trace côté serveur et on ne peut que supposer.
        print(
            f"[mail-test] {k} → {destination} : "
            f"{'OK' if outcome['sent'] else 'ÉCHEC'} — {outcome['detail']}"
            + (f" (message_id={outcome['message_id']})" if outcome["message_id"] else "")
        )
        results.append({
            "key": k,
            "subject": subject,
            "sent": bool(outcome["sent"]),
            # Raison exacte du refus, ou identifiant Brevo du message accepté :
            # sans ça, un envoi manquant est indébuggable depuis la console.
            "detail": outcome["detail"],
            "message_id": outcome["message_id"],
        })

    sent = sum(1 for r in results if r["sent"])
    return {
        "to": destination,
        "requested": len(results),
        "sent": sent,
        "failed": len(results) - sent,
        "results": results,
        "config": mail_config(),
    }
