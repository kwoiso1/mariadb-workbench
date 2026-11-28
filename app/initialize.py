
from pathlib import Path

import pymysql

from app.config import DB_CONFIG
from app.db import DATABASES

REQUIRED_TABLES = {
    "principals",
    "desired_permissions",
    "effective_permissions",
    "audit_events",
}


def initialize(implementation):
    if implementation not in DATABASES:
        raise ValueError(
            f"Unknown implementation: {implementation}"
        )

    database = DATABASES[implementation]

    config = DB_CONFIG.copy()
    connection = pymysql.connect(
        **config,
        autocommit=True,
    )

    schema_path = (
        Path(__file__).resolve().parent.parent
        / "sql"
        / implementation
        / "01_schema.sql"
    )

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{database}`"
            )
            cursor.execute(f"USE `{database}`")

            cursor.execute("""
                SELECT TABLE_NAME
                FROM information_schema.TABLES
                WHERE TABLE_SCHEMA = %s
            """, (database,))

            existing = {
                row[0] for row in cursor.fetchall()
            }

            if REQUIRED_TABLES.issubset(existing):
                print(
                    f"Database '{database}' is already initialized."
                )
                return

            if existing:
                raise RuntimeError(
                    f"Database '{database}' has an incomplete schema. "
                    f"Existing tables: {sorted(existing)}"
                )

            sql = schema_path.read_text(encoding="utf-8")

            for statement in sql.split(";"):
                statement = statement.strip()

                if statement:
                    cursor.execute(statement)

    finally:
        connection.close()
