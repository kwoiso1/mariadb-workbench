"""Start the local MariaDB service, initialize both schemas, and run both demos.

The script is intended for the repository's Docker Compose development setup.
It uses the root password already stored in the untracked .env file and never
prints credentials. The demo replaces the principal named ``alice`` in each
application database, so confirmation is required unless --yes is supplied.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
DATABASES = {
    "conventional": "workbench_conventional",
    "native": "workbench_native",
}


def load_settings() -> dict[str, str]:
    env_path = ROOT / ".env"
    if not env_path.is_file():
        raise RuntimeError(
            "Missing .env. Copy .env.example to .env and set local passwords first."
        )

    from dotenv import dotenv_values

    raw = dotenv_values(env_path)
    settings = {key: value for key, value in raw.items() if value is not None}

    root_password = settings.get("MARIADB_ROOT_PASSWORD", "")
    app_password = settings.get("MARIADB_PASSWORD", "")
    db_password = settings.get("DB_PASSWORD", app_password)
    db_user = settings.get("DB_USER", "project")
    db_host = settings.get("DB_HOST", "127.0.0.1")
    db_port = settings.get("DB_PORT", "3307")

    if not root_password or root_password == "change_me_root":
        raise RuntimeError("Set a non-placeholder MARIADB_ROOT_PASSWORD in .env.")
    if not app_password or app_password == "change_me_app":
        raise RuntimeError("Set a non-placeholder MARIADB_PASSWORD in .env.")
    if db_password != app_password:
        raise RuntimeError(
            "DB_PASSWORD and MARIADB_PASSWORD must match for this Compose setup."
        )
    if db_user != "project":
        raise RuntimeError("This setup script expects DB_USER=project.")
    if db_host != "127.0.0.1" or db_port != "3307":
        raise RuntimeError(
            "This setup script expects DB_HOST=127.0.0.1 and DB_PORT=3307, "
            "matching compose.yaml."
        )

    return {
        "root_password": root_password,
        "app_password": app_password,
        "host": db_host,
        "port": db_port,
    }


def confirm_demo(assume_yes: bool) -> None:
    if assume_yes:
        return

    print(
        "The demonstration deletes and recreates the principal 'alice' in both "
        "application databases. Other principals are left untouched."
    )
    answer = input("Continue? [y/N] ").strip().lower()
    if answer not in {"y", "yes"}:
        raise RuntimeError("Cancelled; no demonstration data was changed.")


def start_database() -> None:
    print("Starting MariaDB with Docker Compose...")
    subprocess.run(
        ["docker", "compose", "up", "-d"],
        cwd=ROOT,
        check=True,
    )


def wait_for_database(settings: dict[str, str], timeout_seconds: int = 120) -> None:
    import pymysql

    print("Waiting for MariaDB to accept administrative connections...")
    deadline = time.monotonic() + timeout_seconds
    last_error: Exception | None = None

    while time.monotonic() < deadline:
        try:
            connection = pymysql.connect(
                host=settings["host"],
                port=int(settings["port"]),
                user="root",
                password=settings["root_password"],
                charset="utf8mb4",
                autocommit=True,
                connect_timeout=3,
            )
            connection.close()
            print("MariaDB is ready.")
            return
        except pymysql.MySQLError as error:
            last_error = error
            time.sleep(2)

    raise RuntimeError(
        f"MariaDB did not become ready within {timeout_seconds} seconds. "
        "Check `docker compose ps` and the container logs. "
        f"Last connection error: {last_error.__class__.__name__ if last_error else 'unknown'}"
    )


def initialize_schemas(settings: dict[str, str]) -> None:
    import pymysql

    print("Initializing conventional and native schemas as the MariaDB administrator...")
    admin_env = os.environ.copy()
    admin_env.update(
        {
            "DB_HOST": settings["host"],
            "DB_PORT": settings["port"],
            "DB_USER": "root",
            "DB_PASSWORD": settings["root_password"],
        }
    )

    for implementation in DATABASES:
        subprocess.run(
            [
                sys.executable,
                "-m",
                "app.cli",
                "--implementation",
                implementation,
                "init",
            ],
            cwd=ROOT,
            env=admin_env,
            check=True,
        )

    # The Compose-created project account initially receives privileges only
    # on the initial `workbench` database. Grant access narrowly to the two
    # application schemas; root credentials are not used by the application.
    connection = pymysql.connect(
        host=settings["host"],
        port=int(settings["port"]),
        user="root",
        password=settings["root_password"],
        charset="utf8mb4",
        autocommit=True,
    )
    try:
        with connection.cursor() as cursor:
            for database in DATABASES.values():
                cursor.execute(
                    f"GRANT ALL PRIVILEGES ON `{database}`.* TO 'project'@'%'"
                )
    finally:
        connection.close()


def run_demos(settings: dict[str, str]) -> None:
    print("Running the conventional and native CLI demonstrations...")
    app_env = os.environ.copy()
    app_env.update(
        {
            "DB_HOST": settings["host"],
            "DB_PORT": settings["port"],
            "DB_USER": "project",
            "DB_PASSWORD": settings["app_password"],
            "MARIADB_PASSWORD": settings["app_password"],
        }
    )

    for implementation in DATABASES:
        subprocess.run(
            [
                sys.executable,
                "-m",
                "app.cli",
                "--implementation",
                implementation,
                "demo",
            ],
            cwd=ROOT,
            env=app_env,
            check=True,
        )


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Start the local MariaDB service, initialize both application "
            "databases, grant project-scoped privileges, and run both demos."
        )
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="skip the confirmation before replacing the demo principal 'alice'",
    )
    args = parser.parse_args()

    try:
        import pymysql

        confirm_demo(args.yes)
        settings = load_settings()
        start_database()
        wait_for_database(settings)
        initialize_schemas(settings)
        run_demos(settings)
    except FileNotFoundError as error:
        print(
            "Error: Docker CLI was not found. Install Docker Desktop and ensure "
            "`docker compose` is available.",
            file=sys.stderr,
        )
        return 1
    except (RuntimeError, subprocess.CalledProcessError, pymysql.MySQLError) as error:
        print(f"Setup/demo failed: {error}", file=sys.stderr)
        return 1

    print("\nSetup and both demonstrations completed successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
