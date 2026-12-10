"""
Tables Pressing Maria — toutes préfixées « pressing_maria_ ».

Même Base que NAVIRE (create_all au démarrage) mais aucune clé étrangère vers
une table NAVIRE ou Kitly : le module peut être sorti de l'API sans migration.
"""

from __future__ import annotations

import secrets
from datetime import date, datetime, timezone

from sqlalchemy import JSON, Boolean, Date, DateTime, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


def new_ref(prefix: str) -> str:
    # Lisible au téléphone : pas de 0/O ni de 1/I.
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return prefix + "-" + "".join(secrets.choice(alphabet) for _ in range(6))


def new_token() -> str:
    return secrets.token_urlsafe(24)


# Statuts d'un rendez-vous, dans l'ordre du traitement.
STATUTS_RDV = ("en_attente", "confirme", "en_cours", "pret", "termine", "refuse", "annule")
# Statuts qui libèrent le créneau.
STATUTS_LIBRES = ("refuse", "annule")

STATUTS_DEVIS = ("nouveau", "repondu", "accepte", "clos")


class PressingService(Base):
    """Une ligne du catalogue (prix affiché, ou « sur devis »)."""

    __tablename__ = "pressing_maria_services"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    category: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(String(400), default="", nullable=False)
    # Prix TTC en centimes ; None = sur devis.
    price_cents: Mapped[int | None] = mapped_column(Integer, nullable=True)
    from_price: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)  # « à partir de »
    unit: Mapped[str] = mapped_column(String(30), default="pièce", nullable=False)  # pièce, kg, m²…
    on_quote: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    delay: Mapped[str] = mapped_column(String(60), default="", nullable=False)  # « 48 h », « 24 h express »
    position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now, nullable=False)


class PressingAppointment(Base):
    """Rendez-vous de dépôt en boutique ou de collecte à domicile."""

    __tablename__ = "pressing_maria_appointments"
    __table_args__ = (Index("ix_pressing_maria_appt_slot", "day", "time", "kind"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ref: Mapped[str] = mapped_column(String(16), unique=True, index=True, nullable=False)
    # Jeton du lien de suivi envoyé au client (voir / annuler sans compte).
    token: Mapped[str] = mapped_column(String(64), nullable=False)
    kind: Mapped[str] = mapped_column(String(20), default="depot", nullable=False)  # depot | collecte
    day: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    time: Mapped[str] = mapped_column(String(5), nullable=False)  # « HH:MM », heure de Paris
    customer_name: Mapped[str] = mapped_column(String(120), nullable=False)
    customer_email: Mapped[str] = mapped_column(String(320), nullable=False)
    customer_phone: Mapped[str] = mapped_column(String(40), nullable=False)
    address: Mapped[str] = mapped_column(String(300), default="", nullable=False)  # collecte
    # [{service_id, name, qty, unit_price_cents, unit, on_quote}]
    items: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    estimated_cents: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    express: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="en_attente", nullable=False, index=True)
    admin_note: Mapped[str] = mapped_column(Text, default="", nullable=False)  # interne, jamais montrée au client
    message_client: Mapped[str] = mapped_column(Text, default="", nullable=False)  # envoyé au client
    final_cents: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ticket: Mapped[str] = mapped_column(String(40), default="", nullable=False)  # n° de ticket papier
    ready_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    paid: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    # [{at, status, by}]
    history: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now, nullable=False)


class PressingQuote(Base):
    """Demande de prix « sur demande » (robe de mariée, cuir, tapis, retouches…)."""

    __tablename__ = "pressing_maria_quotes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ref: Mapped[str] = mapped_column(String(16), unique=True, index=True, nullable=False)
    customer_name: Mapped[str] = mapped_column(String(120), nullable=False)
    customer_email: Mapped[str] = mapped_column(String(320), nullable=False)
    customer_phone: Mapped[str] = mapped_column(String(40), default="", nullable=False)
    category: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    service_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="nouveau", nullable=False, index=True)
    price_cents: Mapped[int | None] = mapped_column(Integer, nullable=True)
    reply: Mapped[str] = mapped_column(Text, default="", nullable=False)
    replied_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now, nullable=False)


class PressingSetting(Base):
    """Réglages clé / valeur JSON (horaires, capacité, infos de la boutique)."""

    __tablename__ = "pressing_maria_settings"

    key: Mapped[str] = mapped_column(String(60), primary_key=True)
    value: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now, nullable=False)
