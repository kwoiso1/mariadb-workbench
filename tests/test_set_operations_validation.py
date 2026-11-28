import pytest

from app.features.set_operations_optimized import (
    _validate_identifier,
    _validate_returning_columns,
)


@pytest.mark.parametrize(
    "identifier",
    ["principals", "principal_id", "_private", "permission2", "A"],
)
def test_valid_sql_identifiers_are_preserved(identifier):
    assert _validate_identifier(identifier) == identifier


@pytest.mark.parametrize(
    "identifier",
    [
        "",
        None,
        123,
        "two words",
        "table.column",
        "table`",
        "name; DROP TABLE principals",
        "name--comment",
        "name/*comment*/",
        "x) OR (1=1",
        "a" * 65,
    ],
)
def test_invalid_sql_identifiers_are_rejected(identifier):
    with pytest.raises(ValueError, match="Invalid SQL identifier"):
        _validate_identifier(identifier)


@pytest.mark.parametrize(
    ("columns", "expected"),
    [
        ("permission_code", "permission_code"),
        ("permission_code, granted_at", "permission_code, granted_at"),
        ("_id, value2", "_id, value2"),
    ],
)
def test_valid_returning_column_lists(columns, expected):
    assert _validate_returning_columns(columns) == expected


@pytest.mark.parametrize(
    "columns",
    ["", ",", "id,", ",id", "id,,name", "id DESC", "id; DROP TABLE x"],
)
def test_invalid_returning_column_lists_are_rejected(columns):
    with pytest.raises(ValueError):
        _validate_returning_columns(columns)
