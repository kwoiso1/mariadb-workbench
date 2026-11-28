
import statistics
import time
import uuid

from app.db import connect
from app import conventional, native


# ------------------------------------------------------------
# Configuration
# ------------------------------------------------------------

SIZES = (100, 1_000, 5_000)

OVERLAPS = {
    "identical": 1.00,
    "high_overlap": 0.90,
    "low_overlap": 0.10,
    "disjoint": 0.00,
}

ROUNDS = 25
WARMUP_ROUNDS = 5

NAMESPACE = uuid.UUID("87654321-4321-8765-4321-876543218765")

IMPLEMENTATIONS = {
    "conventional": conventional,
    "native": native,
}


# ------------------------------------------------------------
# Application instrumentation
# ------------------------------------------------------------

class CountingCursor:
    """
    Counts application-level cursor calls and fetched rows.

    These are API-level measurements, not guaranteed network
    round-trip counts.
    """

    def __init__(self, cursor, stats):
        self._cursor = cursor
        self._stats = stats

    def execute(self, *args, **kwargs):
        self._stats["execute_calls"] += 1
        return self._cursor.execute(*args, **kwargs)

    def executemany(self, *args, **kwargs):
        self._stats["executemany_calls"] += 1
        return self._cursor.executemany(*args, **kwargs)

    def fetchone(self):
        row = self._cursor.fetchone()

        if row is not None:
            self._stats["rows_fetched"] += 1

        return row

    def fetchmany(self, *args, **kwargs):
        rows = self._cursor.fetchmany(*args, **kwargs)
        self._stats["rows_fetched"] += len(rows)
        return rows

    def fetchall(self):
        rows = self._cursor.fetchall()
        self._stats["rows_fetched"] += len(rows)
        return rows

    def __enter__(self):
        self._cursor.__enter__()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return self._cursor.__exit__(
            exc_type,
            exc_value,
            traceback,
        )

    def __getattr__(self, name):
        return getattr(self._cursor, name)


class CountingConnection:
    """Proxy around a database connection."""

    def __init__(self, connection, stats):
        self._connection = connection
        self._stats = stats

    def cursor(self, *args, **kwargs):
        cursor = self._connection.cursor(*args, **kwargs)
        return CountingCursor(cursor, self._stats)

    def __getattr__(self, name):
        return getattr(self._connection, name)


def make_stats():
    return {
        "execute_calls": 0,
        "executemany_calls": 0,
        "rows_fetched": 0,
    }


STATS = {
    name: make_stats()
    for name in IMPLEMENTATIONS
}

ORIGINAL_CONNECT = {}


def install_instrumentation():
    """
    Wrap each application's imported connect function.

    Dataset preparation uses the original connect function,
    so setup operations are not included in application metrics.
    """

    for name, module in IMPLEMENTATIONS.items():
        ORIGINAL_CONNECT[name] = module.connect

        def counted_connect(
            *args,
            _name=name,
            **kwargs,
        ):
            connection = ORIGINAL_CONNECT[_name](*args, **kwargs)

            return CountingConnection(
                connection,
                STATS[_name],
            )

        module.connect = counted_connect


def remove_instrumentation():
    for name, module in IMPLEMENTATIONS.items():
        if name in ORIGINAL_CONNECT:
            module.connect = ORIGINAL_CONNECT[name]


def reset_stats(name):
    STATS[name] = make_stats()


def snapshot_stats(name):
    return dict(STATS[name])


# ------------------------------------------------------------
# Dataset generation
# ------------------------------------------------------------

def make_case(size, overlap_name, overlap_ratio):
    common_count = int(size * overlap_ratio)

    prefix = f"s{size}-{overlap_name}"

    common = [
        f"{prefix}-common-{i}"
        for i in range(common_count)
    ]

    desired_only = [
        f"{prefix}-desired-{i}"
        for i in range(size - common_count)
    ]

    effective_only = [
        f"{prefix}-effective-{i}"
        for i in range(size - common_count)
    ]

    desired = common + desired_only
    effective = common + effective_only

    return {
        "desired": desired,
        "effective": effective,
        "desired_set": set(desired),
        "effective_set": set(effective),
        "overlap_count": common_count,
    }


def principal_id_for(size, overlap_name):
    return str(
        uuid.uuid5(
            NAMESPACE,
            f"set-benchmark-{size}-{overlap_name}",
        )
    )


def username_for(size, overlap_name):
    return f"setbench_{size}_{overlap_name}"


# ------------------------------------------------------------
# Database preparation
# ------------------------------------------------------------

def seed_case(implementation, size, overlap_name, case):
    principal_id = principal_id_for(size, overlap_name)
    username = username_for(size, overlap_name)

    connection = connect(implementation)

    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                DELETE FROM principals
                WHERE principal_id = %s
            """, (principal_id,))

            cursor.execute("""
                INSERT INTO principals (
                    principal_id,
                    username
                )
                VALUES (%s, %s)
            """, (principal_id, username))

            cursor.executemany("""
                INSERT INTO desired_permissions (
                    principal_id,
                    permission_code
                )
                VALUES (%s, %s)
            """, [
                (principal_id, permission)
                for permission in case["desired"]
            ])

            cursor.executemany("""
                INSERT INTO effective_permissions (
                    principal_id,
                    permission_code
                )
                VALUES (%s, %s)
            """, [
                (principal_id, permission)
                for permission in case["effective"]
            ])

        connection.commit()

    finally:
        connection.close()


def seed_all_cases():
    print("\nPreparing identical datasets...")

    cases = {}

    for size in SIZES:
        for overlap_name, overlap_ratio in OVERLAPS.items():
            case = make_case(size, overlap_name, overlap_ratio)
            cases[(size, overlap_name)] = case

            for implementation in IMPLEMENTATIONS:
                seed_case(
                    implementation,
                    size,
                    overlap_name,
                    case,
                )

            print(
                f"  Size={size:>5}, "
                f"overlap={overlap_name:<12}, "
                f"shared={case['overlap_count']}"
            )

    return cases


def reset_effective_permissions(
    implementation,
    principal_id,
    effective,
):
    """
    Restore the initial reconciliation state.

    This work is deliberately outside the timed operation.
    """

    connection = connect(implementation)

    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                DELETE FROM effective_permissions
                WHERE principal_id = %s
            """, (principal_id,))

            cursor.executemany("""
                INSERT INTO effective_permissions (
                    principal_id,
                    permission_code
                )
                VALUES (%s, %s)
            """, [
                (principal_id, permission)
                for permission in effective
            ])

            cursor.execute("""
                DELETE FROM audit_events
                WHERE principal_id = %s
            """, (principal_id,))

        connection.commit()

    finally:
        connection.close()


def prepare_reconciliation_pair(principal_id, case):
    """
    Reset both databases before either implementation runs.

    This prevents one implementation's execution from
    determining when the other implementation is prepared.
    """

    for implementation in IMPLEMENTATIONS:
        reset_effective_permissions(
            implementation,
            principal_id,
            case["effective"],
        )


# ------------------------------------------------------------
# Expected results
# ------------------------------------------------------------

def expected_show_result(username, case):
    desired = case["desired_set"]
    effective = case["effective_set"]

    return {
        "username": username,
        "desired": sorted(desired),
        "effective": sorted(effective),
        "missing": sorted(desired - effective),
        "obsolete": sorted(effective - desired),
        "unchanged": sorted(desired & effective),
    }


def expected_reconcile_result(case):
    desired = case["desired_set"]
    effective = case["effective_set"]

    return {
        "added": sorted(desired - effective),
        "removed": sorted(effective - desired),
        "unchanged": sorted(desired & effective),
    }


def validate_show_result(expected, actual, description):
    if expected != actual:
        raise AssertionError(
            f"show_permissions result mismatch: {description}\n"
            f"Expected: {expected}\n"
            f"Actual:   {actual}"
        )


def validate_reconcile_result(expected, actual, description):
    actual_result = {
        "added": sorted(
            row["permission_code"]
            for row in actual["added"]
        ),
        "removed": sorted(
            row["permission_code"]
            for row in actual["removed"]
        ),
        "unchanged": sorted(actual["unchanged"]),
    }

    if expected != actual_result:
        raise AssertionError(
            f"reconcile result mismatch: {description}\n"
            f"Expected: {expected}\n"
            f"Actual:   {actual_result}"
        )


# ------------------------------------------------------------
# Paired execution order
# ------------------------------------------------------------

def execution_order(round_number):
    """
    Alternate which implementation runs first.

    This reduces systematic first-run and second-run bias.
    """

    if round_number % 2 == 0:
        return ("conventional", "native")

    return ("native", "conventional")


# ------------------------------------------------------------
# Application execution and timing
# ------------------------------------------------------------

def run_measured(name, function):
    """
    Measure the actual application operation.

    Includes:
      - Connection creation
      - SQL execution
      - Result fetching
      - Python-side processing
      - Application-level commit, where applicable

    Excludes benchmark setup and correctness validation.
    """

    reset_stats(name)

    start = time.perf_counter()
    result = function()
    elapsed = (time.perf_counter() - start) * 1000

    return {
        "result": result,
        "elapsed": elapsed,
        "stats": snapshot_stats(name),
    }


def summarize(samples):
    if not samples:
        raise ValueError("Cannot summarize an empty sample collection")

    if len(samples) >= 2:
        standard_deviation = statistics.stdev(samples)
        quartiles = statistics.quantiles(
            samples,
            n=4,
            method="inclusive",
        )
        iqr = quartiles[2] - quartiles[0]
    else:
        standard_deviation = 0.0
        iqr = 0.0

    return {
        "median": statistics.median(samples),
        "mean": statistics.mean(samples),
        "stdev": standard_deviation,
        "iqr": iqr,
        "min": min(samples),
        "max": max(samples),
    }


def summarize_metadata(metadata_samples):
    """
    Check that application activity remains consistent
    between measured rounds.
    """

    first = metadata_samples[0]

    for sample in metadata_samples[1:]:
        if sample != first:
            raise AssertionError(
                "Application activity changed between trials.\n"
                f"First: {first}\n"
                f"Later: {sample}"
            )

    return first


def paired_improvement(conventional_time, native_time):
    """
    Positive percentage means native was faster.

    Negative percentage means conventional was faster.
    """

    if conventional_time == 0:
        return 0.0

    return (
        (conventional_time - native_time)
        / conventional_time
    ) * 100


# ------------------------------------------------------------
# show_permissions benchmark
# ------------------------------------------------------------

def benchmark_show_permissions(
    size,
    overlap_name,
    case,
):
    username = username_for(size, overlap_name)

    expected = expected_show_result(username, case)

    samples = {
        name: []
        for name in IMPLEMENTATIONS
    }

    metadata_samples = {
        name: []
        for name in IMPLEMENTATIONS
    }

    paired_improvements = []

    # Initial correctness check, outside timing.
    for name, module in IMPLEMENTATIONS.items():
        result = module.show_permissions(username)

        validate_show_result(
            expected,
            result,
            f"{name}, size={size}, overlap={overlap_name}",
        )

    # Warm-up pairs.
    for round_number in range(WARMUP_ROUNDS):
        for name in execution_order(round_number):
            module = IMPLEMENTATIONS[name]
            result = module.show_permissions(username)

            validate_show_result(
                expected,
                result,
                f"warm-up {name}, size={size}, overlap={overlap_name}",
            )

    # Measured paired rounds.
    for round_number in range(ROUNDS):
        pair_results = {}

        for name in execution_order(round_number):
            module = IMPLEMENTATIONS[name]

            measured = run_measured(
                name,
                lambda m=module: m.show_permissions(username),
            )

            validate_show_result(
                expected,
                measured["result"],
                f"{name}, size={size}, overlap={overlap_name}",
            )

            samples[name].append(measured["elapsed"])
            metadata_samples[name].append(measured["stats"])

            pair_results[name] = measured["elapsed"]

        paired_improvements.append(
            paired_improvement(
                pair_results["conventional"],
                pair_results["native"],
            )
        )

    timings = {
        name: summarize(values)
        for name, values in samples.items()
    }

    metadata = {
        name: summarize_metadata(values)
        for name, values in metadata_samples.items()
    }

    return timings, metadata, summarize(paired_improvements)


# ------------------------------------------------------------
# reconcile benchmark
# ------------------------------------------------------------

def benchmark_reconcile(
    size,
    overlap_name,
    case,
):
    username = username_for(size, overlap_name)
    principal_id = principal_id_for(size, overlap_name)

    expected = expected_reconcile_result(case)

    samples = {
        name: []
        for name in IMPLEMENTATIONS
    }

    metadata_samples = {
        name: []
        for name in IMPLEMENTATIONS
    }

    paired_improvements = []

    # Warm-up pairs.
    for round_number in range(WARMUP_ROUNDS):
        prepare_reconciliation_pair(principal_id, case)

        for name in execution_order(round_number):
            module = IMPLEMENTATIONS[name]
            result = module.reconcile(username)

            validate_reconcile_result(
                expected,
                result,
                f"warm-up {name}, size={size}, overlap={overlap_name}",
            )

    # Measured paired rounds.
    for round_number in range(ROUNDS):
        # Both databases start from the same logical state.
        # All reset work is outside the timed section.
        prepare_reconciliation_pair(principal_id, case)

        pair_results = {}

        for name in execution_order(round_number):
            module = IMPLEMENTATIONS[name]

            measured = run_measured(
                name,
                lambda m=module: m.reconcile(username),
            )

            validate_reconcile_result(
                expected,
                measured["result"],
                f"{name}, size={size}, overlap={overlap_name}",
            )

            samples[name].append(measured["elapsed"])
            metadata_samples[name].append(measured["stats"])

            pair_results[name] = measured["elapsed"]

        paired_improvements.append(
            paired_improvement(
                pair_results["conventional"],
                pair_results["native"],
            )
        )

    timings = {
        name: summarize(values)
        for name, values in samples.items()
    }

    metadata = {
        name: summarize_metadata(values)
        for name, values in metadata_samples.items()
    }

    return timings, metadata, summarize(paired_improvements)


# ------------------------------------------------------------
# Output
# ------------------------------------------------------------

def print_timing(label, timing):
    print(
        f"  {label:<15}"
        f"median={timing['median']:>9.3f} ms  "
        f"mean={timing['mean']:>9.3f} ms"
    )

    print(
        f"  {'':15}"
        f"stdev={timing['stdev']:>9.3f} ms  "
        f"IQR={timing['iqr']:>9.3f} ms"
    )

    print(
        f"  {'':15}"
        f"min={timing['min']:>9.3f} ms  "
        f"max={timing['max']:>9.3f} ms"
    )


def print_application_metadata(metadata):
    print("\n  Application database activity:")

    for name in IMPLEMENTATIONS:
        stats = metadata[name]

        total_calls = (
            stats["execute_calls"]
            + stats["executemany_calls"]
        )

        print(f"    {name.capitalize()}:")
        print(f"      Cursor execute calls:     {stats['execute_calls']}")
        print(f"      Cursor executemany calls: {stats['executemany_calls']}")
        print(f"      Total cursor calls:       {total_calls}")
        print(f"      Rows fetched:             {stats['rows_fetched']}")


def print_comparison(timings, paired):
    conventional = timings["conventional"]["median"]
    native = timings["native"]["median"]

    if conventional > 0:
        difference = paired["median"]

        if difference > 0:
            print(
                f"\n  Native was {difference:.1f}% faster "
                "by median paired improvement"
            )
        elif difference < 0:
            print(
                f"\n  Conventional was {-difference:.1f}% faster "
                "by median paired improvement"
            )
        else:
            print("\n  Median paired improvement was zero")

    print(
        f"  Mean paired improvement:   {paired['mean']:.2f}%"
    )
    print(
        f"  Paired improvement IQR:    {paired['iqr']:.2f}%"
    )
    print(
        f"  Paired improvement stdev:  {paired['stdev']:.2f}%"
    )


def print_operation_results(title, timings, metadata, paired):
    print(f"\n  {title}")
    print("  " + "-" * 70)

    print_timing(
        "Conventional",
        timings["conventional"],
    )

    print_timing(
        "Native",
        timings["native"],
    )

    print_comparison(timings, paired)
    print_application_metadata(metadata)


# ------------------------------------------------------------
# Cleanup
# ------------------------------------------------------------

def cleanup_benchmark_data():
    print("\nCleaning up benchmark principals...")

    for implementation in IMPLEMENTATIONS:
        connection = connect(implementation)

        try:
            with connection.cursor() as cursor:
                for size in SIZES:
                    for overlap_name in OVERLAPS:
                        principal_id = principal_id_for(
                            size,
                            overlap_name,
                        )

                        cursor.execute("""
                            DELETE FROM principals
                            WHERE principal_id = %s
                        """, (principal_id,))

            connection.commit()

        finally:
            connection.close()


# ------------------------------------------------------------
# Main
# ------------------------------------------------------------

def main():
    print("=" * 75)
    print("APPLICATION SET OPERATIONS BENCHMARK")
    print("=" * 75)

    print(f"Dataset sizes:       {SIZES}")
    print(f"Overlap scenarios:   {list(OVERLAPS)}")
    print(f"Measured pairs:      {ROUNDS}")
    print(f"Warm-up pairs:       {WARMUP_ROUNDS}")
    print("Execution order:     Alternating")
    print("Reconciliation prep: Both databases reset before each pair")

    print("\nImplementations:")
    print("  Conventional: app.conventional")
    print("  Native:       app.native")

    install_instrumentation()

    try:
        cases = seed_all_cases()

        for size in SIZES:
            for overlap_name in OVERLAPS:
                case = cases[(size, overlap_name)]

                print("\n" + "=" * 75)
                print(
                    f"SIZE={size} | OVERLAP={overlap_name}"
                    f" | SHARED={case['overlap_count']}"
                )
                print("=" * 75)

                show_timings, show_metadata, show_paired = (
                    benchmark_show_permissions(
                        size,
                        overlap_name,
                        case,
                    )
                )

                print_operation_results(
                    "SHOW PERMISSIONS",
                    show_timings,
                    show_metadata,
                    show_paired,
                )

                reconcile_timings, reconcile_metadata, reconcile_paired = (
                    benchmark_reconcile(
                        size,
                        overlap_name,
                        case,
                    )
                )

                print_operation_results(
                    "RECONCILIATION",
                    reconcile_timings,
                    reconcile_metadata,
                    reconcile_paired,
                )

    finally:
        remove_instrumentation()
        cleanup_benchmark_data()

    print("\n" + "=" * 75)
    print("APPLICATION SET OPERATIONS BENCHMARK COMPLETE")
    print("=" * 75)


if __name__ == "__main__":
    main()
