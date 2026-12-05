
import os
import uuid

import pymysql
import pytest


def load_env():
    values = {}

    with open(".env", encoding="utf-8") as file:
        for line in file:
            line = line.strip()

            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                values[key.strip()] = value.strip()

    return values


@pytest.fixture
def db():
    env = load_env()

    connection = pymysql.connect(
        host="127.0.0.1",
        port=3307,
        user="project",
        password=env["MARIADB_PASSWORD"],
        database="workbench",
        autocommit=True
    )

    with connection.cursor() as cursor:
        cursor.execute("DROP TABLE IF EXISTS feature_test_tasks")

        cursor.execute("""
            CREATE TABLE feature_test_tasks (
                id UUID NOT NULL DEFAULT UUID_v4(),
                title VARCHAR(150) NOT NULL,
                priority TINYINT UNSIGNED NOT NULL DEFAULT 3,
                PRIMARY KEY (id),
                CHECK (priority BETWEEN 1 AND 5)
            ) ENGINE=InnoDB
        """)

    yield connection

    with connection.cursor() as cursor:
        cursor.execute("DROP TABLE IF EXISTS feature_test_tasks")

    connection.close()


def test_native_uuid_type(db):
    with db.cursor() as cursor:
        cursor.execute("""
            SELECT DATA_TYPE
            FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA = DATABASE()
              AND TABLE_NAME = 'feature_test_tasks'
              AND COLUMN_NAME = 'id'
        """)

        result = cursor.fetchone()

    assert result[0].lower() == "uuid"


def test_insert_returning_generates_uuid(db):
    with db.cursor() as cursor:
        cursor.execute("""
            INSERT INTO feature_test_tasks (title)
            VALUES (%s)
            RETURNING id, title, priority
        """, ("Test inserted task",))

        result = cursor.fetchone()

    assert result is not None
    generated = uuid.UUID(str(result[0]))
    assert str(generated) == str(result[0])
    assert generated.version == 4
    assert result[1] == "Test inserted task"
    assert result[2] == 3


def test_delete_returning_returns_deleted_record(db):
    task_id = str(uuid.uuid4())

    with db.cursor() as cursor:
        cursor.execute("""
            INSERT INTO feature_test_tasks (id, title)
            VALUES (%s, %s)
        """, (task_id, "Task to delete"))

        cursor.execute("""
            DELETE FROM feature_test_tasks
            WHERE id = %s
            RETURNING id, title
        """, (task_id,))

        result = cursor.fetchone()

        assert result is not None
        assert result[1] == "Task to delete"

        cursor.execute("""
            SELECT COUNT(*)
            FROM feature_test_tasks
            WHERE id = %s
        """, (task_id,))

        assert cursor.fetchone()[0] == 0


def test_duplicate_uuid_is_rejected(db):
    task_id = str(uuid.uuid4())

    with db.cursor() as cursor:
        cursor.execute("""
            INSERT INTO feature_test_tasks (id, title)
            VALUES (%s, %s)
        """, (task_id, "Original task"))

        with pytest.raises(pymysql.err.IntegrityError):
            cursor.execute("""
                INSERT INTO feature_test_tasks (id, title)
                VALUES (%s, %s)
            """, (task_id, "Duplicate task"))



def test_invalid_priority_is_rejected(db):
    with db.cursor() as cursor:
        with pytest.raises(pymysql.err.OperationalError) as exc_info:
            cursor.execute("""
                INSERT INTO feature_test_tasks (title, priority)
                VALUES (%s, %s)
            """, ("Invalid priority", 9))

        # MariaDB error 4025: CHECK constraint violation
        assert exc_info.value.args[0] == 4025

    db.rollback()


def test_uuid_v7_generation_returns_version_seven(db):
    with db.cursor() as cursor:
        cursor.execute("SELECT UUID_v7() AS generated_uuid")
        result = cursor.fetchone()

    generated = uuid.UUID(str(result[0]))
    assert generated.version == 7
