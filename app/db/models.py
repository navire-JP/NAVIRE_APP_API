from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    String,
    DateTime,
    Integer,
    Boolean,
    ForeignKey,
    Text,
    JSON,
    Float,
    Date,
    func,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from pgvector.sqlalchemy import Vector  # NAVIRE — colonne vectorielle RAG

from app.core.default_avatars import random_default_avatar_url
from app.db.database import Base


class QcmSession(Base):
    __tablename__ = "qcm_sessions"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)

    file_id: Mapped[int] = mapped_column(Integer, nullable=False)
    difficulty: Mapped[str] = mapped_column(String, nullable=False)  # easy|medium|hard
    pages: Mapped[str] = mapped_column(String, default="", nullable=False)

    status: Mapped[str] = mapped_column(String, default="generating", nullable=False)  # generating|ready|done|error
    current_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    error_message: Mapped[str] = mapped_column(Text, default="", nullable=False)

    questions = relationship("QcmQuestion", back_populates="session", cascade="all, delete-orphan")


class QcmQuestion(Base):
    __tablename__ = "qcm_questions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("qcm_sessions.id"), index=True, nullable=False)

    index: Mapped[int] = mapped_column(Integer, nullable=False)  # 0..4
    question: Mapped[str] = mapped_column(Text, nullable=False)

    choice_a: Mapped[str] = mapped_column(Text, nullable=False)
    choice_b: Mapped[str] = mapped_column(Text, nullable=False)
    choice_c: Mapped[str] = mapped_column(Text, nullable=False)
    choice_d: Mapped[str] = mapped_column(Text, nullable=False)

    correct_letter: Mapped[str] = mapped_column(String, nullable=False)  # A|B|C|D
    explanation: Mapped[str] = mapped_column(Text, nullable=False)

    answered: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    user_letter: Mapped[str] = mapped_column(String, default="", nullable=False)

    session = relationship("QcmSession", back_populates="questions")


# ============================================================
# QCM STATS HISTORY
# ============================================================

class QcmSessionHistory(Base):
    """
    Enregistre chaque session QCM complétée (ou abandonnée) pour le calcul
    des métriques utilisateur : streaks, taux de réussite, fichiers les plus
    utilisés, etc.

    TTL : supprimée automatiquement 6 mois après last_activity_at (APScheduler).
    """
    __tablename__ = "qcm_session_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )

    # Référence à la session QCM active (nullable : si session expirée et purgée)
    session_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)

    # Fichier source du QCM
    file_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    file_name: Mapped[str] = mapped_column(String(255), default="", nullable=False)  # snapshot du nom au moment de la session

    # Résultats bruts
    total_questions: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    correct_answers: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    wrong_answers: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Taux de réussite pré-calculé (0.0 → 1.0) pour éviter divisions répétées
    success_rate: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    # Une session compte pour le streak uniquement si elle est complète (5/5 questions répondues)
    is_complete: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Difficulté choisie (snapshot)
    difficulty: Mapped[str] = mapped_column(String(16), default="", nullable=False)  # easy|medium|hard

    # Timestamps — timezone-aware UTC
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Dernière activité sur cette entrée — sert de référence pour le TTL 6 mois
    last_activity_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )

    # Relation
    user: Mapped["User"] = relationship("User", back_populates="qcm_history")


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    email: Mapped[str] = mapped_column(String(320), unique=True, index=True, nullable=False)
    username: Mapped[str] = mapped_column(String(64), nullable=False)

    # NULL pour les comptes créés via Google/Facebook : ils n'ont pas de mot de
    # passe. Toute vérification doit donc tester la présence du hash avant
    # d'appeler verify_password().
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Adresse confirmée par un code envoyé par email, ou attestée par le
    # fournisseur OAuth (Google/Facebook ne renvoient que des adresses
    # vérifiées chez eux).
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    email_verified_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # Compte lié à un fournisseur : "google" | "facebook" | NULL.
    # oauth_sub est l'identifiant stable de l'utilisateur chez le fournisseur.
    oauth_provider: Mapped[str | None] = mapped_column(String(20), nullable=True)
    oauth_sub: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)

    newsletter_opt_in: Mapped[bool] = mapped_column(Boolean, default=False)
    university: Mapped[str | None] = mapped_column(String(120), nullable=True)
    study_level: Mapped[str | None] = mapped_column(String(120), nullable=True)

    # Photo de profil. À la création du compte, un des avatars prédéfinis
    # NAVIRE est tiré au hasard et enregistré ici (comme Discord) ; il est
    # remplacé par l'URL Cloudinary dès que l'utilisateur uploade sa photo.
    avatar_url: Mapped[str | None] = mapped_column(
        String(500), nullable=True, default=random_default_avatar_url
    )

    # Page profil (façon X) : bannière Cloudinary, courte bio et lien vers le
    # profil LinkedIn. NULL tant que l'élève ne les a pas renseignés.
    banner_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    bio: Mapped[str | None] = mapped_column(String(160), nullable=True)
    linkedin_url: Mapped[str | None] = mapped_column(String(300), nullable=True)

    score: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    grade: Mapped[str] = mapped_column(String(64), default="Primo", nullable=False)

    # Plan d'abonnement : free | membre | membre+ | prepa
    # Source de vérité = table subscriptions.
    # Ce champ est un cache dénormalisé pour éviter une jointure à chaque requête.
    # Il est mis à jour automatiquement par les helpers dans subscriptions.py.
    # NB : "prepa" est un plan à durée limitée (paiement unique). Voir
    # prepa_expires_at ci-dessous : à l'expiration, un job repasse à "free".
    plan: Mapped[str] = mapped_column(String(32), default="free", nullable=False)

    is_admin: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    elo: Mapped[int] = mapped_column(Integer, default=0, nullable=False, index=True)

    # Classement et page profil : les autres peuvent voir mes stats détaillées
    # (QCM, documents, deep work, rang). Le nom, l'Elo et les posts de veille
    # restent toujours visibles. Mode « privé » de la page profil = False.
    stats_public: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # ── Discord ──────────────────────────────────────────────────────────────
    discord_id: Mapped[str | None] = mapped_column(
        String(32), unique=True, nullable=True, index=True
    )
    discord_streak: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    discord_last_active: Mapped[datetime | None] = mapped_column(Date, nullable=True)
    discord_messages_pending: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    # ─────────────────────────────────────────────────────────────────────────

    # ── PrepaPasserelle ──────────────────────────────────────────────────────
    # Année choisie au checkout (L1 | L2 | L3). NULL si l'user n'a jamais
    # souscrit au programme prepa. Gate l'accès aux cours : un élève ne voit
    # que le contenu de SON année (course.annee == user.prepa_annee).
    prepa_annee: Mapped[str | None] = mapped_column(String(4), nullable=True)
    # Fin d'accès prepa (paiement unique → date de fin, ex. fin août).
    # À l'expiration, un job APScheduler repasse plan="prepa" → "free".
    prepa_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    # ─────────────────────────────────────────────────────────────────────────

    # Fin du parcours d'accueil (présentation, photo, Discord, Prép'AdJuris)
    # qui suit l'inscription. NULL tant qu'il n'est ni terminé ni passé.
    onboarding_completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # ============================================================
    # Relations
    # ============================================================
    flash_decks: Mapped[list["FlashDeck"]] = relationship(
        "FlashDeck",
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    files: Mapped[list["File"]] = relationship(
        "File",
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    qcm_history: Mapped[list["QcmSessionHistory"]] = relationship(
        "QcmSessionHistory",
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    subscription: Mapped["Subscription | None"] = relationship(
        "Subscription",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    veille_profile: Mapped["VeilleUserProfile | None"] = relationship(
        "VeilleUserProfile",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    # ============================================================
    # NavireCab
    # ============================================================
    cab_sessions: Mapped[list["CabSession"]] = relationship(
        "CabSession",
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    cab_results: Mapped[list["CabResult"]] = relationship(
        "CabResult",
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    # ============================================================
    # PrepaPasserelle
    # ============================================================
    prepa_submissions: Mapped[list["PrepaSubmission"]] = relationship(
        "PrepaSubmission",
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    # ============================================================
    # Prép'AdJuris
    # ============================================================
    prepa_adjuris_enrollments: Mapped[list["PrepaAdjurisEnrollment"]] = relationship(
        "PrepaAdjurisEnrollment",
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    # ============================================================
    # Deep work Discord
    # ============================================================
    deep_work_sessions: Mapped[list["DeepWorkSession"]] = relationship(
        "DeepWorkSession",
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class File(Base):
    __tablename__ = "files"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )

    filename_original: Mapped[str] = mapped_column(String(255), nullable=False)
    filename_stored: Mapped[str] = mapped_column(String(255), nullable=False)

    # chemin "complet" (au sens STORAGE_PATH), ex: /var/data/storage/UserFiles/1/uuid.pdf
    path: Mapped[str] = mapped_column(String(500), nullable=False)

    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)

    # TTL : free = now + 24h | membre/membre+ = NULL (pas d'expiration)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # ============================================================
    # Relations
    # ============================================================
    user: Mapped["User"] = relationship("User", back_populates="files")


# ============================================================
# FLASHCARDS
# ============================================================

class FlashDeck(Base):
    __tablename__ = "flash_decks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )

    title: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relations
    user: Mapped["User"] = relationship("User", back_populates="flash_decks")
    cards: Mapped[list["FlashCard"]] = relationship(
        "FlashCard",
        back_populates="deck",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class FlashCard(Base):
    __tablename__ = "flash_cards"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    deck_id: Mapped[int] = mapped_column(
        ForeignKey("flash_decks.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )

    front: Mapped[str] = mapped_column(Text, nullable=False)
    back: Mapped[str] = mapped_column(Text, nullable=False)

    # tags simple (string "tag1,tag2") pour V1 (on normalisera plus tard si besoin)
    tags: Mapped[str] = mapped_column(String(255), default="", nullable=False)

    # source_type: manual | pdf
    source_type: Mapped[str] = mapped_column(String(16), default="manual", nullable=False)
    source_file_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source_pages: Mapped[str] = mapped_column(String(64), default="", nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)

    deck: Mapped["FlashDeck"] = relationship("FlashDeck", back_populates="cards")


class FlashStudySession(Base):
    __tablename__ = "flash_study_sessions"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    deck_id: Mapped[int] = mapped_column(ForeignKey("flash_decks.id", ondelete="CASCADE"), index=True, nullable=False)

    # mode: classic | random | exam (V1: classic)
    mode: Mapped[str] = mapped_column(String(32), default="classic", nullable=False)

    total: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    current_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    order_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)   # {"card_ids":[...]}
    stats_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)   # {"correct":0,"wrong":0,...}

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


# ============================================================
# SCORING ELOS
# ============================================================

class EloEvent(Base):
    __tablename__ = "elo_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)

    source: Mapped[str] = mapped_column(String(32), nullable=False)      # "qcm" | "flashcards" | ...
    delta: Mapped[int] = mapped_column(Integer, nullable=False)          # +1 / -2 / ...
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)

    # idempotence / traçabilité
    session_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    question_index: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)

    meta: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)


# ============================================================
# ABONNEMENTS
# ============================================================

class Subscription(Base):
    """
    Table centrale des abonnements. Une ligne par utilisateur (UNIQUE sur user_id).
    On fait toujours un UPSERT (INSERT or UPDATE), jamais plusieurs lignes par user.

    Cycle de vie d'un plan :
      inscription  → plan="free",    status="active", stripe_*=NULL
      paiement OK  → plan="membre",  status="active", stripe_* remplis
      échec pmt    → status="past_due"  (grace period côté Stripe)
      résil/expiry → plan="free",    status="cancelled" ou "expired"
    """
    __tablename__ = "subscriptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,        # 1 seule ligne par user
        nullable=False,
        index=True,
    )

    # Grade actuel — doit toujours être en sync avec User.plan
    plan: Mapped[str] = mapped_column(String(20), default="free", nullable=False)
    # free | membre | membre+

    billing_cycle: Mapped[str | None] = mapped_column(String(10), nullable=True)
    # monthly | annual | NULL si free

    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)
    # active | cancelled | past_due | expired

    # ── Stripe (NULL jusqu'à la Phase 2) ──────────────────────
    stripe_customer_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    stripe_subscription_id: Mapped[str | None] = mapped_column(String(100), nullable=True, unique=True)

    # Période en cours (fournie par Stripe, NULL si free)
    current_period_start: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    current_period_end: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Rempli lors d'une résiliation volontaire
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relation
    user: Mapped["User"] = relationship("User", back_populates="subscription")


class PromoCode(Base):
    """
    Codes promo créés et gérés par les admins.

    discount_type="percent" → discount_value = pourcentage (ex: 20.0 = 20 %)
    discount_type="fixed"   → discount_value = montant en € (ex: 5.0 = 5 €)

    applies_to détermine sur quels cycles le code est valable :
      "monthly" | "annual" | "both" | NULL (= tous)

    Un code est épuisé quand uses_count >= max_uses (si max_uses non NULL).
    Un code expiré (expires_at < now) ne peut plus être utilisé.
    """
    __tablename__ = "promo_codes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)

    discount_type: Mapped[str] = mapped_column(String(10), nullable=False)
    # percent | fixed

    discount_value: Mapped[float] = mapped_column(Float, nullable=False)

    applies_to: Mapped[str | None] = mapped_column(String(20), nullable=True)
    # monthly | annual | both | NULL

    max_uses: Mapped[int | None] = mapped_column(Integer, nullable=True)    # NULL = illimité
    uses_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # NULL = pas d'expiration

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Admin qui a créé le code (NULL si supprimé)
    created_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    # Coupon Stripe correspondant (rempli en Phase 2)
    stripe_coupon_id: Mapped[str | None] = mapped_column(String(100), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relations
    redemptions: Mapped[list["PromoRedemption"]] = relationship(
        "PromoRedemption",
        back_populates="promo_code",
        cascade="all, delete-orphan",
    )


class PromoRedemption(Base):
    """
    Trace chaque utilisation d'un code promo par un utilisateur.
    Contrainte UNIQUE (user_id, promo_code_id) : un user ne peut pas
    utiliser le même code deux fois.
    """
    __tablename__ = "promo_redemptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    promo_code_id: Mapped[int] = mapped_column(
        ForeignKey("promo_codes.id"),
        nullable=False,
    )

    redeemed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relation
    promo_code: Mapped["PromoCode"] = relationship("PromoCode", back_populates="redemptions")


# ============================================================
# ABONNEMENTS EN ATTENTE (email inconnu au moment du paiement)
# ============================================================

class PendingSubscription(Base):
    """
    Enregistre un paiement Stripe dont l'email ne correspond à aucun
    compte NAVIRE existant au moment du webhook.

    Cycle de vie :
      1. checkout.session.completed → email inconnu → INSERT ici + mail Brevo
      2. L'user s'inscrit avec le même email → auth.py détecte → applique le plan → DELETE
      3. Job APScheduler → purge les lignes > 30 jours (paiement sans inscription)
    """
    __tablename__ = "pending_subscriptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    email: Mapped[str] = mapped_column(String(320), unique=True, nullable=False, index=True)

    plan: Mapped[str] = mapped_column(String(20), nullable=False)
    # "membre" | "membre+"

    billing_cycle: Mapped[str] = mapped_column(String(10), nullable=False)
    # "monthly" | "annual"

    stripe_subscription_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    stripe_customer_id: Mapped[str | None] = mapped_column(String(100), nullable=True)

    current_period_start: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    current_period_end: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    mail_sent: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


# ============================================================
# VEILLE JURIDIQUE (NavireActus)
# ============================================================

class VeilleSource(Base):
    """
    Whitelist des sources RSS fiables pour l'ingestion automatique.
    Gérée par les admins.
    """
    __tablename__ = "veille_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    name: Mapped[str] = mapped_column(String(120), nullable=False)
    # Ex: "Dalloz Actualité", "Légifrance", "Cour de cassation"

    url: Mapped[str] = mapped_column(String(500), nullable=False, unique=True)
    # URL du flux RSS

    category: Mapped[str] = mapped_column(String(50), default="general", nullable=False)
    # civil | penal | public | affaires | general

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    last_fetched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


class VeilleItem(Base):
    """
    Une carte d'actualité juridique générée à partir d'une source RSS.
    Contient le résumé IA (essentiel + impact).
    """
    __tablename__ = "veille_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    source_id: Mapped[int | None] = mapped_column(
        ForeignKey("veille_sources.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # Identifiant unique de l'article source (GUID RSS ou URL)
    external_id: Mapped[str] = mapped_column(String(500), unique=True, nullable=False, index=True)

    # Contenu affiché
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    essentiel: Mapped[str] = mapped_column(Text, nullable=False)
    # 2-3 phrases max, le cœur de l'actu

    impact: Mapped[str] = mapped_column(Text, nullable=False)
    # "Pourquoi c'est important" — 1-2 phrases

    category: Mapped[str] = mapped_column(String(50), default="general", nullable=False)
    # civil | penal | public | affaires | general

    source_url: Mapped[str] = mapped_column(String(500), nullable=False)
    # Lien vers l'article original

    source_name: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    # Snapshot du nom de la source au moment de l'ingestion

    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Date de publication originale (depuis le RSS)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )

    # Qui a posté l'actu (admin aujourd'hui ; professeurs et étudiants ensuite).
    # NULL : actu importée automatiquement (RSS) ou postée avant ce champ.
    author_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # Format : "actu" (résumé essentiel + impact, souvent importé) ou "article"
    # (texte rédigé sur NAVIRE par un doctorant vérifié ou l'équipe). Un
    # article garde un extrait en texte brut dans `essentiel` (listes, profil,
    # recherche) et son texte mis en forme dans `body_html`, nettoyé à
    # l'enregistrement (app/services/articles.py). Adresse publique :
    # navire-ai.com/actus/NA<id>.
    kind: Mapped[str] = mapped_column(String(16), default="actu", nullable=False, index=True)
    body_html: Mapped[str | None] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Adresse lisible : navire-ai.com/actus/<slug> (page CMS Framer). Posé à
    # la création à partir du titre, puis figé (app/services/seo.py).
    slug: Mapped[str | None] = mapped_column(String(120), unique=True, nullable=True)

    # Relation
    source: Mapped["VeilleSource | None"] = relationship("VeilleSource")
    author: Mapped["User | None"] = relationship("User", foreign_keys=[author_id])


class VeilleUserProfile(Base):
    """
    Profil de lecture d'un utilisateur pour la veille.
    Stocke le streak, les préférences de catégories, etc.
    """
    __tablename__ = "veille_user_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )

    # Streak actuel (jours consécutifs avec objectif atteint)
    streak: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Dernier jour où l'objectif a été atteint (pour calcul streak)
    last_goal_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Nombre total d'actus lues (all time)
    total_read: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Préférences de catégories (JSON: {"civil": 1.2, "penal": 0.8, ...})
    category_weights: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relation
    user: Mapped["User"] = relationship("User", back_populates="veille_profile")


class VeilleEvent(Base):
    """
    Enregistre chaque interaction utilisateur avec une carte.
    Sert au ranking personnalisé et aux analytics.
    """
    __tablename__ = "veille_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    item_id: Mapped[int] = mapped_column(
        ForeignKey("veille_items.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    event_type: Mapped[str] = mapped_column(String(20), nullable=False)
    # impression | read | skip | open (clic source)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )


class VeilleDailyState(Base):
    """
    Progression journalière d'un utilisateur.
    Reset chaque jour à minuit (ou créée à la demande).
    """
    __tablename__ = "veille_daily_states"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Date du jour (sans heure) — stockée comme datetime à 00:00 UTC
    date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)

    # Nombre d'actus lues ce jour
    read_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Objectif du jour (par défaut 5)
    goal: Mapped[int] = mapped_column(Integer, default=5, nullable=False)

    # Objectif atteint ?
    goal_reached: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


class VeilleBookmark(Base):
    """
    Actu mise de côté par un utilisateur (« À relire » dans l'embed Actualités).
    Une ligne par couple (user, actu) : enregistrer deux fois ne crée pas de doublon.
    """
    __tablename__ = "veille_bookmarks"
    __table_args__ = (UniqueConstraint("user_id", "item_id", name="uq_veille_bookmark_user_item"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    item_id: Mapped[int] = mapped_column(
        ForeignKey("veille_items.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


# ============================================================
# NAVIRECAB — Simulation cabinet d'avocat
# ============================================================

class CabSession(Base):
    """
    Session de simulation NavireCab en cours.
    Le dossier complet est stocké en JSON une fois généré.
    """
    __tablename__ = "cab_sessions"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )

    # Configuration de la session
    difficulty: Mapped[str] = mapped_column(String(20), default="medium", nullable=False)
    # easy | medium | hard

    support_type: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    # 1 = IA (génération complète), 2 = Template DB

    # Dossier généré (stocké en JSON complet)
    # Structure: {mail: {}, attachment: "", phases: [], meta: {}}
    dossier_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # État de la session
    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    # pending | ready | running | finished | abandoned

    current_phase: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    # 0 = pas encore commencé, 1-5 = phase en cours

    # Réponses utilisateur (JSON array)
    # [{phase: 0, choice: 2, ref_given: "Art. 1103", points: 3, correct: true}, ...]
    answers_json: Mapped[list | None] = mapped_column(JSON, nullable=True, default=list)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    # Quand l'user clique "Ouvrir le mail"

    finished_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Relations
    user: Mapped["User"] = relationship("User", back_populates="cab_sessions")


class CabDossierTemplate(Base):
    """
    Templates de dossiers pour Support 2 (sans IA).
    Gérés par les admins, peuvent être désactivés.
    """
    __tablename__ = "cab_dossier_templates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Identifiant unique du template
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    # Ex: "contrat_vente_01", "rc_magasin_01"

    title: Mapped[str] = mapped_column(String(200), nullable=False)
    # Titre affiché (ex: "Retard de livraison - SAS TechDistrib")

    # Métadonnées
    theme: Mapped[str] = mapped_column(String(100), nullable=False)
    # contrats | responsabilité | sociétés | travail | etc.

    difficulty: Mapped[str] = mapped_column(String(20), default="medium", nullable=False)
    # easy | medium | hard

    branch: Mapped[str] = mapped_column(String(100), default="", nullable=False)
    # droit civil | droit des affaires | droit pénal | etc.

    # Contenu complet du dossier (JSON)
    # {mail: {subject, from, body}, attachment: "...", phases: [...]}
    content_json: Mapped[dict] = mapped_column(JSON, nullable=False)

    # Stats d'utilisation
    times_used: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    avg_score: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Activation
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


class CabResult(Base):
    """
    Historique des sessions terminées.
    Permet de suivre la progression long terme de l'utilisateur.
    """
    __tablename__ = "cab_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )

    # Référence session (non FK car session peut être purgée)
    session_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)

    # Config de la session (snapshot)
    difficulty: Mapped[str] = mapped_column(String(20), nullable=False)
    support_type: Mapped[int] = mapped_column(Integer, nullable=False)
    theme: Mapped[str] = mapped_column(String(100), default="", nullable=False)
    template_code: Mapped[str | None] = mapped_column(String(50), nullable=True)

    # Résultats
    score_raw: Mapped[int] = mapped_column(Integer, nullable=False)
    # Points bruts (0-25 pour 5 phases avec bonus)

    score_20: Mapped[float] = mapped_column(Float, nullable=False)
    # Note normalisée /20

    mention: Mapped[str] = mapped_column(String(50), default="", nullable=False)
    # insuffisant | fragile | passable | assez bien | bien | très bien | excellent

    correct_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    # Nombre de bonnes réponses (0-5)

    ref_bonus_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    # Nombre de bonus références obtenus

    # Détail des réponses (copie de answers_json)
    answers_json: Mapped[list | None] = mapped_column(JSON, nullable=True)

    # Durée de la session
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )

    # Relations
    user: Mapped["User"] = relationship("User", back_populates="cab_results")

# ============================================================
# PREPASSERELLE — Programme d'été (cours + exercices encadrés)
# ============================================================

class PrepaCourse(Base):
    """
    Un cours = une matière d'une année donnée (ex: "Droit constitutionnel" en L1).
    Contenu curé par l'admin, en lecture seule pour l'élève. Contient plusieurs
    PDF de leçons (PrepaCourseFile).

    L'accès est gaté côté router par :
        user.plan == "prepa"  ET  user.prepa_annee == course.annee.
    """
    __tablename__ = "prepa_courses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    annee: Mapped[str] = mapped_column(String(4), nullable=False, index=True)
    # L1 | L2 | L3

    titre: Mapped[str] = mapped_column(String(200), nullable=False)
    # Nom de la matière (ex: "Droit des obligations")

    description: Mapped[str] = mapped_column(Text, default="", nullable=False)

    # Ordre d'affichage dans la liste des cours de l'année
    ordre: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Publié = visible par les élèves. Permet de produire au fil de l'eau :
    # on remplit semaine par semaine sans tout exposer d'un coup.
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relations
    files: Mapped[list["PrepaCourseFile"]] = relationship(
        "PrepaCourseFile",
        back_populates="course",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="PrepaCourseFile.ordre",
    )


class PrepaCourseFile(Base):
    """
    Un PDF de leçon rattaché à un cours. Stocké sur le disque persistant via
    app/core/prepa_storage.py (dossier PREPA_COURSES_DIR/<course_id>/).
    Les champs filename_* / path / size_bytes mappent exactement le dict
    renvoyé par save_prepa_pdf().
    """
    __tablename__ = "prepa_course_files"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    course_id: Mapped[int] = mapped_column(
        ForeignKey("prepa_courses.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )

    titre: Mapped[str] = mapped_column(String(200), nullable=False)
    # Titre de la leçon (ex: "Leçon 1 : la formation du contrat")

    filename_original: Mapped[str] = mapped_column(String(255), nullable=False)
    filename_stored: Mapped[str] = mapped_column(String(255), nullable=False)
    path: Mapped[str] = mapped_column(String(500), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)

    ordre: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relation
    course: Mapped["PrepaCourse"] = relationship("PrepaCourse", back_populates="files")


class PrepaExercise(Base):
    """
    Un exercice hebdomadaire (1 à 6) pour une année donnée. L'élève dépose sa
    copie (PrepaSubmission), corrigée et notée individuellement.

    Le sujet est visible dès publication ; le corrigé-type n'est révélé qu'une
    fois corrige_published passé à True (en général après la deadline).
    Les exercices ne sont PAS rattachés à un cours précis : ils sont rangés par
    année et par semaine (offre : 1 exercice / semaine pendant 6 semaines).
    """
    __tablename__ = "prepa_exercises"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    annee: Mapped[str] = mapped_column(String(4), nullable=False, index=True)
    # L1 | L2 | L3

    week_number: Mapped[int] = mapped_column(Integer, nullable=False)
    # 1 à 6

    titre: Mapped[str] = mapped_column(String(200), nullable=False)
    consigne: Mapped[str] = mapped_column(Text, default="", nullable=False)
    # Type d'exo + instructions (ex: "Fiche d'arrêt — Cass. civ. 1re, 29 mai 2024")

    # ── Sujet (PDF déposé par l'admin) ───────────────────────
    subject_filename_original: Mapped[str | None] = mapped_column(String(255), nullable=True)
    subject_filename_stored: Mapped[str | None] = mapped_column(String(255), nullable=True)
    subject_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    subject_size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # ── Corrigé-type (PDF, révélé après la deadline) ─────────
    corrige_filename_original: Mapped[str | None] = mapped_column(String(255), nullable=True)
    corrige_filename_stored: Mapped[str | None] = mapped_column(String(255), nullable=True)
    corrige_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    corrige_size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)

    corrige_published: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Date limite de rendu — alimente les carrés "devoir" du calendrier
    due_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    is_published: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relations
    submissions: Mapped[list["PrepaSubmission"]] = relationship(
        "PrepaSubmission",
        back_populates="exercise",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class PrepaSubmission(Base):
    """
    Le dépôt d'un élève pour un exercice. Stocké via prepa_storage.py dans
    PREPA_SUBMISSIONS_DIR/<user_id>/. Reçoit ensuite une note /20 et un
    feedback saisis par le correcteur.

    Règle métier : un seul dépôt par (user, exercice). Le router fait un UPSERT
    (un nouveau dépôt remplace l'ancien + supprime l'ancien fichier disque),
    même logique que les redemptions de codes promo (contrainte gérée applicativement).
    """
    __tablename__ = "prepa_submissions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    exercise_id: Mapped[int] = mapped_column(
        ForeignKey("prepa_exercises.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )

    # ── Copie déposée (PDF) ──────────────────────────────────
    filename_original: Mapped[str] = mapped_column(String(255), nullable=False)
    filename_stored: Mapped[str] = mapped_column(String(255), nullable=False)
    path: Mapped[str] = mapped_column(String(500), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)

    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # ── Correction (remplie par le correcteur) ───────────────
    status: Mapped[str] = mapped_column(String(20), default="submitted", nullable=False)
    # submitted | corrected

    note: Mapped[float | None] = mapped_column(Float, nullable=True)
    # Note /20

    feedback: Mapped[str] = mapped_column(Text, default="", nullable=False)
    corrected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relations
    user: Mapped["User"] = relationship("User", back_populates="prepa_submissions")
    exercise: Mapped["PrepaExercise"] = relationship("PrepaExercise", back_populates="submissions")


# ============================================================
# NAVIRE - IA juridique etudiante (RAG)
# ============================================================

class NavireChunk(Base):
    """
    Un chunk de texte source vectorisé pour le RAG de NAVIRE.

    source_type : "cours" | "actu" | "pdf_user"
        - "cours"    -> découpe de PrepaCourseFile (cours L1/L2/L3 + méthodo)
        - "actu"     -> une VeilleItem (title + essentiel + impact)
        - "pdf_user" -> découpe d'un File uploadé par un utilisateur

    owner_user_id : NULL pour tout contenu global (cours, actus).
        Rempli UNIQUEMENT pour les chunks issus des PDF perso d'un
        utilisateur ("pdf_user"). Le retrieval DOIT filtrer par
        (owner_user_id IS NULL OR owner_user_id == current_user.id)
        — jamais d'exception, c'est la garantie de confidentialité
        entre utilisateur X et Y.

    source_id : id de l'objet d'origine (PrepaCourseFile.id, VeilleItem.id,
        File.id) — permet de retrouver / re-ingérer / citer la source.

    embedding : liste de floats sérialisée en JSON (fallback pré-pgvector).
        Dimension attendue : 1536 (text-embedding-3-small).
    """
    __tablename__ = "navire_chunks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    source_type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    source_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)

    # NULL = contenu global (cours, actus). Rempli seulement pour pdf_user.
    owner_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )

    # Filtre pédagogique (L1|L2|L3) — NULL si non applicable (actu, pdf_user)
    annee: Mapped[str | None] = mapped_column(String(4), nullable=True, index=True)

    content: Mapped[str] = mapped_column(Text, nullable=False)
    # Texte brut du chunk (ce qui est injecté dans le prompt si retenu)

    embedding: Mapped[list] = mapped_column(Vector(1536), nullable=False)
    # 1536 = dimension de text-embedding-3-small. Colonne pgvector native,
    # utilisée directement par l'opérateur <=> (distance cosinus) en SQL.

    extra: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    # Métadonnées libres pour la citation : titre du cours, source_url actu,
    # nom du fichier PDF, etc. Ex: {"titre": "Leçon 3 : la formation du contrat"}

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


class NavireConversation(Base):
    """
    Historique de conversation NAVIRE par utilisateur.

    Une ligne = UNE conversation (pas un message). `messages` contient
    la liste complète des tours (user + assistant) en JSON.

    Rétention : on ne garde que les 10 dernières conversations par user
    (purge applicative au moment de la création d'une 11e — voir
    app/services/navire_chat.py::_enforce_conversation_retention).
    """
    __tablename__ = "navire_conversations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )

    title: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    # Résumé auto (ex: 1res mots de la 1re question) pour affichage liste

    messages: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    # [{"role": "user"|"assistant", "content": "...", "at": "iso datetime"}, ...]

    mode: Mapped[str] = mapped_column(String(20), default="chat", nullable=False)
    # chat | cas_pratique | note_synthese  (préprompt utilisé)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )

    # Relation
    user: Mapped["User"] = relationship("User")


# ============================================================
# PRÉP'ADJURIS — soutien scolaire par matière (Stripe + Discord)
# ============================================================

class PrepaAdjurisEnrollment(Base):
    """
    Une inscription active à une matière Prép'AdJuris. Un user peut avoir
    plusieurs lignes actives en parallèle (une par matière souscrite) —
    structurellement différent de PREPASSERELLE (User.plan == "prepa"), qui
    ne gère qu'une année unique par plan.

    Deux points structurants :

    - user_id est NULLABLE. Le paiement part d'un formulaire public : on ne
      peut pas exiger d'être connecté (l'embed est dans une iframe et ne peut
      pas lire le token du site parent). Si l'email ne correspond à aucun
      compte NAVIRE au moment du paiement, la ligne est créée sans user_id et
      rattachée à l'inscription du compte — même patron que
      PendingSubscription / activate_pending_subscription dans auth.py.
      email est donc TOUJOURS rempli : c'est lui la clé de rattachement.

    - stripe_subscription_id n'est PAS unique. Un Checkout Session ne peut
      créer qu'UN abonnement : si l'étudiant prend 3 matières d'un coup, les
      3 lignes partagent le même abonnement Stripe (à 3 items).
    """
    __tablename__ = "prepa_adjuris_enrollments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=True
    )

    email: Mapped[str | None] = mapped_column(String(320), nullable=True, index=True)
    # Email du payeur — sert à rattacher la ligne au compte NAVIRE créé après coup.

    matiere_key: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    # une des clés de PREPA_PRICES

    stripe_subscription_id: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    stripe_customer_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    stripe_schedule_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    # ID du Subscription Schedule (une phase par mois facturé)

    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)
    # active | payment_failed (impayé, accès conservé 7 jours) |
    # suspendu (impayé > 7 jours, accès retiré) | cancelled | expired

    # ── Facturation au prorata des séances (voir prepa_adjuris_billing.py) ──
    inscrit_le: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Instant de l'inscription : base de tous les recalculs. NULL = inscription
    # antérieure à la facturation par séance (« historique », non recalculée).

    echeancier: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    # Echeancier.to_dict() : séance prépayée, séances par mois, crédits.

    echeancier_statut: Mapped[str | None] = mapped_column(String(20), nullable=True)
    # ok | erreur (échéancier Stripe non créé) | a_resynchroniser

    impaye_depuis: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    impaye_relance_le: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Premier échec de paiement non régularisé, et date de la relance J+5.

    source: Mapped[str | None] = mapped_column(String(10), nullable=True)
    # "stripe" (paiement) | "admin" (accès accordé à la main) | NULL (legacy)

    classe_id: Mapped[int | None] = mapped_column(
        ForeignKey("prepa_adjuris_classes.id", ondelete="SET NULL"), nullable=True, index=True
    )
    # Groupe de la matière, choisi dans la console. NULL = premier groupe
    # actif de la matière (voir app/services/professeurs.py).
    professeur_ref_id: Mapped[int | None] = mapped_column(
        ForeignKey("prepa_adjuris_professeurs.id", ondelete="SET NULL"), nullable=True, index=True
    )
    # Professeur dont la fiche publique a amené l'inscription (bouton
    # « S'inscrire à la Prép'AdJuris » d'une fiche). NULL = inscription directe.

    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Échéance d'un accès accordé à la main (source="admin"). NULL pour un
    # accès payé (Stripe) — celui-ci n'expire que par annulation/impayé.

    # ── Engagement et résiliation par l'élève (paramètres du profil) ──
    engagement_mois: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # Engagement minimal accepté au paiement (PREPA_ENGAGEMENT_MOIS à cette
    # date). NULL = inscription antérieure à l'engagement : aucun.
    resiliation_demandee_le: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resiliation_effet_le: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Résiliation demandée depuis le profil : l'échéancier est arrêté au
    # dernier mois dû ; l'accès prend fin à resiliation_effet_le (dernier
    # prélèvement), appliqué par le job horaire.

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    # Relation
    user: Mapped["User"] = relationship("User", back_populates="prepa_adjuris_enrollments")


class PrepaAdjurisRessource(Base):
    """PDF déposé pour une matière AdJuris, ou pour le bloc méthodo commun
    d'un niveau (matiere_key NULL)."""
    __tablename__ = "prepa_adjuris_ressources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    niveau: Mapped[str] = mapped_column(String(4), nullable=False, index=True)
    matiere_key: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    # NULL = ressource du bloc méthodo commun au niveau

    titre: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)

    filename_original: Mapped[str] = mapped_column(String(255), nullable=False)
    filename_stored: Mapped[str] = mapped_column(String(255), nullable=False)
    path: Mapped[str] = mapped_column(String(500), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)

    ordre: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Déposée par un chargé de TD pour son groupe (espace /professeurs) :
    # seuls les étudiants de ce groupe la voient. NULL = toute la matière.
    classe_id: Mapped[int | None] = mapped_column(
        ForeignKey("prepa_adjuris_classes.id", ondelete="CASCADE"), nullable=True, index=True
    )
    uploaded_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )


class PrepaAdjurisSeance(Base):
    """Cours daté (visio/Discord) pour une matière AdJuris, ou séance commune
    à tout un niveau (matiere_key NULL — ex: la séance offerte du 10 septembre)."""
    __tablename__ = "prepa_adjuris_seances"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    niveau: Mapped[str] = mapped_column(String(4), nullable=False, index=True)
    matiere_key: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)

    titre: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    date_debut: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    duree_minutes: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    lien: Mapped[str] = mapped_column(String(500), default="", nullable=False)

    statut: Mapped[str] = mapped_column(String(20), default="prevue", nullable=False)
    # prevue | annulee

    date_initiale: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Date prévue avant le premier déplacement (NULL = jamais déplacée) :
    # l'emploi du temps de l'espace Prépa affiche « déplacée du … ».

    def deplacer(self, nouvelle: datetime) -> None:
        """Change la date en gardant la date d'origine (premier déplacement).
        Revenir à la date d'origine efface la trace du déplacement."""
        def utc(dt: datetime) -> datetime:
            return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)

        if self.date_debut is not None and utc(nouvelle) == utc(self.date_debut):
            return
        if self.date_initiale is None and self.date_debut is not None:
            self.date_initiale = self.date_debut
        elif self.date_initiale is not None and utc(nouvelle) == utc(self.date_initiale):
            self.date_initiale = None
        self.date_debut = nouvelle

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    # Colonne présente en prod depuis une version antérieure (NOT NULL) :
    # sans elle dans le modèle, tout INSERT de séance échouait.
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        nullable=False,
    )


class AdjurisPromoCode(Base):
    """
    Code promo appliqué au tarif d'inscription (one_time) Prép'AdJuris.

    Contrairement à PromoCode (subscriptions), ce n'est pas une réduction
    en % ou en € fixe sur un prix Stripe existant : override_price_cents
    remplace intégralement le prix facturé, matière par matière, via un
    price_data dynamique côté Stripe Checkout (voir _creer_checkout_session).
    Le montant récurrent (mensualités après le trial) n'est jamais concerné —
    seule l'inscription (séance de septembre) l'est.

    Le code s'applique à toutes les matières du panier au moment du checkout :
    pas de scope par matiere_key, un seul code vaut pour toute l'offre AdJuris.
    """
    __tablename__ = "adjuris_promo_codes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)

    override_price_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    # Prix exact facturé par matière quand ce code est utilisé (en centimes).

    max_uses: Mapped[int | None] = mapped_column(Integer, nullable=True)    # NULL = illimité
    uses_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # NULL = pas d'expiration

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    created_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


class DiscordLinkCode(Base):
    """
    Code de liaison à usage unique servant à authentifier un utilisateur sur
    Discord. Consommé par le Modal du bot, qui exige le triplet
    (identifiant du compte, email, code) — voir app/services/discord_link.py,
    seul endroit où ces codes sont générés et vérifiés.
    """
    __tablename__ = "discord_link_codes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )

    # Format "AJ" + 6 chiffres (ex. AJ601405). Volontairement non unique en
    # base : l'espace n'est que d'un million de valeurs, et l'unicité utile est
    # (user_id, code) — un code ne vaut que pour le compte qui l'a demandé.
    code: Mapped[str] = mapped_column(String(16), nullable=False, index=True)

    # "profile"  → bouton de la page profil, valable quelques minutes
    # "purchase" → envoyé par email à l'achat, valable plusieurs jours
    source: Mapped[str] = mapped_column(String(16), default="profile", nullable=False)

    # Essais ratés. Au-delà du seuil le code est consommé : six chiffres ne
    # résistent au balayage que si le nombre de tentatives est borné.
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class PrepaAdjurisMatiere(Base):
    """
    Cours Prép'AdJuris créé depuis la console (onglet AdJuris → Cours) :
    matière, niveau, semestre, année universitaire et période. À la création,
    le produit et ses deux Prices Stripe (mensuel + inscription) sont créés
    automatiquement ; le cours rejoint alors PREPA_PRICES et l'offre du site
    (voir app/services/prepa_adjuris_catalogue.py).

    `key` est la clé technique (matiere_key) partout ailleurs : figée une
    fois créée. Une ligne dont la clé est une matière historique de
    prepa_adjuris_config la surcharge (période, ouverture, nom).
    """
    __tablename__ = "prepa_adjuris_matieres"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    key: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)

    niveau: Mapped[str] = mapped_column(String(4), nullable=False, index=True)   # L1…M2
    # Discipline de l'offre Cours particuliers (PREPA_DISCIPLINES) : droit, eco…
    discipline: Mapped[str] = mapped_column(String(16), default="droit", server_default="droit", nullable=False)
    nom: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)

    semestre: Mapped[str | None] = mapped_column(String(2), nullable=True)       # S1 | S2
    annee: Mapped[str | None] = mapped_column(String(9), nullable=True)          # 2026-2027
    date_debut: Mapped[datetime | None] = mapped_column(Date, nullable=True)
    date_fin: Mapped[datetime | None] = mapped_column(Date, nullable=True)

    # Créneau habituel (Paris) : sert au calendrier de secours et à la
    # génération des séances de la période.
    jour_semaine: Mapped[int | None] = mapped_column(Integer, nullable=True)     # lundi = 0
    heure: Mapped[str | None] = mapped_column(String(5), nullable=True)          # "21:00"
    duree_minutes: Mapped[int] = mapped_column(Integer, default=60, nullable=False)

    ouvert: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    ordre: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    stripe_product_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    price_recurring: Mapped[str | None] = mapped_column(String(100), nullable=True)
    price_one_time: Mapped[str | None] = mapped_column(String(100), nullable=True)
    stripe_erreur: Mapped[str | None] = mapped_column(Text, nullable=True)

    discord_role_id: Mapped[str | None] = mapped_column(String(32), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc), nullable=False,
    )

    def vers_registre(self) -> dict:
        creneau = None
        if self.jour_semaine is not None and self.heure:
            creneau = (int(self.jour_semaine), self.heure, int(self.duree_minutes or 60))
        return {
            "key": self.key, "nom": self.nom, "description": self.description or "",
            "discipline": self.discipline or "droit",
            "semestre": self.semestre, "annee": self.annee,
            "date_debut": self.date_debut, "date_fin": self.date_fin,
            "ouvert": self.ouvert, "ordre": self.ordre, "creneau": creneau,
            "stripe_product_id": self.stripe_product_id,
            "price_recurring": self.price_recurring, "price_one_time": self.price_one_time,
            "discord_role_id": self.discord_role_id,
        }


class PrepaAdjurisInscription(Base):
    """
    Pré-inscription déposée via le formulaire public du site (embed HTML).

    C'est une manifestation d'intérêt, PAS un paiement : elle précède le
    checkout Stripe et n'ouvre aucun accès. Elle sert à remplir les 10 places
    par matière et à recontacter les étudiants.

    Une seule ligne par email (upsert applicatif dans le router) : une
    nouvelle soumission avec le même email met à jour la ligne existante et
    fusionne les matières, plutôt que d'empiler des doublons.
    """
    __tablename__ = "prepa_adjuris_inscriptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    prenom: Mapped[str] = mapped_column(String(80), nullable=False)
    nom: Mapped[str] = mapped_column(String(80), nullable=False)
    email: Mapped[str] = mapped_column(String(320), unique=True, nullable=False, index=True)

    niveau: Mapped[str] = mapped_column(String(4), nullable=False, index=True)
    # L1 | L2 | L3

    matieres: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    # liste de matiere_key (mêmes clés que PREPA_PRICES)

    # Saisi sur la page de paiement Stripe (ou le formulaire du site).
    telephone: Mapped[str | None] = mapped_column(String(30), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

class EmailVerification(Base):
    """
    Code à 6 chiffres envoyé pour prouver qu'une adresse email appartient bien
    à la personne qui s'inscrit. Une ligne par adresse, réécrite à chaque
    nouvel envoi : il n'existe jamais qu'un seul code valide par adresse.

    La ligne survit à la vérification (verified_at renseigné) le temps que
    l'inscription se termine, puis est purgée par le job de nettoyage.
    """

    __tablename__ = "email_verifications"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    email: Mapped[str] = mapped_column(String(320), unique=True, index=True, nullable=False)

    # Le code n'est jamais stocké en clair : une fuite de base ne doit pas
    # permettre de valider des adresses.
    code_hash: Mapped[str] = mapped_column(String(255), nullable=False)

    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Horodatage du dernier envoi, pour le délai anti-spam entre deux demandes.
    last_sent_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )


# ============================================================
# DEEP WORK — sessions de travail en vocal Discord
# ============================================================

class DeepWorkSession(Base):
    """
    Une session = un passage dans le salon vocal deep work.

    Créée quand le membre rejoint le vocal, clôturée quand il le quitte. Le
    temps fait foi côté serveur : `started_at` est posé à la création,
    `duration_seconds` calculé à la clôture, jamais envoyé par le bot.

    Cycle de vie de `status` :
      active    — le membre est actuellement dans le vocal
      completed — session terminée normalement, comptée dans les stats
      discarded — passage trop court (< MIN_SESSION_SECONDS), hors stats
      stale     — session laissée ouverte par un redémarrage du bot ; sa durée
                  réelle est inconnue, donc exclue des stats

    Seules les sessions `completed` alimentent les statistiques du profil.
    """

    __tablename__ = "deep_work_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )

    # Doublon de users.discord_id au moment de la session : permet de retrouver
    # les sessions même si le compte est délié puis relié à un autre Discord.
    discord_id: Mapped[str] = mapped_column(String(32), default="", nullable=False, index=True)
    guild_id: Mapped[str] = mapped_column(String(32), default="", nullable=False)
    channel_id: Mapped[str] = mapped_column(String(32), default="", nullable=False)

    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Objectif choisi dans le MP (20 | 60 | 90 | 120 minutes).
    # NULL = session libre : l'utilisateur n'a pas répondu, ou a choisi
    # explicitement de travailler sans objectif.
    goal_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    goal_set_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    goal_reached: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    goal_reached_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    status: Mapped[str] = mapped_column(String(16), default="active", nullable=False, index=True)

    # Message privé qui affiche le chronomètre — mémorisé pour pouvoir le
    # retrouver/éditer sans garder l'état uniquement en mémoire du bot.
    dm_message_id: Mapped[str] = mapped_column(String(32), default="", nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    user: Mapped["User"] = relationship("User", back_populates="deep_work_sessions")


# ============================================================
# PROGRAMME AMBASSADEUR — parrainage Prép'AdJuris
# ============================================================
#
# Un étudiant candidate (/ambassadeur), un admin valide sa candidature depuis
# la console, puis il partage un lien /rejoindre?ref=CODE. Chaque prospect
# venu par ce lien et qui paie son inscription Prép'AdJuris lui rapporte une
# commission unique (app/services/ambassadors.py), versée à la main par
# virement : aucune automatisation Stripe côté paiement des ambassadeurs.

class Ambassador(Base):
    """
    Candidature puis statut d'ambassadeur. Une ligne par compte NAVIRE.

    Cycle de vie de `status` :
      pending   — candidature envoyée, en attente de la console
      approved  — validée : le lien de parrainage est actif
      rejected  — refusée (rejection_reason) ; l'étudiant peut recandidater
      suspended — lien coupé par un admin ; les commissions déjà acquises
                  restent dues
    """

    __tablename__ = "ambassadors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True, nullable=False
    )

    # Code du lien de parrainage (ex. JULIE-7K2). Généré à la validation,
    # jamais avant : un code n'existe que pour un ambassadeur approuvé.
    code: Mapped[str | None] = mapped_column(String(32), unique=True, index=True, nullable=True)

    # Nom montré au prospect sur la page /rejoindre (« Julie t'invite »).
    # Choisi par l'ambassadeur : on n'expose jamais son nom complet ni son email.
    display_name: Mapped[str] = mapped_column(String(40), nullable=False)

    prenom: Mapped[str] = mapped_column(String(80), nullable=False)
    nom: Mapped[str] = mapped_column(String(80), nullable=False)
    telephone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    university: Mapped[str | None] = mapped_column(String(120), nullable=True)
    study_level: Mapped[str | None] = mapped_column(String(120), nullable=True)

    # Réponses libres du formulaire de candidature.
    motivation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    reseaux: Mapped[str] = mapped_column(Text, default="", nullable=False)

    # IBAN pour le virement des commissions. Lu uniquement par la console ;
    # l'ambassadeur n'en revoit que les 4 derniers caractères.
    iban: Mapped[str | None] = mapped_column(String(34), nullable=True)

    status: Mapped[str] = mapped_column(String(16), default="pending", nullable=False, index=True)

    terms_version: Mapped[str] = mapped_column(String(16), default="", nullable=False)
    terms_accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    applied_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    decided_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    rejection_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # Visites de la page /rejoindre avec ce code (statistique, pas de traçage
    # individuel).
    clicks: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    user: Mapped["User"] = relationship("User", foreign_keys=[user_id])


class AmbassadorReferral(Base):
    """
    Un prospect rattaché à un ambassadeur. Premier code utilisé = seul code
    retenu : une ligne par compte, et une par email (le formulaire public paie
    sans compte, le rattachement se fait alors sur l'adresse).
    """

    __tablename__ = "ambassador_referrals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    ambassador_id: Mapped[int] = mapped_column(
        ForeignKey("ambassadors.id", ondelete="CASCADE"), index=True, nullable=False
    )
    referred_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), unique=True, index=True, nullable=True
    )
    referred_email: Mapped[str] = mapped_column(String(320), unique=True, index=True, nullable=False)

    # register | oauth | checkout | formulaire
    source: Mapped[str] = mapped_column(String(16), default="register", nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True
    )

    referred_user: Mapped["User | None"] = relationship("User", foreign_keys=[referred_user_id])


class AmbassadorCommission(Base):
    """
    Commission due pour une inscription Prép'AdJuris payée par un filleul.
    Unique par Checkout Session : un event Stripe relivré n'en crée pas deux.

    Cycle de vie de `status` :
      pending   — due ; versable à partir de available_at (délai de
                  rétractation, pendant lequel un remboursement l'annule)
      paid      — virement fait (paid_at, paid_reference)
      cancelled — paiement remboursé ou annulation manuelle
    """

    __tablename__ = "ambassador_commissions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    ambassador_id: Mapped[int] = mapped_column(
        ForeignKey("ambassadors.id", ondelete="CASCADE"), index=True, nullable=False
    )
    referral_id: Mapped[int | None] = mapped_column(
        ForeignKey("ambassador_referrals.id", ondelete="SET NULL"), index=True, nullable=True
    )

    amount_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    matiere_keys: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    stripe_checkout_session_id: Mapped[str] = mapped_column(
        String(100), unique=True, index=True, nullable=False
    )
    stripe_payment_intent_id: Mapped[str | None] = mapped_column(String(100), index=True, nullable=True)

    status: Mapped[str] = mapped_column(String(16), default="pending", nullable=False, index=True)
    available_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    paid_reference: Mapped[str | None] = mapped_column(String(120), nullable=True)
    cancelled_reason: Mapped[str | None] = mapped_column(String(200), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True
    )

    referral: Mapped["AmbassadorReferral | None"] = relationship("AmbassadorReferral")


# ============================================================
# Parrainage étudiant (Prép'AdJuris)
# ============================================================

class Parrain(Base):
    """
    Élève Prép'AdJuris inscrit au programme de parrainage. Une ligne par
    compte. Pas de candidature : le lien est actif dès l'inscription
    (conditions acceptées). Règles : app/services/parrainage.py.

    Cycle de vie de `status` :
      active    — le lien enregistre des filleuls et des récompenses
      suspended — lien coupé par un admin ; les récompenses acquises restent
                  créditées
    """

    __tablename__ = "parrains"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True, nullable=False
    )

    # Code du lien (ex. JULIE-7K2), unique avec ceux des ambassadeurs : les
    # deux programmes partagent la page /rejoindre?ref=CODE.
    code: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)

    # Nom montré à l'ami sur la page /rejoindre (« Julie t'invite »).
    display_name: Mapped[str] = mapped_column(String(40), nullable=False)

    status: Mapped[str] = mapped_column(String(16), default="active", nullable=False, index=True)

    terms_version: Mapped[str] = mapped_column(String(16), default="", nullable=False)
    terms_accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Visites de la page /rejoindre avec ce code.
    clicks: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    suspended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    user: Mapped["User"] = relationship("User", foreign_keys=[user_id])


class ParrainageFilleul(Base):
    """
    Un ami rattaché à un parrain. Premier code utilisé = seul code retenu,
    tous programmes confondus (un filleul d'ambassadeur n'est pas filleul
    d'un parrain, et inversement).
    """

    __tablename__ = "parrainage_filleuls"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    parrain_id: Mapped[int] = mapped_column(
        ForeignKey("parrains.id", ondelete="CASCADE"), index=True, nullable=False
    )
    referred_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), unique=True, index=True, nullable=True
    )
    referred_email: Mapped[str] = mapped_column(String(320), unique=True, index=True, nullable=False)

    # register | oauth | checkout | claim
    source: Mapped[str] = mapped_column(String(16), default="register", nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True
    )

    referred_user: Mapped["User | None"] = relationship("User", foreign_keys=[referred_user_id])


class ParrainageRecompense(Base):
    """
    Récompense due au parrain quand son filleul paie sa première inscription
    (une seule par filleul). Elle est créditée automatiquement sur le solde
    client Stripe du parrain, qui la déduit de ses prochains prélèvements.
    Unique par Checkout Session.

    Cycle de vie de `status` :
      pending   — due ; créditée par le job horaire à partir de available_at
                  (délai de rétractation, pendant lequel un remboursement
                  l'annule). Passé ce délai, elle reste pending tant que le
                  crédit Stripe n'a pas réussi (last_error).
      credited  — crédit Stripe fait (credited_at, stripe_balance_transaction_id)
      cancelled — paiement remboursé ou annulation manuelle
    """

    __tablename__ = "parrainage_recompenses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    parrain_id: Mapped[int] = mapped_column(
        ForeignKey("parrains.id", ondelete="CASCADE"), index=True, nullable=False
    )
    filleul_id: Mapped[int | None] = mapped_column(
        ForeignKey("parrainage_filleuls.id", ondelete="SET NULL"), index=True, nullable=True
    )

    amount_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    matiere_keys: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    stripe_checkout_session_id: Mapped[str] = mapped_column(
        String(100), unique=True, index=True, nullable=False
    )
    stripe_payment_intent_id: Mapped[str | None] = mapped_column(String(100), index=True, nullable=True)

    status: Mapped[str] = mapped_column(String(16), default="pending", nullable=False, index=True)
    available_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    credited_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    stripe_customer_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    stripe_balance_transaction_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    last_error: Mapped[str | None] = mapped_column(String(300), nullable=True)
    cancelled_reason: Mapped[str | None] = mapped_column(String(200), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True
    )

    filleul: Mapped["ParrainageFilleul | None"] = relationship("ParrainageFilleul")


class ParrainageReductionFilleul(Base):
    """
    Réduction offerte au filleul (l'ami invité) à son premier paiement : un
    crédit sur son solde client Stripe, déduit de ses prochains prélèvements.
    Créditée tout de suite par le webhook (le job horaire réessaie en cas
    d'échec). Une seule par filleul, unique par Checkout Session.

    status : pending (crédit à faire) | credited | cancelled
    """

    __tablename__ = "parrainage_reductions_filleul"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    parrain_id: Mapped[int] = mapped_column(
        ForeignKey("parrains.id", ondelete="CASCADE"), index=True, nullable=False
    )
    filleul_id: Mapped[int] = mapped_column(
        ForeignKey("parrainage_filleuls.id", ondelete="CASCADE"), index=True, nullable=False
    )

    amount_cents: Mapped[int] = mapped_column(Integer, nullable=False)

    stripe_checkout_session_id: Mapped[str] = mapped_column(
        String(100), unique=True, index=True, nullable=False
    )
    stripe_payment_intent_id: Mapped[str | None] = mapped_column(String(100), index=True, nullable=True)
    # Client Stripe du paiement du filleul : c'est lui qui reçoit le crédit.
    stripe_customer_id: Mapped[str | None] = mapped_column(String(100), nullable=True)

    status: Mapped[str] = mapped_column(String(16), default="pending", nullable=False, index=True)
    credited_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    stripe_balance_transaction_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    last_error: Mapped[str | None] = mapped_column(String(300), nullable=True)
    cancelled_reason: Mapped[str | None] = mapped_column(String(200), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True
    )

    filleul: Mapped["ParrainageFilleul"] = relationship("ParrainageFilleul")


# ============================================================
# NAVIRE Lib — cours, dissertations, points de passage
# ============================================================

class LibDocument(Base):
    """
    Cours (ou dissertation, fiche, cas pratique) importé d'un .docx / .pdf par
    la console. `content` garde les blocs produits par
    app/services/lib_parser.py : {"blocks": [...], "plan": [...], "stats": {...}}.
    Le fichier d'origine reste sur le disque (source_path) pour un ré-import.
    """
    __tablename__ = "lib_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    kind: Mapped[str] = mapped_column(String(20), default="cours", nullable=False, index=True)
    # cours | fiche | fiche_arret | commentaire | dissertation | cas_pratique | prepa | perso (fichier de l'élève)
    niveau: Mapped[str] = mapped_column(String(10), default="", nullable=False, index=True)
    matiere: Mapped[str] = mapped_column(String(120), default="", nullable=False)

    titre: Mapped[str] = mapped_column(String(200), nullable=False)
    sous_titre: Mapped[str] = mapped_column(String(400), default="", nullable=False)
    kicker: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    maj: Mapped[str] = mapped_column(String(120), default="", nullable=False)  # « À jour au … »
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    # Image de l'encart dans la bibliothèque (Cloudinary), posée à gauche avec
    # un fondu vers le texte. Vide : encart sans image.
    image_url: Mapped[str] = mapped_column(String(500), default="", nullable=False)

    content: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    source_filename: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    source_path: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Elo minimal pour ouvrir le document en Lib+ (0 = libre)
    elo_requis: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Réservé à NAVIRE Lib+ (abonnés NAVIRE AI, NAVIRE AI+ ou AdJuris) : absent
    # de NAVIRE Lib, la version en simple consultation.
    is_plus: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    # Lisible en entier sans compte (visiteur). Faux : le visiteur lit le
    # début, puis l'embed floute la page et propose de créer un compte.
    # Accès d'un document (console) : « libre » (sans_compte), « compte »
    # (par défaut), « membre » (is_plus). Voir lib.acces_doc().
    sans_compte: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Document personnel : un PDF de « Mes fichiers » (files.id), lu dans Lib
    # par son propriétaire seul. Créé vide à la synchronisation, découpé en
    # blocs à la première ouverture (content == {}).
    owner_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=True
    )
    source_file_id: Mapped[int | None] = mapped_column(
        ForeignKey("files.id", ondelete="CASCADE"), unique=True, nullable=True
    )
    # Document Prép'AdJuris (kind "prepa") : le PDF d'une ressource de l'espace
    # Prépa (matière, méthodo, ou dépôt d'un chargé de TD), lu dans Lib comme un
    # cours par les seuls étudiants qui y ont accès. Créé à la synchronisation,
    # découpé en blocs à la première ouverture.
    prepa_ressource_id: Mapped[int | None] = mapped_column(
        ForeignKey("prepa_adjuris_ressources.id", ondelete="CASCADE"), unique=True, nullable=True
    )

    ordre: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)

    # Adresse lisible : navire-ai.com/lib/<slug> (page CMS Framer). Documents
    # de la bibliothèque commune seulement ; suit le titre tant que le
    # document est en brouillon, figé ensuite (app/services/seo.py).
    slug: Mapped[str | None] = mapped_column(String(120), unique=True, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    checkpoints: Mapped[list["LibCheckpoint"]] = relationship(
        "LibCheckpoint",
        back_populates="document",
        cascade="all, delete-orphan",
        order_by="LibCheckpoint.anchor_block",
    )


class LibCheckpoint(Base):
    """
    Point de passage : la suite du document (blocs après anchor_block) reste
    floutée tant que l'élève n'a pas atteint `elo_requis` et obtenu
    `seuil_pct` % des points aux questions.

    questions : [{id, type: "qcm"|"courte", question, choices?, answer?,
                  accepted?, points, explication}]
    """
    __tablename__ = "lib_checkpoints"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    document_id: Mapped[int] = mapped_column(
        ForeignKey("lib_documents.id", ondelete="CASCADE"), index=True, nullable=False
    )

    anchor_block: Mapped[int] = mapped_column(Integer, nullable=False)
    titre: Mapped[str] = mapped_column(String(200), default="", nullable=False)

    elo_requis: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    seuil_pct: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    recompense_elo: Mapped[int] = mapped_column(Integer, default=10, nullable=False)

    questions: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    source: Mapped[str] = mapped_column(String(20), default="auto", nullable=False)  # tableau|paragraphes|ia|manuel
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    document: Mapped["LibDocument"] = relationship("LibDocument", back_populates="checkpoints")


class LibProgress(Base):
    """Résultat d'un élève à un point de passage (une ligne par couple)."""
    __tablename__ = "lib_progress"
    __table_args__ = (UniqueConstraint("user_id", "checkpoint_id", name="uq_lib_progress_user_checkpoint"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    document_id: Mapped[int] = mapped_column(
        ForeignKey("lib_documents.id", ondelete="CASCADE"), index=True, nullable=False
    )
    checkpoint_id: Mapped[int] = mapped_column(
        ForeignKey("lib_checkpoints.id", ondelete="CASCADE"), index=True, nullable=False
    )

    passed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    best_score_pct: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_score_pct: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    elo_gagne: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    # Passé sans réussir, après LIB_ESSAIS_MAX échecs : la suite est ouverte,
    # sans Elo.
    skipped: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    passed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_attempt_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )


class LibFavori(Base):
    """Document NAVIRE Lib mis en favori par un élève : épinglé en tête de sa bibliothèque."""
    __tablename__ = "lib_favoris"
    __table_args__ = (UniqueConstraint("user_id", "document_id", name="uq_lib_favori_user_document"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    document_id: Mapped[int] = mapped_column(
        ForeignKey("lib_documents.id", ondelete="CASCADE"), index=True, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )


# ============================================================
# Professeurs (chargés de TD) — espace /professeurs
# ============================================================
# Règles et calculs : app/services/professeurs.py.

class PrepaAdjurisClasse(Base):
    """
    Groupe d'étudiants d'une matière AdJuris, avec son salon Discord et ses
    liens. Une matière peut avoir plusieurs groupes ; un étudiant sans groupe
    choisi est dans le premier groupe actif de sa matière.
    """
    __tablename__ = "prepa_adjuris_classes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    matiere_key: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    nom: Mapped[str] = mapped_column(String(120), nullable=False)

    discord_url: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    # Salon vocal du groupe (identifiant Discord) : la présence y est relevée
    # pendant les cours lancés depuis #cours-start. Vide = pas de relevé.
    discord_vocal_id: Mapped[str] = mapped_column(String(32), default="", server_default="", nullable=False)
    # Autres liens du groupe : [{"label": "Drive", "url": "https://…"}]
    liens: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )


class PrepaAdjurisProfesseur(Base):
    """
    Professeur attaché par un admin dans la console. Une ligne par compte.
    status : active | suspendu (plus d'accès à l'espace, affectations gardées).
    """
    __tablename__ = "prepa_adjuris_professeurs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True, nullable=False
    )

    grade: Mapped[str] = mapped_column(String(64), default="ChargéTD", nullable=False)
    prenom: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    nom: Mapped[str] = mapped_column(String(80), default="", nullable=False)

    status: Mapped[str] = mapped_column(String(16), default="active", nullable=False, index=True)

    created_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    user: Mapped["User"] = relationship("User", foreign_keys=[user_id])
    affectations: Mapped[list["PrepaAdjurisAffectation"]] = relationship(
        "PrepaAdjurisAffectation",
        back_populates="professeur",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class ProfProfil(Base):
    """
    Fiche publique d'un professeur (page /professeurs#slug). Règles :
    app/services/prof_profils.py.

    Les colonnes de contenu portent la version PUBLIÉE ; `brouillon` porte la
    version que le professeur édite, en attente de validation. La fiche est
    visible du public dès sa première publication (publie_le), tant qu'elle
    n'est pas masquée et que le professeur est actif.
    etat : brouillon | en_attente | publie | refuse (suit le brouillon).
    """
    __tablename__ = "prof_profils"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    professeur_id: Mapped[int] = mapped_column(
        ForeignKey("prepa_adjuris_professeurs.id", ondelete="CASCADE"), unique=True, index=True, nullable=False
    )
    slug: Mapped[str | None] = mapped_column(String(100), unique=True, index=True, nullable=True)

    nom_complet_public: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    photo_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    statut_pro: Mapped[str] = mapped_column(String(32), default="", nullable=False)
    poste: Mapped[str] = mapped_column(String(160), default="", nullable=False)
    experience_annees: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # [{"diplome": "...", "etablissement": "...", "annee": "2021"}]
    formation: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    linkedin_url: Mapped[str | None] = mapped_column(String(300), nullable=True)

    brouillon: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    etat: Mapped[str] = mapped_column(String(16), default="brouillon", nullable=False, index=True)
    motif_refus: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    soumis_le: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    verifie_le: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    verifie_par_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    masque: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    ordre: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    publie_le: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    professeur: Mapped["PrepaAdjurisProfesseur"] = relationship("PrepaAdjurisProfesseur")


class PrepaAdjurisAffectation(Base):
    """
    Un professeur sur un groupe, avec sa rémunération. Par séance du groupe :
    remu_seance_cents + remu_etudiant_cents × étudiants inscrits.
    """
    __tablename__ = "prepa_adjuris_affectations"
    __table_args__ = (
        UniqueConstraint("professeur_id", "classe_id", name="uq_prepa_adjuris_affectation"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    professeur_id: Mapped[int] = mapped_column(
        ForeignKey("prepa_adjuris_professeurs.id", ondelete="CASCADE"), index=True, nullable=False
    )
    classe_id: Mapped[int] = mapped_column(
        ForeignKey("prepa_adjuris_classes.id", ondelete="CASCADE"), index=True, nullable=False
    )

    remu_seance_cents: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    remu_etudiant_cents: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    # Extra (cours prolongé au-delà de l'heure, voir app/services/cours_live.py) :
    # montant versé au professeur par étudiant resté et facturé.
    remu_extra_etudiant_cents: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    professeur: Mapped["PrepaAdjurisProfesseur"] = relationship(
        "PrepaAdjurisProfesseur", back_populates="affectations"
    )
    classe: Mapped["PrepaAdjurisClasse"] = relationship("PrepaAdjurisClasse")


class PrepaAdjurisRemuneration(Base):
    """
    Pilotage manuel de la rémunération d'une affectation pour un mois (pas de
    Stripe : le versement se fait par virement). montant_cents fixé par un
    admin remplace le montant calculé ; NULL = montant calculé. Au versement,
    le montant versé est figé dans montant_cents.
    """
    __tablename__ = "prepa_adjuris_remunerations"
    __table_args__ = (
        UniqueConstraint("affectation_id", "mois", name="uq_prepa_adjuris_remuneration"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    affectation_id: Mapped[int] = mapped_column(
        ForeignKey("prepa_adjuris_affectations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    mois: Mapped[str] = mapped_column(String(7), nullable=False, index=True)   # AAAA-MM

    montant_cents: Mapped[int | None] = mapped_column(Integer, nullable=True)
    note: Mapped[str] = mapped_column(String(300), default="", nullable=False)

    verse_le: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reference: Mapped[str | None] = mapped_column(String(120), nullable=True)

    updated_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


# ============================================================
# Cours en direct et extras — salon Discord #cours-start
# ============================================================
# Règles et calculs : app/services/cours_live.py.

class PrepaAdjurisCours(Base):
    """
    Un cours lancé par un professeur depuis Discord. L'heure de cours démarre
    au clic ; au-delà, le cours entre en extra. Un extra ajouté (possible une
    fois l'extra dépassé de 10 minutes) fait compter le cours 1 h 30 et
    facture un supplément à chaque étudiant resté.
    statut : en_cours | termine
    """
    __tablename__ = "prepa_adjuris_cours"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    classe_id: Mapped[int] = mapped_column(
        ForeignKey("prepa_adjuris_classes.id", ondelete="CASCADE"), index=True, nullable=False
    )
    matiere_key: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    professeur_id: Mapped[int] = mapped_column(
        ForeignKey("prepa_adjuris_professeurs.id", ondelete="CASCADE"), index=True, nullable=False
    )
    seance_id: Mapped[int | None] = mapped_column(
        ForeignKey("prepa_adjuris_seances.id", ondelete="SET NULL"), nullable=True
    )
    # Séance de l'agenda la plus proche du lancement, s'il y en a une.

    statut: Mapped[str] = mapped_column(String(16), default="en_cours", nullable=False, index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    extra_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Instant où le professeur a ajouté l'extra. NULL = pas d'extra.
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cloture_auto: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    duree_comptee_minutes: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    # 60, ou 90 avec un extra.
    presence_releve_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Dernier relevé du salon vocal par le bot (app/services/presences.py).
    cree_par_admin: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0", nullable=False)
    # Cours ajouté après coup dans la console (oublié sur Discord).

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    classe: Mapped["PrepaAdjurisClasse"] = relationship("PrepaAdjurisClasse")
    professeur: Mapped["PrepaAdjurisProfesseur"] = relationship("PrepaAdjurisProfesseur")
    eleves: Mapped[list["PrepaAdjurisCoursEleve"]] = relationship(
        "PrepaAdjurisCoursEleve",
        back_populates="cours",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="PrepaAdjurisCoursEleve.id",
    )


class PrepaAdjurisCoursEleve(Base):
    """
    Un étudiant du groupe au moment où l'extra est ajouté. Le professeur
    retire ceux qui partent (retire_le) ; les autres sont facturés à la fin.
    facturation : NULL (rien à facturer) | a_facturer | facture |
    sans_paiement (accès sans abonnement Stripe : à régler à la main) | erreur
    """
    __tablename__ = "prepa_adjuris_cours_eleves"
    __table_args__ = (
        UniqueConstraint("cours_id", "enrollment_id", name="uq_prepa_adjuris_cours_eleve"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    cours_id: Mapped[int] = mapped_column(
        ForeignKey("prepa_adjuris_cours.id", ondelete="CASCADE"), index=True, nullable=False
    )
    enrollment_id: Mapped[int | None] = mapped_column(
        ForeignKey("prepa_adjuris_enrollments.id", ondelete="SET NULL"), index=True, nullable=True
    )
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    nom: Mapped[str] = mapped_column(String(170), default="", nullable=False)
    discord_id: Mapped[str | None] = mapped_column(String(32), nullable=True)

    retire_le: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    extra_cents: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    facturation: Mapped[str | None] = mapped_column(String(16), nullable=True, index=True)
    stripe_invoice_item_id: Mapped[str | None] = mapped_column(String(100), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    cours: Mapped["PrepaAdjurisCours"] = relationship("PrepaAdjurisCours", back_populates="eleves")


class PrepaPresence(Base):
    """
    Présence d'une personne à un cours (PrepaAdjurisCours). Règles :
    app/services/presences.py.

    Relevée par le bot dans le salon vocal du groupe pendant le cours
    (secondes cumulées ; présent au-delà du seuil), puis corrigeable par le
    professeur (48 h) ou la console. Une correction fixe `present` : les
    relevés suivants ne le recalculent plus.
    source : discord | prof | admin
    user_id NULL : membre Discord sans compte NAVIRE relié (affiché, jamais
    compté) ou inscription payée sans compte (marquée à la main).
    """
    __tablename__ = "prepa_presences"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    cours_id: Mapped[int] = mapped_column(
        ForeignKey("prepa_adjuris_cours.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True
    )
    enrollment_id: Mapped[int | None] = mapped_column(
        ForeignKey("prepa_adjuris_enrollments.id", ondelete="SET NULL"), nullable=True
    )
    discord_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    nom: Mapped[str] = mapped_column(String(170), default="", nullable=False)
    secondes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    present: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    source: Mapped[str] = mapped_column(String(16), default="discord", nullable=False)
    modifie_par_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    modifie_le: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    cours: Mapped["PrepaAdjurisCours"] = relationship("PrepaAdjurisCours")


# ============================================================
# Devoirs Prép'AdJuris — rendus par les étudiants dans NAVIRE Lib (vue Prépa)
# ============================================================

class PrepaAdjurisDevoir(Base):
    """
    Copie (PDF) déposée par un étudiant pour une matière, depuis la vue Prépa
    de NAVIRE Lib. Le groupe (classe_id) est figé au dépôt : ce sont les
    professeurs de ce groupe qui la voient dans leur espace (onglet Devoirs),
    la commentent, la notent et peuvent joindre une copie corrigée.
    statut : depose | corrige
    """
    __tablename__ = "prepa_adjuris_devoirs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    matiere_key: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    classe_id: Mapped[int | None] = mapped_column(
        ForeignKey("prepa_adjuris_classes.id", ondelete="SET NULL"), index=True, nullable=True
    )

    titre: Mapped[str] = mapped_column(String(200), nullable=False)
    message: Mapped[str] = mapped_column(Text, default="", nullable=False)  # mot de l'étudiant

    filename_original: Mapped[str] = mapped_column(String(255), nullable=False)
    filename_stored: Mapped[str] = mapped_column(String(255), nullable=False)
    path: Mapped[str] = mapped_column(String(500), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)

    statut: Mapped[str] = mapped_column(String(16), default="depose", nullable=False, index=True)
    commentaire: Mapped[str] = mapped_column(Text, default="", nullable=False)
    note: Mapped[str] = mapped_column(String(40), default="", nullable=False)  # « 14/20 », « B+ »…

    # Copie corrigée (PDF) jointe par le professeur, facultative.
    correction_filename: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    correction_path: Mapped[str] = mapped_column(String(500), default="", nullable=False)

    corrige_par_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    corrige_le: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    contenu: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    # La copie mise en forme par NAVIRE (app/services/copies.py) :
    # {"blocs": [{"id", "t", "runs": [[texte, gras, italique]], "text"}]}.
    # NULL = pas encore lue (copie déposée avant la mise en forme).

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    annotations: Mapped[list["PrepaAdjurisAnnotation"]] = relationship(
        "PrepaAdjurisAnnotation",
        back_populates="devoir",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="PrepaAdjurisAnnotation.id",
    )


class PrepaAdjurisAnnotation(Base):
    """
    Révision ou commentaire du correcteur sur un passage de la copie
    (bloc + positions dans le texte du bloc).

    type :
      commentaire  passage commenté (texte = le commentaire)
      surligne     passage surligné (texte = commentaire facultatif)
      correction   passage barré, remplacé par `texte` s'il n'est pas vide ;
                   debut == fin : `texte` inséré à cet endroit
    L'étudiant les voit une fois la correction rendue (devoir « corrige »),
    dans sa copie en ligne et dans les exports .docx (révisions et
    commentaires Word) et .pdf.
    """
    __tablename__ = "prepa_adjuris_annotations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    devoir_id: Mapped[int] = mapped_column(
        ForeignKey("prepa_adjuris_devoirs.id", ondelete="CASCADE"), index=True, nullable=False
    )
    auteur_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    type: Mapped[str] = mapped_column(String(16), nullable=False)
    bloc: Mapped[str] = mapped_column(String(16), nullable=False)
    debut: Mapped[int] = mapped_column(Integer, nullable=False)
    fin: Mapped[int] = mapped_column(Integer, nullable=False)
    citation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    texte: Mapped[str] = mapped_column(Text, default="", nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    devoir: Mapped["PrepaAdjurisDevoir"] = relationship("PrepaAdjurisDevoir", back_populates="annotations")


class PrepaEpreuve(Base):
    """
    Contrôle / épreuve planifié par un professeur pour un groupe : type
    (dissertation, commentaire d'arrêt, cas pratique, fiche d'arrêt), sujet
    (texte et/ou PDF), durée, date d'ouverture et durée de disponibilité
    (« persistance ») : les étudiants peuvent la commencer entre ouvre_le et
    ferme_le ; une fois commencée, le chrono court sa durée entière.
    Règles : app/services/epreuves.py.
    """
    __tablename__ = "prepa_epreuves"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    classe_id: Mapped[int] = mapped_column(
        ForeignKey("prepa_adjuris_classes.id", ondelete="CASCADE"), index=True, nullable=False
    )
    cree_par_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    type: Mapped[str] = mapped_column(String(20), nullable=False)
    titre: Mapped[str] = mapped_column(String(200), nullable=False)
    sujet: Mapped[str] = mapped_column(Text, default="", nullable=False)
    sujet_filename: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    sujet_path: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    duree_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    ouvre_le: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    ferme_le: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )


class PrepaEpreuveSession(Base):
    """
    Une épreuve chronométrée lancée par un étudiant : épreuve planifiée
    (epreuve_id) ou entraînement libre (epreuve_id NULL). Le chrono part de
    started_at, côté serveur. La copie rendue est un devoir (devoir_id).
    """
    __tablename__ = "prepa_epreuve_sessions"
    __table_args__ = (UniqueConstraint("epreuve_id", "user_id", name="uq_prepa_epreuve_session"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    epreuve_id: Mapped[int | None] = mapped_column(
        ForeignKey("prepa_epreuves.id", ondelete="SET NULL"), index=True, nullable=True
    )
    type: Mapped[str] = mapped_column(String(20), nullable=False)
    titre: Mapped[str] = mapped_column(String(200), nullable=False)
    matiere_key: Mapped[str] = mapped_column(String(64), nullable=False)
    sujet: Mapped[str] = mapped_column(Text, default="", nullable=False)
    duree_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    rendu_le: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    devoir_id: Mapped[int | None] = mapped_column(
        ForeignKey("prepa_adjuris_devoirs.id", ondelete="SET NULL"), nullable=True
    )
    abandonnee: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    # Copie en cours de saisie dans NAVIRE (écran d'épreuve) : {"blocs": [...],
    # "notes": "…", "saved_at": iso}, enregistrée au fil de l'eau.
    brouillon: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )


class PrepaSuivi(Base):
    """Cours NAVIRE Lib qu'un étudiant suit dans son espace Prépa
    (« Suivre dans Prépa » depuis Lib)."""
    __tablename__ = "prepa_suivis"
    __table_args__ = (UniqueConstraint("user_id", "document_id", name="uq_prepa_suivi"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    document_id: Mapped[int] = mapped_column(
        ForeignKey("lib_documents.id", ondelete="CASCADE"), index=True, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )


# ============================================================
# Mails de la console — envois groupés rédigés par un admin
# ============================================================
# Règles (destinataires, mise en forme, envoi Brevo) : app/services/mailing.py.

class MailCampaign(Base):
    """
    Un mail rédigé dans la console admin et envoyé à une ou plusieurs
    catégories de destinataires (ambassadeurs, professeurs, une matière…).

    status : draft (brouillon, modifiable) | sending (envoi en cours) |
             sent | partial (une partie des lots refusée par Brevo) | failed

    Les pièces jointes sont gardées en base (base64) : un brouillon doit
    pouvoir être repris tel quel, PJ comprises. Leur taille est plafonnée
    (voir mailing.MAX_ATTACHMENTS_BYTES).
    """
    __tablename__ = "mail_campaigns"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    subject: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    body: Mapped[str] = mapped_column(Text, default="", nullable=False)
    # Texte saisi par l'admin (mise en forme légère, voir mailing.render_body).

    segments: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    # Clés de catégories : ["ambassadeurs", "matiere:L1_intro_au_droit", …]

    attachments: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    # [{"name": "planning.pdf", "size": 12345, "content_b64": "…"}]

    extra_recipients: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    # Adresses ajoutées à la main ou importées (Excel, CSV, Google Forms), en
    # plus des catégories : [{"email": "…", "prenom": "…", "nom": "…"}].

    invite_signup: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    # Les destinataires sans compte NAVIRE reçoivent, sous le message, une
    # invitation à créer leur compte gratuit (même adresse email).

    status: Mapped[str] = mapped_column(String(16), default="draft", nullable=False, index=True)

    recipients_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    sent_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    failed_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    sent_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    # L'admin qui a cliqué « Envoyer » : c'est lui qui signe le mail.

    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


# ============================================================
# Catégories de profil (universités, niveaux d'études)
# ============================================================

class MetaOption(Base):
    """
    Une entrée des listes déroulantes de l'inscription et du profil :
    université (kind="university") ou niveau d'études (kind="study_level").

    Gérées depuis la console (/admin/options). La table est remplie au premier
    accès avec les préréglages historiques (app/routers/meta.py), puis la
    console en devient la seule source.

    requires_verification : le niveau n'est pas déclaratif (ex. « Doctorant »).
    Le choisir ouvre une demande (StatusVerification) ; le niveau et son badge
    ne sont appliqués au compte qu'après validation dans la console.
    """

    __tablename__ = "meta_options"
    __table_args__ = (UniqueConstraint("kind", "label", name="uq_meta_options_kind_label"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    kind: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    label: Mapped[str] = mapped_column(String(120), nullable=False)
    position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Une option désactivée disparaît des listes, sans toucher aux comptes
    # qui l'ont déjà.
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    requires_verification: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    # Pastille affichée sur le profil une fois la demande validée (ex. « Doctorant »).
    badge: Mapped[str | None] = mapped_column(String(40), nullable=True)
    # Ce que l'élève doit fournir pour être validé (affiché dans le formulaire).
    verification_hint: Mapped[str | None] = mapped_column(String(300), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )


class StatusVerification(Base):
    """
    Demande de statut vérifié (ex. doctorant), validée à la main dans la console.

    Cycle de vie de `status` :
      pending   — envoyée, en attente de la console
      approved  — validée : study_level et badge appliqués au compte
      rejected  — refusée (rejection_reason) ; l'élève peut redemander
      revoked   — retirée après coup par un admin
    """

    __tablename__ = "status_verifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    option_id: Mapped[int | None] = mapped_column(
        ForeignKey("meta_options.id", ondelete="SET NULL"), nullable=True, index=True
    )
    # Copie du libellé et du badge au moment de la demande : l'option peut
    # être renommée ou supprimée ensuite.
    label: Mapped[str] = mapped_column(String(120), nullable=False)
    badge: Mapped[str | None] = mapped_column(String(40), nullable=True)

    status: Mapped[str] = mapped_column(String(16), default="pending", nullable=False, index=True)

    # Justificatif libre (établissement, école doctorale, directeur de thèse…)
    message: Mapped[str] = mapped_column(Text, default="", nullable=False)
    # Pièce jointe facultative (carte étudiante, attestation), sur Cloudinary.
    proof_url: Mapped[str | None] = mapped_column(String(500), nullable=True)

    rejection_reason: Mapped[str | None] = mapped_column(String(300), nullable=True)
    reviewed_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    user: Mapped["User"] = relationship("User", foreign_keys=[user_id])


# ============================================================
# Crédits NAVIRE AI (modèles Avancé / Expert)
# ============================================================

class NavireCreditEvent(Base):
    """
    Mouvement de crédits NAVIRE AI. Le solde du mois se calcule :
      crédits du plan (limits.py) + bonus du mois − dépenses du mois.

    delta < 0 : question posée à un modèle payant (tier, model, conversation)
    delta > 0 : crédits offerts par un admin (valables le mois en cours)
    period    : mois concerné, "AAAA-MM" (UTC) : le solde repart chaque mois.
    """

    __tablename__ = "navire_credit_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    period: Mapped[str] = mapped_column(String(7), index=True, nullable=False)
    delta: Mapped[int] = mapped_column(Integer, nullable=False)
    kind: Mapped[str] = mapped_column(String(16), nullable=False)  # usage | bonus
    tier: Mapped[str | None] = mapped_column(String(16), nullable=True)
    model: Mapped[str | None] = mapped_column(String(64), nullable=True)
    conversation_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    reason: Mapped[str | None] = mapped_column(String(200), nullable=True)
    granted_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True
    )


# ============================================================
# Avis affichés sur la page d'accueil (embeds/landing_avis.html)
# ============================================================

class LandingAvis(Base):
    """
    Avis saisi à la main depuis la console (onglet « Avis ») et relié à un
    vrai compte NAVIRE : le nom et la photo affichés sont ceux du compte, ils
    suivent donc ses changements.

    mention : sous-titre facultatif (ex. « L2 · Paris 1 ») ; vide, la page
              reprend le niveau et la fac du compte.
    active  : un avis masqué reste en base mais ne s'affiche plus.
    position: ordre d'affichage (croissant).
    """

    __tablename__ = "landing_avis"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    texte: Mapped[str] = mapped_column(Text, nullable=False)
    note: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    mention: Mapped[str | None] = mapped_column(String(80), nullable=True)
    position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    user: Mapped["User"] = relationship("User", foreign_keys=[user_id])


# ============================================================
# Posts des élèves, abonnements entre élèves, posts enregistrés
# ============================================================

class UserPost(Base):
    """
    Post court écrit par un élève (100 caractères au plus), affiché sur son
    profil (et plus tard dans /feed). Peut porter une image et un document
    (un devoir à partager, PDF ou Word), hébergés sur Cloudinary.
    """

    __tablename__ = "user_posts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    author_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    text: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    doc_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    doc_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    doc_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True, nullable=False
    )

    author: Mapped["User"] = relationship("User", foreign_keys=[author_id])


class UserFollow(Base):
    """`follower_id` suit `followed_id`. Une ligne par couple."""

    __tablename__ = "user_follows"
    __table_args__ = (UniqueConstraint("follower_id", "followed_id", name="uq_user_follow"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    follower_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    followed_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )


class UserPostSave(Base):
    """Post d'élève enregistré par un utilisateur. Une ligne par couple."""

    __tablename__ = "user_post_saves"
    __table_args__ = (UniqueConstraint("user_id", "post_id", name="uq_user_post_save"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    post_id: Mapped[int] = mapped_column(
        ForeignKey("user_posts.id", ondelete="CASCADE"), index=True, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )


# ============================================================
# Accueil de l'élève (embeds/home.html) : annonces et événements
# ============================================================

class HomeAnnonce(Base):
    """
    Encart « Annonces » de l'accueil, réglé depuis la console (onglet
    « Accueil ») : un titre posé sur une image de fond, un sous-titre
    facultatif et un bouton.

    audience : tous | prepa (inscrits Prép'AdJuris) | non_prepa
    debut / fin : fenêtre d'affichage facultative (vide = sans limite).
    active : une annonce masquée reste en base mais ne s'affiche plus.
    position : ordre du carrousel (croissant).
    """

    __tablename__ = "home_annonces"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    titre: Mapped[str] = mapped_column(String(140), nullable=False)
    sous_titre: Mapped[str] = mapped_column(String(240), default="", nullable=False)
    image_url: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    bouton_label: Mapped[str] = mapped_column(String(40), default="", nullable=False)
    bouton_url: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    audience: Mapped[str] = mapped_column(String(16), default="tous", nullable=False)
    debut: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    fin: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )


class HomeEvenement(Base):
    """
    Événement ajouté à la main au calendrier de l'accueil depuis la console
    (onglet « Accueil ») : conférence, live, date limite… Les séances
    Prép'AdJuris et les épreuves y figurent d'office, sans passer par ici.

    audience : tous | prepa | non_prepa ; niveau : L1…M1, vide = tous niveaux
    (comparé au niveau Prép'AdJuris, sinon au niveau d'études du compte).
    """

    __tablename__ = "home_evenements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    titre: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(String(400), default="", nullable=False)
    date_debut: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    duree_minutes: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    lien: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    audience: Mapped[str] = mapped_column(String(16), default="tous", nullable=False)
    niveau: Mapped[str] = mapped_column(String(4), default="", nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
