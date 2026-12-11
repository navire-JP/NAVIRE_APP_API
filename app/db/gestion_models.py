"""
app/db/gestion_models.py
========================
Tables du hub « Gestion » de la console (voir app/routers/gestion.py).

- `gestion_page_views` : une ligne par page vue sur le site (pixel interne,
  app/routers/tracking.py). Sans cookie ni adresse IP : le visiteur est une
  empreinte qui change chaque jour (sel du jour + IP + navigateur, hachés).
- `gestion_livre`      : livre de recettes (encaissements Stripe et saisis).
- `gestion_settings`   : réglages et suivi saisis dans la console
  (déclarations URSSAF, ajustements de chiffre d'affaires…), en JSON par clé.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


class GestionPageView(Base):
    __tablename__ = "gestion_page_views"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, index=True, nullable=False)

    # Identifiant de la vue tiré par le navigateur : permet d'ajouter la
    # durée de lecture quand le visiteur quitte la page.
    pid: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="")

    host: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    path: Mapped[str] = mapped_column(String(300), index=True, nullable=False, default="/")

    referrer_host: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    utm_source: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    utm_campaign: Mapped[str] = mapped_column(String(80), nullable=False, default="")

    visitor: Mapped[str] = mapped_column(String(16), index=True, nullable=False, default="")  # empreinte du jour
    session: Mapped[str] = mapped_column(String(24), index=True, nullable=False, default="")  # sessionStorage

    device: Mapped[str] = mapped_column(String(10), nullable=False, default="desktop")  # desktop|mobile|tablet
    browser: Mapped[str] = mapped_column(String(20), nullable=False, default="")
    os: Mapped[str] = mapped_column(String(20), nullable=False, default="")
    logged: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)  # compte NAVIRE connecté

    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)


class GestionSetting(Base):
    __tablename__ = "gestion_settings"

    key: Mapped[str] = mapped_column(String(80), primary_key=True)
    value: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now, nullable=False)


class GestionLivre(Base):
    """Livre de recettes : une ligne par encaissement (Stripe ou saisi à la main).

    Les lignes Stripe sont recopiées depuis les mouvements du solde
    (`txn_…`) et mises à jour à chaque synchronisation, sauf la note.
    Les lignes manuelles (virement, espèces, chèque…) ont un id `man_…`.
    La console, l'export Excel et Google Sheet lisent tous cette table.
    """

    __tablename__ = "gestion_livre"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)  # date d'encaissement
    kind: Mapped[str] = mapped_column(String(20), nullable=False, default="paiement")
    # paiement | remboursement | litige | litige_annule

    client: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    email: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    nature: Mapped[str] = mapped_column(String(300), nullable=False, default="")
    reference: Mapped[str] = mapped_column(String(120), nullable=False, default="")  # n° de facture
    mode: Mapped[str] = mapped_column(String(80), nullable=False, default="")        # mode de règlement

    amount: Mapped[int] = mapped_column(Integer, nullable=False, default=0)  # centimes, négatif si sortie
    fee: Mapped[int] = mapped_column(Integer, nullable=False, default=0)     # frais Stripe
    net: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="eur")

    source: Mapped[str] = mapped_column(String(10), nullable=False, default="stripe")  # stripe | manuel
    charge_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False, default="")
    note: Mapped[str] = mapped_column(String(500), nullable=False, default="")

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now, nullable=False)
