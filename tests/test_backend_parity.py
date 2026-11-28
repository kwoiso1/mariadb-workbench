
import importlib
import uuid

import pytest

from app.db import connect


IMPLEMENTATIONS = ["conventional", "native"]


@pytest.fixture(params=IMPLEMENTATIONS)
def backend(request):
    implementation = request.param
    module = importlib.import_module(f"app.{implementation}")

    username = f"parity_{uuid.uuid4().hex[:12]}"

    yield implementation, module, username

    # Remove test data. Foreign keys cascade to dependent records.
    connection = connect(implementation)
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "DELETE FROM principals WHERE username = %s",
                (username,),
            )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def seed_effective_permissions(implementation, username, permissions):
    """Insert existing effective permissions for a test principal."""
    connection = connect(implementation)
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT principal_id FROM principals WHERE username = %s",
                (username,),
            )
            principal = cursor.fetchone()
            assert principal is not None

            cursor.executemany(
                """
                INSERT INTO effective_permissions
                    (principal_id, permission_code)
                VALUES (%s, %s)
                """,
                [
                    (principal["principal_id"], permission)
                    for permission in permissions
                ],
            )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def get_column_type(implementation, table, column):
    connection = connect(implementation)
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT DATA_TYPE
                FROM information_schema.COLUMNS
                WHERE TABLE_SCHEMA = DATABASE()
                  AND TABLE_NAME = %s
                  AND COLUMN_NAME = %s
                """,
                (table, column),
            )
            result = cursor.fetchone()
            assert result is not None
            return result["DATA_TYPE"].lower()
    finally:
        connection.close()


def test_create_principal(backend):
    implementation, app, username = backend

    result = app.create_principal(username)

    assert result["username"] == username
    assert uuid.UUID(str(result["principal_id"]))

    principals = app.list_principals()
    assert any(p["username"] == username for p in principals)


def test_duplicate_principal_is_rejected(backend):
    _, app, username = backend

    app.create_principal(username)

    with pytest.raises(ValueError, match="already exists"):
        app.create_principal(username)


def test_permission_comparison(backend):
    implementation, app, username = backend

    app.create_principal(username)

    app.set_desired_permissions(
        username,
        ["documents.read", "documents.write", "users.read"],
    )

    seed_effective_permissions(
        implementation,
        username,
        ["documents.read", "users.delete"],
    )

    result = app.show_permissions(username)

    assert result["desired"] == [
        "documents.read",
        "documents.write",
        "users.read",
    ]
    assert result["effective"] == [
        "documents.read",
        "users.delete",
    ]
    assert result["missing"] == [
        "documents.write",
        "users.read",
    ]
    assert result["obsolete"] == ["users.delete"]
    assert result["unchanged"] == ["documents.read"]


def test_reconciliation_and_idempotence(backend):
    implementation, app, username = backend

    app.create_principal(username)

    app.set_desired_permissions(
        username,
        ["documents.read", "documents.write", "users.read"],
    )

    seed_effective_permissions(
        implementation,
        username,
        ["documents.read", "users.delete"],
    )

    result = app.reconcile(username)

    assert [
        row["permission_code"] for row in result["added"]
    ] == ["documents.write", "users.read"]

    assert [
        row["permission_code"] for row in result["removed"]
    ] == ["users.delete"]

    assert result["unchanged"] == ["documents.read"]
    assert result["event_id"] is not None

    # Reconciliation must leave desired and effective permissions equal.
    state = app.show_permissions(username)

    assert state["desired"] == state["effective"]
    assert state["missing"] == []
    assert state["obsolete"] == []
    assert state["unchanged"] == state["desired"]

    # A second reconciliation must make no further changes.
    repeated = app.reconcile(username)

    assert repeated["added"] == []
    assert repeated["removed"] == []
    assert repeated["unchanged"] == state["desired"]


def test_empty_effective_permissions(backend):
    _, app, username = backend

    app.create_principal(username)
    app.set_desired_permissions(
        username,
        ["documents.read", "users.read"],
    )

    state = app.show_permissions(username)

    assert state["effective"] == []
    assert state["missing"] == ["documents.read", "users.read"]
    assert state["obsolete"] == []
    assert state["unchanged"] == []


def test_empty_desired_and_effective_overlap(backend):
    implementation, app, username = backend

    app.create_principal(username)

    app.set_desired_permissions(
        username,
        ["documents.read"],
    )

    seed_effective_permissions(
        implementation,
        username,
        ["documents.read", "users.delete"],
    )

    result = app.show_permissions(username)

    assert result["missing"] == []
    assert result["obsolete"] == ["users.delete"]
    assert result["unchanged"] == ["documents.read"]


def test_duplicate_permission_inputs_are_normalized(backend):
    _, app, username = backend

    app.create_principal(username)

    result = app.set_desired_permissions(
        username,
        [
            "documents.read",
            "users.read",
            "documents.read",
        ],
    )

    assert result["permissions"] == [
        "documents.read",
        "users.read",
    ]

    state = app.show_permissions(username)
    assert state["desired"] == ["documents.read", "users.read"]


def test_audit_history(backend):
    _, app, username = backend

    app.create_principal(username)

    app.set_desired_permissions(
        username,
        ["documents.read", "users.read"],
    )

    app.reconcile(username)

    history = app.get_history(username)

    assert len(history) == 2

    assert history[0]["action"] == "RECONCILIATION"
    assert history[0]["metadata"] == {
        "added": ["documents.read", "users.read"],
        "removed": [],
        "unchanged": [],
    }

    assert history[1]["action"] == "DESIRED_PERMISSIONS_UPDATED"
    assert history[1]["metadata"] == {
        "permissions": ["documents.read", "users.read"],
    }


def test_missing_principal_errors(backend):
    _, app, username = backend

    with pytest.raises(ValueError, match="does not exist"):
        app.show_permissions(username)

    with pytest.raises(ValueError, match="does not exist"):
        app.reconcile(username)

    with pytest.raises(ValueError, match="does not exist"):
        app.set_desired_permissions(username, ["documents.read"])

    with pytest.raises(ValueError, match="does not exist"):
        app.get_history(username)


def test_invalid_username_is_rejected(backend):
    _, app, _ = backend

    with pytest.raises(ValueError):
        app.create_principal("")

    with pytest.raises(ValueError):
        app.create_principal("x" * 81)


def test_invalid_permissions_are_rejected(backend):
    _, app, username = backend

    app.create_principal(username)

    with pytest.raises(ValueError, match="at least one permission"):
        app.set_desired_permissions(username, [])

    with pytest.raises(ValueError, match="Invalid permission"):
        app.set_desired_permissions(username, [""])

    with pytest.raises(ValueError, match="Invalid permission"):
        app.set_desired_permissions(username, ["x" * 101])


def test_failed_update_rolls_back_existing_permissions(
    backend, monkeypatch
):
    _, app, username = backend

    app.create_principal(username)

    app.set_desired_permissions(
        username,
        ["documents.read"],
    )

    def fail_audit(*args, **kwargs):
        raise RuntimeError("Simulated audit failure")

    monkeypatch.setattr(app, "write_audit", fail_audit)

    with pytest.raises(RuntimeError, match="Simulated audit failure"):
        app.set_desired_permissions(
            username,
            ["documents.write", "users.read"],
        )

    # The DELETE and INSERT preceding the failed audit must roll back.
    state = app.show_permissions(username)
    assert state["desired"] == ["documents.read"]


def test_principal_uuid_schema_type(backend):
    implementation, _, _ = backend

    actual_type = get_column_type(
        implementation,
        "principals",
        "principal_id",
    )

    expected_type = {
        "conventional": "char",
        "native": "uuid",
    }[implementation]

    assert actual_type == expected_type
