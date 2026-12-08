"""Compare complete conventional/native application operations under concurrency.

Each operation replaces desired permissions, reconciles effective permissions,
and reads the resulting state. Setup, warmup, final correctness checks, and
cleanup are outside timed intervals. A single shared principal intentionally
serializes workers through the application's principal-row lock.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import importlib
import json
import math
import statistics
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from threading import Barrier


WORKER_LEVELS = (1, 2, 4, 8, 16)
ROUNDS = 3
OPERATIONS_PER_WORKER = 5
PERMISSIONS = ("documents.read", "documents.write", "users.read", "reports.export")
IMPLEMENTATIONS = ("conventional", "native")


def percentile(values, percentile_value):
    ordered = sorted(values)
    if not ordered:
        return 0.0
    index = max(0, math.ceil(percentile_value * len(ordered)) - 1)
    return ordered[index]


def cleanup_principals(implementation, prefix, connector=None):
    if connector is None:
        from app.db import connect
        connector = connect

    connection = connector(implementation)
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "DELETE FROM principals WHERE LEFT(username, CHAR_LENGTH(%s)) = %s",
                (prefix, prefix),
            )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def verify_principals(module, names):
    for name in names:
        state = module.show_permissions(name)
        if state["desired"] != state["effective"]:
            raise AssertionError(f"Permission state did not converge for {name}: {state}")


def run_operation(module, username, permissions=PERMISSIONS, require_convergence=True):
    module.set_desired_permissions(username, permissions)
    module.reconcile(username)
    state = module.show_permissions(username)
    converged = state["desired"] == state["effective"]
    if require_convergence and not converged:
        raise AssertionError(f"Permission state diverged for {username}")
    return converged


def execute_round(module, usernames, workers, operations_per_worker, shared):
    barrier = Barrier(workers)
    latencies = []
    errors = []
    completed_operations = 0
    transient_mismatches = 0

    def worker(worker_index):
        local_latencies = []
        local_completed = 0
        local_mismatches = 0
        barrier.wait()
        username = usernames[0] if shared else usernames[worker_index]
        permissions = PERMISSIONS + (f"benchmark.worker_{worker_index}",) if shared else PERMISSIONS
        for _ in range(operations_per_worker):
            started = time.perf_counter()
            try:
                converged = run_operation(
                    module,
                    username,
                    permissions=permissions,
                    require_convergence=not shared,
                )
                local_completed += 1
                if not converged:
                    local_mismatches += 1
            except Exception as error:
                errors.append(f"{type(error).__name__}: {error}")
            finally:
                local_latencies.append(time.perf_counter() - started)
        return local_latencies, local_completed, local_mismatches

    started = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
        futures = [executor.submit(worker, index) for index in range(workers)]
        for future in futures:
            worker_latencies, worker_completed, worker_mismatches = future.result()
            latencies.extend(worker_latencies)
            completed_operations += worker_completed
            transient_mismatches += worker_mismatches
    elapsed = time.perf_counter() - started
    return latencies, errors, elapsed, completed_operations, transient_mismatches


def run_case(implementation, scenario, workers, run_token):
    module = importlib.import_module(f"app.{implementation}")
    prefix = f"cb_{run_token}_{implementation}_{scenario}_{workers}"
    shared = scenario == "shared_principal"
    names = [f"{prefix}_shared"] if shared else [f"{prefix}_{index}" for index in range(workers)]
    try:
        for name in names:
            module.create_principal(name)
            module.set_desired_permissions(name, ["documents.read"])
            module.reconcile(name)
        # Warmup operations use the same application path and are not timed.
        for index in range(workers):
            username = names[0] if shared else names[index]
            run_operation(module, username)

        all_latencies = []
        total_elapsed = 0.0
        completed_operations = 0
        transient_mismatches = 0
        errors = []
        for _ in range(ROUNDS):
            latencies, round_errors, elapsed, completed, mismatches = execute_round(
                module, names, workers, OPERATIONS_PER_WORKER, shared
            )
            all_latencies.extend(latencies)
            errors.extend(round_errors)
            total_elapsed += elapsed
            completed_operations += completed
            transient_mismatches += mismatches
            if round_errors:
                break

        # A final serialized reconciliation verifies convergence after all workers finish.
        if not errors:
            username = names[0]
            module.reconcile(username)
            verify_principals(module, names)

        operation_count = len(all_latencies)
        throughput = completed_operations / total_elapsed if total_elapsed else 0.0
        return {
            "implementation": implementation,
            "scenario": scenario,
            "workers": workers,
            "rounds": ROUNDS,
            "operations_per_worker_per_round": OPERATIONS_PER_WORKER,
            "operations_attempted": operation_count,
            "operations_completed": completed_operations,
            "transient_state_mismatch_count": transient_mismatches,
            "elapsed_seconds_sum_of_rounds": round(total_elapsed, 6),
            "throughput_operations_per_second": round(throughput, 3),
            "median_latency_ms": round(statistics.median(all_latencies) * 1000, 3) if all_latencies else None,
            "p95_latency_ms": round(percentile(all_latencies, 0.95) * 1000, 3) if all_latencies else None,
            "error_count": len(errors),
            "errors": errors[:10],
            "correctness": "passed" if not errors else "failed",
        }
    finally:
        if names:
            cleanup_principals(implementation, prefix)


def compare_case(scenario, workers, run_token, order_index):
    order = IMPLEMENTATIONS if order_index % 2 == 0 else tuple(reversed(IMPLEMENTATIONS))
    results = {}
    for implementation in order:
        results[implementation] = run_case(implementation, scenario, workers, run_token)
    conventional = results["conventional"]
    native = results["native"]
    parity = (
        conventional["error_count"] == 0
        and native["error_count"] == 0
        and conventional["correctness"] == native["correctness"] == "passed"
    )
    return [
        {**results[name], "execution_order": list(order), "parity": parity}
        for name in IMPLEMENTATIONS
    ]


def main():
    global ROUNDS, OPERATIONS_PER_WORKER
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json-output", type=Path, default=Path("results/concurrent_application_benchmark.json"))
    parser.add_argument("--rounds", type=int, default=ROUNDS)
    parser.add_argument("--operations-per-worker", type=int, default=OPERATIONS_PER_WORKER)
    args = parser.parse_args()
    if args.rounds < 1 or args.operations_per_worker < 1:
        parser.error("--rounds and --operations-per-worker must be positive")

    ROUNDS = args.rounds
    OPERATIONS_PER_WORKER = args.operations_per_worker
    token = uuid.uuid4().hex[:10]
    results = []
    case_index = 0
    try:
        for scenario in ("independent_principals", "shared_principal"):
            for workers in WORKER_LEVELS:
                case_results = compare_case(scenario, workers, token, case_index)
                results.extend(case_results)
                case_index += 1
                for item in case_results:
                    print(
                        f"{item['scenario']:24} workers={item['workers']:2} "
                        f"{item['implementation']:12} throughput={item['throughput_operations_per_second']:9.2f} op/s "
                        f"median={item['median_latency_ms']} ms p95={item['p95_latency_ms']} ms "
                        f"errors={item['error_count']} correctness={item['correctness']} parity={item['parity']}"
                    )
    except Exception:
        raise

    failed = [item for item in results if item["error_count"] or not item["parity"]]
    document = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "methodology": {
            "scenarios": ["independent_principals", "shared_principal"],
            "worker_levels": list(WORKER_LEVELS),
            "rounds": ROUNDS,
            "operations_per_worker_per_round": OPERATIONS_PER_WORKER,
            "warmup": "one complete application operation per worker before measured rounds",
            "timed_operation": "set_desired_permissions + reconcile + show_permissions",
            "shared_principal_workload": "each worker repeatedly applies its own permission set to the shared principal; transient read mismatches are counted and final convergence is verified",
            "setup_cleanup_excluded": True,
            "execution_order": "conventional/native order alternates by worker/scenario case",
        },
        "results": results,
        "overall_correctness": "failed" if failed else "passed",
    }
    args.json_output.parent.mkdir(parents=True, exist_ok=True)
    args.json_output.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    print(f"\nJSON results: {args.json_output}")
    if failed:
        raise SystemExit(f"Concurrent benchmark failed: {len(failed)} result rows reported errors or parity failure")


if __name__ == "__main__":
    main()
