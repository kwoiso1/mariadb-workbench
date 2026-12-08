"""Compare Python sets, UNION ALL/GROUP BY, and EXCEPT/INTERSECT.

All strategies run against the same temporary tables on one MariaDB session.
Dataset preparation is outside the timed section. Timings include query
execution, fetching, and the Python work needed to normalize each result.
"""

import statistics
import time

from app.db import connect

SIZES = (100, 1_000, 5_000, 10_000)
OVERLAPS = {
    "identical": 1.00,
    "high_overlap": 0.90,
    "low_overlap": 0.10,
    "disjoint": 0.00,
}
ROUNDS = 25
WARMUP_ROUNDS = 5
STRATEGIES = ("python_sets", "union_group", "except_intersect")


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


def make_case(size, overlap_name, overlap_ratio):
    shared_count = int(size * overlap_ratio)
    prefix = f"strategy-{size}-{overlap_name}"
    shared = [f"{prefix}-shared-{i}" for i in range(shared_count)]
    desired_only = [
        f"{prefix}-desired-{i}" for i in range(size - shared_count)
    ]
    effective_only = [
        f"{prefix}-effective-{i}" for i in range(size - shared_count)
    ]
    return shared + desired_only, shared + effective_only


def seed_tables(cursor, desired, effective):
    cursor.execute("DELETE FROM strategy_desired")
    cursor.execute("DELETE FROM strategy_effective")
    cursor.executemany(
        "INSERT INTO strategy_desired (permission_code) VALUES (%s)",
        [(value,) for value in desired],
    )
    cursor.executemany(
        "INSERT INTO strategy_effective (permission_code) VALUES (%s)",
        [(value,) for value in effective],
    )


def python_sets(cursor):
    cursor.execute(
        "SELECT permission_code FROM strategy_desired ORDER BY permission_code"
    )
    desired = {row["permission_code"] for row in cursor.fetchall()}
    cursor.execute(
        "SELECT permission_code FROM strategy_effective ORDER BY permission_code"
    )
    effective = {row["permission_code"] for row in cursor.fetchall()}
    return (
        tuple(sorted(desired - effective)),
        tuple(sorted(effective - desired)),
        tuple(sorted(desired & effective)),
    )


def union_group(cursor):
    cursor.execute("""
        WITH combined AS (
            SELECT permission_code AS value, 1 AS in_desired, 0 AS in_effective
            FROM strategy_desired
            UNION ALL
            SELECT permission_code AS value, 0 AS in_desired, 1 AS in_effective
            FROM strategy_effective
        ), classified AS (
            SELECT value,
                   MAX(in_desired) AS in_desired,
                   MAX(in_effective) AS in_effective
            FROM combined
            GROUP BY value
        )
        SELECT value, in_desired, in_effective
        FROM classified
        ORDER BY value
    """)
    missing, obsolete, unchanged = [], [], []
    for row in cursor.fetchall():
        if row["in_desired"] and not row["in_effective"]:
            missing.append(row["value"])
        elif row["in_effective"] and not row["in_desired"]:
            obsolete.append(row["value"])
        else:
            unchanged.append(row["value"])
    return tuple(missing), tuple(obsolete), tuple(unchanged)


def except_intersect(cursor):
    cursor.execute("""
        SELECT permission_code FROM strategy_desired
        EXCEPT
        SELECT permission_code FROM strategy_effective
        ORDER BY permission_code
    """)
    missing = tuple(row["permission_code"] for row in cursor.fetchall())

    cursor.execute("""
        SELECT permission_code FROM strategy_effective
        EXCEPT
        SELECT permission_code FROM strategy_desired
        ORDER BY permission_code
    """)
    obsolete = tuple(row["permission_code"] for row in cursor.fetchall())

    cursor.execute("""
        SELECT permission_code FROM strategy_desired
        INTERSECT
        SELECT permission_code FROM strategy_effective
        ORDER BY permission_code
    """)
    unchanged = tuple(row["permission_code"] for row in cursor.fetchall())
    return missing, obsolete, unchanged


def run_strategy(name, cursor):
    if name == "python_sets":
        return python_sets(cursor)
    if name == "union_group":
        return union_group(cursor)
    if name == "except_intersect":
        return except_intersect(cursor)
    raise ValueError(f"Unknown strategy: {name}")


def benchmark_case(cursor, size, overlap_name, overlap_ratio):
    desired, effective = make_case(size, overlap_name, overlap_ratio)
    seed_tables(cursor, desired, effective)

    expected = (
        tuple(sorted(set(desired) - set(effective))),
        tuple(sorted(set(effective) - set(desired))),
        tuple(sorted(set(desired) & set(effective))),
    )
    for strategy in STRATEGIES:
        if run_strategy(strategy, cursor) != expected:
            raise RuntimeError(
                f"{strategy} returned a different result for "
                f"size={size}, overlap={overlap_name}"
            )

    samples = {name: [] for name in STRATEGIES}
    paired = {name: [] for name in STRATEGIES if name != "python_sets"}

    for iteration in range(WARMUP_ROUNDS + ROUNDS):
        offset = iteration % len(STRATEGIES)
        order = STRATEGIES[offset:] + STRATEGIES[:offset]
        pair = {}
        for name in order:
            started = time.perf_counter()
            result = run_strategy(name, cursor)
            elapsed_ms = (time.perf_counter() - started) * 1000
            if result != expected:
                raise RuntimeError(f"{name} result changed during measurement")
            pair[name] = elapsed_ms
        if iteration < WARMUP_ROUNDS:
            continue
        for name in STRATEGIES:
            samples[name].append(pair[name])
        baseline = pair["python_sets"]
        for name in paired:
            paired[name].append((baseline - pair[name]) / baseline * 100)

    summaries = {name: summarize(values) for name, values in samples.items()}
    improvements = {name: summarize(values) for name, values in paired.items()}
    return summaries, improvements


def main():
    print("SET-OPERATION STRATEGY BENCHMARK")
    print(f"Sizes: {SIZES}; overlaps: {tuple(OVERLAPS)}")
    print(f"Measured rounds: {ROUNDS}; warmups: {WARMUP_ROUNDS}")
    print("One native-schema session; setup and correctness checks excluded.")
    print("Python baseline: two SELECTs, fetch both sets, compare in Python.")
    print("Grouped strategy: one UNION ALL/GROUP BY query.")
    print("Set-operator strategy: EXCEPT, EXCEPT, and INTERSECT queries.")

    connection = connect("native")
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                CREATE TEMPORARY TABLE IF NOT EXISTS strategy_desired (
                    permission_code VARCHAR(100) NOT NULL PRIMARY KEY
                ) ENGINE=InnoDB
            """)
            cursor.execute("""
                CREATE TEMPORARY TABLE IF NOT EXISTS strategy_effective (
                    permission_code VARCHAR(100) NOT NULL PRIMARY KEY
                ) ENGINE=InnoDB
            """)

            for size in SIZES:
                for overlap_name, ratio in OVERLAPS.items():
                    summaries, improvements = benchmark_case(
                        cursor, size, overlap_name, ratio
                    )
                    print(
                        f"\nSIZE={size} OVERLAP={overlap_name} "
                        f"SHARED={int(size * ratio)}"
                    )
                    for name in STRATEGIES:
                        result = summaries[name]
                        print(
                            f"  {name:<18} median={result['median']:.3f} ms "
                            f"mean={result['mean']:.3f} ms "
                            f"stdev={result['stdev']:.3f} ms "
                            f"IQR={result['iqr']:.3f} ms "
                            f"min={result['min']:.3f} ms "
                            f"max={result['max']:.3f} ms"
                        )
                        if name in improvements:
                            improvement = improvements[name]
                            print(
                                f"    vs Python: paired median="
                                f"{improvement['median']:+.2f}% "
                                f"mean={improvement['mean']:+.2f}% "
                                f"stdev={improvement['stdev']:.2f}%"
                            )
    finally:
        connection.close()

    print("\nSET-OPERATION STRATEGY BENCHMARK COMPLETE")


if __name__ == "__main__":
    main()
