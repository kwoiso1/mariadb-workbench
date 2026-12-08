"""Compare MariaDB UUIDv4 and UUIDv7 insertion behaviour.

Both tables use the same native UUID type and schema. MariaDB generates the
identifiers in both cases; only the UUID version differs. The benchmark
reports insert latency and the fraction of adjacent inserted UUIDs that are
in increasing order. The latter is a simple locality indicator, not a direct
measurement of page splits or production index performance.
"""

import statistics
import time
import uuid

from app.db import connect

ROWS = 10_000
ROUNDS = 15
WARMUPS = 3
IMPLEMENTATIONS = ("uuid_v4", "uuid_v7")


def summarize(values):
    ordered = sorted(values)
    return {
        "median": statistics.median(values),
        "mean": statistics.mean(values),
        "stdev": statistics.stdev(values) if len(values) > 1 else 0.0,
        "iqr": (
            statistics.quantiles(ordered, n=4)[2]
            - statistics.quantiles(ordered, n=4)[0]
            if len(ordered) >= 4 else 0.0
        ),
        "min": min(values),
        "max": max(values),
    }


def reset_table(cursor, table):
    cursor.execute(f"TRUNCATE TABLE {table}")


def insert_rows(cursor, table, payloads):
    cursor.executemany(
        f"INSERT INTO {table} (payload) VALUES (%s)",
        [(payload,) for payload in payloads],
    )


def measure(connection):
    payloads = [f"uuid-version-row-{i}" for i in range(ROWS)]
    samples = {name: [] for name in IMPLEMENTATIONS}

    for iteration in range(WARMUPS + ROUNDS):
        order = (
            IMPLEMENTATIONS
            if iteration % 2 == 0
            else tuple(reversed(IMPLEMENTATIONS))
        )
        pair = {}
        for name in order:
            table = f"benchmark_{name}"
            with connection.cursor() as cursor:
                reset_table(cursor, table)
            connection.commit()

            started = time.perf_counter()
            with connection.cursor() as cursor:
                insert_rows(cursor, table, payloads)
            connection.commit()
            pair[name] = (time.perf_counter() - started) * 1000

        if iteration >= WARMUPS:
            for name in IMPLEMENTATIONS:
                samples[name].append(pair[name])

    return {name: summarize(values) for name, values in samples.items()}


def increasing_fraction(connection, table):
    with connection.cursor() as cursor:
        cursor.execute(f"""
            SELECT
                SUM(current_row.id > previous_row.id) AS increasing_pairs,
                COUNT(*) AS adjacent_pairs
            FROM {table} AS current_row
            JOIN {table} AS previous_row
              ON previous_row.seq = current_row.seq - 1
        """)
        row = cursor.fetchone()
    count = row["adjacent_pairs"]
    return (row["increasing_pairs"] / count * 100) if count else 0.0


def main():
    print("MARIADB UUID VERSION BENCHMARK")
    print(f"Rows per trial: {ROWS:,}; rounds: {ROUNDS}; warmups: {WARMUPS}")
    print("Connection setup, table cleanup, and validation are excluded.")
    print("Timed section includes multi-row INSERT execution and commit.")

    connection = connect("native")
    try:
        with connection.cursor() as cursor:
            cursor.execute("DROP TABLE IF EXISTS benchmark_uuid_v4")
            cursor.execute("DROP TABLE IF EXISTS benchmark_uuid_v7")
            cursor.execute("""
                CREATE TABLE benchmark_uuid_v4 (
                    seq BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
                    id UUID NOT NULL DEFAULT UUID_v4(),
                    payload VARCHAR(64) NOT NULL,
                    PRIMARY KEY (id),
                    UNIQUE KEY uq_uuid_v4_seq (seq)
                ) ENGINE=InnoDB
            """)
            cursor.execute("""
                CREATE TABLE benchmark_uuid_v7 (
                    seq BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
                    id UUID NOT NULL DEFAULT UUID_v7(),
                    payload VARCHAR(64) NOT NULL,
                    PRIMARY KEY (id),
                    UNIQUE KEY uq_uuid_v7_seq (seq)
                ) ENGINE=InnoDB
            """)
        connection.commit()

        results = measure(connection)
        for name in IMPLEMENTATIONS:
            item = results[name]
            print(
                f"\n{name}: median={item['median']:.3f} ms "
                f"mean={item['mean']:.3f} ms stdev={item['stdev']:.3f} ms "
                f"IQR={item['iqr']:.3f} ms min={item['min']:.3f} ms "
                f"max={item['max']:.3f} ms"
            )

        for name, expected_version in (("uuid_v4", 4), ("uuid_v7", 7)):
            table = f"benchmark_{name}"
            fraction = increasing_fraction(connection, table)
            with connection.cursor() as cursor:
                cursor.execute(f"SELECT id FROM {table} ORDER BY seq LIMIT 10")
                sample_ids = [uuid.UUID(str(row["id"])) for row in cursor.fetchall()]
            if len(sample_ids) != 10 or any(item.version != expected_version for item in sample_ids):
                raise RuntimeError(f"{name} generated an unexpected UUID version")
            print(
                f"{name} adjacent inserted UUIDs in increasing order: "
                f"{fraction:.2f}%"
            )

        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    (SELECT COUNT(*) FROM benchmark_uuid_v4) AS v4_rows,
                    (SELECT COUNT(*) FROM benchmark_uuid_v7) AS v7_rows
            """)
            counts = cursor.fetchone()
            if counts["v4_rows"] != ROWS or counts["v7_rows"] != ROWS:
                raise RuntimeError(f"Unexpected final row counts: {counts}")
            cursor.execute("DROP TABLE benchmark_uuid_v4")
            cursor.execute("DROP TABLE benchmark_uuid_v7")
        connection.commit()
    finally:
        connection.close()

    print("\nUUID VERSION BENCHMARK COMPLETE")


if __name__ == "__main__":
    main()
