"""Run an isolated two-node MariaDB UUID replication demonstration.

The script recreates only its dedicated replication Compose project and its
named volumes. It does not touch the main application database volume.
"""

import argparse
import re
import subprocess
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
COMPOSE_FILE = ROOT / "replication" / "compose.yaml"
PROJECT = "mariadb-workbench-uuid-replication"
PRIMARY_PORT = 3310
REPLICA_PORT = 3311
REPLICATION_USER = "replication_demo"


def read_env(path):
    values = {}
    if not path.exists():
        raise RuntimeError("Create .env from .env.example before running this demo")
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip().strip('"').strip("'")
    if not values.get("MARIADB_ROOT_PASSWORD"):
        raise RuntimeError(".env must define MARIADB_ROOT_PASSWORD")
    replication_password = values.get("REPLICATION_PASSWORD", "")
    if not replication_password or replication_password == "change_me_replication":
        raise RuntimeError(".env must define a non-placeholder REPLICATION_PASSWORD")
    replication_user = values.get("REPLICATION_USER", REPLICATION_USER)
    if not re.fullmatch(r"[A-Za-z0-9_]{1,32}", replication_user):
        raise RuntimeError("REPLICATION_USER must contain 1 to 32 letters, digits, or underscores")
    return values


def compose(*args):
    command = [
        "docker", "compose", "-f", str(COMPOSE_FILE),
        "--project-directory", str(ROOT), "-p", PROJECT, *args,
    ]
    subprocess.run(command, cwd=ROOT, check=True)


def connect(port, password, timeout=3):
    import pymysql

    return pymysql.connect(
        host="127.0.0.1",
        port=port,
        user="root",
        password=password,
        autocommit=True,
        connect_timeout=timeout,
        cursorclass=pymysql.cursors.DictCursor,
    )


def wait_for_server(port, password, timeout=150):
    deadline = time.monotonic() + timeout
    last_error = None
    while time.monotonic() < deadline:
        try:
            return connect(port, password)
        except Exception as error:  # server is still initializing
            last_error = error
            time.sleep(2)
    raise RuntimeError(f"MariaDB on port {port} did not become ready: {last_error}")


def wait_for_replica(connection, timeout=90):
    deadline = time.monotonic() + timeout
    last_status = None
    while time.monotonic() < deadline:
        with connection.cursor() as cursor:
            cursor.execute("SHOW SLAVE STATUS")
            last_status = cursor.fetchone()
        if last_status:
            if (
                last_status.get("Slave_IO_Running") == "Yes"
                and last_status.get("Slave_SQL_Running") == "Yes"
            ):
                return last_status
            if last_status.get("Last_IO_Error") or last_status.get("Last_SQL_Error"):
                raise RuntimeError(
                    "Replication error: "
                    f"IO={last_status.get('Last_IO_Error')}; "
                    f"SQL={last_status.get('Last_SQL_Error')}"
                )
        time.sleep(1)
    raise RuntimeError(f"Replica did not start: {last_status}")


def wait_for_replicated_row(connection, label, timeout=45):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT id FROM replication_lab.uuid_probe WHERE label=%s",
                (label,),
            )
            row = cursor.fetchone()
        if row:
            return str(row["id"])
        time.sleep(0.5)
    raise RuntimeError("Timed out waiting for the UUID row on the replica")


def run_demo(root_password, replication_password, replication_user=REPLICATION_USER):
    print("Starting isolated MariaDB primary and replica containers...")
    compose("down", "--volumes", "--remove-orphans")
    compose("up", "-d")

    primary = wait_for_server(PRIMARY_PORT, root_password)
    replica = wait_for_server(REPLICA_PORT, root_password)
    try:
        with primary.cursor() as cursor:
            cursor.execute(
                f"CREATE USER '{replication_user}'@'%%' "
                "IDENTIFIED BY %s",
                (replication_password,),
            )
            cursor.execute(
                f"GRANT REPLICATION SLAVE ON *.* TO '{replication_user}'@'%'"
            )
            cursor.execute("RESET MASTER")

        with replica.cursor() as cursor:
            cursor.execute(
                "CHANGE MASTER TO "
                "MASTER_HOST='primary', MASTER_PORT=3306, "
                f"MASTER_USER='{replication_user}', "
                "MASTER_PASSWORD=%s, "
                "MASTER_USE_GTID=slave_pos",
                (replication_password,)
            )
            cursor.execute("START SLAVE")
        status = wait_for_replica(replica)
        print(
            "Replication threads: "
            f"IO={status['Slave_IO_Running']}, "
            f"SQL={status['Slave_SQL_Running']}"
        )

        with primary.cursor() as cursor:
            cursor.execute("CREATE DATABASE replication_lab")
            cursor.execute("""
                CREATE TABLE replication_lab.uuid_probe (
                    id UUID NOT NULL DEFAULT UUID_v4(),
                    label VARCHAR(80) NOT NULL,
                    PRIMARY KEY (id),
                    UNIQUE KEY uq_uuid_probe_label (label)
                ) ENGINE=InnoDB
            """)
        print("Created the UUID probe table on the primary; DDL is replicated.")

        # Test both UUID versions under STATEMENT format. Each transaction is
        # rolled back after SHOW WARNINGS, so no unsafe event reaches the replica.
        for version, function_name in ((4, "UUID_v4"), (7, "UUID_v7")):
            primary.autocommit(False)
            with primary.cursor() as cursor:
                cursor.execute("SET SESSION binlog_format='STATEMENT'")
                cursor.execute(
                    "INSERT INTO replication_lab.uuid_probe (id, label) "
                    f"VALUES ({function_name}(), %s)",
                    (f"statement-format-uuid-v{version}-rolled-back",),
                )
                cursor.execute("SHOW WARNINGS")
                warnings = cursor.fetchall()
            primary.rollback()
            print(f"\nSTATEMENT-format warning for UUIDv{version}():")
            for warning in warnings:
                print(warning)
            if not any(
                "unsafe" in str(warning.get("Message", "")).lower()
                for warning in warnings
            ):
                raise RuntimeError(
                    f"Expected MariaDB to warn that UUIDv{version}() is unsafe "
                    "in statement-based binary logging."
                )

        # MIXED format must log the generated row value so the replica does
        # not independently evaluate the non-deterministic UUID function.
        primary.autocommit(True)
        replicated_ids = {}
        for version, function_name in ((4, "UUID_v4"), (7, "UUID_v7")):
            label = f"mixed-format-uuid-v{version}"
            with primary.cursor() as cursor:
                cursor.execute("SET SESSION binlog_format='MIXED'")
                cursor.execute(
                    "INSERT INTO replication_lab.uuid_probe (id, label) "
                    f"VALUES ({function_name}(), %s) RETURNING id",
                    (label,),
                )
                primary_id = str(cursor.fetchone()["id"])
            replica_id = wait_for_replicated_row(replica, label)
            print(f"\nMIXED-format committed UUIDv{version}() row:")
            print(f"  primary UUID: {primary_id}")
            print(f"  replica UUID: {replica_id}")
            if primary_id != replica_id:
                raise RuntimeError(
                    f"Primary and replica UUIDv{version} values do not match"
                )
            replicated_ids[version] = primary_id
            print("  result: identical generated UUID replicated to the replica")

        with primary.cursor() as cursor:
            cursor.execute("SELECT @@log_bin AS log_bin, @@binlog_format AS binlog_format")
            print("\nPrimary binary-log configuration:", cursor.fetchone())
            cursor.execute("SHOW MASTER STATUS")
            master_status = cursor.fetchone()
            if master_status:
                print("Master status:", master_status)
                binlog_file = master_status.get("File")
                if binlog_file and re.fullmatch(r"[A-Za-z0-9._-]+", binlog_file):
                    cursor.execute(f"SHOW BINLOG EVENTS IN '{binlog_file}'")
                    events = cursor.fetchall()
                    relevant = [
                        event for event in events
                        if event.get("Event_type") in {
                            "Table_map", "Write_rows", "Query", "Xid"
                        }
                    ]
                    print("Recent binary-log event types:")
                    for event in relevant[-12:]:
                        print(
                            f"  {event.get('Event_type')}: "
                            f"{event.get('Info', '')}"
                        )
                    row_events = [
                        event for event in events
                        if "Write_rows" in str(event.get("Event_type", ""))
                    ]
                    if not row_events:
                        raise RuntimeError(
                            "MIXED logging did not expose a row event in the binary log."
                        )
    finally:
        primary.close()
        replica.close()

    print("\nReplication demo completed. The isolated containers remain running.")
    print(
        "Stop and remove this demo and its volumes with:\n"
        f"  docker compose -f replication/compose.yaml "
        f"--project-directory . -p {PROJECT} down --volumes"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--cleanup",
        action="store_true",
        help="remove only the isolated replication containers and their volumes",
    )
    args = parser.parse_args()
    if args.cleanup:
        compose("down", "--volumes", "--remove-orphans")
        print("Replication demo containers and volumes removed.")
        return
    values = read_env(ROOT / ".env")
    run_demo(
        values["MARIADB_ROOT_PASSWORD"],
        values["REPLICATION_PASSWORD"],
        values.get("REPLICATION_USER", REPLICATION_USER),
    )


if __name__ == "__main__":
    main()
