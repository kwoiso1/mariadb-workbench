def execute_returning(cursor, sql, params=()):
    """Execute a DML statement with RETURNING and return its rows."""
    cursor.execute(sql, params)
    return list(cursor.fetchall())