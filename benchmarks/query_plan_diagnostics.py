"""Print read-only MariaDB plans for the active native permission queries."""

from __future__ import annotations

import argparse
import json

from app.db import connect


PLANS = (
    (
        "Grouped UNION ALL comparison",
        """
        WITH combined AS (
            SELECT permission_code AS value, 1 AS in_left, 0 AS in_right
            FROM desired_permissions
            WHERE principal_id = %s
            UNION ALL
            SELECT permission_code AS value, 0 AS in_left, 1 AS in_right
            FROM effective_permissions
            WHERE principal_id = %s
        ),
        classified AS (
            SELECT value, MAX(in_left) AS in_left, MAX(in_right) AS in_right
            FROM combined
            GROUP BY value
        )
        SELECT value, in_left, in_right
        FROM classified
        ORDER BY value
        """,
    ),
    (
        "INTERSECT unchanged-permission query",
        """
        SELECT permission_code AS value
        FROM desired_permissions
        WHERE principal_id = %s
        INTERSECT
        SELECT permission_code AS value
        FROM effective_permissions
        WHERE principal_id = %s
        ORDER BY value
        """,
    ),
    (
        "EXCEPT missing-permission query",
        """
        SELECT permission_code AS value
        FROM desired_permissions
        WHERE principal_id = %s
        EXCEPT
        SELECT permission_code AS value
        FROM effective_permissions
        WHERE principal_id = %s
        ORDER BY value
        """,
    ),
)


def explain(cursor, title: str, query: str, params: tuple[str, str]) -> None:
    cursor.execute("EXPLAIN FORMAT=JSON " + query, params)
    row = cursor.fetchone()
    plan = next(iter(row.values()))
    if isinstance(plan, str):
        try:
            plan = json.loads(plan)
        except json.JSONDecodeError:
            pass

    print(f"\n--- {title} ---")
    print(json.dumps(plan, indent=2, default=str))
    return plan


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Inspect read-only EXPLAIN FORMAT=JSON plans on the native schema."
    )
    parser.add_argument(
        "username",
        nargs="?",
        help="principal whose permission rows should be used (default: first principal)",
    )
    args = parser.parse_args()

    connection = connect("native")
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT VERSION() AS server_version")
            version = cursor.fetchone()["server_version"]

            if args.username:
                cursor.execute(
                    "SELECT principal_id, username FROM principals WHERE username = %s",
                    (args.username,),
                )
            else:
                cursor.execute(
                    "SELECT principal_id, username FROM principals ORDER BY username LIMIT 1"
                )

            principal = cursor.fetchone()
            if principal is None:
                raise SystemExit(
                    "No matching principal exists. Run the demo or create a principal first."
                )

            principal_id = principal["principal_id"]
            print(f"MariaDB: {version}")
            print(f"Principal: {principal['username']}")
            print("Plans are estimates from EXPLAIN; query execution is not timed.")

            for title, query in PLANS:
                explain(cursor, title, query, (principal_id, principal_id))
    finally:
        connection.close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
