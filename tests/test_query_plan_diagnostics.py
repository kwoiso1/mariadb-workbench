import uuid

from app import native
from app.db import connect
from benchmarks.query_plan_diagnostics import PLANS, explain


def test_active_native_query_shapes_produce_json_explain_plans(capsys):
    username = f"plan_{uuid.uuid4().hex[:12]}"
    native.create_principal(username)

    try:
        native.set_desired_permissions(
            username,
            ["documents.read", "documents.write"],
        )
        native.reconcile(username)

        connection = connect("native")
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT principal_id FROM principals WHERE username = %s",
                    (username,),
                )
                principal_id = cursor.fetchone()["principal_id"]

                plans = [
                    explain(cursor, title, query, (principal_id, principal_id))
                    for title, query in PLANS
                ]
        finally:
            connection.close()

        assert len(plans) == 3
        assert all(isinstance(plan, dict) for plan in plans)
        output = capsys.readouterr().out
        assert all(title in output for title, _ in PLANS)
    finally:
        connection = connect("native")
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
