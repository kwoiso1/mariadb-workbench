
import re

from app.features.returning import execute_returning


# ------------------------------------------------------------
# Identifier validation
# ------------------------------------------------------------

_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _validate_identifier(identifier):
    """Accept only simple, unqualified MariaDB identifiers.

    Dynamic identifiers cannot be supplied as SQL value parameters. The
    helper therefore permits ASCII letters/underscores initially, followed
    by ASCII letters, digits, or underscores, and enforces MariaDB's
    64-character identifier limit. SQL fragments and qualified names are
    deliberately rejected.
    """
    if (
        not isinstance(identifier, str)
        or not identifier
        or len(identifier) > 64
        or not _IDENTIFIER.fullmatch(identifier)
    ):
        raise ValueError(f"Invalid SQL identifier: {identifier!r}")

    return identifier


def _validate_returning_columns(columns):
    if not isinstance(columns, str):
        raise ValueError("returning_columns must be a string")

    raw_columns = columns.split(",")
    if not raw_columns or any(not column.strip() for column in raw_columns):
        raise ValueError("At least one valid RETURNING column is required")

    validated = [
        _validate_identifier(column.strip())
        for column in raw_columns
    ]

    return ", ".join(validated)


# ------------------------------------------------------------
# Set comparison
# ------------------------------------------------------------


def compare_sets(
    cursor,
    left_query,
    right_query,
    left_params=(),
    right_params=(),
    left_name="left",
    right_name="right",
):
    """
    Compare two SQL result sets.

    Each distinct value is returned once with membership
    indicators for both input sets.

    Classification and final ordering are performed in Python.
    """

    cursor.execute(f"""
        WITH combined AS (
            SELECT value, 1 AS in_left, 0 AS in_right
            FROM ({left_query}) AS left_input

            UNION ALL

            SELECT value, 0 AS in_left, 1 AS in_right
            FROM ({right_query}) AS right_input
        ),

        classified AS (
            SELECT
                value,
                MAX(in_left) AS in_left,
                MAX(in_right) AS in_right
            FROM combined
            GROUP BY value
        )

        SELECT
            value,
            in_left,
            in_right
        FROM classified
    """, (*left_params, *right_params))

    result = {
        left_name: [],
        right_name: [],
        "missing": [],
        "obsolete": [],
        "unchanged": [],
    }

    for row in cursor.fetchall():
        value = row["value"]
        in_left = bool(row["in_left"])
        in_right = bool(row["in_right"])

        if in_left:
            result[left_name].append(value)

        if in_right:
            result[right_name].append(value)

        if in_left and not in_right:
            result["missing"].append(value)

        elif in_right and not in_left:
            result["obsolete"].append(value)

        elif in_left and in_right:
            result["unchanged"].append(value)

    for values in result.values():
        values.sort()

    return result



# ------------------------------------------------------------
# Set reconciliation
# ------------------------------------------------------------

def reconcile_set(
    cursor,
    target_table,
    desired_table,
    scope_column,
    key_column,
    scope_value,
    returning_columns,
):
    """
    Synchronize a target set with a desired set.

    INTERSECT identifies unchanged values.
    DELETE ... NOT EXISTS removes obsolete records.
    INSERT ... EXCEPT inserts missing records.
    RETURNING retrieves the actual inserted and deleted records.

    SQL performs the set operations and modifications directly.
    No dynamically generated IN lists or VALUES statements are needed.
    """

    target_table = _validate_identifier(target_table)
    desired_table = _validate_identifier(desired_table)
    scope_column = _validate_identifier(scope_column)
    key_column = _validate_identifier(key_column)
    returning_columns = _validate_returning_columns(returning_columns)

    # --------------------------------------------------------
    # 1. Find unchanged values using INTERSECT.
    # --------------------------------------------------------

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

    unchanged = [
        row["value"]
        for row in cursor.fetchall()
    ]

    # --------------------------------------------------------
    # 2. Delete obsolete records.
    # --------------------------------------------------------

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

    # --------------------------------------------------------
    # 3. Insert missing records using EXCEPT.
    # --------------------------------------------------------

    added = execute_returning(cursor, f"""
        INSERT INTO {target_table}
            ({scope_column}, {key_column})
        SELECT %s, missing.value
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

    # --------------------------------------------------------
    # 4. Return a consistent result.
    # --------------------------------------------------------

    added.sort(key=lambda row: row[key_column])
    removed.sort(key=lambda row: row[key_column])

    return {
        "added": added,
        "removed": removed,
        "unchanged": unchanged,
    }
