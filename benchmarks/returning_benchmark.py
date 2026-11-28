
import statistics
import time
import uuid

from app.db import connect
from app.features.returning import execute_returning


# ------------------------------------------------------------
# Configuration
# ------------------------------------------------------------

ROUNDS = 25
WARMUP_ROUNDS = 5

BATCH_SIZES = (1, 10, 100, 1000)

TABLE_NAME = "benchmark_returning_permissions"

# Both databases deliberately use the same schema here.
# This isolates RETURNING from the application's UUID storage difference.


# ------------------------------------------------------------
# Database helpers
# ------------------------------------------------------------

def get_connection(implementation):
    if implementation == "native":
        return connect("native")

    return connect()


def create_benchmark_table(implementation):
    connection = get_connection(implementation)

    try:
        with connection.cursor() as cursor:
            cursor.execute(f"""
                CREATE TABLE IF NOT EXISTS {TABLE_NAME} (
                    principal_id CHAR(36) NOT NULL,
                    permission_code VARCHAR(100) NOT NULL,
                    granted_at TIMESTAMP(6) NOT NULL
                        DEFAULT CURRENT_TIMESTAMP(6),
                    PRIMARY KEY (principal_id, permission_code)
                ) ENGINE=InnoDB
            """)

        connection.commit()

    finally:
        connection.close()


def drop_benchmark_table(implementation):
    connection = get_connection(implementation)

    try:
        with connection.cursor() as cursor:
            cursor.execute(f"DROP TABLE IF EXISTS {TABLE_NAME}")

        connection.commit()

    finally:
        connection.close()


def clear_permissions(implementation, principal_id):
    connection = get_connection(implementation)

    try:
        with connection.cursor() as cursor:
            cursor.execute(f"""
                DELETE FROM {TABLE_NAME}
                WHERE principal_id = %s
            """, (principal_id,))

        connection.commit()

    finally:
        connection.close()


def seed_permissions(implementation, principal_id, codes):
    connection = get_connection(implementation)

    try:
        with connection.cursor() as cursor:
            cursor.execute(f"""
                DELETE FROM {TABLE_NAME}
                WHERE principal_id = %s
            """, (principal_id,))

            if codes:
                cursor.executemany(f"""
                    INSERT INTO {TABLE_NAME}
                        (principal_id, permission_code)
                    VALUES (%s, %s)
                """, [
                    (principal_id, code)
                    for code in codes
                ])

        connection.commit()

    finally:
        connection.close()


# ------------------------------------------------------------
# INSERT operations
# ------------------------------------------------------------

def conventional_insert(principal_id, codes):
    """
    Conventional equivalent:
        INSERT
        SELECT inserted rows
    """

    connection = get_connection("conventional")

    try:
        with connection.cursor() as cursor:
            values_sql = ", ".join(
                ["(%s, %s)"] * len(codes)
            )

            params = tuple(
                value
                for code in codes
                for value in (principal_id, code)
            )

            cursor.execute(f"""
                INSERT INTO {TABLE_NAME}
                    (principal_id, permission_code)
                VALUES {values_sql}
            """, params)

            placeholders = ", ".join(
                ["%s"] * len(codes)
            )

            cursor.execute(f"""
                SELECT permission_code, granted_at
                FROM {TABLE_NAME}
                WHERE principal_id = %s
                  AND permission_code IN ({placeholders})
            """, (principal_id, *codes))

            rows = cursor.fetchall()

        connection.commit()
        return rows

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def native_insert(principal_id, codes):
    """
    Native equivalent:
        INSERT ... RETURNING

    Uses the same execute_returning helper as the application.
    """

    connection = get_connection("native")

    try:
        with connection.cursor() as cursor:
            values_sql = ", ".join(
                ["(%s, %s)"] * len(codes)
            )

            params = tuple(
                value
                for code in codes
                for value in (principal_id, code)
            )

            rows = execute_returning(cursor, f"""
                INSERT INTO {TABLE_NAME}
                    (principal_id, permission_code)
                VALUES {values_sql}
                RETURNING permission_code, granted_at
            """, params)

        connection.commit()
        return rows

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# ------------------------------------------------------------
# DELETE operations
# ------------------------------------------------------------

def conventional_delete(principal_id, codes):
    """
    Conventional equivalent:
        SELECT rows
        DELETE rows
    """

    connection = get_connection("conventional")

    try:
        with connection.cursor() as cursor:
            placeholders = ", ".join(
                ["%s"] * len(codes)
            )

            params = (principal_id, *codes)

            cursor.execute(f"""
                SELECT permission_code, granted_at
                FROM {TABLE_NAME}
                WHERE principal_id = %s
                  AND permission_code IN ({placeholders})
            """, params)

            rows = cursor.fetchall()

            cursor.execute(f"""
                DELETE FROM {TABLE_NAME}
                WHERE principal_id = %s
                  AND permission_code IN ({placeholders})
            """, params)

        connection.commit()
        return rows

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def native_delete(principal_id, codes):
    """
    Native equivalent:
        DELETE ... RETURNING

    Uses the same execute_returning helper as the application.
    """

    connection = get_connection("native")

    try:
        with connection.cursor() as cursor:
            placeholders = ", ".join(
                ["%s"] * len(codes)
            )

            rows = execute_returning(cursor, f"""
                DELETE FROM {TABLE_NAME}
                WHERE principal_id = %s
                  AND permission_code IN ({placeholders})
                RETURNING permission_code, granted_at
            """, (principal_id, *codes))

        connection.commit()
        return rows

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# ------------------------------------------------------------
# Measurement and verification
# ------------------------------------------------------------

def measure(function):
    start = time.perf_counter()
    result = function()
    elapsed = (time.perf_counter() - start) * 1000

    return elapsed, result


def summarize(samples):
    ordered = sorted(samples)

    q1 = statistics.median(ordered[:len(ordered) // 2])
    q3 = statistics.median(
        ordered[(len(ordered) + 1) // 2:]
    )

    return {
        "median": statistics.median(samples),
        "mean": statistics.mean(samples),
        "stdev": statistics.stdev(samples) if len(samples) > 1 else 0,
        "iqr": q3 - q1,
        "min": min(samples),
        "max": max(samples),
    }


def print_summary(label, samples):
    stats = summarize(samples)

    print(
        f"  {label:<14}"
        f"median={stats['median']:9.3f} ms  "
        f"mean={stats['mean']:9.3f} ms  "
        f"stdev={stats['stdev']:8.3f} ms  "
        f"IQR={stats['iqr']:8.3f} ms  "
        f"min={stats['min']:8.3f} ms  "
        f"max={stats['max']:8.3f} ms"
    )


def verify_rows(conventional_rows, native_rows, expected_codes):
    conventional_codes = sorted(
        row["permission_code"]
        for row in conventional_rows
    )

    native_codes = sorted(
        row["permission_code"]
        for row in native_rows
    )

    expected = sorted(expected_codes)

    if conventional_codes != expected:
        raise AssertionError(
            "Conventional implementation returned unexpected rows."
        )

    if native_codes != expected:
        raise AssertionError(
            "Native implementation returned unexpected rows."
        )

    if conventional_codes != native_codes:
        raise AssertionError(
            "The implementations returned different records."
        )


def paired_improvements(conventional, native):
    return [
        (c - n) / c * 100
        for c, n in zip(conventional, native)
    ]


def print_paired_summary(conventional, native):
    improvements = paired_improvements(
        conventional,
        native,
    )

    stats = summarize(improvements)

    print(
        f"  {'Native improvement':<22}"
        f"median={stats['median']:8.2f}%  "
        f"mean={stats['mean']:8.2f}%  "
        f"stdev={stats['stdev']:7.2f}%  "
        f"IQR={stats['iqr']:7.2f}%"
    )


# ------------------------------------------------------------
# Benchmark execution
# ------------------------------------------------------------

def benchmark_operation(
    operation_name,
    batch_size,
    principal_id,
    codes,
    rounds,
    warmup=False,
):
    if operation_name == "INSERT":
        operations = {
            "conventional": conventional_insert,
            "native": native_insert,
        }
    elif operation_name == "DELETE":
        operations = {
            "conventional": conventional_delete,
            "native": native_delete,
        }
    else:
        raise ValueError(f"Unknown operation: {operation_name}")

    samples = {
        "conventional": [],
        "native": [],
    }

    for round_number in range(rounds):

        # Restore equivalent initial state outside the timed section.
        if operation_name == "INSERT":
            for implementation in ("conventional", "native"):
                clear_permissions(
                    implementation,
                    principal_id,
                )

        else:
            for implementation in ("conventional", "native"):
                seed_permissions(
                    implementation,
                    principal_id,
                    codes,
                )

        # Alternate execution order to reduce systematic ordering bias.
        if round_number % 2 == 0:
            order = ("conventional", "native")
        else:
            order = ("native", "conventional")

        results = {}

        for implementation in order:
            elapsed, rows = measure(
                lambda impl=implementation: operations[impl](
                    principal_id,
                    codes,
                )
            )

            results[implementation] = rows

            if not warmup:
                samples[implementation].append(elapsed)

        verify_rows(
            results["conventional"],
            results["native"],
            codes,
        )

    return samples


def benchmark_batch(batch_size, principal_id, run_token):
    insert_codes = [
        f"{run_token}-insert-{i:06d}"
        for i in range(batch_size)
    ]

    delete_codes = [
        f"{run_token}-delete-{i:06d}"
        for i in range(batch_size)
    ]

    print(f"\n{'=' * 80}")
    print(f"Batch size: {batch_size}")
    print(f"{'=' * 80}")

    # Warmups are separate from measured rounds.
    for operation_name, codes in (
        ("INSERT", insert_codes),
        ("DELETE", delete_codes),
    ):
        benchmark_operation(
            operation_name,
            batch_size,
            principal_id,
            codes,
            WARMUP_ROUNDS,
            warmup=True,
        )

    # INSERT
    insert_samples = benchmark_operation(
        "INSERT",
        batch_size,
        principal_id,
        insert_codes,
        ROUNDS,
    )

    print("\nINSERT")
    print_summary(
        "Conventional",
        insert_samples["conventional"],
    )
    print_summary(
        "Native",
        insert_samples["native"],
    )
    print_paired_summary(
        insert_samples["conventional"],
        insert_samples["native"],
    )

    # DELETE
    delete_samples = benchmark_operation(
        "DELETE",
        batch_size,
        principal_id,
        delete_codes,
        ROUNDS,
    )

    print("\nDELETE")
    print_summary(
        "Conventional",
        delete_samples["conventional"],
    )
    print_summary(
        "Native",
        delete_samples["native"],
    )
    print_paired_summary(
        delete_samples["conventional"],
        delete_samples["native"],
    )


# ------------------------------------------------------------
# Main
# ------------------------------------------------------------

def main():
    implementations = ("conventional", "native")

    principal_id = str(uuid.uuid4())
    run_token = uuid.uuid4().hex[:12]

    print("=" * 80)
    print("MARIADB RETURNING BENCHMARK")
    print("=" * 80)

    print(f"Measured rounds: {ROUNDS}")
    print(f"Warmup rounds:   {WARMUP_ROUNDS}")
    print(f"Batch sizes:     {BATCH_SIZES}")

    print(
        "\nTimed operations include connection setup, SQL execution, "
        "fetching and commit."
    )
    print(
        "Data preparation and correctness verification are excluded."
    )
    print(
        "Both implementations use identical benchmark table definitions."
    )

    try:
        for implementation in implementations:
            create_benchmark_table(implementation)

        for batch_size in BATCH_SIZES:
            benchmark_batch(
                batch_size,
                principal_id,
                run_token,
            )

    finally:
        for implementation in implementations:
            try:
                drop_benchmark_table(implementation)
            except Exception as error:
                print(
                    f"Warning: could not drop benchmark table "
                    f"for {implementation}: {error}"
                )


if __name__ == "__main__":
    main()
