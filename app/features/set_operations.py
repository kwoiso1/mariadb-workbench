
from app.features.returning import execute_returning

def compare_sets(
    cursor,
    left_query,
    right_query,
    left_params=(),
    right_params=(),
    left_name="left",
    right_name="right",
):
    """Compare two SQL result sets using EXCEPT and INTERSECT."""

    cursor.execute(f"""
        WITH left_set AS ({left_query}),
             right_set AS ({right_query})

        SELECT 'left' AS result_type, value FROM left_set

        UNION ALL

        SELECT 'right', value FROM right_set

        UNION ALL

        SELECT 'missing', value
        FROM (
            SELECT value FROM left_set
            EXCEPT
            SELECT value FROM right_set
        ) AS missing

        UNION ALL

        SELECT 'obsolete', value
        FROM (
            SELECT value FROM right_set
            EXCEPT
            SELECT value FROM left_set
        ) AS obsolete

        UNION ALL

        SELECT 'unchanged', value
        FROM (
            SELECT value FROM left_set
            INTERSECT
            SELECT value FROM right_set
        ) AS unchanged

        ORDER BY result_type, value
    """, (*left_params, *right_params))

    names = {
        "left": left_name,
        "right": right_name,
    }

    result = {
        left_name: [],
        right_name: [],
        "missing": [],
        "obsolete": [],
        "unchanged": [],
    }

    for row in cursor.fetchall():
        result[names.get(row["result_type"], row["result_type"])].append(
            row["value"]
        )

    return result

def reconcile_set(
    cursor,
    target_table,
    desired_table,
    scope_column,
    key_column,
    scope_value,
    returning_columns,
):
    """Synchronize a target set with a desired set."""

    # Calculate unchanged permissions BEFORE modifying either set.
    cursor.execute(f"""
        SELECT {key_column} AS value
        FROM {desired_table}
        WHERE {scope_column} = %s

        INTERSECT

        SELECT {key_column} AS value
        FROM {target_table}
        WHERE {scope_column} = %s

        ORDER BY value
    """, (scope_value, scope_value))

    unchanged = [row["value"] for row in cursor.fetchall()]

    # Delete obsolete records and retrieve them in the same operation.
    removed = execute_returning(cursor, f"""
        DELETE FROM {target_table}
        WHERE {scope_column} = %s
          AND NOT EXISTS (
              SELECT 1
              FROM {desired_table}
              WHERE {desired_table}.{scope_column} =
                    {target_table}.{scope_column}
                AND {desired_table}.{key_column} =
                    {target_table}.{key_column}
          )
        RETURNING {returning_columns}
    """, (scope_value,))

    # EXCEPT identifies missing records; INSERT RETURNING retrieves them.
    added = execute_returning(cursor, f"""
        INSERT INTO {target_table} ({scope_column}, {key_column})
        SELECT %s, value
        FROM (
            SELECT {key_column} AS value
            FROM {desired_table}
            WHERE {scope_column} = %s

            EXCEPT

            SELECT {key_column} AS value
            FROM {target_table}
            WHERE {scope_column} = %s
        ) AS missing
        RETURNING {returning_columns}
    """, (scope_value, scope_value, scope_value))

    added.sort(key=lambda row: row[key_column])
    removed.sort(key=lambda row: row[key_column])

    return {
        "added": added,
        "removed": removed,
        "unchanged": unchanged,
    }