import json
import uuid

from pymysql.err import IntegrityError

from app.db import connect

def get_principal(cursor, username):
    cursor.execute(
        """
        SELECT principal_id, username, created_at
        FROM principals
        WHERE username = %s
        """,
        (username,),
    )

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
    # The application serializes the metadata into JSON.
    serialized_metadata = json.dumps(metadata)

    cursor.execute(
        """
        INSERT INTO audit_events
            (principal_id, action, metadata)
        VALUES (%s, %s, %s)
        """,
        (principal_id, action, serialized_metadata),
    )

    return cursor.lastrowid

def create_principal(username):
    username = username.strip()

    if not username or len(username) > 80:
        raise ValueError("Username must contain 1 to 80 characters.")

    principal_id = str(uuid.uuid4())

    connection = connect()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO principals (principal_id, username)
                VALUES (%s, %s)
                """,
                (principal_id, username),
            )

        connection.commit()

        return {
            "principal_id": principal_id,
            "username": username,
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
    connection = connect()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT principal_id, username, created_at
                FROM principals
                ORDER BY username
                """
            )

            return cursor.fetchall()

    finally:
        connection.close()

def set_desired_permissions(username, permission_codes):
    # Remove duplicates and validate the input.
    permissions = sorted(set(permission_codes))

    if not permissions:
        raise ValueError("Provide at least one permission.")

    for permission in permissions:
        if not permission.strip() or len(permission) > 100:
            raise ValueError(
                f"Invalid permission code: {permission!r}"
            )

    connection = connect()

    try:
        with connection.cursor() as cursor:
            principal = lock_principal(cursor, username)
            principal_id = principal["principal_id"]

            # Replace the desired permission set.
            cursor.execute(
                """
                DELETE FROM desired_permissions
                WHERE principal_id = %s
                """,
                (principal_id,),
            )

            cursor.executemany(
                """
                INSERT INTO desired_permissions
                    (principal_id, permission_code)
                VALUES (%s, %s)
                """,
                [
                    (principal_id, permission)
                    for permission in permissions
                ],
            )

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
    connection = connect()

    try:
        with connection.cursor() as cursor:
            principal = get_principal(cursor, username)
            principal_id = principal["principal_id"]

            cursor.execute(
                """
                SELECT permission_code
                FROM desired_permissions
                WHERE principal_id = %s
                ORDER BY permission_code
                """,
                (principal_id,),
            )

            desired = {
                row["permission_code"]
                for row in cursor.fetchall()
            }

            cursor.execute(
                """
                SELECT permission_code
                FROM effective_permissions
                WHERE principal_id = %s
                ORDER BY permission_code
                """,
                (principal_id,),
            )

            effective = {
                row["permission_code"]
                for row in cursor.fetchall()
            }

            return {
                "username": username,
                "desired": sorted(desired),
                "effective": sorted(effective),
                "missing": sorted(desired - effective),
                "obsolete": sorted(effective - desired),
                "unchanged": sorted(desired & effective),
            }

    finally:
        connection.close()

def reconcile(username):
    connection = connect()

    try:
        with connection.cursor() as cursor:
            principal = lock_principal(cursor, username)
            principal_id = principal["principal_id"]

            # 1. Fetch the desired permissions.
            cursor.execute(
                """
                SELECT permission_code
                FROM desired_permissions
                WHERE principal_id = %s
                """,
                (principal_id,),
            )

            desired = {
                row["permission_code"]
                for row in cursor.fetchall()
            }

            # 2. Fetch the effective permissions.
            cursor.execute(
                """
                SELECT permission_code
                FROM effective_permissions
                WHERE principal_id = %s
                """,
                (principal_id,),
            )

            effective = {
                row["permission_code"]
                for row in cursor.fetchall()
            }

            # 3. Calculate the three sets in Python.
            missing = sorted(desired - effective)
            obsolete = sorted(effective - desired)
            unchanged = sorted(desired & effective)

            # 4. Retrieve obsolete records before deleting them.
            removed = []

            if obsolete:
                placeholders = ", ".join(
                    ["%s"] * len(obsolete)
                )

                cursor.execute(
                    f"""
                    SELECT permission_code, granted_at
                    FROM effective_permissions
                    WHERE principal_id = %s
                      AND permission_code IN ({placeholders})
                    """,
                    [principal_id, *obsolete],
                )

                removed = cursor.fetchall()

                # 5. Delete obsolete records.
                cursor.execute(
                    f"""
                    DELETE FROM effective_permissions
                    WHERE principal_id = %s
                      AND permission_code IN ({placeholders})
                    """,
                    [principal_id, *obsolete],
                )

            # 6. Insert missing records.
            if missing:
                cursor.executemany(
                    """
                    INSERT INTO effective_permissions
                        (principal_id, permission_code)
                    VALUES (%s, %s)
                    """,
                    [
                        (principal_id, permission)
                        for permission in missing
                    ],
                )

            # 7. Retrieve the inserted records separately.
            added = []

            if missing:
                placeholders = ", ".join(
                    ["%s"] * len(missing)
                )

                cursor.execute(
                    f"""
                    SELECT permission_code, granted_at
                    FROM effective_permissions
                    WHERE principal_id = %s
                      AND permission_code IN ({placeholders})
                    """,
                    [principal_id, *missing],
                )

                added = cursor.fetchall()

            # 8. Record the reconciliation.
            event_id = write_audit(
                cursor,
                principal_id,
                "RECONCILIATION",
                {
                    "added": missing,
                    "removed": obsolete,
                    "unchanged": unchanged,
                },
            )

        connection.commit()

        return {
            "username": username,
            "added": added,
            "removed": removed,
            "unchanged": unchanged,
            "event_id": event_id,
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

def get_history(username):
    connection = connect()

    try:
        with connection.cursor() as cursor:
            principal = get_principal(cursor, username)

            cursor.execute(
                """
                SELECT event_id, action, metadata, created_at
                FROM audit_events
                WHERE principal_id = %s
                ORDER BY event_id DESC
                """,
                (principal["principal_id"],),
            )

            events = cursor.fetchall()

            for event in events:
                event["metadata"] = json.loads(
                    event["metadata"]
                )

            return events

    finally:
        connection.close()

def reset_demo():
    connection = connect()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT principal_id FROM principals WHERE username = %s",
                ("alice",),
            )

            existing = cursor.fetchone()

            if existing:
                cursor.execute(
                    "DELETE FROM principals WHERE principal_id = %s",
                    (existing["principal_id"],),
                )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

    # Create Alice and her desired permissions.
    create_principal("alice")

    set_desired_permissions(
        "alice",
        [
            "documents.read",
            "documents.write",
            "users.read",
        ],
    )

    # Simulate her current permissions being out of date.
    connection = connect()

    try:
        with connection.cursor() as cursor:
            principal = get_principal(cursor, "alice")
            principal_id = principal["principal_id"]

            cursor.executemany(
                """
                INSERT INTO effective_permissions
                    (principal_id, permission_code)
                VALUES (%s, %s)
                """,
                [
                    (principal_id, "documents.read"),
                    (principal_id, "users.delete"),
                ],
            )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()