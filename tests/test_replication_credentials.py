from pathlib import Path

import pytest

from scripts.replication_demo import read_env


def test_replication_password_is_required(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("MARIADB_ROOT_PASSWORD=root-secret\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="REPLICATION_PASSWORD"):
        read_env(env_file)


def test_replication_credentials_are_loaded_without_printing(tmp_path, capsys):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "MARIADB_ROOT_PASSWORD=root-secret\nREPLICATION_USER=replication_demo\nREPLICATION_PASSWORD=replica-secret\n",
        encoding="utf-8",
    )
    values = read_env(env_file)
    assert values["REPLICATION_PASSWORD"] == "replica-secret"
    assert values["REPLICATION_USER"] == "replication_demo"
    assert "replica-secret" not in capsys.readouterr().out
