"""
app/services/email.py
=====================
Wrapper Brevo (anciennement Sendinblue) pour l'envoi d'emails transactionnels.

Usage :
    from app.services.email import send_mail
    send_mail(
        to="user@example.com",
        subject="Bienvenue sur NAVIRE",
        html="<p>Bonjour !</p>",
    )

Variables d'environnement requises (Render) :
    BREVO_API_KEY       — clé API Brevo (Transactional > API Keys)
    BREVO_SENDER_EMAIL  — adresse expéditeur vérifiée sur Brevo (ex: no-reply@navire.fr)
    BREVO_SENDER_NAME   — nom affiché (ex: NAVIRE)
"""

from __future__ import annotations

import logging
import httpx

from app.core.config import (
    BREVO_API_KEY,
    BREVO_SENDER_EMAIL,
    BREVO_SENDER_NAME,
    DISCORD_GUILD_ID,
    DISCORD_PREPA_ADJURIS_CHANNEL_ID,
    DISCORD_SYNC_CHANNEL_ID,
    EMAIL_LOGO_URL,
    FRONTEND_URL,
)

logger = logging.getLogger(__name__)

BREVO_API_URL = "https://api.brevo.com/v3/smtp/email"


def mail_config() -> dict:
    """
    État de la configuration d'envoi, sans jamais exposer la clé elle-même.
    Sert au diagnostic depuis la console admin : un envoi qui ne part pas vient
    presque toujours d'ici (clé absente, expéditeur non validé chez Brevo).
    """
    return {
        "brevo_key_present": bool(BREVO_API_KEY),
        "sender_email": BREVO_SENDER_EMAIL,
        "sender_name": BREVO_SENDER_NAME,
        "logo_url": EMAIL_LOGO_URL,
    }


BREVO_ACCOUNT_URL = "https://api.brevo.com/v3/account"
BREVO_SENDERS_URL = "https://api.brevo.com/v3/senders"


def brevo_diagnostic() -> dict:
    """
    Interroge Brevo pour répondre aux deux seules questions qui expliquent la
    quasi-totalité des « le mail ne part pas » :

      1. la clé API est-elle valide ? (GET /v3/account)
      2. l'expéditeur configuré est-il validé chez Brevo ? (GET /v3/senders)

    Un expéditeur non validé est le piège classique : Brevo accepte l'appel
    (HTTP 201, donc `sent: true` de notre côté) puis ne délivre rien. Sans
    cette vérification, l'envoi paraît réussi et disparaît en silence.

    Ne lève jamais : toute panne est rendue dans "erreur".
    """
    out = {
        "sender_configured": BREVO_SENDER_EMAIL,
        "key_valid": None,
        "account": None,
        "senders": [],
        "sender_is_verified": None,
        "erreur": None,
    }

    if not BREVO_API_KEY:
        out["erreur"] = "BREVO_API_KEY absente de l'environnement du serveur."
        out["key_valid"] = False
        return out

    headers = {"api-key": BREVO_API_KEY, "Accept": "application/json"}

    try:
        r = httpx.get(BREVO_ACCOUNT_URL, headers=headers, timeout=10.0)
        if r.status_code == 200:
            data = r.json() or {}
            out["key_valid"] = True
            out["account"] = {
                "email": data.get("email"),
                "company": (data.get("companyName") or ""),
                "plan": [
                    {"type": p.get("type"), "credits": p.get("credits")}
                    for p in (data.get("plan") or [])
                ],
            }
        else:
            out["key_valid"] = False
            out["erreur"] = f"Clé refusée par Brevo — HTTP {r.status_code} : {r.text[:200]}"
            return out
    except Exception as exc:
        out["erreur"] = f"Brevo injoignable — {exc}"
        return out

    try:
        r = httpx.get(BREVO_SENDERS_URL, headers=headers, timeout=10.0)
        if r.status_code == 200:
            senders = (r.json() or {}).get("senders") or []
            out["senders"] = [
                {
                    "email": sdr.get("email"),
                    "name": sdr.get("name"),
                    "active": bool(sdr.get("active")),
                }
                for sdr in senders
            ]
            configured = (BREVO_SENDER_EMAIL or "").lower()
            out["sender_is_verified"] = any(
                (sdr["email"] or "").lower() == configured and sdr["active"]
                for sdr in out["senders"]
            )
        else:
            out["erreur"] = f"Liste des expéditeurs indisponible — HTTP {r.status_code}."
    except Exception as exc:
        out["erreur"] = f"Liste des expéditeurs indisponible — {exc}"

    return out


def send_mail_result(to: str, subject: str, html: str) -> dict:
    """
    Envoie un email via l'API Brevo et rend le détail de ce qui s'est passé :

        {"sent": bool, "detail": str, "message_id": str | None}

    C'est la version diagnostiquable de send_mail() : le booléen seul ne dit
    pas *pourquoi* rien n'est parti, ce qui rend un envoi manquant impossible
    à expliquer depuis la console. Ne lève jamais.

    Attention : `sent` signifie « Brevo a accepté le message », pas « la boîte
    du destinataire l'a affiché ». Un message accepté peut encore finir en
    indésirables, ou être rejeté par le serveur d'en face — message_id sert
    alors à le retrouver dans les logs Brevo.
    """
    if not BREVO_API_KEY:
        logger.warning("BREVO_API_KEY manquant — email non envoyé à %s", to)
        return {
            "sent": False,
            "detail": "BREVO_API_KEY absente de l'environnement du serveur.",
            "message_id": None,
        }

    payload = {
        "sender": {
            "email": BREVO_SENDER_EMAIL,
            "name": BREVO_SENDER_NAME,
        },
        "to": [{"email": to}],
        "subject": subject,
        "htmlContent": html,
    }

    try:
        response = httpx.post(
            BREVO_API_URL,
            json=payload,
            headers={
                "api-key": BREVO_API_KEY,
                "Content-Type": "application/json",
            },
            timeout=10.0,
        )
        if response.status_code not in (200, 201):
            logger.error(
                "Brevo error %s for %s : %s",
                response.status_code,
                to,
                response.text,
            )
            return {
                "sent": False,
                "detail": f"Brevo HTTP {response.status_code} — {response.text[:300]}",
                "message_id": None,
            }

        message_id = None
        try:
            message_id = (response.json() or {}).get("messageId")
        except Exception:
            pass

        return {
            "sent": True,
            "detail": f"Accepté par Brevo (expéditeur {BREVO_SENDER_EMAIL}).",
            "message_id": message_id,
        }

    except Exception as exc:
        logger.error("Brevo send failed for %s : %s", to, exc)
        return {
            "sent": False,
            "detail": f"Appel Brevo impossible — {exc}",
            "message_id": None,
        }


def send_bulk_result(
    recipients: list[dict],
    subject: str,
    html: str,
    attachments: list[dict] | None = None,
) -> dict:
    """
    Envoie le même message à plusieurs destinataires en UN appel Brevo, grâce
    aux `messageVersions` : chacun reçoit son propre mail (personne ne voit les
    autres adresses), et les pièces jointes ne sont transmises qu'une fois.

    recipients  : [{"email": "...", "params": {"prenom": "Julie"}}] — `params`
                  alimente les {{ params.x }} présents dans `html`.
    attachments : [{"name": "planning.pdf", "content": "<base64>"}]

    Rend {"sent": bool, "detail": str, "message_ids": list[str]}. Ne lève jamais.
    Brevo plafonne le nombre de versions par appel : l'appelant découpe en lots.
    """
    if not recipients:
        return {"sent": False, "detail": "Aucun destinataire.", "message_ids": []}
    if not BREVO_API_KEY:
        logger.warning("BREVO_API_KEY manquant — envoi groupé non effectué")
        return {
            "sent": False,
            "detail": "BREVO_API_KEY absente de l'environnement du serveur.",
            "message_ids": [],
        }

    payload: dict = {
        "sender": {"email": BREVO_SENDER_EMAIL, "name": BREVO_SENDER_NAME},
        "subject": subject,
        "htmlContent": html,
        "messageVersions": [
            {"to": [{"email": r["email"]}], **({"params": r["params"]} if r.get("params") else {})}
            for r in recipients
        ],
    }
    if attachments:
        payload["attachment"] = [{"name": a["name"], "content": a["content"]} for a in attachments]

    try:
        response = httpx.post(
            BREVO_API_URL,
            json=payload,
            headers={"api-key": BREVO_API_KEY, "Content-Type": "application/json"},
            timeout=60.0,
        )
        if response.status_code not in (200, 201, 202):
            logger.error("Brevo bulk error %s : %s", response.status_code, response.text)
            return {
                "sent": False,
                "detail": f"Brevo HTTP {response.status_code} — {response.text[:300]}",
                "message_ids": [],
            }
        ids: list[str] = []
        try:
            data = response.json() or {}
            ids = list(data.get("messageIds") or ([data["messageId"]] if data.get("messageId") else []))
        except Exception:
            pass
        return {"sent": True, "detail": f"Accepté par Brevo ({len(recipients)} destinataires).", "message_ids": ids}
    except Exception as exc:
        logger.error("Brevo bulk send failed : %s", exc)
        return {"sent": False, "detail": f"Appel Brevo impossible — {exc}", "message_ids": []}


def send_mail(to: str, subject: str, html: str) -> bool:
    """
    Envoie un email via l'API Brevo.
    Retourne True si l'envoi a réussi, False sinon (sans lever d'exception).
    Les erreurs sont loggées mais ne font jamais planter l'appelant.
    """
    return send_mail_result(to, subject, html)["sent"]



# ============================================================
# Gabarit commun — en-tête au logo NAVIRE
# ============================================================
# Tous les emails passent par layout() : un seul endroit à toucher pour
# changer l'identité visuelle, et surtout un logo présent partout au lieu du
# titre texte « NAVIRE » que chaque template redéfinissait dans son coin.
#
# Contraintes propres au mail, qui expliquent le HTML daté ci-dessous :
#   - tableaux plutôt que flex/grid : Outlook ne sait pas faire autrement ;
#   - styles en ligne uniquement : les <style> sont retirés par Gmail ;
#   - l'image porte un alt « NAVIRE » : la plupart des clients bloquent les
#     images par défaut, l'en-tête doit rester lisible sans elle.

def logo_url() -> str:
    """URL absolue du logo. Publique et sans jeton : c'est le client mail qui
    la télécharge, pas l'application."""
    return EMAIL_LOGO_URL


def layout(content_html: str, preheader: str = "", signature_html: str = "") -> str:
    """
    Enveloppe un contenu dans le gabarit NAVIRE (en-tête logo + pied de page).

    `preheader` est le texte d'aperçu affiché par la boîte de réception à côté
    de l'objet ; masqué dans le corps du message.

    `signature_html` se place en bas de la carte, sous le contenu : c'est la
    signature de l'admin (photo + pseudo) des mails rédigés dans la console.
    """
    preheader_block = ""
    if preheader:
        preheader_block = (
            '<div style="display:none;max-height:0;overflow:hidden;opacity:0;'
            'mso-hide:all;font-size:1px;line-height:1px;color:#0a0a0a;">'
            f"{preheader}</div>"
        )

    return f"""
<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="dark">
</head>
<body style="margin:0; padding:0; background:#0a0a0a; color:#f0f0f0;
             font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;">
  {preheader_block}
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"
         style="background:#0a0a0a; padding:32px 16px;">
    <tr>
      <td align="center">
        <table role="presentation" width="520" cellpadding="0" cellspacing="0" border="0"
               style="max-width:520px; width:100%;">

          <!-- En-tête : logo + nom -->
          <tr>
            <td align="center" style="padding-bottom:20px;">
              <img src="{EMAIL_LOGO_URL}" alt="NAVIRE" width="56" height="56"
                   style="display:block; width:56px; height:56px; border:0; outline:none;
                          text-decoration:none; margin:0 auto 10px;">
              <div style="font-size:15px; font-weight:700; letter-spacing:5px;
                          color:#f0f0f0; text-transform:uppercase;">NAVIRE</div>
            </td>
          </tr>

          <!-- Corps -->
          <tr>
            <td style="background:#141414; border-radius:12px; padding:32px;
                       font-size:15px; line-height:1.6; color:#f0f0f0;">
              {content_html}
              {signature_html}
            </td>
          </tr>

          <!-- Pied de page -->
          <tr>
            <td align="center" style="padding-top:20px; font-size:11px; color:#666;
                                      line-height:1.6;">
              <a href="{FRONTEND_URL}" style="color:#888; text-decoration:none;">{FRONTEND_URL}</a><br>
              Email automatique — merci de ne pas y répondre.
            </td>
          </tr>

        </table>
      </td>
    </tr>
  </table>
</body>
</html>
"""


# ============================================================
# Templates
# ============================================================

def mail_pending_subscription(email: str, plan: str, frontend_url: str) -> tuple[str, str]:
    """
    Retourne (subject, html) pour notifier un paiement en attente
    d'un compte non encore créé.
    """
    plan_label = "NAVIRE_AI+" if plan == "membre+" else "NAVIRE_AI"
    register_url = f"{frontend_url}/register?email={email}&pending_plan={plan}"

    subject = f"Votre abonnement {plan_label} est prêt — créez votre compte NAVIRE"
    html = layout(f"""
    <p style="margin-top:0;">Bonjour,</p>
    <p>
      Votre paiement pour l'abonnement <strong>{plan_label}</strong> a bien été enregistré.
      Il ne vous reste plus qu'à créer votre compte NAVIRE pour activer votre accès.
    </p>
    <a href="{register_url}"
       style="display: inline-block; background: #e63946; color: #fff;
              padding: 12px 24px; border-radius: 8px; text-decoration: none;
              font-weight: bold; margin: 16px 0;">
      Créer mon compte NAVIRE
    </a>
    <p style="font-size: 0.85em; color: #888;">
      Ce lien est associé à l'adresse email utilisée lors du paiement ({email}).
      Utilisez la même adresse pour vous inscrire.
    </p>
    <p style="font-size: 0.85em; color: #888;">
      Si vous n'êtes pas à l'origine de ce paiement, contactez-nous.
    </p>
""", preheader=f"Votre abonnement {plan_label} vous attend.")
    return subject, html


def mail_prepa_adjuris_link_code(
    email: str, code: str, matiere_label: str, user_id: int | None = None
) -> tuple[str, str]:
    """
    Retourne (subject, html) pour envoyer le code de liaison Discord après
    une inscription Prép'AdJuris (utilisateur pas encore lié en discord_id).
    """
    identifiant_line = (
        f"<li>ton identifiant NAVIRE : <strong>{user_id}</strong></li>"
        if user_id is not None
        else ""
    )
    channel_url = None
    if DISCORD_GUILD_ID and DISCORD_PREPA_ADJURIS_CHANNEL_ID:
        channel_url = f"https://discord.com/channels/{DISCORD_GUILD_ID}/{DISCORD_PREPA_ADJURIS_CHANNEL_ID}"

    channel_block = ""
    if channel_url:
        channel_block = f"""
    <a href="{channel_url}"
       style="display: inline-block; background: #5865F2; color: #fff;
              padding: 12px 24px; border-radius: 8px; text-decoration: none;
              font-weight: bold; margin: 16px 0;">
      Rejoindre le channel Discord
    </a>"""

    subject = "Débloque ton accès Discord — Cours particuliers NAVIRE"
    html = layout(f"""
    <p style="margin-top:0;">Bonjour,</p>
    <p>
      Ton inscription aux <strong>Cours particuliers — {matiere_label}</strong> est confirmée.
      Il ne reste plus qu'à lier ton compte NAVIRE sur Discord pour accéder au channel.
    </p>
    <p style="font-size: 1.4em; letter-spacing: 2px; font-weight: bold; text-align: center;
              background: #1f1f1f; border-radius: 8px; padding: 16px; margin: 16px 0;">
      {code}
    </p>
    <p>
      Rejoins le serveur Discord, clique sur le bouton <strong>« Lier mes comptes »</strong>,
      puis renseigne :
    </p>
    <ul style="line-height: 1.7;">
      {identifiant_line}
      <li>ton email : <strong>{email}</strong></li>
      <li>ce code : <strong>{code}</strong></li>
    </ul>{channel_block}
    <p style="font-size: 0.85em; color: #888;">
      Ce code est valable 7 jours et à usage unique. Tu peux aussi en générer un
      nouveau depuis ton profil, bouton « Connecter mes comptes ».
    </p>
""", preheader=f"Ton code de liaison Discord : {code}")
    return subject, html

# ============================================================
# Prép'AdJuris — impayés
# ============================================================

def mail_prepa_adjuris_impaye(
    etape: str,
    matieres: str,
    url_paiement: str | None = None,
    date_retrait: str = "",
) -> tuple[str, str]:
    """
    Retourne (subject, html) pour un prélèvement Prép'AdJuris refusé.

    etape : "echec"    — le jour du refus ;
            "relance"  — J+5, l'accès sera retiré dans 2 jours ;
            "suspendu" — J+7, accès retiré.
    url_paiement : page Stripe de la facture impayée, où l'élève peut payer
    avec une autre carte. Le grade revient tout seul dès le paiement.
    """
    bouton = ""
    if url_paiement:
        bouton = f"""
    <a href="{url_paiement}"
       style="display: inline-block; background: #e63946; color: #fff;
              padding: 12px 24px; border-radius: 8px; text-decoration: none;
              font-weight: bold; margin: 16px 0;">
      Régler le paiement
    </a>"""

    if etape == "suspendu":
        subject = "Cours particuliers : ton accès est suspendu"
        corps = f"""
    <p>
      Le prélèvement de ta participation à <strong>Cours particuliers — {matieres}</strong>
      n'a toujours pas pu être effectué. Ton accès (grade et salons Discord) est
      donc suspendu.
    </p>
    <p>Il est rétabli automatiquement dès que le paiement est réglé.</p>"""
        preheader = "Ton accès aux cours particuliers est suspendu jusqu'au paiement."
    elif etape == "relance":
        subject = "Cours particuliers : ton accès sera suspendu dans 2 jours"
        corps = f"""
    <p>
      Le prélèvement de ta participation à <strong>Cours particuliers — {matieres}</strong>
      n'a pas encore pu être effectué.
    </p>
    <p>
      Sans paiement, ton accès (grade et salons Discord) sera suspendu
      <strong>{date_retrait or "dans 2 jours"}</strong>.
    </p>"""
        preheader = "Dernier rappel avant suspension de ton accès."
    else:
        subject = "Cours particuliers : ton prélèvement n'a pas pu être effectué"
        corps = f"""
    <p>
      Le prélèvement mensuel de ta participation à
      <strong>Cours particuliers — {matieres}</strong> a été refusé par ta banque.
    </p>
    <p>
      Ton accès est conservé pendant 7 jours. Tu peux régler dès maintenant,
      par exemple avec une autre carte ; Stripe fera aussi de nouvelles
      tentatives automatiquement.
    </p>"""
        preheader = "Ton accès est conservé 7 jours, le temps de régulariser."

    html = layout(f"""
    <p style="margin-top:0;">Bonjour,</p>{corps}{bouton}
    <p style="font-size: 0.85em; color: #888;">
      Une question ? Réponds sur le Discord NAVIRE ou contacte l'équipe.
    </p>
""", preheader=preheader)
    return subject, html


def mail_prepa_adjuris_resiliation(
    matieres: str,
    date_effet: str,
    engagement_jusquau: str = "",
    restant: str = "",
) -> tuple[str, str]:
    """
    Retourne (subject, html) confirmant une résiliation Prép'AdJuris faite
    depuis les paramètres du profil.

    date_effet         : dernier prélèvement, fin de l'accès (« 31 janvier 2027 ») ;
    engagement_jusquau : rempli si la demande intervient pendant l'engagement ;
    restant            : « 2 prélèvements pour un total de 160,00 € », ou vide.
    """
    engagement = ""
    if engagement_jusquau:
        engagement = f"""
    <p>
      Ta demande intervient pendant ta période d'engagement, qui court
      jusqu'au <strong>{engagement_jusquau}</strong> : les séances jusqu'à la
      fin de ce mois restent dues, conformément aux conditions acceptées à
      l'inscription.
    </p>"""
    reste = f"<p>D'ici là : {restant}, au titre des séances de chaque mois.</p>" if restant else ""
    corps = f"""
    <p>
      Ta résiliation des <strong>Cours particuliers — {matieres}</strong> est bien
      enregistrée. Elle prend effet le <strong>{date_effet}</strong>, date du
      dernier prélèvement ; aucun prélèvement n'aura lieu ensuite.
    </p>{engagement}{reste}
    <p>
      Tu gardes ton accès (grade et salons Discord) jusqu'à cette date. Tu peux
      encore revenir sur ta décision d'ici là, depuis ton profil :
      Paramètres, onglet Abonnement.
    </p>"""
    html = layout(f"""
    <p style="margin-top:0;">Bonjour,</p>{corps}
    <p style="font-size: 0.85em; color: #888;">
      Une question ? Réponds sur le Discord NAVIRE ou contacte l'équipe.
    </p>
""", preheader=f"Résiliation enregistrée : effet le {date_effet}.")
    return "Cours particuliers : ta résiliation est enregistrée", html


# ============================================================
# Liaison Discord — code d'authentification et confirmation
# ============================================================

def discord_sync_channel_url() -> str | None:
    """Lien profond vers #🔹connecter-mon-compte-navire, si configuré."""
    if DISCORD_GUILD_ID and DISCORD_SYNC_CHANNEL_ID:
        return f"https://discord.com/channels/{DISCORD_GUILD_ID}/{DISCORD_SYNC_CHANNEL_ID}"
    return None


def mail_discord_link_code(
    user_id: int,
    email: str,
    code: str,
    validity_label: str,
    context_label: str = "",
) -> tuple[str, str]:
    """
    (subject, html) du mail contenant un code de liaison Discord.
    Envoyé à l'achat ; le même code peut aussi être obtenu à tout moment
    depuis la page profil.
    """
    channel_url = discord_sync_channel_url()
    channel_block = ""
    if channel_url:
        channel_block = f"""
    <a href="{channel_url}"
       style="display: inline-block; background: #5865F2; color: #fff;
              padding: 12px 24px; border-radius: 8px; text-decoration: none;
              font-weight: bold; margin: 16px 0;">
      Ouvrir le salon Discord
    </a>"""

    intro = (
        f"Ton accès <strong>{context_label}</strong> est confirmé."
        if context_label
        else "Ton achat est confirmé."
    )

    subject = "Ton code pour lier ton compte NAVIRE à Discord"
    html = layout(f"""
    <p style="margin-top:0;">Bonjour,</p>
    <p>
      {intro} Pour recevoir tes accès sur le serveur Discord, lie ton compte
      NAVIRE à ton compte Discord avec le code ci-dessous.
    </p>
    <p style="font-size: 1.6em; letter-spacing: 4px; font-weight: bold; text-align: center;
              background: #1f1f1f; border-radius: 8px; padding: 16px; margin: 16px 0;">
      {code}
    </p>
    <p>
      Dans le salon <strong>#connecter-mon-compte-navire</strong>, clique sur
      <strong>« Lier mes comptes »</strong> puis renseigne :
    </p>
    <ul style="line-height: 1.7;">
      <li>ton identifiant NAVIRE : <strong>{user_id}</strong></li>
      <li>ton email : <strong>{email}</strong></li>
      <li>ce code : <strong>{code}</strong></li>
    </ul>{channel_block}
    <p style="font-size: 0.85em; color: #888;">
      Ce code est valable {validity_label} et à usage unique. Tu peux aussi en
      générer un nouveau à tout moment depuis ton profil sur {FRONTEND_URL},
      bouton « Connecter mes comptes ».
    </p>
    <p style="font-size: 0.85em; color: #888;">
      Ne transmets ce code à personne : il permet de rattacher un compte Discord au tien.
    </p>
""", preheader=f"Ton code de liaison Discord : {code}")
    return subject, html


def mail_discord_linked(
    username: str,
    discord_name: str,
    plan_label: str,
) -> tuple[str, str]:
    """
    (subject, html) de la confirmation envoyée une fois les comptes liés.
    Sert aussi d'alerte de sécurité : c'est par ce mail que l'utilisateur
    apprend qu'un compte Discord a été rattaché au sien.
    """
    subject = "Ton compte Discord est lié à NAVIRE"
    html = layout(f"""
    <p style="margin-top:0;">Bonjour {username},</p>
    <p>
      Le compte Discord <strong>{discord_name}</strong> vient d'être lié à ton
      compte NAVIRE. Ton rôle sur le serveur correspond désormais à ton
      abonnement : <strong>{plan_label}</strong>.
    </p>
    <p>
      Il suivra automatiquement tes changements d'abonnement — rien à refaire
      lors d'un renouvellement, d'un changement de formule ou d'une résiliation.
    </p>
    <p style="font-size: 0.85em; color: #888;">
      Tu n'es pas à l'origine de cette liaison ? Change ton mot de passe sur
      {FRONTEND_URL} et préviens l'équipe : nous délierons le compte Discord.
    </p>
""", preheader=f"{discord_name} est désormais lié à ton compte NAVIRE.")
    return subject, html


def mail_password_changed(username: str, was_set: bool = False, via_code: bool = False) -> tuple[str, str]:
    """
    (subject, html) de l'alerte envoyée après un changement de mot de passe
    depuis la page profil.

    was_set=True quand le compte n'avait pas de mot de passe jusque-là (compte
    Google/Facebook qui vient d'en définir un) : le message parle alors de
    création, pas de modification.
    """
    action = "défini" if was_set else "modifié"
    subject = (
        "Un mot de passe a été défini sur ton compte NAVIRE"
        if was_set
        else "Ton mot de passe NAVIRE a été modifié"
    )
    html = layout(f"""
    <p style="margin-top:0;">Bonjour {username},</p>
    <p>
      Le mot de passe de ton compte NAVIRE vient d'être <strong>{action}</strong>
      {"avec un code reçu par email (mot de passe oublié)" if via_code else "depuis ta page profil"}.
    </p>
    <p>
      Tu peux désormais te connecter sur {FRONTEND_URL} avec ton adresse email
      et ce nouveau mot de passe.
    </p>
    <p style="font-size: 0.85em; color: #888;">
      Tu n'es pas à l'origine de ce changement ? Préviens l'équipe
      immédiatement : ton compte a probablement été compromis.
    </p>
""", preheader=f"Ton mot de passe a été {action}.")
    return subject, html


def mail_verification_code(code: str, username: str, ttl_minutes: int) -> tuple[str, str]:
    """
    (subject, html) du code à 6 chiffres qui prouve que l'adresse appartient
    bien à la personne en train de s'inscrire.
    """
    hello = f"Bonjour {username}," if username else "Bonjour,"

    subject = f"{code} est ton code de confirmation NAVIRE"
    html = layout(f"""
    <p style="margin-top:0;">{hello}</p>
    <p>Voici le code qui confirme ton adresse email et termine ton inscription :</p>
    <p style="font-size: 2em; letter-spacing: 10px; font-weight: bold; text-align: center;
              background: #1f1f1f; border-radius: 8px; padding: 20px; margin: 20px 0;">
      {code}
    </p>
    <p style="font-size: 0.85em; color: #888;">
      Ce code est valable {ttl_minutes} minutes et ne sert qu'une fois.
    </p>
    <p style="font-size: 0.85em; color: #888;">
      Tu n'es pas à l'origine de cette inscription ? Ignore ce message :
      sans ce code, aucun compte ne sera créé avec ton adresse.
    </p>
""", preheader=f"{code} — valable {ttl_minutes} minutes.")
    return subject, html


def mail_password_reset_code(code: str, username: str, ttl_minutes: int) -> tuple[str, str]:
    """(subject, html) du code à 6 chiffres de « Mot de passe oublié »."""
    hello = f"Bonjour {username}," if username else "Bonjour,"
    subject = f"{code} est ton code pour changer ton mot de passe NAVIRE"
    html = layout(f"""
    <p style="margin-top:0;">{hello}</p>
    <p>Tu as demandé à changer le mot de passe de ton compte NAVIRE. Voici ton code :</p>
    <p style="font-size: 2em; letter-spacing: 10px; font-weight: bold; text-align: center;
              background: #1f1f1f; border-radius: 8px; padding: 20px; margin: 20px 0;">
      {code}
    </p>
    <p style="font-size: 0.85em; color: #888;">
      Ce code est valable {ttl_minutes} minutes et ne sert qu'une fois.
    </p>
    <p style="font-size: 0.85em; color: #888;">
      Tu n'as rien demandé ? Ignore ce message : sans ce code, ton mot de passe
      ne change pas.
    </p>
""", preheader=f"{code} — valable {ttl_minutes} minutes.")
    return subject, html


# ============================================================
# Catalogue des emails — aperçu et envoi de test
# ============================================================
# Sert la commande `/mails` de la console admin : lister ce que l'application
# sait envoyer, et se l'envoyer à soi-même pour vérifier le rendu réel dans une
# boîte (le logo, surtout, qui dépend d'une URL publique joignable depuis le
# client mail). Les données sont fictives et n'écrivent rien en base.

# ============================================================
# Programme ambassadeur
# ============================================================

def _bouton(url: str, texte: str) -> str:
    return (
        f'<a href="{url}" style="display: inline-block; background: #e63946; color: #fff; '
        'padding: 12px 24px; border-radius: 8px; text-decoration: none; '
        f'font-weight: bold; margin: 16px 0;">{texte}</a>'
    )


def mail_ambassador_application(prenom: str) -> tuple[str, str]:
    """(subject, html) accusant réception d'une candidature ambassadeur."""
    from html import escape
    subject = "Ta candidature d'ambassadeur NAVIRE est bien reçue"
    html = layout(f"""
    <p style="margin-top:0;">Bonjour {escape(prenom)},</p>
    <p>
      Merci pour ta candidature au programme <strong>Ambassadeur NAVIRE</strong>.
      L'équipe l'examine et te répond par email, en général sous quelques jours.
    </p>
    <p>
      Tu peux suivre son état à tout moment sur ta page ambassadeur.
    </p>
    {_bouton(f"{FRONTEND_URL}/ambassadeur", "Ma page ambassadeur")}
""", preheader="Ta candidature est en cours d'examen.")
    return subject, html


def mail_ambassador_approved(prenom: str, link: str, commission_eur: str) -> tuple[str, str]:
    """(subject, html) envoyé quand la console valide une candidature."""
    from html import escape
    subject = "Bienvenue parmi les ambassadeurs NAVIRE"
    html = layout(f"""
    <p style="margin-top:0;">Bonjour {escape(prenom)},</p>
    <p>
      Ta candidature est <strong>acceptée</strong> : tu es désormais ambassadeur NAVIRE.
    </p>
    <p>Voici ton lien d'invitation personnel :</p>
    <div style="font-family: 'Courier New', monospace; font-size: 14px;
                background: #1f1f1f; border-radius: 8px; padding: 16px; margin: 16px 0;
                word-break: break-all;">{escape(link)}</div>
    <p>
      Chaque étudiant qui crée son compte avec ce lien puis paie son inscription
      aux cours particuliers te rapporte <strong>{commission_eur} par matière</strong>.
      Tes filleuls, tes statistiques et tes gains sont sur ta page ambassadeur.
    </p>
    {_bouton(f"{FRONTEND_URL}/ambassadeur", "Mon tableau de bord")}
""", preheader="Ton lien d'invitation est prêt.")
    return subject, html


def mail_ambassador_rejected(prenom: str, reason: str | None) -> tuple[str, str]:
    """(subject, html) envoyé quand la console refuse une candidature."""
    from html import escape
    motif = (
        f'<p style="background: #1f1f1f; border-radius: 8px; padding: 16px;">{escape(reason)}</p>'
        if (reason or "").strip() else ""
    )
    subject = "Ta candidature d'ambassadeur NAVIRE"
    html = layout(f"""
    <p style="margin-top:0;">Bonjour {escape(prenom)},</p>
    <p>
      Merci pour l'intérêt que tu portes à NAVIRE. Nous ne pouvons pas retenir
      ta candidature au programme ambassadeur pour le moment.
    </p>
    {motif}
    <p>Tu pourras candidater à nouveau depuis ta page ambassadeur.</p>
""", preheader="Réponse à ta candidature d'ambassadeur.")
    return subject, html


def mail_prof_profil_publie(prenom: str, lien: str) -> tuple[str, str]:
    """(subject, html) envoyé au professeur quand la console publie sa fiche."""
    from html import escape
    subject = "Ta fiche professeur est en ligne"
    html = layout(f"""
    <p style="margin-top:0;">Bonjour {escape(prenom)},</p>
    <p>
      Ta fiche publique est <strong>validée et en ligne</strong> sur la page
      Professeurs de NAVIRE. Les étudiants peuvent la consulter et s'inscrire
      à tes cours depuis ta fiche.
    </p>
    <p>Ton lien à partager :</p>
    <div style="font-family: 'Courier New', monospace; font-size: 14px;
                background: #1f1f1f; border-radius: 8px; padding: 16px; margin: 16px 0;
                word-break: break-all;">{escape(lien)}</div>
    {_bouton(escape(lien, quote=True), "Voir ma fiche")}
""", preheader="Ta fiche est visible sur la page Professeurs.")
    return subject, html


def mail_prof_profil_refuse(prenom: str, motif: str) -> tuple[str, str]:
    """(subject, html) envoyé au professeur quand la console refuse sa fiche."""
    from html import escape
    bloc = (
        f'<p style="background: #1f1f1f; border-radius: 8px; padding: 16px;">{escape(motif)}</p>'
        if (motif or "").strip() else ""
    )
    subject = "Ta fiche professeur est à reprendre"
    html = layout(f"""
    <p style="margin-top:0;">Bonjour {escape(prenom)},</p>
    <p>
      L'équipe NAVIRE a relu ta fiche publique et te demande quelques
      modifications avant de la mettre en ligne.
    </p>
    {bloc}
    <p>Tu peux la corriger et la soumettre à nouveau depuis ton espace professeur, rubrique « Mon profil public ».</p>
    {_bouton(f"{FRONTEND_URL}/professeurs", "Mon espace professeur")}
""", preheader="Quelques modifications avant la mise en ligne.")
    return subject, html


def mail_status_verification(
    username: str, label: str, approved: bool, reason: str | None = None,
) -> tuple[str, str]:
    """(subject, html) envoyé quand la console valide ou refuse un statut (ex. Doctorant)."""
    from html import escape
    if approved:
        subject = f"Ton statut {label} est validé"
        body = f"""
    <p style="margin-top:0;">Bonjour {escape(username)},</p>
    <p>Ton statut <strong>{escape(label)}</strong> vient d'être validé : le badge
    apparaît maintenant sur ton profil NAVIRE.</p>
    {_bouton(f"{FRONTEND_URL}/profil", "Voir mon profil")}
"""
        return subject, layout(body, preheader=f"Badge {label} ajouté à ton profil.")

    motif = (
        f'<p style="background: #1f1f1f; border-radius: 8px; padding: 16px;">{escape(reason)}</p>'
        if (reason or "").strip() else ""
    )
    subject = f"Ta demande de statut {label}"
    body = f"""
    <p style="margin-top:0;">Bonjour {escape(username)},</p>
    <p>Nous n'avons pas pu valider ton statut <strong>{escape(label)}</strong> pour le moment.</p>
    {motif}
    <p>Tu peux refaire une demande depuis ton profil, avec un justificatif
    (attestation d'inscription en doctorat, par exemple).</p>
"""
    return subject, layout(body, preheader="Réponse à ta demande de statut.")


def mail_ambassador_commission(prenom: str, filleul: str, montant_eur: str) -> tuple[str, str]:
    """(subject, html) envoyé à l'ambassadeur quand un filleul paie son inscription."""
    from html import escape
    subject = f"+{montant_eur} : un de tes filleuls a rejoint les cours particuliers NAVIRE"
    html = layout(f"""
    <p style="margin-top:0;">Bonjour {escape(prenom)},</p>
    <p>
      <strong>{escape(filleul)}</strong> vient de payer son inscription aux cours particuliers
      grâce à ton lien. Tu gagnes <strong>{montant_eur}</strong>.
    </p>
    <p style="font-size: 0.85em; color: #888;">
      La commission devient versable après le délai de rétractation de 14 jours.
    </p>
    {_bouton(f"{FRONTEND_URL}/ambassadeur", "Voir mes gains")}
""", preheader=f"Tu gagnes {montant_eur}.")
    return subject, html


# ------------------------------------------------------------
# Parrainage étudiant
# ------------------------------------------------------------

def mail_parrainage_bienvenue(nom: str, link: str, credit_eur: str, credit_ami_eur: str) -> tuple[str, str]:
    """(subject, html) envoyé à l'élève qui active son lien de parrainage."""
    from html import escape
    subject = "Ton lien de parrainage NAVIRE est prêt"
    html = layout(f"""
    <p style="margin-top:0;">Bonjour {escape(nom)},</p>
    <p>
      Ton lien de parrainage cours particuliers est actif. Chaque ami qui paie son
      inscription avec ce lien te fait gagner <strong>{credit_eur} par matière</strong>,
      et lui économise <strong>{credit_ami_eur}</strong>. Les réductions sont déduites
      automatiquement de vos prochains prélèvements.
    </p>
    <p style="word-break: break-all;"><a href="{escape(link)}">{escape(link)}</a></p>
    {_bouton(f"{FRONTEND_URL}/parrainage", "Ma page parrainage")}
""", preheader="Invite tes amis et réduis tes prélèvements.")
    return subject, html


def mail_parrainage_recompense(nom: str, filleul: str, montant_eur: str, delai_jours: int) -> tuple[str, str]:
    """(subject, html) envoyé au parrain quand son filleul paie son inscription."""
    from html import escape
    subject = f"+{montant_eur} : ton ami a rejoint les cours particuliers NAVIRE"
    html = layout(f"""
    <p style="margin-top:0;">Bonjour {escape(nom)},</p>
    <p>
      <strong>{escape(filleul)}</strong> vient de payer son inscription aux cours particuliers
      grâce à ton lien. Tu gagnes <strong>{montant_eur}</strong> de réduction.
    </p>
    <p style="font-size: 0.85em; color: #888;">
      La réduction est créditée automatiquement sur ton compte après le délai de
      rétractation de {delai_jours} jours, puis déduite de tes prochains prélèvements.
    </p>
    {_bouton(f"{FRONTEND_URL}/parrainage", "Voir mes récompenses")}
""", preheader=f"Tu gagnes {montant_eur} de réduction.")
    return subject, html


def mail_parrainage_filleul(nom: str, parrain: str, montant_eur: str) -> tuple[str, str]:
    """(subject, html) envoyé à l'ami invité quand sa réduction est créditée."""
    from html import escape
    subject = f"{montant_eur} offerts grâce à {parrain}"
    salut = f"Bonjour {escape(nom)}," if nom else "Bonjour,"
    html = layout(f"""
    <p style="margin-top:0;">{salut}</p>
    <p>
      Tu t'es inscrit·e aux cours particuliers NAVIRE grâce à l'invitation de <strong>{escape(parrain)}</strong> :
      <strong>{montant_eur}</strong> viennent d'être crédités sur ton compte. Ils seront déduits
      automatiquement de ton prochain prélèvement.
    </p>
    {_bouton(f"{FRONTEND_URL}/parrainage", "Parrainer à mon tour")}
""", preheader=f"{montant_eur} en moins sur ton prochain prélèvement.")
    return subject, html


def mail_parrainage_credit(nom: str, montant_eur: str) -> tuple[str, str]:
    """(subject, html) envoyé quand la récompense est créditée sur Stripe."""
    from html import escape
    subject = f"{montant_eur} crédités sur ton compte cours particuliers"
    html = layout(f"""
    <p style="margin-top:0;">Bonjour {escape(nom)},</p>
    <p>
      Ta récompense de parrainage de <strong>{montant_eur}</strong> vient d'être
      créditée. Elle sera déduite automatiquement de ton prochain prélèvement
      des cours particuliers.
    </p>
    {_bouton(f"{FRONTEND_URL}/parrainage", "Ma page parrainage")}
""", preheader=f"{montant_eur} en moins sur ton prochain prélèvement.")
    return subject, html


EMAIL_CATALOG: dict[str, dict] = {
    "verification_code": {
        "label": "Code de confirmation (inscription)",
        "trigger": "POST /auth/request-code",
        "render": lambda: mail_verification_code("428913", "Jean", 15),
    },
    "pending_subscription": {
        "label": "Paiement sans compte — invitation à s'inscrire",
        "trigger": "Webhook Stripe, aucun compte pour cette adresse",
        "render": lambda: mail_pending_subscription(
            "eleve@example.com", "membre+", FRONTEND_URL
        ),
    },
    "discord_link_code": {
        "label": "Code de liaison Discord (après achat)",
        "trigger": "Achat NAVIRE AI / AI+ / PREPASSERELLE",
        "render": lambda: mail_discord_link_code(
            user_id=42,
            email="eleve@example.com",
            code="A7K2P9",
            validity_label="7 jours",
            context_label="NAVIRE AI+",
        ),
    },
    "prepa_adjuris_link_code": {
        "label": "Code de liaison Discord — Cours particuliers",
        "trigger": "Achat cours particuliers",
        "render": lambda: mail_prepa_adjuris_link_code(
            "eleve@example.com", "A7K2P9", "L2 — Droit administratif", user_id=42
        ),
    },
    "prepa_adjuris_impaye": {
        "label": "Cours particuliers — prélèvement refusé (J0)",
        "trigger": "Webhook Stripe invoice.payment_failed",
        "render": lambda: mail_prepa_adjuris_impaye(
            "echec", "L2 – Droit administratif", "https://invoice.stripe.com/exemple"
        ),
    },
    "prepa_adjuris_impaye_relance": {
        "label": "Cours particuliers — relance impayé (J+5)",
        "trigger": "Job horaire, 5 jours après le refus",
        "render": lambda: mail_prepa_adjuris_impaye(
            "relance", "L2 – Droit administratif", "https://invoice.stripe.com/exemple",
            date_retrait="le 9 novembre",
        ),
    },
    "prepa_adjuris_suspendu": {
        "label": "Cours particuliers — accès suspendu (J+7)",
        "trigger": "Job horaire, 7 jours après le refus",
        "render": lambda: mail_prepa_adjuris_impaye(
            "suspendu", "L2 – Droit administratif", "https://invoice.stripe.com/exemple"
        ),
    },
    "discord_linked": {
        "label": "Confirmation de liaison Discord",
        "trigger": "Le bot valide le code de liaison",
        "render": lambda: mail_discord_linked("Jean", "jean#4021", "NAVIRE AI+"),
    },
    "password_changed": {
        "label": "Mot de passe modifié",
        "trigger": "POST /users/me/password (compte avec mot de passe)",
        "render": lambda: mail_password_changed("Jean"),
    },
    "password_set": {
        "label": "Mot de passe défini (compte Google/Facebook)",
        "trigger": "POST /users/me/password (compte sans mot de passe)",
        "render": lambda: mail_password_changed("Jean", was_set=True),
    },
    "ambassador_application": {
        "label": "Ambassadeur : candidature reçue",
        "trigger": "POST /ambassadors/apply",
        "render": lambda: mail_ambassador_application("Julie"),
    },
    "ambassador_approved": {
        "label": "Ambassadeur : candidature acceptée",
        "trigger": "Console : POST /ambassadors/admin/{id}/approve",
        "render": lambda: mail_ambassador_approved(
            "Julie", f"{FRONTEND_URL}/rejoindre?ref=JULIE-7K2", "2,00 €"
        ),
    },
    "ambassador_rejected": {
        "label": "Ambassadeur : candidature refusée",
        "trigger": "Console : POST /ambassadors/admin/{id}/reject",
        "render": lambda: mail_ambassador_rejected("Julie", "Profil incomplet."),
    },
    "prof_profil_publie": {
        "label": "Professeur : fiche publique en ligne",
        "trigger": "Console, onglet Prof. : fiche publiée",
        "render": lambda: mail_prof_profil_publie("Camille", "https://navire-ai.com/professeurs#camille-martin"),
    },
    "prof_profil_refuse": {
        "label": "Professeur : fiche publique à reprendre",
        "trigger": "Console, onglet Prof. : fiche refusée avec un motif",
        "render": lambda: mail_prof_profil_refuse("Camille", "Merci d'ajouter une photo plus nette."),
    },
    "ambassador_commission": {
        "label": "Ambassadeur : nouvelle commission",
        "trigger": "Webhook Stripe : inscription aux cours particuliers payée par un filleul",
        "render": lambda: mail_ambassador_commission("Julie", "marc_l2", "4,00 €"),
    },
    "parrainage_bienvenue": {
        "label": "Parrainage : lien activé",
        "trigger": "POST /parrainage/join",
        "render": lambda: mail_parrainage_bienvenue(
            "Julie", f"{FRONTEND_URL}/rejoindre?ref=JULIE-7K2", "5,00 €", "5,00 €"
        ),
    },
    "parrainage_recompense": {
        "label": "Parrainage : un ami a payé son inscription",
        "trigger": "Webhook Stripe : inscription aux cours particuliers payée par un filleul",
        "render": lambda: mail_parrainage_recompense("Julie", "marc_l2", "10,00 €", 14),
    },
    "parrainage_filleul": {
        "label": "Parrainage : réduction de l'ami invité",
        "trigger": "Webhook Stripe : l'ami paie sa première inscription",
        "render": lambda: mail_parrainage_filleul("marc_l2", "Julie", "5,00 €"),
    },
    "parrainage_credit": {
        "label": "Parrainage : récompense créditée sur Stripe",
        "trigger": "Job horaire, 14 jours après le paiement du filleul",
        "render": lambda: mail_parrainage_credit("Julie", "5,00 €"),
    },
}


def catalog() -> list[dict]:
    """Liste des emails connus, avec leur objet réel (données d'exemple)."""
    rows = []
    for key, entry in EMAIL_CATALOG.items():
        subject, _ = entry["render"]()
        rows.append({
            "key": key,
            "label": entry["label"],
            "trigger": entry["trigger"],
            "subject": subject,
        })
    return rows


def render_sample(key: str) -> tuple[str, str]:
    """(subject, html) d'un email du catalogue, rempli de données fictives."""
    entry = EMAIL_CATALOG.get(key)
    if not entry:
        raise KeyError(key)
    return entry["render"]()
