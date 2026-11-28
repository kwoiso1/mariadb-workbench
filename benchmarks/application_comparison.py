
import importlib
import statistics
import time
import uuid

from app.db import connect


# ------------------------------------------------------------
# Configuration
# ------------------------------------------------------------

DESIRED = [
    "documents.read",
    "documents.write",
    "users.read",
]

EFFECTIVE = [
    "documents.read",
    "users.delete",
]

ROUNDS = 25
WARMUP_ROUNDS = 5

IMPLEMENTATIONS = ("conventional", "native")
OPERATIONS = ("show_permissions", "reconcile")


# ------------------------------------------------------------
# Instrumentation
# ------------------------------------------------------------

class CountingCursor:
    def __init__(self, cursor, counter):
        self.cursor = cursor
        self.counter = counter

    def execute(self, *args, **kwargs):
        self.counter["calls"] += 1
        return self.cursor.execute(*args, **kwargs)

    def executemany(self, *args, **kwargs):
        self.counter["calls"] += 1
        return self.cursor.executemany(*args, **kwargs)

    def fetchone(self):
        row = self.cursor.fetchone()

        if row is not None:
            self.counter["rows"] += 1

        return row

    def fetchall(self):
        rows = self.cursor.fetchall()
        self.counter["rows"] += len(rows)
        return rows

    def fetchmany(self, *args, **kwargs):
        rows = self.cursor.fetchmany(*args, **kwargs)
        self.counter["rows"] += len(rows)
        return rows

    def __enter__(self):
        self.cursor.__enter__()
        return self

    def __exit__(self, *args):
        return self.cursor.__exit__(*args)

    def __getattr__(self, name):
        return getattr(self.cursor, name)


class CountingConnection:
    def __init__(self, connection, counter):
        self.connection = connection
        self.counter = counter

    def cursor(self, *args, **kwargs):
        return CountingCursor(
            self.connection.cursor(*args, **kwargs),
            self.counter,
        )

    def __getattr__(self, name):
        return getattr(self.connection, name)


# ------------------------------------------------------------
# Application setup
# ------------------------------------------------------------

def seed_effective_permissions(implementation, username):
    connection = connect(implementation)

    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT principal_id
                FROM principals
                WHERE username = %s
            """, (username,))

            principal = cursor.fetchone()

            if principal is None:
                raise RuntimeError(
                    f"Missing benchmark principal: {username}"
                )

            principal_id = principal["principal_id"]

            cursor.execute("""
                DELETE FROM effective_permissions
                WHERE principal_id = %s
            """, (principal_id,))

            cursor.executemany("""
                INSERT INTO effective_permissions
                    (principal_id, permission_code)
                VALUES (%s, %s)
            """, [
                (principal_id, permission)
                for permission in EFFECTIVE
            ])

            # Remove previous reconciliation audit events.
            # This is setup, not part of the timed operation.
            cursor.execute("""
                DELETE FROM audit_events
                WHERE principal_id = %s
                  AND action = 'RECONCILIATION'
            """, (principal_id,))

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def prepare_application(implementation, username):
    backend = importlib.import_module(f"app.{implementation}")

    backend.create_principal(username)
    backend.set_desired_permissions(username, DESIRED)

    seed_effective_permissions(implementation, username)


def cleanup_application(implementation, username):
    connection = connect(implementation)

    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                DELETE FROM principals
                WHERE username = %s
            """, (username,))

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# ------------------------------------------------------------
# Result verification
# ------------------------------------------------------------

def normalize_permission_rows(rows):
    return sorted(
        row["permission_code"]
        for row in rows
    )


def normalize_show_result(result):
    keys = (
        "desired",
        "effective",
        "missing",
        "obsolete",
        "unchanged",
    )

    return {
        key: sorted(result[key])
        for key in keys
    }


def normalize_reconcile_result(result):
    return {
        "added": normalize_permission_rows(result["added"]),
        "removed": normalize_permission_rows(result["removed"]),
        "unchanged": sorted(result["unchanged"]),
    }


def verify_results(operation, conventional, native):
    if operation == "show_permissions":
        conventional_result = normalize_show_result(conventional)
        native_result = normalize_show_result(native)

    else:
        conventional_result = normalize_reconcile_result(conventional)
        native_result = normalize_reconcile_result(native)

    if conventional_result != native_result:
        raise AssertionError(
            f"Application result mismatch for {operation}:\n"
            f"Conventional: {conventional_result}\n"
            f"Native:      {native_result}"
        )


# ------------------------------------------------------------
# Measurement
# ------------------------------------------------------------

def instrumented_operation(implementation, operation, username):
    backend = importlib.import_module(f"app.{implementation}")
    original_connect = backend.connect

    counter = {
        "calls": 0,
        "rows": 0,
    }

    def counted_connect(*args, **kwargs):
        connection = original_connect(*args, **kwargs)
        return CountingConnection(connection, counter)

    backend.connect = counted_connect

    try:
        start = time.perf_counter()

        if operation == "show_permissions":
            result = backend.show_permissions(username)
        elif operation == "reconcile":
            result = backend.reconcile(username)
        else:
            raise ValueError(f"Unknown operation: {operation}")

        elapsed_ms = (time.perf_counter() - start) * 1000

        return {
            "result": result,
            "elapsed_ms": elapsed_ms,
            "calls": counter["calls"],
            "rows": counter["rows"],
        }

    finally:
        backend.connect = original_connect


# ------------------------------------------------------------
# Statistics
# ------------------------------------------------------------

def summarize(samples):
    ordered = sorted(samples)

    quartiles = statistics.quantiles(
        ordered,
        n=4,
        method="inclusive",
    )

    return {
        "median": statistics.median(samples),
        "mean": statistics.mean(samples),
        "stdev": (
            statistics.stdev(samples)
            if len(samples) > 1
            else 0
        ),
        "iqr": quartiles[2] - quartiles[0],
        "min": min(samples),
        "max": max(samples),
    }


def print_timing_summary(label, samples):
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


def print_paired_summary(conventional, native):
    improvements = [
        (c - n) / c * 100
        for c, n in zip(conventional, native)
    ]

    stats = summarize(improvements)

    print(
        f"  {'Native improvement':<22}"
        f"median={stats['median']:8.2f}%  "
        f"mean={stats['mean']:8.2f}%  "
        f"stdev={stats['stdev']:7.2f}%  "
        f"IQR={stats['iqr']:7.2f}%"
    )


def verify_metadata(implementation, operation, metadata, expected):
    current = (
        metadata["calls"],
        metadata["rows"],
    )

    if expected is not None and current != expected:
        raise RuntimeError(
            f"Inconsistent instrumentation for "
            f"{implementation}.{operation}: "
            f"{current} versus {expected}"
        )

    return current


# ------------------------------------------------------------
# Benchmark execution
# ------------------------------------------------------------

def prepare_pair(operation, username):
    if operation == "reconcile":
        # Restore both databases before either implementation runs.
        for implementation in IMPLEMENTATIONS:
            seed_effective_permissions(
                implementation,
                username,
            )


def run_operation(operation, username, total_rounds):
    timings = {
        implementation: []
        for implementation in IMPLEMENTATIONS
    }

    metadata = {}
    expected_metadata = {
        implementation: None
        for implementation in IMPLEMENTATIONS
    }

    all_results = {}

    for round_number in range(total_rounds):
        prepare_pair(operation, username)

        # Alternate order, including warmup rounds.
        if round_number % 2 == 0:
            order = IMPLEMENTATIONS
        else:
            order = tuple(reversed(IMPLEMENTATIONS))

        pair_results = {}

        for implementation in order:
            measurement = instrumented_operation(
                implementation,
                operation,
                username,
            )

            pair_results[implementation] = measurement["result"]

            current_metadata = verify_metadata(
                implementation,
                operation,
                measurement,
                expected_metadata[implementation],
            )

            expected_metadata[implementation] = current_metadata

            if round_number >= WARMUP_ROUNDS:
                timings[implementation].append(
                    measurement["elapsed_ms"]
                )

                metadata[implementation] = current_metadata

        verify_results(
            operation,
            pair_results["conventional"],
            pair_results["native"],
        )

        all_results = pair_results

    return timings, metadata


def benchmark_operation(operation, username):
    total_rounds = WARMUP_ROUNDS + ROUNDS

    print(f"\n{'=' * 80}")
    print(operation.upper())
    print(f"{'=' * 80}")

    timings, metadata = run_operation(
        operation,
        username,
        total_rounds,
    )

    print("\nTiming")
    print_timing_summary(
        "Conventional",
        timings["conventional"],
    )
    print_timing_summary(
        "Native",
        timings["native"],
    )
    print_paired_summary(
        timings["conventional"],
        timings["native"],
    )

    print("\nApplication instrumentation")
    for implementation in IMPLEMENTATIONS:
        calls, rows = metadata[implementation]

        print(
            f"  {implementation:<14}"
            f"SQL cursor calls={calls:<4}"
            f"rows fetched={rows}"
        )


# ------------------------------------------------------------
# Main
# ------------------------------------------------------------

def main():
    username = f"bench_{uuid.uuid4().hex[:12]}"

    print("=" * 80)
    print("APPLICATION COMPARISON BENCHMARK")
    print("=" * 80)

    print(f"Measured rounds: {ROUNDS}")
    print(f"Warmup rounds:   {WARMUP_ROUNDS}")
    print(f"Principal:       {username}")

    print(
        "\nTimed operations include application connection setup, "
        "SQL execution, fetching, Python processing and commit."
    )
    print(
        "Benchmark setup, state restoration and correctness checks "
        "are excluded."
    )
    print(
        "SQL cursor calls count execute/executemany calls, "
        "not network round trips."
    )

    created = []

    try:
        for implementation in IMPLEMENTATIONS:
            prepare_application(implementation, username)
            created.append(implementation)

        for operation in OPERATIONS:
            benchmark_operation(operation, username)

    finally:
        for implementation in reversed(created):
            try:
                cleanup_application(implementation, username)
            except Exception as error:
                print(
                    f"Warning: cleanup failed for {implementation}: "
                    f"{error}"
                )


if __name__ == "__main__":
    main()
