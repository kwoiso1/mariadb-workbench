import importlib
import uuid

import pymysql
import pytest

from app.db import connect


@pytest.mark.parametrize("implementation", ["conventional", "native"])
def test_reconcile_database_error_rolls_back_permission_and_audit_changes(
    implementation,
):
    app = importlib.import_module(f"app.{implementation}")
    username = f"failure_{uuid.uuid4().hex[:12]}"
    trigger_name = f"trg_fail_reconcile_{uuid.uuid4().hex[:12]}"
    trigger_created = False

    try:
        app.create_principal(username)
        app.set_desired_permissions(username, ["stable.read"])
        app.reconcile(username)

        connection = connect(implementation)
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    f"""
                    CREATE TRIGGER `{trigger_name}`
                    BEFORE INSERT ON effective_permissions
                    FOR EACH ROW
                    BEGIN
                        IF NEW.permission_code = 'failure.trigger' THEN
                            SIGNAL SQLSTATE '45000'
                                SET MESSAGE_TEXT = 'forced reconciliation failure';
                        END IF;
                    END
                    """
                )
                trigger_created = True
            connection.commit()
        finally:
            connection.close()

        app.set_desired_permissions(
            username,
            ["new.read", "failure.trigger"],
        )

        with pytest.raises(pymysql.MySQLError, match="forced reconciliation failure"):
            app.reconcile(username)

        state = app.show_permissions(username)
        assert state["desired"] == ["failure.trigger", "new.read"]
        assert state["effective"] == ["stable.read"]

        connection = connect(implementation)
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT COUNT(*) AS event_count
                    FROM audit_events
                    WHERE principal_id = (
                        SELECT principal_id
                        FROM principals
                        WHERE username = %s
                    )
                      AND action = 'RECONCILIATION'
                    """,
                    (username,),
                )
                event_count = cursor.fetchone()["event_count"]
        finally:
            connection.close()

        assert event_count == 1
    finally:
        connection = connect(implementation)
        try:
            with connection.cursor() as cursor:
                if trigger_created:
                    cursor.execute(f"DROP TRIGGER IF EXISTS `{trigger_name}`")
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
