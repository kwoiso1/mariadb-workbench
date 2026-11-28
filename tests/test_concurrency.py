import importlib
import json
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor

import pytest

from app.db import connect


IMPLEMENTATIONS = ["conventional", "native"]


@pytest.fixture(params=IMPLEMENTATIONS)
def backend(request):
    implementation = request.param
    app = importlib.import_module(f"app.{implementation}")
    username = f"concurrency_{uuid.uuid4().hex[:12]}"
    app.create_principal(username)

    yield implementation, app, username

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


def _history(implementation, username):
    connection = connect(implementation)
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT action, metadata
                FROM audit_events
                WHERE principal_id = (
                    SELECT principal_id FROM principals WHERE username = %s
                )
                ORDER BY event_id
                """,
                (username,),
            )
            return [
                (row["action"], json.loads(row["metadata"]))
                for row in cursor.fetchall()
            ]
    finally:
        connection.close()


def _state(app, username):
    return app.show_permissions(username)


def test_two_simultaneous_reconciliations_are_serialized(backend):
    implementation, app, username = backend
    desired = ["docs.read", "docs.write", "users.read"]
    app.set_desired_permissions(username, desired)

    barrier = threading.Barrier(2)

    def reconcile_together():
        barrier.wait(timeout=10)
        return app.reconcile(username)

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(reconcile_together) for _ in range(2)]
        results = [future.result(timeout=30) for future in futures]

    assert sorted(len(result["added"]) for result in results) == [0, 3]
    assert all(result["removed"] == [] for result in results)
    state = _state(app, username)
    assert state["desired"] == state["effective"] == desired

    events = _history(implementation, username)
    reconciliations = [metadata for action, metadata in events
                       if action == "RECONCILIATION"]
    assert len(reconciliations) == 2
    assert sum(len(event["added"]) for event in reconciliations) == 3


def test_simultaneous_desired_update_and_reconciliation_preserve_consistency(backend):
    implementation, app, username = backend
    app.set_desired_permissions(username, ["old.read"])
    app.reconcile(username)

    barrier = threading.Barrier(2)

    def update():
        barrier.wait(timeout=10)
        return app.set_desired_permissions(
            username, ["new.read", "new.write"]
        )

    def reconcile():
        barrier.wait(timeout=10)
        return app.reconcile(username)

    with ThreadPoolExecutor(max_workers=2) as pool:
        update_future = pool.submit(update)
        reconcile_future = pool.submit(reconcile)
        update_future.result(timeout=30)
        reconcile_future.result(timeout=30)

    # The update may serialize before or after the concurrent reconciliation.
    # A final reconciliation must converge from whichever valid serial order won.
    app.reconcile(username)
    state = _state(app, username)
    assert state["desired"] == ["new.read", "new.write"]
    assert state["effective"] == state["desired"]
    assert state["missing"] == []
    assert state["obsolete"] == []

    events = _history(implementation, username)
    assert any(action == "DESIRED_PERMISSIONS_UPDATED" for action, _ in events)
    assert all(action in {"DESIRED_PERMISSIONS_UPDATED", "RECONCILIATION"}
               for action, _ in events)


def test_repeated_reconciliation_is_idempotent_and_audited(backend):
    implementation, app, username = backend
    app.set_desired_permissions(username, ["alpha.read", "beta.read"])

    first = app.reconcile(username)
    second = app.reconcile(username)
    third = app.reconcile(username)

    assert len(first["added"]) == 2
    assert second["added"] == second["removed"] == []
    assert third["added"] == third["removed"] == []
    assert second["unchanged"] == third["unchanged"] == [
        "alpha.read", "beta.read"
    ]

    events = _history(implementation, username)
    reconciliation_events = [
        metadata for action, metadata in events if action == "RECONCILIATION"
    ]
    assert len(reconciliation_events) == 3
    assert sum(len(event["added"]) for event in reconciliation_events) == 2
    assert all(
        set(event) == {"added", "removed", "unchanged"}
        for event in reconciliation_events
    )


def test_failed_locked_update_rolls_back_permissions_and_audit(backend, monkeypatch):
    implementation, app, username = backend
    app.set_desired_permissions(username, ["stable.read"])
    before = _history(implementation, username)

    def fail_audit(*args, **kwargs):
        raise RuntimeError("concurrency rollback probe")

    monkeypatch.setattr(app, "write_audit", fail_audit)
    with pytest.raises(RuntimeError, match="concurrency rollback probe"):
        app.set_desired_permissions(username, ["partial.write"])

    assert _state(app, username)["desired"] == ["stable.read"]
    assert _history(implementation, username) == before


def test_locking_one_principal_does_not_block_another(backend):
    implementation, app, username = backend
    other_username = f"other_{uuid.uuid4().hex[:12]}"
    app.create_principal(other_username)

    blocker = connect(implementation)
    try:
        with blocker.cursor() as cursor:
            cursor.execute(
                """
                SELECT principal_id
                FROM principals
                WHERE username = %s
                FOR UPDATE
                """,
                (username,),
            )

        completed = threading.Event()
        errors = []
        pool = ThreadPoolExecutor(max_workers=1)

        def update_other_principal():
            try:
                app.set_desired_permissions(other_username, ["other.read"])
            except Exception as error:
                errors.append(error)
            finally:
                completed.set()

        future = pool.submit(update_other_principal)
        completed_without_release = completed.wait(timeout=10)
    finally:
        # Always release the held row lock before waiting for a blocked worker,
        # so a regression fails the assertion rather than hanging the suite.
        if blocker.open:
            blocker.rollback()
            blocker.close()
        if "pool" in locals():
            pool.shutdown(wait=True)

    future.result(timeout=10)
    assert completed_without_release, (
        "An operation on a different principal was blocked by the lock."
    )
    assert not errors
    assert _state(app, other_username)["desired"] == ["other.read"]

    cleanup = connect(implementation)
    try:
        with cleanup.cursor() as cursor:
            cursor.execute(
                "DELETE FROM principals WHERE username = %s",
                (other_username,),
            )
        cleanup.commit()
    except Exception:
        cleanup.rollback()
        raise
    finally:
        cleanup.close()
