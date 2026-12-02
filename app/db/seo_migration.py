# app/db/seo_migration.py
#
# Adresses lisibles des actus et des documents Lib (app/services/seo.py) :
# colonne slug, index unique, puis un slug pour chaque ligne qui n'en a pas.
# SQL idempotent joué au démarrage, comme les autres migrations maison.

from sqlalchemy import text

from app.db.database import SessionLocal, engine

_MIGRATIONS = [
    "ALTER TABLE veille_items ADD COLUMN IF NOT EXISTS slug VARCHAR(120)",
    "CREATE UNIQUE INDEX IF NOT EXISTS ux_veille_items_slug ON veille_items (slug)",
    "ALTER TABLE lib_documents ADD COLUMN IF NOT EXISTS slug VARCHAR(120)",
    "CREATE UNIQUE INDEX IF NOT EXISTS ux_lib_documents_slug ON lib_documents (slug)",
]


def run_seo_migration() -> None:
    with engine.begin() as conn:
        for sql in _MIGRATIONS:
            try:
                conn.execute(text(sql))
            except Exception as e:
                print(f"⚠️  migrate_seo [{e.__class__.__name__}]: {sql.strip()[:70]}")

    from app.services import seo

    db = SessionLocal()
    try:
        n = seo.backfill(db)
    except Exception as e:
        db.rollback()
        print(f"⚠️  migrate_seo backfill [{e.__class__.__name__}]: {e}")
        n = 0
    finally:
        db.close()
    print(f"✅ seo_migration : OK ({n} slug(s) posé(s))")
