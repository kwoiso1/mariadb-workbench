import json

from pymysql.err import IntegrityError

from app.db import connect
from app.features.returning import execute_returning
from app.features.set_operations_optimized import compare_sets, reconcile_set

def get_principal(cursor, username):
    cursor.execute("""
        SELECT principal_id, username, created_at
        FROM principals
        WHERE username = %s
    """, (username,))

    principal = cursor.fetchone()

    if principal is None:
        raise ValueError(f"Principal '{username}' does not exist.")

    return principal

def lock_principal(cursor, username):
    """Lock one principal row for the duration of the current transaction.

    All operations that change a principal's desired/effective permission
    state acquire this lock before reading or writing permission rows.
    """
    cursor.execute(
        """
        SELECT principal_id, username, created_at
        FROM principals
        WHERE username = %s
        FOR UPDATE
        """,
        (username,),
    )
    principal = cursor.fetchone()

    if principal is None:
        raise ValueError(f"Principal '{username}' does not exist.")

    return principal


def write_audit(cursor, principal_id, action, metadata):
    rows = execute_returning(cursor, """
        INSERT INTO audit_events (principal_id, action, metadata)
        VALUES (%s, %s, %s)
        RETURNING event_id
    """, (principal_id, action, json.dumps(metadata)))

    return rows[0]["event_id"]

def create_principal(username):
    username = username.strip()

    if not username or len(username) > 80:
        raise ValueError("Username must contain 1 to 80 characters.")

    connection = connect("native")
    try:
        with connection.cursor() as cursor:
            rows = execute_returning(cursor, """
                INSERT INTO principals (username)
                VALUES (%s)
                RETURNING principal_id, username
            """, (username,))

        connection.commit()

        return {
            "principal_id": str(rows[0]["principal_id"]),
            "username": rows[0]["username"],
        }

    except IntegrityError as error:
        connection.rollback()
        raise ValueError(
            f"Principal '{username}' already exists."
        ) from error

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

def list_principals():
    connection = connect("native")
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT principal_id, username, created_at
                FROM principals
                ORDER BY username
            """)

            return [
                {**row, "principal_id": str(row["principal_id"])}
                for row in cursor.fetchall()
            ]

    finally:
        connection.close()

def set_desired_permissions(username, permission_codes):
    permissions = sorted(set(permission_codes))

    if not permissions:
        raise ValueError("Provide at least one permission.")

    for permission in permissions:
        if not permission.strip() or len(permission) > 100:
            raise ValueError(f"Invalid permission code: {permission!r}")

    connection = connect("native")
    try:
        with connection.cursor() as cursor:
            principal = lock_principal(cursor, username)
            principal_id = principal["principal_id"]

            cursor.execute("""
                DELETE FROM desired_permissions
                WHERE principal_id = %s
            """, (principal_id,))

            cursor.executemany("""
                INSERT INTO desired_permissions
                    (principal_id, permission_code)
                VALUES (%s, %s)
            """, [
                (principal_id, permission)
                for permission in permissions
            ])

            event_id = write_audit(
                cursor,
                principal_id,
                "DESIRED_PERMISSIONS_UPDATED",
                {"permissions": permissions},
            )

        connection.commit()

        return {
            "username": username,
            "permissions": permissions,
            "event_id": event_id,
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

def show_permissions(username):
    connection = connect("native")
    try:
        with connection.cursor() as cursor:
            principal = get_principal(cursor, username)
            principal_id = principal["principal_id"]

            return {
                "username": username,
                **compare_sets(
                    cursor,
                    """
                        SELECT permission_code AS value
                        FROM desired_permissions
                        WHERE principal_id = %s
                    """,
                    """
                        SELECT permission_code AS value
                        FROM effective_permissions
                        WHERE principal_id = %s
                    """,
                    (principal_id,),
                    (principal_id,),
                    "desired",
                    "effective",
                ),
            }
    finally:
        connection.close()

def reconcile(username):
    connection = connect("native")
    try:
        with connection.cursor() as cursor:
            principal = lock_principal(cursor, username)
            principal_id = principal["principal_id"]

            changes = reconcile_set(
                cursor,
                target_table="effective_permissions",
                desired_table="desired_permissions",
                scope_column="principal_id",
                key_column="permission_code",
                scope_value=principal_id,
                returning_columns="permission_code, granted_at",
            )

            event_id = write_audit(
                cursor,
                principal_id,
                "RECONCILIATION",
                {
                    "added": [
                        row["permission_code"] for row in changes["added"]
                    ],
                    "removed": [
                        row["permission_code"] for row in changes["removed"]
                    ],
                    "unchanged": changes["unchanged"],
                },
            )

        connection.commit()

        return {
            "username": username,
            **changes,
            "event_id": event_id,
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

def get_history(username):
    connection = connect("native")
    try:
        with connection.cursor() as cursor:
            principal = get_principal(cursor, username)

            cursor.execute("""
                SELECT event_id, action, metadata, created_at
                FROM audit_events
                WHERE principal_id = %s
                ORDER BY event_id DESC
            """, (principal["principal_id"],))

            events = cursor.fetchall()

            for event in events:
                event["metadata"] = json.loads(event["metadata"])

            return events

    finally:
        connection.close()

def reset_demo():
    connection = connect("native")
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                DELETE FROM principals
                WHERE username = %s
            """, ("alice",))

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

    create_principal("alice")

    set_desired_permissions(
        "alice",
        [
            "documents.read",
            "documents.write",
            "users.read",
        ],
    )

    connection = connect("native")
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                INSERT INTO effective_permissions
                    (principal_id, permission_code)
                SELECT principal_id, 'documents.read'
                FROM principals
                WHERE username = %s

                UNION ALL

                SELECT principal_id, 'users.delete'
                FROM principals
                WHERE username = %s
            """, ("alice", "alice"))

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()