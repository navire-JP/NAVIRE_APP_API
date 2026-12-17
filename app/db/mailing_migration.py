# app/db/mailing_migration.py
#
# Mails de la console : destinataires ajoutés à la main / importés (Excel, CSV,
# Google Forms) et invitation à créer un compte pour ceux qui n'en ont pas.
# SQL idempotent joué au démarrage, comme les autres migrations maison.

from sqlalchemy import text

from app.db.database import engine

_MIGRATIONS = [
    "ALTER TABLE mail_campaigns ADD COLUMN IF NOT EXISTS extra_recipients JSON NOT NULL DEFAULT '[]'",
    "ALTER TABLE mail_campaigns ADD COLUMN IF NOT EXISTS invite_signup BOOLEAN NOT NULL DEFAULT TRUE",
]


def run_mailing_migration() -> None:
    if engine.url.get_backend_name().startswith("sqlite"):
        return  # tests : create_all crée déjà les colonnes
    with engine.begin() as conn:
        for sql in _MIGRATIONS:
            try:
                conn.execute(text(sql))
            except Exception as e:
                print(f"⚠️  migrate_mailing [{e.__class__.__name__}]: {sql.strip()[:80]}")
    print("✅ mailing_migration : OK")
