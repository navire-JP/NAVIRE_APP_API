"""
app/db/prepa_adjuris_migration.py
==================================
Migration légère Prép'AdJuris, exécutée AU DÉMARRAGE de l'app (lifespan),
même pattern que app/db/prepa_migration.py : statements idempotents
(IF NOT EXISTS partout), rejouables à chaque boot sans risque.

⚠️ Postgres uniquement. En dev SQLite, ignorée (create_all() gère les
nouvelles tables).
"""

from __future__ import annotations

import logging

from sqlalchemy import text

from app.db.database import engine, is_sqlite

logger = logging.getLogger("prepa_adjuris_migration")


_STATEMENTS: list[str] = [
    # ── prepa_adjuris_enrollments ────────────────────────────
    """
    CREATE TABLE IF NOT EXISTS prepa_adjuris_enrollments (
        id                       SERIAL       PRIMARY KEY,
        user_id                  INTEGER
                                 REFERENCES users (id) ON DELETE CASCADE,
        email                    VARCHAR(320),
        matiere_key              VARCHAR(64)  NOT NULL,
        stripe_subscription_id   VARCHAR(100),
        stripe_customer_id       VARCHAR(100),
        stripe_schedule_id       VARCHAR(100),
        status                   VARCHAR(20)  NOT NULL DEFAULT 'active',
        created_at               TIMESTAMPTZ  NOT NULL DEFAULT now()
    )
    """,
    # Rattrapage si la table a été créée par une version antérieure de ce
    # fichier (user_id NOT NULL, stripe_subscription_id UNIQUE, pas d'email).
    "ALTER TABLE prepa_adjuris_enrollments ADD COLUMN IF NOT EXISTS email VARCHAR(320)",
    "ALTER TABLE prepa_adjuris_enrollments ALTER COLUMN user_id DROP NOT NULL",
    "ALTER TABLE prepa_adjuris_enrollments DROP CONSTRAINT IF EXISTS prepa_adjuris_enrollments_stripe_subscription_id_key",
    "CREATE INDEX IF NOT EXISTS ix_prepa_adjuris_enrollments_user_id ON prepa_adjuris_enrollments (user_id)",
    "CREATE INDEX IF NOT EXISTS ix_prepa_adjuris_enrollments_email ON prepa_adjuris_enrollments (email)",
    "CREATE INDEX IF NOT EXISTS ix_prepa_adjuris_enrollments_matiere_key ON prepa_adjuris_enrollments (matiere_key)",
    "CREATE INDEX IF NOT EXISTS ix_prepa_adjuris_enrollments_stripe_subscription_id ON prepa_adjuris_enrollments (stripe_subscription_id)",
    # source ("stripe"|"admin") + expires_at (accès accordé à la main, sans
    # paiement) : ajoutés après coup, la table existait déjà en prod.
    "ALTER TABLE prepa_adjuris_enrollments ADD COLUMN IF NOT EXISTS source VARCHAR(10)",
    "ALTER TABLE prepa_adjuris_enrollments ADD COLUMN IF NOT EXISTS expires_at TIMESTAMPTZ",
    # Facturation au prorata des séances (octobre 2026).
    "ALTER TABLE prepa_adjuris_enrollments ADD COLUMN IF NOT EXISTS inscrit_le TIMESTAMPTZ",
    "ALTER TABLE prepa_adjuris_enrollments ADD COLUMN IF NOT EXISTS echeancier JSON",
    "ALTER TABLE prepa_adjuris_enrollments ADD COLUMN IF NOT EXISTS echeancier_statut VARCHAR(20)",
    "ALTER TABLE prepa_adjuris_enrollments ADD COLUMN IF NOT EXISTS impaye_depuis TIMESTAMPTZ",
    "ALTER TABLE prepa_adjuris_enrollments ADD COLUMN IF NOT EXISTS impaye_relance_le TIMESTAMPTZ",
    # Engagement minimal et résiliation depuis le profil (décembre 2026).
    "ALTER TABLE prepa_adjuris_enrollments ADD COLUMN IF NOT EXISTS engagement_mois INTEGER",
    "ALTER TABLE prepa_adjuris_enrollments ADD COLUMN IF NOT EXISTS resiliation_demandee_le TIMESTAMPTZ",
    "ALTER TABLE prepa_adjuris_enrollments ADD COLUMN IF NOT EXISTS resiliation_effet_le TIMESTAMPTZ",

    # ── prepa_adjuris_ressources (PDF matières + méthodo) ────
    """
    CREATE TABLE IF NOT EXISTS prepa_adjuris_ressources (
        id                  SERIAL       PRIMARY KEY,
        niveau              VARCHAR(4)   NOT NULL,
        matiere_key         VARCHAR(64),
        titre               VARCHAR(200) NOT NULL,
        description         TEXT         NOT NULL DEFAULT '',
        filename_original   VARCHAR(255) NOT NULL,
        filename_stored     VARCHAR(255) NOT NULL,
        path                VARCHAR(500) NOT NULL,
        size_bytes          INTEGER      NOT NULL,
        ordre               INTEGER      NOT NULL DEFAULT 0,
        is_published        BOOLEAN      NOT NULL DEFAULT false,
        created_at          TIMESTAMPTZ  NOT NULL DEFAULT now()
    )
    """,
    "CREATE INDEX IF NOT EXISTS ix_prepa_adjuris_ressources_niveau ON prepa_adjuris_ressources (niveau)",
    "CREATE INDEX IF NOT EXISTS ix_prepa_adjuris_ressources_matiere_key ON prepa_adjuris_ressources (matiere_key)",

    # ── prepa_adjuris_seances (cours datés visio/Discord) ────
    """
    CREATE TABLE IF NOT EXISTS prepa_adjuris_seances (
        id              SERIAL       PRIMARY KEY,
        niveau          VARCHAR(4)   NOT NULL,
        matiere_key     VARCHAR(64),
        titre           VARCHAR(200) NOT NULL DEFAULT '',
        date_debut      TIMESTAMPTZ  NOT NULL,
        duree_minutes   INTEGER      NOT NULL DEFAULT 60,
        lien            VARCHAR(500) NOT NULL DEFAULT '',
        statut          VARCHAR(20)  NOT NULL DEFAULT 'prevue',
        created_at      TIMESTAMPTZ  NOT NULL DEFAULT now()
    )
    """,
    "CREATE INDEX IF NOT EXISTS ix_prepa_adjuris_seances_niveau ON prepa_adjuris_seances (niveau)",
    "CREATE INDEX IF NOT EXISTS ix_prepa_adjuris_seances_matiere_key ON prepa_adjuris_seances (matiere_key)",
    "CREATE INDEX IF NOT EXISTS ix_prepa_adjuris_seances_date_debut ON prepa_adjuris_seances (date_debut)",
    # updated_at : créée NOT NULL sans défaut par une version antérieure du
    # modèle (prod). On garantit la colonne et un défaut côté base.
    "ALTER TABLE prepa_adjuris_seances ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT now()",
    "ALTER TABLE prepa_adjuris_seances ALTER COLUMN updated_at SET DEFAULT now()",

    # ── adjuris_promo_codes (codes promo — prix d'inscription) ──
    """
    CREATE TABLE IF NOT EXISTS adjuris_promo_codes (
        id                      SERIAL       PRIMARY KEY,
        code                    VARCHAR(50)  NOT NULL UNIQUE,
        override_price_cents    INTEGER      NOT NULL,
        max_uses                INTEGER,
        uses_count              INTEGER      NOT NULL DEFAULT 0,
        expires_at              TIMESTAMPTZ,
        is_active               BOOLEAN      NOT NULL DEFAULT true,
        created_by              INTEGER      REFERENCES users (id) ON DELETE SET NULL,
        created_at              TIMESTAMPTZ  NOT NULL DEFAULT now()
    )
    """,
    "CREATE INDEX IF NOT EXISTS ix_adjuris_promo_codes_code ON adjuris_promo_codes (code)",

    # ── discord_link_codes ───────────────────────────────────
    """
    CREATE TABLE IF NOT EXISTS discord_link_codes (
        id            SERIAL       PRIMARY KEY,
        user_id       INTEGER      NOT NULL
                      REFERENCES users (id) ON DELETE CASCADE,
        code          VARCHAR(16)  NOT NULL UNIQUE,
        created_at    TIMESTAMPTZ  NOT NULL DEFAULT now(),
        expires_at    TIMESTAMPTZ  NOT NULL,
        used_at       TIMESTAMPTZ
    )
    """,
    "CREATE INDEX IF NOT EXISTS ix_discord_link_codes_user_id ON discord_link_codes (user_id)",
    "CREATE INDEX IF NOT EXISTS ix_discord_link_codes_code ON discord_link_codes (code)",
    # Codes AJ + 6 chiffres : origine et compteur d'essais (anti-balayage).
    "ALTER TABLE discord_link_codes ADD COLUMN IF NOT EXISTS source   VARCHAR(16) NOT NULL DEFAULT 'profile'",
    "ALTER TABLE discord_link_codes ADD COLUMN IF NOT EXISTS attempts INTEGER     NOT NULL DEFAULT 0",
    # L'unicité globale du code ne tient plus avec un espace d'un million de
    # valeurs : l'unicité utile est (user_id, code), vérifiée à l'usage.
    "ALTER TABLE discord_link_codes DROP CONSTRAINT IF EXISTS discord_link_codes_code_key",

    # ── prepa_adjuris_inscriptions (formulaire public du site) ──
    """
    CREATE TABLE IF NOT EXISTS prepa_adjuris_inscriptions (
        id          SERIAL       PRIMARY KEY,
        prenom      VARCHAR(80)  NOT NULL,
        nom         VARCHAR(80)  NOT NULL,
        email       VARCHAR(320) NOT NULL UNIQUE,
        niveau      VARCHAR(4)   NOT NULL,
        matieres    JSON         NOT NULL DEFAULT '[]'::json,
        created_at  TIMESTAMPTZ  NOT NULL DEFAULT now(),
        updated_at  TIMESTAMPTZ  NOT NULL DEFAULT now()
    )
    """,
    "CREATE INDEX IF NOT EXISTS ix_prepa_adjuris_inscriptions_email ON prepa_adjuris_inscriptions (email)",
    "CREATE INDEX IF NOT EXISTS ix_prepa_adjuris_inscriptions_niveau ON prepa_adjuris_inscriptions (niveau)",
    "CREATE INDEX IF NOT EXISTS ix_prepa_adjuris_inscriptions_created_at ON prepa_adjuris_inscriptions (created_at)",
    # Téléphone, saisi sur la page de paiement Stripe (octobre 2026).
    "ALTER TABLE prepa_adjuris_inscriptions ADD COLUMN IF NOT EXISTS telephone VARCHAR(30)",

    # ── Professeurs : groupes (prepa_adjuris_classes, créée par create_all) ──
    # Groupe de l'étudiant, et ressources déposées par un chargé de TD.
    "ALTER TABLE prepa_adjuris_enrollments ADD COLUMN IF NOT EXISTS classe_id INTEGER REFERENCES prepa_adjuris_classes (id) ON DELETE SET NULL",
    "CREATE INDEX IF NOT EXISTS ix_prepa_adjuris_enrollments_classe_id ON prepa_adjuris_enrollments (classe_id)",
    "ALTER TABLE prepa_adjuris_ressources ADD COLUMN IF NOT EXISTS classe_id INTEGER REFERENCES prepa_adjuris_classes (id) ON DELETE CASCADE",
    "ALTER TABLE prepa_adjuris_ressources ADD COLUMN IF NOT EXISTS uploaded_by_id INTEGER REFERENCES users (id) ON DELETE SET NULL",
    "CREATE INDEX IF NOT EXISTS ix_prepa_adjuris_ressources_classe_id ON prepa_adjuris_ressources (classe_id)",

    # ── Extras (novembre 2026) : tables prepa_adjuris_cours et
    # prepa_adjuris_cours_eleves créées par create_all ; colonne ajoutée à
    # une table existante.
    "ALTER TABLE prepa_adjuris_affectations ADD COLUMN IF NOT EXISTS remu_extra_etudiant_cents INTEGER NOT NULL DEFAULT 0",

    # ── Espace Prépa (novembre 2026) : séances déplacées, copies mises en
    # forme. Tables prepa_adjuris_annotations et prepa_suivis créées par
    # create_all.
    "ALTER TABLE prepa_adjuris_seances ADD COLUMN IF NOT EXISTS date_initiale TIMESTAMPTZ",
    "ALTER TABLE prepa_adjuris_devoirs ADD COLUMN IF NOT EXISTS contenu JSON",
    # ── Copies saisies dans NAVIRE (écran d'épreuve) : brouillon enregistré.
    "ALTER TABLE prepa_epreuve_sessions ADD COLUMN IF NOT EXISTS brouillon JSON",

    # ── Fiches publiques des professeurs (novembre 2026) : table prof_profils
    # créée par create_all ; inscription attribuée au professeur de la fiche.
    "ALTER TABLE prepa_adjuris_enrollments ADD COLUMN IF NOT EXISTS professeur_ref_id INTEGER REFERENCES prepa_adjuris_professeurs (id) ON DELETE SET NULL",
    "CREATE INDEX IF NOT EXISTS ix_prepa_adjuris_enrollments_professeur_ref_id ON prepa_adjuris_enrollments (professeur_ref_id)",

    # ── Présence aux cours (novembre 2026) : table prepa_presences créée par
    # create_all ; salon vocal du groupe, dernier relevé du bot.
    "ALTER TABLE prepa_adjuris_classes ADD COLUMN IF NOT EXISTS discord_vocal_id VARCHAR(32) NOT NULL DEFAULT ''",
    "ALTER TABLE prepa_adjuris_cours ADD COLUMN IF NOT EXISTS presence_releve_at TIMESTAMPTZ",
    "ALTER TABLE prepa_adjuris_cours ADD COLUMN IF NOT EXISTS cree_par_admin BOOLEAN NOT NULL DEFAULT FALSE",

    # ── Cours particuliers droit / éco (décembre 2026) : discipline du cours.
    # Les cours existants sont en droit.
    "ALTER TABLE prepa_adjuris_matieres ADD COLUMN IF NOT EXISTS discipline VARCHAR(16) NOT NULL DEFAULT 'droit'",
]


def run_prepa_adjuris_migration() -> None:
    """
    Applique la migration Prép'AdJuris. Idempotent : sans effet si déjà appliqué.
    À appeler une fois au démarrage (lifespan). Ne lève jamais : en cas
    d'échec, log l'erreur sans empêcher le boot.
    """
    if is_sqlite:
        logger.info("SQLite détecté : migration Postgres ignorée (dev via create_all).")
        return

    try:
        with engine.begin() as conn:
            for stmt in _STATEMENTS:
                conn.execute(text(stmt))
        logger.info("Migration Prép'AdJuris appliquée (ou déjà à jour).")
    except Exception as exc:  # noqa: BLE001 — on ne veut pas bloquer le démarrage
        logger.exception("Échec de la migration Prép'AdJuris : %s", exc)
