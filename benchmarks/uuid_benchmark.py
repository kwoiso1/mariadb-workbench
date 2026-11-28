
import os
import statistics
import time
import uuid

from app.db import connect


# ------------------------------------------------------------
# Configuration
# ------------------------------------------------------------

GENERATION_ROWS = 1_000
STORAGE_ROWS = int(os.getenv("UUID_STORAGE_ROWS", "50000"))
CHILDREN_PER_PARENT = 3

BATCH_SIZE = 1_000
ROUNDS = 15
WARMUP_ROUNDS = 3

NAMESPACE = uuid.UUID("12345678-1234-5678-1234-567812345678")

IMPLEMENTATIONS = ("conventional", "native")


# ------------------------------------------------------------
# Paired measurement helpers
# ------------------------------------------------------------

def summarize(samples):
    ordered = sorted(samples)

    return {
        "median": statistics.median(samples),
        "mean": statistics.mean(samples),
        "stdev": statistics.stdev(samples) if len(samples) > 1 else 0,
        "iqr": (
            statistics.quantiles(ordered, n=4)[2]
            - statistics.quantiles(ordered, n=4)[0]
            if len(ordered) >= 4
            else 0
        ),
        "min": min(samples),
        "max": max(samples),
    }


def measure_pairs(functions, rounds=ROUNDS, warmups=WARMUP_ROUNDS):
    """
    Run conventional and native measurements in alternating order.

    Each function receives no arguments and returns its measured result.
    """

    samples = {
        implementation: []
        for implementation in IMPLEMENTATIONS
    }

    paired_improvements = []

    for iteration in range(warmups + rounds):
        order = (
            IMPLEMENTATIONS
            if iteration % 2 == 0
            else tuple(reversed(IMPLEMENTATIONS))
        )

        pair = {}

        for implementation in order:
            start = time.perf_counter()
            result = functions[implementation]()
            elapsed = (time.perf_counter() - start) * 1000

            pair[implementation] = (elapsed, result)

        if iteration < warmups:
            continue

        for implementation in IMPLEMENTATIONS:
            samples[implementation].append(
                pair[implementation][0]
            )

        conventional_time = pair["conventional"][0]
        native_time = pair["native"][0]

        improvement = (
            (conventional_time - native_time)
            / conventional_time
        ) * 100

        paired_improvements.append(improvement)

    return {
        implementation: summarize(values)
        for implementation, values in samples.items()
    }, summarize(paired_improvements)


def print_comparison(title, conventional, native, paired):
    print(f"\n{title}")

    for name, result in (
        ("Conventional", conventional),
        ("Native", native),
    ):
        print(
            f"  {name:<13} "
            f"median={result['median']:.3f} ms, "
            f"mean={result['mean']:.3f} ms, "
            f"stdev={result['stdev']:.3f}, "
            f"IQR={result['iqr']:.3f}, "
            f"min={result['min']:.3f}, "
            f"max={result['max']:.3f}"
        )

    print(
        f"  Paired native improvement: "
        f"median={paired['median']:+.2f}%, "
        f"mean={paired['mean']:+.2f}%, "
        f"stdev={paired['stdev']:.2f}%, "
        f"IQR={paired['iqr']:.2f}%"
    )


# ------------------------------------------------------------
# Schema
# ------------------------------------------------------------

def create_tables():
    for implementation in IMPLEMENTATIONS:
        with connect(implementation) as connection:
            with connection.cursor() as cursor:
                if implementation == "conventional":
                    uuid_type = "CHAR(36)"
                    default_clause = ""
                else:
                    uuid_type = "UUID"
                    default_clause = " DEFAULT UUID_v4()"

                cursor.execute("""
                    DROP TABLE IF EXISTS benchmark_uuid_child
                """)
                cursor.execute("""
                    DROP TABLE IF EXISTS benchmark_uuid_parent
                """)

                cursor.execute(f"""
                    CREATE TABLE benchmark_uuid_parent (
                        principal_id {uuid_type}
                            NOT NULL{default_clause},
                        label VARCHAR(100) NOT NULL,
                        PRIMARY KEY (principal_id),
                        UNIQUE KEY uq_benchmark_label (label)
                    ) ENGINE=InnoDB
                """)

                cursor.execute(f"""
                    CREATE TABLE benchmark_uuid_child (
                        child_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
                        principal_id {uuid_type} NOT NULL,
                        payload VARCHAR(100) NOT NULL,
                        PRIMARY KEY (child_id),
                        KEY idx_benchmark_child_principal (principal_id),
                        CONSTRAINT fk_benchmark_uuid_parent
                            FOREIGN KEY (principal_id)
                            REFERENCES benchmark_uuid_parent(principal_id)
                            ON DELETE CASCADE
                    ) ENGINE=InnoDB
                """)

            connection.commit()


# ------------------------------------------------------------
# UUID generation + insertion
# ------------------------------------------------------------

def clear_generation_table(connection):
    with connection.cursor() as cursor:
        cursor.execute("""
            DELETE FROM benchmark_uuid_parent
        """)
    connection.commit()


def generation_trial(implementation, connection, labels):
    with connection.cursor() as cursor:
        if implementation == "conventional":
            rows = [
                (str(uuid.uuid4()), label)
                for label in labels
            ]

            cursor.executemany("""
                INSERT INTO benchmark_uuid_parent
                    (principal_id, label)
                VALUES (%s, %s)
            """, rows)

        else:
            cursor.executemany("""
                INSERT INTO benchmark_uuid_parent (label)
                VALUES (%s)
            """, [(label,) for label in labels])

    connection.commit()


def benchmark_generation():
    print("\n" + "=" * 65)
    print("UUID GENERATION + INSERTION")
    print("=" * 65)
    print(f"Rows per trial: {GENERATION_ROWS:,}")
    print("Connection setup is excluded. DELETE and commits are included.")

    labels = [
        f"generation-{i}"
        for i in range(GENERATION_ROWS)
    ]

    connections = {
        implementation: connect(implementation)
        for implementation in IMPLEMENTATIONS
    }

    def make_trial(implementation):
        connection = connections[implementation]

        def trial():
            clear_generation_table(connection)
            generation_trial(
                implementation,
                connection,
                labels,
            )

        return trial

    functions = {
        implementation: make_trial(implementation)
        for implementation in IMPLEMENTATIONS
    }

    try:
        results, paired = measure_pairs(functions)

        # Verify the final trial left the expected number of rows.
        for implementation, connection in connections.items():
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT COUNT(*) AS row_count
                    FROM benchmark_uuid_parent
                """)
                count = cursor.fetchone()["row_count"]

            if count != GENERATION_ROWS:
                raise RuntimeError(
                    f"{implementation}: expected {GENERATION_ROWS} "
                    f"generation rows, found {count}"
                )

    finally:
        for connection in connections.values():
            connection.close()

    print_comparison(
        "Generation + insertion",
        results["conventional"],
        results["native"],
        paired,
    )


# ------------------------------------------------------------
# Identical dataset for lookup, join and storage
# ------------------------------------------------------------

def make_parent_rows(start, end):
    return [
        (
            str(uuid.uuid5(NAMESPACE, f"principal-{i}")),
            f"storage-principal-{i}",
        )
        for i in range(start, end)
    ]


def insert_identical_dataset(connection):
    with connection.cursor() as cursor:
        cursor.execute("DELETE FROM benchmark_uuid_child")
        cursor.execute("DELETE FROM benchmark_uuid_parent")

    connection.commit()

    for start in range(0, STORAGE_ROWS, BATCH_SIZE):
        end = min(start + BATCH_SIZE, STORAGE_ROWS)
        parents = make_parent_rows(start, end)

        children = [
            (
                principal_id,
                f"child-{child_number}-for-{label}",
            )
            for principal_id, label in parents
            for child_number in range(CHILDREN_PER_PARENT)
        ]

        with connection.cursor() as cursor:
            cursor.executemany("""
                INSERT INTO benchmark_uuid_parent
                    (principal_id, label)
                VALUES (%s, %s)
            """, parents)

            cursor.executemany("""
                INSERT INTO benchmark_uuid_child
                    (principal_id, payload)
                VALUES (%s, %s)
            """, children)

        connection.commit()


def seed_identical_data():
    print("\nPreparing identical lookup and storage datasets...")
    print(f"  Parents: {STORAGE_ROWS:,}")
    print(
        f"  Children: "
        f"{STORAGE_ROWS * CHILDREN_PER_PARENT:,}"
    )

    for implementation in IMPLEMENTATIONS:
        print(f"  Loading {implementation} database...")
        connection = connect(implementation)

        try:
            insert_identical_dataset(connection)
        finally:
            connection.close()


def verify_dataset():
    expected_children = STORAGE_ROWS * CHILDREN_PER_PARENT

    for implementation in IMPLEMENTATIONS:
        connection = connect(implementation)

        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT COUNT(*) AS row_count
                    FROM benchmark_uuid_parent
                """)
                parent_count = cursor.fetchone()["row_count"]

                cursor.execute("""
                    SELECT COUNT(*) AS row_count
                    FROM benchmark_uuid_child
                """)
                child_count = cursor.fetchone()["row_count"]

            if parent_count != STORAGE_ROWS:
                raise RuntimeError(
                    f"{implementation}: expected {STORAGE_ROWS} "
                    f"parents, found {parent_count}"
                )

            if child_count != expected_children:
                raise RuntimeError(
                    f"{implementation}: expected {expected_children} "
                    f"children, found {child_count}"
                )

        finally:
            connection.close()


# ------------------------------------------------------------
# Lookup benchmark
# ------------------------------------------------------------

def lookup_trial(connection, principal_id):
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT principal_id, label
            FROM benchmark_uuid_parent
            WHERE principal_id = %s
        """, (principal_id,))

        parent = cursor.fetchone()

        cursor.execute("""
            SELECT child_id, principal_id, payload
            FROM benchmark_uuid_child
            WHERE principal_id = %s
            ORDER BY child_id
        """, (principal_id,))

        children = cursor.fetchall()

    return parent, children


def benchmark_lookup():
    print("\n" + "=" * 65)
    print("UUID LOOKUP")
    print("=" * 65)
    print("Connection setup is excluded. Fetching is included.")

    target_id = str(uuid.uuid5(NAMESPACE, "principal-25000"))

    connections = {
        implementation: connect(implementation)
        for implementation in IMPLEMENTATIONS
    }

    functions = {
        implementation: (
            lambda connection=connections[implementation]:
                lookup_trial(connection, target_id)
        )
        for implementation in IMPLEMENTATIONS
    }

    try:
        # Correctness check outside timed measurements.
        conventional_result = functions["conventional"]()
        native_result = functions["native"]()

        if conventional_result != native_result:
            raise RuntimeError("Lookup results differ between databases")

        results, paired = measure_pairs(functions)

    finally:
        for connection in connections.values():
            connection.close()

    print_comparison(
        "Parent lookup + child lookup",
        results["conventional"],
        results["native"],
        paired,
    )


# ------------------------------------------------------------
# Join benchmark
# ------------------------------------------------------------

def join_trial(connection, principal_id):
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT
                p.principal_id,
                p.label,
                c.child_id,
                c.payload
            FROM benchmark_uuid_parent AS p
            JOIN benchmark_uuid_child AS c
                ON c.principal_id = p.principal_id
            WHERE p.principal_id = %s
            ORDER BY c.child_id
        """, (principal_id,))

        return cursor.fetchall()


def benchmark_join():
    print("\n" + "=" * 65)
    print("UUID JOIN")
    print("=" * 65)
    print("Connection setup is excluded. Fetching is included.")

    target_id = str(uuid.uuid5(NAMESPACE, "principal-25000"))

    connections = {
        implementation: connect(implementation)
        for implementation in IMPLEMENTATIONS
    }

    functions = {
        implementation: (
            lambda connection=connections[implementation]:
                join_trial(connection, target_id)
        )
        for implementation in IMPLEMENTATIONS
    }

    try:
        conventional_result = functions["conventional"]()
        native_result = functions["native"]()

        if conventional_result != native_result:
            raise RuntimeError("Join results differ between databases")

        results, paired = measure_pairs(functions)

    finally:
        for connection in connections.values():
            connection.close()

    print_comparison(
        "Parent-child join",
        results["conventional"],
        results["native"],
        paired,
    )


# ------------------------------------------------------------
# Storage benchmark
# ------------------------------------------------------------

def analyze_tables(connection):
    with connection.cursor() as cursor:
        cursor.execute("""
            ANALYZE TABLE
                benchmark_uuid_parent,
                benchmark_uuid_child
        """)
        cursor.fetchall()


def storage_report(connection):
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT
                table_name,
                data_length,
                index_length
            FROM information_schema.tables
            WHERE table_schema = DATABASE()
              AND table_name IN (
                  'benchmark_uuid_parent',
                  'benchmark_uuid_child'
              )
        """)

        rows = cursor.fetchall()

    report = {}

    for row in rows:
        table_name = row["table_name"]
        data_bytes = row["data_length"] or 0
        index_bytes = row["index_length"] or 0

        report[table_name] = {
            "clustered_bytes": data_bytes,
            "secondary_bytes": index_bytes,
            "total_bytes": data_bytes + index_bytes,
        }

    expected_tables = {
        "benchmark_uuid_parent",
        "benchmark_uuid_child",
    }

    if set(report) != expected_tables:
        raise RuntimeError(
            f"Unexpected storage report: {set(report)}"
        )

    return report


def format_bytes(value):
    units = ("B", "KB", "MB", "GB", "TB")
    value = float(value)

    for unit in units:
        if value < 1024 or unit == units[-1]:
            return f"{value:,.2f} {unit}"
        value /= 1024

    return f"{value:,.2f} TB"


def benchmark_storage():
    print("\n" + "=" * 65)
    print("INNODB STORAGE COMPARISON")
    print("=" * 65)
    print(f"Parents: {STORAGE_ROWS:,}")
    print(
        f"Children: "
        f"{STORAGE_ROWS * CHILDREN_PER_PARENT:,}"
    )
    print("Values are estimated InnoDB page allocations.")
    print("They are not exact on-disk file sizes.")

    reports = {}

    for implementation in IMPLEMENTATIONS:
        connection = connect(implementation)

        try:
            analyze_tables(connection)
            reports[implementation] = storage_report(connection)
        finally:
            connection.close()

    for table_name in (
        "benchmark_uuid_parent",
        "benchmark_uuid_child",
    ):
        conventional = reports["conventional"][table_name]
        native = reports["native"][table_name]

        print(f"\n{table_name}")

        print(
            "  Conventional: "
            f"clustered={format_bytes(conventional['clustered_bytes'])}, "
            f"secondary={format_bytes(conventional['secondary_bytes'])}, "
            f"total={format_bytes(conventional['total_bytes'])}"
        )

        print(
            "  Native:       "
            f"clustered={format_bytes(native['clustered_bytes'])}, "
            f"secondary={format_bytes(native['secondary_bytes'])}, "
            f"total={format_bytes(native['total_bytes'])}"
        )

        if conventional["total_bytes"] > 0:
            percentage = (
                (
                    conventional["total_bytes"]
                    - native["total_bytes"]
                )
                / conventional["total_bytes"]
            ) * 100

            print(
                f"  Native allocation reduction: {percentage:.1f}%"
            )

    conventional_total = sum(
        table["total_bytes"]
        for table in reports["conventional"].values()
    )

    native_total = sum(
        table["total_bytes"]
        for table in reports["native"].values()
    )

    print("\nCombined tables")
    print(f"  Conventional: {format_bytes(conventional_total)}")
    print(f"  Native:       {format_bytes(native_total)}")

    if conventional_total > 0:
        percentage = (
            (conventional_total - native_total)
            / conventional_total
        ) * 100

        print(
            f"  Native allocation reduction: {percentage:.1f}%"
        )


# ------------------------------------------------------------
# Main
# ------------------------------------------------------------

def main():
    print("=" * 65)
    print("UUID BENCHMARK")
    print("=" * 65)
    print(f"Measured rounds: {ROUNDS}")
    print(f"Warmup rounds: {WARMUP_ROUNDS}")

    print("\nRecreating benchmark tables...")
    create_tables()

    benchmark_generation()

    seed_identical_data()
    verify_dataset()

    benchmark_lookup()
    benchmark_join()
    benchmark_storage()

    print("\n" + "=" * 65)
    print("UUID BENCHMARK COMPLETE")
    print("=" * 65)


if __name__ == "__main__":
    main()
