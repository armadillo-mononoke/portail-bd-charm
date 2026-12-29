"""Exécute les migrations SQL numérotées dans l'ordre."""

import psycopg
from pathlib import Path



SQL_DIR = Path(__file__).resolve().parent

def run_migrations():
    migrations = sorted(
        path for path in SQL_DIR.iterdir()
        if path.is_file() and path.suffix ==".sql"
    )

    with psycopg.connect(service="bd_charm_ecriture") as conn:
        for migration in migrations:
            sql = migration.read_text(encoding="utf-8")
            with conn.transaction():
                conn.execute(sql)
            print(f"Migration appliquée : {migration.name}")

if __name__ == "__main__":
    run_migrations()

