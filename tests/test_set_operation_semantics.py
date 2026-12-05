from app.db import connect
from app.features.set_operations_optimized import compare_sets


def test_except_and_intersect_eliminate_duplicate_rows():
    connection = connect("native")
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT value
                FROM (
                    SELECT 'alpha' AS value
                    UNION ALL SELECT 'alpha'
                    UNION ALL SELECT 'beta'
                ) AS left_values
                INTERSECT
                SELECT value
                FROM (
                    SELECT 'alpha' AS value
                    UNION ALL SELECT 'alpha'
                ) AS right_values
                ORDER BY value
                """
            )
            intersection = [row["value"] for row in cursor.fetchall()]

            cursor.execute(
                """
                SELECT value
                FROM (
                    SELECT 'alpha' AS value
                    UNION ALL SELECT 'alpha'
                    UNION ALL SELECT 'beta'
                ) AS left_values
                EXCEPT
                SELECT value
                FROM (
                    SELECT 'alpha' AS value
                    UNION ALL SELECT 'alpha'
                ) AS right_values
                ORDER BY value
                """
            )
            difference = [row["value"] for row in cursor.fetchall()]

        assert intersection == ["alpha"]
        assert difference == ["beta"]
    finally:
        connection.close()


def test_grouped_comparison_collapses_duplicate_input_rows():
    connection = connect("native")
    try:
        with connection.cursor() as cursor:
            result = compare_sets(
                cursor,
                """
                SELECT 'alpha' AS value
                UNION ALL SELECT 'alpha'
                UNION ALL SELECT 'beta'
                """,
                """
                SELECT 'alpha' AS value
                UNION ALL SELECT 'gamma'
                UNION ALL SELECT 'gamma'
                """,
            )

        assert result == {
            "left": ["alpha", "beta"],
            "right": ["alpha", "gamma"],
            "missing": ["beta"],
            "obsolete": ["gamma"],
            "unchanged": ["alpha"],
        }
    finally:
        connection.close()
