A project for area 1, ["SQL that saves you work"](https://mariadb.org/bachelor_hackathon_2026-09/) for the MariaDB student database projects, 2026-09.

# MariaDB Workbench: Permission Management and Reconciliation

> **Start here:** use the [quick start](#2-quick-start) to launch the application, the [SQL learning path](#7-standalone-sql-examples) to understand the MariaDB features, and the [feature-to-evidence index](#feature-to-evidence-index) to trace each feature into its implementation, tests, and benchmarks. The [verified execution record](#verified-execution-evidence) documents the completed local run.


## 1. Project overview

MariaDB Workbench is a permission-management and reconciliation application. It tracks:

- **Principals** — application identities.
- **Desired permissions** — permissions a principal should have.
- **Effective permissions** — permissions currently assigned to that principal.
- **Audit events** — application operations and their metadata.

The application supports creating and listing principals, setting desired permissions, comparing desired and effective permissions, reconciling effective permissions to the desired state, and viewing audit history.

Two implementations expose the same CLI and are expected to produce equivalent application-level results:

| Backend | Implementation |
|---|---|
| Conventional | Standard SQL plus Python UUID generation, Python set comparison, and separate retrieval statements where needed. |
| MariaDB-native | MariaDB `UUID`/`UUID_v4()`, SQL set operations, and DML `RETURNING` where appropriate. |

The databases are separate so that schemas and data can be initialized and tested independently. The purpose is not to claim that native SQL is always faster. It is to measure where MariaDB-specific features reduce application-side work, data transfer, storage allocation, or the number of database operations—and to document cases where conventional processing performs better.

### MariaDB capabilities demonstrated

1. **Native UUID storage and generation:** `UUID`, `UUID_v4()` and the UUIDv7 comparison/replication experiment using `UUID_v7()`.
2. **Set operations:** `EXCEPT` and `INTERSECT` for permission-set comparison/reconciliation, alongside a grouped `UNION ALL` strategy.
3. **DML `RETURNING`:** `INSERT ... RETURNING` and `DELETE ... RETURNING` to retrieve affected records from the modifying statement.

This exceeds the area's minimum of two MariaDB-specific SQL features. Conventional SQL alternatives are implemented and measured rather than treated as straw-man comparisons.

## Verified execution evidence

**Successful local capture — 8 December 2026 (`20261208-clean01`)**

The completed Windows capture below records a successful run against source commit `6bfe4f5ed87812bed99f8cb00941c9795f81b8d3`. The captured pytest log reports **80 passed in 12.72 seconds**. The same capture contains the SQL tutorial runs, all **seven timed benchmark programs**, query-plan diagnostics, the concurrent application benchmark output (including its JSON results), and the isolated primary/replica UUID experiment.

| Evidence | Captured result |
|---|---|
| Source revision | `6bfe4f5ed87812bed99f8cb00941c9795f81b8d3` |
| Automated tests | **80 passed in 12.72s** — [full pytest log](results/20261208-clean01/pytest.txt) |
| Timed benchmarks | **7 programs** — see [benchmark logs](#captured-benchmark-logs) |
| Concurrent application test | [Readable output](results/20261208-clean01/concurrent_application_benchmark.txt) · [JSON results](results/20261208-clean01/concurrent_application_benchmark.json) |
| SQL tutorials | Both tutorial executions are recorded in the [capture directory](results/20261208-clean01/); the source scripts are [`sql/walkthrough.sql`](sql/walkthrough.sql) and [`sql/comparison_tutorial.sql`](sql/comparison_tutorial.sql). |
| Query-plan diagnostics | [Diagnostic log](results/20261208-clean01/query_plan_diagnostics.txt) |
| UUID replication experiment | [Primary/replica log](results/20261208-clean01/uuid_replication_demo.txt) |
| Capture completion | [Completion marker](results/20261208-clean01/CAPTURE_COMPLETE.txt) |

The captured environment is documented in [the environment record](results/20261208-clean01/environment.txt). It records the machine, software versions, Docker configuration, and MariaDB server settings used for this run.

**Captured machine and database environment**

| Component | Recorded environment |
|---|---|
| Operating system | Windows 11 Home, 64-bit, build 26300 |
| Computer | ASUS Vivobook S 15 M5506UA |
| Processor | AMD Ryzen 7 8845HS, 8 cores / 16 logical processors |
| System memory | 16 GB |
| Python | 3.13.3 |
| PyMySQL | 1.2.4 |
| pytest | 9.2.0 |
| Docker Desktop | 4.91.0 |
| Docker Engine | 29.8.0 |
| Docker Compose | 5.5.1 |
| MariaDB | 11.8.9-MariaDB-ubu2404 |
| MariaDB buffer pool | 128 MiB |
| Transaction isolation | REPEATABLE-READ |
| Server character set | utf8mb4 |
| Server collation | utf8mb4_uca1400_ai_ci |
| Performance Schema | OFF |

The complete environment record also captures the MariaDB SQL mode, page size, connection limit, binary-log format, and InnoDB durability settings.

The capture script requires a clean Git working tree and records the committed source revision before running. The `20261208-clean01` capture was therefore run from a clean working tree at commit `6bfe4f5ed87812bed99f8cb00941c9795f81b8d3`. Its 80-test result and experiment logs document the execution of that revision.


### Captured terminal output

The following is an excerpt from the recorded concurrent application benchmark, not illustrative output. The complete run is available in [`concurrent_application_benchmark.txt`](results/20261208-clean01/concurrent_application_benchmark.txt), with machine-readable results in [`concurrent_application_benchmark.json`](results/20261208-clean01/concurrent_application_benchmark.json).

```text

independent_principals workers= 1 conventional throughput=     6.11 op/s median= 167.866 ms p95= 186.211 ms errors=0 correctness=passed parity=True
independent_principals workers= 1 native       throughput=     5.99 op/s median= 169.468 ms p95= 196.381 ms errors=0 correctness=passed parity=True
independent_principals workers= 2 conventional throughput=     8.28 op/s median= 233.708 ms p95= 288.413 ms errors=0 correctness=passed parity=True
independent_principals workers= 2 native       throughput=     8.27 op/s median= 234.828 ms p95= 280.013 ms errors=0 correctness=passed parity=True
independent_principals workers= 4 conventional throughput=     9.77 op/s median= 396.600 ms p95= 481.342 ms errors=0 correctness=passed parity=True
independent_principals workers= 4 native       throughput=     9.64 op/s median= 407.765 ms p95= 496.300 ms errors=0 correctness=passed parity=True
independent_principals workers= 8 conventional throughput=    10.01 op/s median= 789.412 ms p95= 975.286 ms errors=0 correctness=passed parity=True
independent_principals workers= 8 native       throughput=    10.20 op/s median= 767.050 ms p95= 953.267 ms errors=0 correctness=passed parity=True
independent_principals workers=16 conventional throughput=    10.30 op/s median=1519.810 ms p95=1877.266 ms errors=0 correctness=passed parity=True
independent_principals workers=16 native       throughput=    10.31 op/s median=1522.287 ms p95=1847.002 ms errors=0 correctness=passed parity=True
shared_principal         workers= 1 conventional throughput=     6.11 op/s median= 162.419 ms p95= 187.144 ms errors=0 correctness=passed parity=True
shared_principal         workers= 1 native       throughput=     6.12 op/s median= 164.922 ms p95= 192.636 ms errors=0 correctness=passed parity=True
shared_principal         workers= 2 conventional throughput=     8.27 op/s median= 232.393 ms p95= 286.816 ms errors=0 correctness=passed parity=True
shared_principal         workers= 2 native       throughput=     8.20 op/s median= 234.806 ms p95= 282.878 ms errors=0 correctness=passed parity=True
shared_principal         workers= 4 conventional throughput=     9.64 op/s median= 410.245 ms p95= 485.817 ms errors=0 correctness=passed parity=True
shared_principal         workers= 4 native       throughput=     9.66 op/s median= 404.419 ms p95= 482.213 ms errors=0 correctness=passed parity=True
shared_principal         workers= 8 conventional throughput=     9.98 op/s median= 781.763 ms p95= 969.318 ms errors=0 correctness=passed parity=True
shared_principal         workers= 8 native       throughput=    10.01 op/s median= 779.125 ms p95= 970.683 ms errors=0 correctness=passed parity=True
shared_principal         workers=16 conventional throughput=    10.15 op/s median=1540.631 ms p95=1848.248 ms errors=0 correctness=passed parity=True
shared_principal         workers=16 native       throughput=    10.14 op/s median=1537.469 ms p95=1807.983 ms errors=0 correctness=passed parity=True
```

The captured test summary is **80 passed in 12.72 seconds**; see the [full pytest log](results/20261208-clean01/pytest.txt). The complete SQL tutorial outputs are preserved as separate capture logs and linked below. The setup script's output was displayed interactively during the capture; the current capture script does not write that interactive output to a standalone `setup_demo.txt` file, so it is not represented here as a saved transcript.

## 2. Quick start

Requirements:

- Python 3.10 or later (the captured environment used Python 3.13.3).
- Docker Desktop or Docker Engine with Docker Compose.
- MariaDB image `mariadb:11.8.9` (the project and CI use this version).
- Dependencies in `requirements.txt`.

```bash
git clone https://github.com/kwoiso1/mariadb-workbench.git
cd mariadb-workbench
python -m venv .venv
```

Activate the environment:

```powershell
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
```

```bash
# Linux/macOS
source .venv/bin/activate
```

Install dependencies and configure credentials:

```bash
python -m pip install -r requirements.txt
```

Copy `.env.example` to `.env` (`Copy-Item .env.example .env` in PowerShell, or `cp .env.example .env` in a POSIX shell). Replace the placeholder values; do not commit `.env`.

| Variable | Purpose |
|---|---|
| `MARIADB_ROOT_PASSWORD` | Root password used by the local MariaDB container. |
| `MARIADB_PASSWORD` | Password assigned to the application database account. |
| `DB_HOST`, `DB_PORT` | Application database host and published port. |
| `DB_USER`, `DB_PASSWORD` | Application database credentials. |
| `REPLICATION_USER` | User created by the isolated replication demonstration. |
| `REPLICATION_PASSWORD` | Password for that replication user. |

For the included Compose setup, use `DB_HOST=127.0.0.1`, `DB_PORT=3307`, `DB_USER=project`, and set `DB_PASSWORD` to the same value as `MARIADB_PASSWORD`. The replication demonstration requires a non-placeholder `REPLICATION_PASSWORD`. Credentials are loaded from `.env`; they are not intended to be supplied as command-line arguments.

Initialize both application databases and run the CLI demonstration:

```bash
python scripts/setup_demo.py
```

The setup script starts the pinned MariaDB service, initializes `workbench_conventional` and `workbench_native`, grants the application account database-scoped privileges, and demonstrates both backends. It asks before deleting and recreating the demo principal `alice` in each database. Do not approve that reset if you need to preserve an existing `alice` principal.

Verify the service and test suite:

```bash
docker compose ps
python -m pytest -v
```

The database-backed tests require the initialized databases and the configured `project` account. Stop the service while preserving its volume with `docker compose down`; remove the volume and its data only with `docker compose down -v`.

## 3. Data model and transaction behaviour

The application models permission management as a desired-state reconciliation problem. For each principal, it stores two permission sets:

- **Desired state:** the permissions that the principal is supposed to have.
- **Effective state:** the permissions currently recorded as assigned to that principal.

The application does not treat changing the desired set as equivalent to granting or revoking permissions. Instead, it records the requested state first and applies the difference through an explicit reconciliation operation. This separation makes the difference inspectable, allows reconciliation to be repeated, and gives the application a well-defined operation to test and benchmark.

### 3.1 Relational schema

Both implementations use the same logical relational model. Their schemas differ primarily in how principal identifiers are represented.

| Table | Columns and purpose | Integrity rules |
|---|---|---|
| `principals` | `principal_id`, `username`, `created_at`. Represents an application identity. | `principal_id` is the primary key; `username` has a unique constraint. |
| `desired_permissions` | `principal_id`, `permission_code`. Stores the requested permission set. | Composite primary key on `(principal_id, permission_code)` and a foreign key to `principals`. |
| `effective_permissions` | `principal_id`, `permission_code`, `granted_at`. Stores the current permission set and when each permission was recorded as granted. | Composite primary key and principal foreign key. |
| `audit_events` | `event_id`, `principal_id`, `action`, `metadata`, `created_at`. Records application operations and their associated information. | Auto-increment primary key, principal foreign key, and an index on `(principal_id, created_at)`. |

The composite primary keys on the permission tables are important to the set-based design. A permission code can occur only once for a given principal in either table. This means the application can treat each table as a mathematical set rather than having to account for duplicate permission rows during normal reconciliation.

The foreign keys prevent permission and audit records from referring to nonexistent principals. `ON DELETE CASCADE` also ensures that deleting a principal removes its dependent permission and audit records. The unique username constraint prevents two principals from being created with the same application-level name.

The audit table uses `LONGTEXT` for metadata. The application serializes metadata to JSON before insertion and parses it when reading history. This keeps the event structure flexible without requiring a separate table for every event type. The `(principal_id, created_at)` index supports retrieving events associated with a principal.

### 3.2 Conventional and native identifier schemas

The conventional schema represents a UUID as `CHAR(36)`. The application generates the identifier using Python's `uuid.uuid4()`, converts it to a string, and supplies it to the database during principal creation.

The native schema declares the identifier as MariaDB's `UUID` type and defines `UUID_v4()` as its default. The application can therefore omit the identifier from the insert and obtain the generated value through `INSERT ... RETURNING`.

The identifier type is consistent across the related foreign-key columns in each schema. This matters because the parent identifier is referenced by both permission tables and the audit table. The comparison therefore measures a consistent parent/child schema rather than comparing two isolated identifier columns.

The project maintains separate databases for the conventional and native implementations. This allows each schema to be initialized independently and prevents one implementation's storage representation from affecting the other's test data.

### 3.3 Desired-permission updates

`set_desired_permissions()` implements replacement semantics. It does not add the supplied permissions to the existing desired set.

Before opening the database transaction, the function removes duplicate permission codes and sorts the input. It rejects an empty set and validates that each permission code is non-empty and does not exceed the schema's 100-character limit.

The database operation then follows this sequence:

1. Acquire a row lock on the principal using `SELECT ... FOR UPDATE`.
2. Delete the principal's previous rows from `desired_permissions`.
3. Insert the replacement permission set using `executemany()`.
4. Insert a `DESIRED_PERMISSIONS_UPDATED` audit event containing the new permission list.
5. Commit the transaction.

The lock is acquired before the existing desired set is changed. This is important because desired-state updates and reconciliation must coordinate through the same principal row. Without a shared serialization point, one operation could calculate changes using a permission set that another operation is replacing.

The replacement and audit event are committed together. If the delete, insert, or audit operation fails, the exception handler rolls back the transaction. This prevents a partially replaced desired set from being committed without its corresponding event.

The effective permission set is deliberately untouched by this operation. An operator can therefore inspect the difference between requested and currently assigned permissions before applying it.

### 3.4 Permission inspection

`show_permissions()` is read-only. It retrieves the principal identifier and compares the desired and effective permission collections.

The conventional implementation performs two permission queries:

- One query retrieves the desired permission codes.
- A second query retrieves the effective permission codes.

It converts the fetched rows into Python sets and calculates:

- `missing = desired - effective`
- `obsolete = effective - desired`
- `unchanged = desired & effective`

The result is sorted before being returned so that the CLI and tests receive deterministic output.

The native implementation passes two parameterized SELECT statements to `compare_sets()`. That helper combines the results with `UNION ALL`, groups by permission value, and calculates membership flags using `MAX()`. Python then classifies the returned rows into the same result fields.

This is a deliberate division of work. MariaDB performs the combined query and membership aggregation; Python converts the resulting rows into the application's response structure.

Inspection does not modify either permission table. It also does not acquire the principal's update lock, because it is not a state-changing operation. Consequently, an inspection performed as part of a larger sequence of separate application calls should not be treated as an atomic snapshot of that entire sequence.

### 3.5 Reconciliation

Reconciliation is the operation that makes effective permissions match desired permissions.

For desired set \(D\) and effective set \(E\), the three relevant sets are:

\[
\begin{aligned}
\text{Missing} &= D \setminus E \\
\text{Obsolete} &= E \setminus D \\
\text{Unchanged} &= D \cap E
\end{aligned}
\]

The conventional backend retrieves both collections and calculates these differences in Python. It then:

1. Retrieves the full records for obsolete permissions so their `granted_at` values remain available for the result.
2. Deletes the obsolete rows using a parameterized `IN` list.
3. Inserts missing permissions using `executemany()`.
4. Retrieves the inserted records separately.
5. Writes a reconciliation audit event containing the added, removed, and unchanged permission codes.

The native backend delegates reconciliation to `reconcile_set()`. It follows a different execution strategy:

1. `INTERSECT` identifies permissions present in both tables.
2. `DELETE ... NOT EXISTS ... RETURNING` removes effective permissions that no longer appear in the desired table and returns the deleted records.
3. `INSERT ... SELECT ... EXCEPT ... RETURNING` inserts desired permissions that are not already effective and returns the inserted records.

The native helper therefore does not need to retrieve both complete permission collections into Python before deciding which rows to change. It also does not need a separate SELECT after the INSERT or DELETE to recover the affected records.

Both implementations construct the same application-level result: added records, removed records, unchanged permission codes, and the audit event identifier.

### 3.6 Transaction boundaries and failure handling

Both backends acquire the principal row lock before modifying desired or effective permission state. The lock is held for the duration of the transaction and released when the transaction commits or rolls back.

The desired-state update and reconciliation operations use the same locking convention. This gives operations affecting one principal a common serialization point. Two workers changing the same principal cannot independently pass the lock and modify its permission state at the same time.

Operations affecting different principals can proceed independently because they acquire locks on different principal rows.

Permission changes and their associated audit event are committed in the same transaction. If a reconciliation fails after deleting obsolete permissions or inserting missing ones, the rollback restores the database to its previous committed state. The failure-mode tests exercise this behaviour.

The application also relies on the permission tables' primary keys and foreign keys as a second layer of integrity enforcement. Application validation provides useful error messages, but the database constraints remain responsible for rejecting duplicate permission rows and invalid principal references.

### 3.7 Concurrency interpretation

The principal lock protects each state-changing transaction. It does not turn a sequence of separate CLI or backend calls into one indivisible transaction.

For example, a worker can successfully update the desired set, another worker can then update that same principal, and the first worker can subsequently run reconciliation or inspection. The intermediate observation can therefore differ from the state that worker originally requested.

This distinction is especially relevant to the shared-principal concurrency benchmark. Its operations consist of setting desired permissions, reconciling, and inspecting the result as separate application operations. The benchmark records transient mismatches separately and performs a final serialized reconciliation to verify convergence after the workers finish.

The benchmark therefore evaluates both transaction-level serialization and the behaviour of a multi-operation application workflow under contention.

### 3.8 Scope of the model

The application manages permission state; it is not an authorization server and does not enforce these permissions in external services. Another application would need to consume the effective permissions and make its own authorization decisions.

Likewise, `audit_events` is an application-level history. A database administrator or another account with sufficient privileges could modify or delete its records. It should not be interpreted as a tamper-proof compliance ledger.

## 4. Architecture and repository map

The application has one CLI and two interchangeable implementations. Both use the same configuration/database connection layer and operate against separate MariaDB schemas. The conventional backend keeps UUID generation and set comparison in Python; the native backend uses MariaDB UUIDs, set operations, and DML `RETURNING` where appropriate.

```mermaid
flowchart TB
    U[User / operator] --> CLI[CLI: app/cli.py]
    CLI --> CFG["Configuration and DB access<br/>app/config.py · app/db.py"]
    CFG --> CONV["Conventional backend<br/>app/conventional.py"]
    CFG --> NAT["MariaDB-native backend<br/>app/native.py"]
    CONV --> CDB[("MariaDB 11.8.9<br/>workbench_conventional")]
    NAT --> NDB[("MariaDB 11.8.9<br/>workbench_native")]
    CONV --- CP["Python UUIDs<br/>CHAR(36) · Python set operations<br/>separate retrieval statements"]
    NAT --- NP["Native UUID / UUID_v4()<br/>EXCEPT / INTERSECT / UNION ALL<br/>INSERT / DELETE RETURNING"]
    TUT["Standalone SQL tutorials<br/>sql/walkthrough.sql<br/>sql/comparison_tutorial.sql"] --> NDB
    TESTS[Tests and CI] -. verify .-> CONV
    TESTS -. verify .-> NAT
    BENCH[Benchmarks and query-plan diagnostics] -. compare .-> CONV
    BENCH -. compare .-> NAT
    REPL[Isolated UUID replication lab] --> RDB[(Separate primary / replica pair)]
```

The diagram separates runtime application paths from verification tooling: tests and benchmarks exercise the two backends, while the UUID replication experiment uses its own primary/replica containers rather than the application databases.

### Repository map

The main implementation and verification paths are:

```text
app/
  cli.py
  config.py
  db.py
  initialize.py
  conventional.py
  native.py
  features/
    returning.py
    set_operations_optimized.py

benchmarks/
  application_comparison.py
  concurrent_application_benchmark.py
  query_plan_diagnostics.py
  returning_benchmark.py
  set_operation_strategies.py
  set_operations_benchmark.py
  uuid_benchmark.py
  uuid_version_benchmark.py

sql/
  conventional/01_schema.sql
  native/01_schema.sql
  walkthrough.sql
  comparison_tutorial.sql

tests/
  test_backend_parity.py
  test_concurrency.py
  test_concurrent_application_benchmark.py
  test_database.py
  test_failure_modes.py
  test_query_plan_diagnostics.py
  test_replication_credentials.py
  test_set_operation_semantics.py
  test_set_operations_validation.py

scripts/
  capture_results.ps1
  replication_demo.py
  setup_demo.py

replication/
  compose.yaml

.github/workflows/
  tests.yml
  evidence.yml

results/
  20261208-clean01/  # Authoritative local verification and captured experiment logs
```

There are **seven timed benchmark programs**: six feature/application benchmarks plus the concurrent application benchmark. `query_plan_diagnostics.py` is a read-only diagnostic, not an eighth timed benchmark. The replication demonstration is a correctness experiment, not a throughput benchmark.

### Feature-to-evidence index

| MariaDB capability / strategy | Application implementation | Standalone SQL example | Tests | Timed benchmark / diagnostic |
|---|---|---|---|---|
| Native `UUID` and `UUID_v4()` default | `sql/native/01_schema.sql`; native principal creation in `app/native.py` | `sql/walkthrough.sql`; comparison in `sql/comparison_tutorial.sql` | `tests/test_database.py`; `tests/test_backend_parity.py` | `benchmarks/uuid_benchmark.py` |
| UUIDv4 versus UUIDv7 generation/locality | Database-generated UUID defaults in the UUID experiment | `sql/walkthrough.sql` includes UUID generation examples | `tests/test_database.py` | `benchmarks/uuid_version_benchmark.py` |
| `EXCEPT` / `INTERSECT` | `app/features/set_operations_optimized.py`, used by the native backend during reconciliation | `sql/walkthrough.sql`; side-by-side comparison in `sql/comparison_tutorial.sql` | `tests/test_set_operation_semantics.py`; `tests/test_set_operations_validation.py`; `tests/test_backend_parity.py` | `benchmarks/set_operations_benchmark.py`; `benchmarks/set_operation_strategies.py`; `benchmarks/query_plan_diagnostics.py` |
| Grouped `UNION ALL` comparison strategy | `app/features/set_operations_optimized.py` (`compare_sets()`) | Comparison tutorial explains the conventional and native approaches | `tests/test_set_operations_validation.py`; `tests/test_backend_parity.py` | `benchmarks/set_operation_strategies.py`; `benchmarks/query_plan_diagnostics.py` |
| `INSERT ... RETURNING` | `app/features/returning.py` (`execute_returning()`); native principal and audit insertion | `sql/walkthrough.sql`; `sql/comparison_tutorial.sql` | `tests/test_backend_parity.py`; `tests/test_database.py` | `benchmarks/returning_benchmark.py` |
| `DELETE ... RETURNING` | `app/features/returning.py`; native permission reconciliation | `sql/walkthrough.sql`; `sql/comparison_tutorial.sql` | `tests/test_backend_parity.py`; `tests/test_failure_modes.py` | `benchmarks/returning_benchmark.py` |
| Complete backend behaviour and concurrency | `app/conventional.py`; `app/native.py`; transaction/locking paths | CLI examples below | `tests/test_backend_parity.py`; `tests/test_concurrency.py`; `tests/test_failure_modes.py` | `benchmarks/application_comparison.py`; `benchmarks/concurrent_application_benchmark.py` |

The active native permission helper is `app/features/set_operations_optimized.py`. It combines a grouped `UNION ALL` comparison strategy with set operations during reconciliation. The benchmark suite does not treat an obsolete helper as the active implementation.


## 5. MariaDB features and conventional alternatives

The project evaluates three MariaDB-specific capabilities through working application operations: native UUID storage and generation, SQL set operations, and DML `RETURNING`.

Each capability has a conventional alternative. This is important because the comparison is intended to show what changes when work is moved between Python and MariaDB, not to assume that database-specific SQL is automatically better. The two backends preserve the same application-level behaviour while using different implementation strategies.

The comparisons consider several separate dimensions:

- **Correctness:** both backends must return equivalent permission sets and application results.
- **Database interaction:** how many cursor operations are issued and how many rows are fetched.
- **Application work:** how much comparison, identifier generation, and result reconstruction is performed in Python.
- **Latency:** how long the complete measured operation takes under the benchmark's documented timing boundary.
- **Storage:** how the identifier representation affects estimated table and index allocation.

These dimensions should not be conflated. Fewer cursor calls do not necessarily mean fewer network round trips, and fewer fetched rows do not automatically guarantee lower latency. A query that performs grouping or materialization inside MariaDB can cost more than fetching two small collections and comparing them in Python. The benchmark results later in this README are therefore interpreted by workload rather than presented as a universal ranking.

### 5.1 Native UUID storage and database-side generation

A principal needs a stable identifier that can be referenced by the permission and audit tables. The project implements two ways of generating and storing that identifier.

**Conventional implementation**

The conventional schema stores the identifier as `CHAR(36)`. Python generates a UUIDv4 value, converts it to its canonical string representation, and supplies it as part of the `INSERT`:

```python
principal_id = str(uuid.uuid4())
```

Conceptually, the insert supplies both the identifier and username:

```sql
INSERT INTO principals (principal_id, username)
VALUES (%s, %s);
```

This keeps identifier generation independent of MariaDB-specific functions. The application is responsible for generating a value before insertion, and the database stores its textual representation.

**MariaDB-native implementation**

The native schema declares the principal identifier using MariaDB's `UUID` type and defines a database-side default:

```sql
principal_id UUID NOT NULL DEFAULT UUID_v4()
```

The application can omit the identifier from the insert:

```sql
INSERT INTO principals (username)
VALUES (%s)
RETURNING principal_id, username;
```

MariaDB generates the UUID and returns the inserted values. The native backend converts the returned identifier into the string representation expected by the Python application interface. The same identifier type is used by the related foreign-key columns in the native schema, so the parent and child tables use a consistent representation.

This changes the responsibility boundary. In the conventional implementation, Python generates the identifier and sends it to MariaDB. In the native implementation, the schema defines how an identifier is generated, and the database returns the generated value as part of the insert operation.

The native UUID schema also changes storage representation. A UUID stored using MariaDB's native type does not require the same character representation as a 36-character UUID string. The project's storage experiment measures the resulting allocation difference across a parent table and its related child tables. The result is specific to the tested schema, row counts, indexes, and MariaDB environment; it should not be interpreted as a universal storage ratio for every UUID workload.

**UUIDv4 and UUIDv7 are a separate comparison**

The application uses UUIDv4 as its native default. The project also examines UUIDv7 separately, using the same MariaDB UUID type and comparable table structures. This isolates the UUID version rather than mixing the UUID version comparison with the `CHAR(36)` versus native UUID representation comparison.

UUIDv4 values are random with respect to generation order. UUIDv7 includes a time component and is designed to sort approximately by generation time. That ordering can make sequentially generated identifiers more naturally ordered in an index, but it also reveals approximate creation time. The experiment measures insertion latency and the percentage of adjacent generated identifiers that are in increasing order. That percentage is a locality indicator; it is not a direct measurement of InnoDB page splits or index fragmentation.

**Captured SQL output — conventional versus MariaDB-native UUIDs**

The following output is from the captured walkthrough against MariaDB 11.8.9:

```text
1A. Conventional: CHAR(36), identifier supplied by the application
principal_id                            username
123e4567-e89b-42d3-a456-426614174000     conventional-alice

1B. MariaDB-native: UUID, UUID_v4() default, no identifier parameter
principal_id                            username
4181b45b-1cad-4ccc-b4c6-319ab08bffa1     native-alice
random_uuid_v4                           time_ordered_uuid_v7
c8473ddd-f849-4cfa-9915-6724799e4891    01a25691-e4fb-723c-a39b-f8f28b0c8d92
```

*Source: [captured SQL walkthrough](results/20261208-clean01/sql_walkthrough.txt).*

The isolated replication experiment addresses an operational consequence of database-side UUID generation. MariaDB documents UUID generation functions as unsafe for statement-based replication because their results are non-deterministic. The project demonstrates this using a separate primary/replica environment and verifies that generated values are replicated consistently when the unsafe statements are logged using mixed or row-based events.

Run the isolated experiment with:

```bash
python scripts/replication_demo.py
```

It uses its own primary/replica containers and volumes, separate from the application databases. Clean up that isolated lab with:

```bash
python scripts/replication_demo.py --cleanup
```

**Trade-off:** native UUID storage and database-side generation reduce application responsibility and reduced estimated allocation in the measured schema. The conventional implementation remains useful where portability across database engines is more important than using MariaDB's native UUID features.

References: [UUID data type](https://mariadb.com/docs/server/reference/data-types/string-data-types/uuid-data-type), [`UUID_v4()`](https://mariadb.com/docs/server/reference/sql-functions/secondary-functions/miscellaneous-functions/uuid_v4), [`UUID_v7()`](https://mariadb.com/docs/server/reference/sql-functions/secondary-functions/miscellaneous-functions/uuid_v7), [unsafe statements for statement-based replication](https://mariadb.com/docs/server/ha-and-performance/standard-replication/unsafe-statements-for-statement-based-replication).

### 5.2 `EXCEPT`, `INTERSECT`, and grouped comparison

Permission comparison is a set problem. For a principal, let:

- \(D\) be the desired permission set.
- \(E\) be the effective permission set.

The application needs to identify three results:

\[
\begin{aligned}
\text{Missing} &= D \setminus E \\
\text{Obsolete} &= E \setminus D \\
\text{Unchanged} &= D \cap E
\end{aligned}
\]

A missing permission belongs in the desired set but not the effective set. An obsolete permission is currently effective but is no longer desired. An unchanged permission belongs to both sets and does not need to be modified.

**Conventional implementation: fetch and compare in Python**

The conventional backend retrieves the desired and effective permission codes with separate `SELECT` statements. It converts the returned values into Python sets and calculates the three results:

```python
desired = set(desired_permissions)
effective = set(effective_permissions)

missing = desired - effective
obsolete = effective - desired
unchanged = desired & effective
```

This is straightforward and uses Python's built-in set operations. It is particularly reasonable when the collections are small or when the application already needs both collections for other processing. Its cost is that both result sets must be transferred to the application before the comparison can be completed.

**MariaDB set operations**

MariaDB provides `EXCEPT` and `INTERSECT` for expressing these operations in SQL:

```sql
-- Missing: desired permissions that are not effective
SELECT permission_code
FROM desired_permissions
WHERE principal_id = ?
EXCEPT
SELECT permission_code
FROM effective_permissions
WHERE principal_id = ?;
```

The reverse direction identifies obsolete permissions:

```sql
-- Obsolete: effective permissions that are no longer desired
SELECT permission_code
FROM effective_permissions
WHERE principal_id = ?
EXCEPT
SELECT permission_code
FROM desired_permissions
WHERE principal_id = ?;
```

The intersection identifies unchanged permissions:

```sql
-- Unchanged: permissions present in both sets
SELECT permission_code
FROM desired_permissions
WHERE principal_id = ?
INTERSECT
SELECT permission_code
FROM effective_permissions
WHERE principal_id = ?;
```

`EXCEPT` and `INTERSECT` use distinct set semantics by default. This is appropriate for the application's permission model, where a permission code is either present or absent in a principal's set. The composite primary key on `(principal_id, permission_code)` also prevents duplicate permission rows at the schema level.

**The active grouped `UNION ALL` comparison**

The active native helper uses a grouped `UNION ALL` query for `compare_sets()`. It does not simply issue three independent set-operation queries to display the comparison.

The helper combines the two input queries into one common result and adds a membership flag to each side. It then groups by permission value and uses `MAX()` over those flags to determine whether each value appeared on the left, right, or both sides. Python classifies the returned rows into the application's `left`, `right`, `missing`, `obsolete`, and `unchanged` result fields, then sorts them for deterministic output.

The general query strategy is:

1. Select the values from the left-hand query and mark them as belonging to the left set.
2. Select the values from the right-hand query and mark them as belonging to the right set.
3. Combine both result streams with `UNION ALL`.
4. Group by the permission value.
5. Aggregate the membership flags to determine whether the value appeared in each input.
6. Return the grouped rows and construct the application response.

This strategy gives the display comparison one combined SQL query rather than fetching both complete collections through separate application queries. It still returns the values needed by the Python caller, so it does not eliminate all result transfer or Python processing.

**Reconciliation uses a different query strategy**

The native `reconcile_set()` helper performs the state changes in MariaDB. Its operations are deliberately separated according to the information needed by the application:

1. `INTERSECT` identifies the unchanged permissions.
2. `DELETE ... WHERE NOT EXISTS (...) RETURNING` deletes effective permissions that are no longer desired and returns the deleted records.
3. `INSERT ... SELECT ... EXCEPT ... RETURNING` inserts desired permissions that are not already effective and returns the inserted records.

The deletion uses `NOT EXISTS` to identify effective rows without a matching desired row. The insertion uses `EXCEPT` to identify desired values absent from the effective table. The returned rows allow the helper to report the added and removed records without issuing another retrieval query after each modification.

The conventional backend performs the corresponding work by retrieving both sets, calculating the differences in Python, fetching obsolete records so their `granted_at` values remain available, deleting obsolete rows, inserting missing rows, and retrieving the inserted records. Both implementations return the same application-level categories.

**Captured SQL output — permission set comparison**

The walkthrough compares the conventional application-side approach with MariaDB-native set operations:

```text
2B. MariaDB-native: EXCEPT and INTERSECT return set differences in SQL
missing_permission
documents.write
users.read

obsolete_permission
users.delete

unchanged_permission
documents.read
```

The output identifies two missing permissions, one obsolete permission, and one unchanged permission.

*Source: [captured SQL walkthrough](results/20261208-clean01/sql_walkthrough.txt).*

**Why the project benchmarks more than one SQL strategy**

The project includes a separate strategy benchmark comparing three ways to calculate equivalent results on the same input:

- Two `SELECT` statements followed by Python set operations.
- A grouped `UNION ALL` query.
- Separate `EXCEPT` and `INTERSECT` queries.

The benchmark verifies result equality before measuring execution. This is important because a faster query is not useful if it changes the set semantics or produces a different result.

The comparison also demonstrates why the location of computation matters. If both collections are already fetched, Python can compare them without another database query. If the collections are stored in MariaDB and would otherwise need to be transferred, performing the comparison in SQL can reduce application-side work and fetched data. The relative performance depends on collection size, overlap, query plan, and the cost of transferring and processing the rows.

References: [MariaDB `EXCEPT`](https://mariadb.com/docs/server/reference/sql-statements/data-manipulation/selecting-data/set-operations/except), [MariaDB `INTERSECT`](https://mariadb.com/docs/server/reference/sql-statements/data-manipulation/selecting-data/set-operations/intersect).

### 5.3 DML `RETURNING`

A modifying SQL statement normally reports its effect through the statement result and affected-row information. If the application also needs values from the inserted or deleted records, a conventional implementation may need another query to retrieve those values.

MariaDB's DML `RETURNING` allows the application to retrieve values from rows affected by supported `INSERT` and `DELETE` statements.

**`INSERT ... RETURNING`**

The native backend uses `INSERT ... RETURNING` when creating principals and audit events. This allows it to receive generated identifiers from the insert itself:

```sql
INSERT INTO principals (username)
VALUES (%s)
RETURNING principal_id, username;
```

The application receives the inserted row, including the database-generated principal identifier. It does not need to issue a separate `SELECT` merely to retrieve that identifier.

The native audit insertion follows the same pattern for the generated audit event identifier. The conventional backend instead uses the identifier it generated in Python for principal creation and retrieves the inserted audit event's generated identifier through the conventional insert result.

**`DELETE ... RETURNING`**

During reconciliation, the application needs information about permissions that were removed. The conventional backend first retrieves the obsolete rows, preserving values such as `granted_at`, and then deletes them.

The native backend can perform the deletion and retrieve the deleted records in one statement:

```sql
DELETE FROM effective_permissions
WHERE ...
RETURNING permission_code, granted_at;
```

The returned records contain the values needed to report which permissions were removed. This avoids a separate pre-deletion retrieval query for those records.

**Captured SQL output — INSERT and DELETE RETURNING**

The following is the captured walkthrough output:

```text
3B. MariaDB-native: INSERT ... RETURNING returns affected rows directly

permission_code    granted_at
reports.read       2026-12-08 16:52:11.666141
4B. MariaDB-native: DELETE ... RETURNING returns the deleted rows

permission_code    granted_at
reports.read       2026-12-08 16:52:11.666141
```

The returned rows are available directly from the DML statements, without a separate retrieval query.

*Source: [captured SQL walkthrough](results/20261208-clean01/sql_walkthrough.txt).*

A shared helper in `app/features/returning.py` executes the DML statement and fetches its returned rows. The helper is intentionally small: it executes the supplied statement and returns the fetched result rows to the caller. The native backend uses it where the application needs the affected records.

**How the benchmark isolates the feature**

The `RETURNING` benchmark uses equivalent benchmark table definitions with `CHAR(36)` identifiers for both implementations. This is deliberate: if the native benchmark also used the native UUID type while the conventional benchmark used `CHAR(36)`, the timing difference would mix two separate changes. Matching the identifier representation makes the benchmark more focused on the retrieval strategy.

For conventional insertion, the benchmark performs the insert and then retrieves the inserted values separately. The native path uses `INSERT ... RETURNING`. For deletion, the conventional path retrieves the relevant rows before deleting them; the native path uses `DELETE ... RETURNING`. The benchmark repeats these operations at multiple batch sizes so that the comparison is not based on a single-row example.

The architectural benefit is clear even where the measured latency difference is small or mixed: the modifying statement can return the affected values directly. Whether that produces a measurable timing improvement depends on batch size, connection overhead, query execution, and the amount of data being returned.

The project targets MariaDB 11.8.9. It does not claim support for `UPDATE ... RETURNING` on that baseline; single-table `UPDATE ... RETURNING` is documented as a MariaDB 13.0 addition. The project therefore tests `INSERT` and `DELETE RETURNING`, rather than claiming support for newer syntax unavailable on its target server.

Reference: [MariaDB 13.0 release announcement](https://mariadb.com/resources/blog/announcing-mariadb-community-server-13-0-ga/).


## 6. Run the application

All operations use the same CLI. Replace `native` with `conventional` to run the corresponding operation against the conventional database.

```bash
# Initialize the selected schema
python -m app.cli --implementation native init

# Create and list a principal
python -m app.cli --implementation native principal create project-reader
python -m app.cli --implementation native principal list

# Set the desired permission set
python -m app.cli --implementation native permissions set project-reader documents.read reports.view

# Compare desired and effective permissions
python -m app.cli --implementation native permissions show project-reader

# Apply the desired state
python -m app.cli --implementation native reconcile project-reader

# Inspect the audit history
python -m app.cli --implementation native history project-reader
```

For the new principal, the intended state after reconciliation is that `documents.read` and `reports.view` appear in both desired and effective permissions. Before reconciliation, the effective set may be empty; after reconciliation, the difference should be empty. The history command should show the principal's operations.

The conventional backend exposes the same commands:

```bash
python -m app.cli --implementation conventional principal create project-reader
python -m app.cli --implementation conventional permissions set project-reader documents.read reports.view
python -m app.cli --implementation conventional permissions show project-reader
python -m app.cli --implementation conventional reconcile project-reader
python -m app.cli --implementation conventional history project-reader
```

Each backend has its own database. Run the same scenario against both to compare equivalent application behaviour.

### Complete reconciliation demonstration

The built-in demo resets the principal `alice` in the selected database and starts with:

- Desired: `documents.read`, `documents.write`, `users.read`.
- Effective: `documents.read`, `users.delete`.

Expected changes:

```text
GRANTED
  + documents.write
  + users.read

REVOKED
  - users.delete

UNCHANGED
  = documents.read

Reconciliation successful.
Audit event: <generated event ID>
```

**Actual execution — `python scripts/setup_demo.py`**

The following screenshots show the captured setup demonstration against both application databases. The script initializes the schemas, resets the demonstration principal, and runs the conventional and native reconciliation examples.

![Setup demonstration terminal output, part 1](docs/images/setup-demo-output-1.png)

*Part 1: MariaDB startup, initialization and the first reconciliation demonstration.*

![Setup demonstration terminal output, part 2](docs/images/setup-demo-output-2.png)

*Part 2: The second reconciliation demonstration and successful completion.*


Run it with `python -m app.cli --implementation native demo` or replace `native` with `conventional`. It deletes and recreates `alice`; do not run it where that principal's existing data must be preserved.

## 7. Standalone SQL examples

The two SQL tutorials are the quickest way to understand the database features without first reading the Python application. They use temporary tables and leave the application's persistent tables unchanged. Run them against the initialized `workbench_native` database.

| Order | File | Purpose | What to focus on |
|---:|---|---|---|
| 1 | [`sql/walkthrough.sql`](sql/walkthrough.sql) | A guided, MariaDB-native walkthrough of the demonstrated SQL features. | Follow how native UUID generation, set comparison, and DML `RETURNING` work in SQL. |
| 2 | [`sql/comparison_tutorial.sql`](sql/comparison_tutorial.sql) | A side-by-side comparison of conventional SQL/application work and MariaDB-native query shapes. | Compare what the database returns, what the application would otherwise need to fetch or calculate, and where the approaches differ. |

### Run the tutorials

Run each script from the repository root after completing the [quick start](#2-quick-start) and initializing the databases:

```bash
mariadb --host 127.0.0.1 --port 3307 --user project --password workbench_native < sql/walkthrough.sql
mariadb --host 127.0.0.1 --port 3307 --user project --password workbench_native < sql/comparison_tutorial.sql
```

The client prompts for the `project` account password. The temporary tables are removed when the connection closes. The scripts are intended as learning examples; the application itself uses the corresponding implementation in `app/native.py` and `app/features/`.

### Captured results for the tutorials

The clean capture stores the actual MariaDB client output separately for each script:

- [`sql_walkthrough.txt`](results/20261208-clean01/sql_walkthrough.txt) — output from `sql/walkthrough.sql`.
- [`sql_comparison_tutorial.txt`](results/20261208-clean01/sql_comparison_tutorial.txt) — output from `sql/comparison_tutorial.sql`.


#### Comparison tutorial — captured output

The comparison tutorial independently demonstrates the same MariaDB capabilities and their conventional alternatives.

**1. Native UUID generation**

```text
principal_id                            username
4c416539-20fa-442c-b0a6-772ba555899e    alice
```

**2. EXCEPT and INTERSECT**

```text
Missing permissions:
documents.write
users.read

Obsolete permissions:
users.delete

Unchanged permissions:
documents.read
```

**3. INSERT ... RETURNING**

```text
id    description
1     Example record
```

**4. DELETE ... RETURNING**

```text
id    description
1     Example record

remaining_rows
0
```

The final remaining-row count confirms that the demonstration row was deleted.

*Source: [captured comparison tutorial](results/20261208-clean01/sql_comparison_tutorial.txt).*


These are the database's captured results, rather than hand-written expected output. Open either link to inspect the full transcript. The README keeps the complete transcripts in their log files so that the SQL examples remain readable and the full output remains available to evaluators.

### From tutorial to application

Use this route to connect each SQL example to the code that uses it:

1. **UUIDs:** compare the conventional schema in [`sql/conventional/01_schema.sql`](sql/conventional/01_schema.sql) with the native schema in [`sql/native/01_schema.sql`](sql/native/01_schema.sql), then inspect principal creation in [`app/conventional.py`](app/conventional.py) and [`app/native.py`](app/native.py).
2. **Set comparison and reconciliation:** start with the `EXCEPT`/`INTERSECT` examples, then inspect [`app/features/set_operations_optimized.py`](app/features/set_operations_optimized.py) and the native backend that calls it. The grouped `UNION ALL` strategy is used for comparison; set operations identify the reconciliation differences.
3. **Affected-row retrieval:** follow the `INSERT ... RETURNING` and `DELETE ... RETURNING` examples, then inspect [`app/features/returning.py`](app/features/returning.py) and its use by the native backend.
4. **Correctness and measured trade-offs:** use the [feature-to-evidence index](#feature-to-evidence-index) to find the tests and benchmark for each capability. The benchmarks compare equivalent outcomes; they do not assume the MariaDB-native query is always faster.

The capture for `20261208-clean01` includes the outputs from both tutorial executions in [`results/20261208-clean01/`](results/20261208-clean01/).

## 8. Tests and correctness

The captured suite contains 80 passing tests across these nine modules:

| Test module | Verified behaviour |
|---|---|
| `test_backend_parity.py` | Conventional/native parity; principal creation; duplicate and invalid inputs; permission comparison; reconciliation and idempotence; audit history; missing-principal errors; schema UUID types; transaction rollback. |
| `test_concurrency.py` | Simultaneous reconciliations; desired-permission updates racing with reconciliation; audit consistency; rollback under locking; independent locks for different principals. |
| `test_concurrent_application_benchmark.py` | Percentile calculations; operation correctness checks; detection of permission divergence; exact-prefix cleanup. |
| `test_database.py` | Native UUID type; insert/delete `RETURNING`; duplicate UUID rejection; schema constraints; UUIDv7 generation. |
| `test_failure_modes.py` | Database errors during reconciliation roll back permission and audit changes. |
| `test_query_plan_diagnostics.py` | Active native query shapes produce JSON `EXPLAIN` plans. |
| `test_replication_credentials.py` | Replication password is required and credentials are loaded without being printed. |
| `test_set_operation_semantics.py` | `EXCEPT`, `INTERSECT`, and grouped comparison eliminate duplicate rows as expected. |
| `test_set_operations_validation.py` | SQL identifiers and `RETURNING` column lists are validated, including malformed injection-shaped identifiers. |

The archived run collected and passed all 80 tests. See the [complete pytest transcript](results/20261208-clean01/pytest.txt).

Run the suite after initializing both application databases:

```bash
python -m pytest -v
```

The CI workflow `.github/workflows/tests.yml` runs on pushes and pull requests. It starts MariaDB 11.8.9, configures Python 3.13, initializes both schemas, grants the application account access, executes both standalone SQL tutorials, and runs the full pytest suite. The workflow's result is tied to the commit shown in its GitHub Actions run summary.

The manually dispatched `.github/workflows/evidence.yml` workflow performs the same broader reproducibility inventory on a GitHub-hosted runner. It records runner and database environment details, runs both SQL tutorials and the test suite, executes the query-plan diagnostic, all seven timed benchmarks, and the isolated UUID replication lab, then uploads the logs and concurrency benchmark JSON as a GitHub Actions artifact.


## 9. Benchmark methodology

The project contains **seven timed benchmark programs**, one read-only query-plan diagnostic, and one isolated replication correctness experiment. Each benchmark answers a different question. They should not be treated as interchangeable measurements because they use different workloads and timing boundaries.

### 9.1 Benchmark inventory

| Program | What it compares | Main variables |
|---|---|---|
| `uuid_benchmark.py` | Conventional `CHAR(36)` identifiers and Python UUID generation versus native UUID storage and database-side generation | Generation, insertion, lookup, join, and estimated storage allocation |
| `set_operations_benchmark.py` | Complete conventional and native permission comparison/reconciliation operations | Collection size and overlap between desired and effective sets |
| `returning_benchmark.py` | Separate retrieval statements versus DML `RETURNING` | INSERT/DELETE operation and batch size |
| `application_comparison.py` | Complete conventional and native `show_permissions()` and `reconcile()` operations | End-to-end operation latency, cursor calls, and fetched rows |
| `set_operation_strategies.py` | Python sets, grouped `UNION ALL`, and explicit `EXCEPT`/`INTERSECT` strategies | Query strategy, collection size, and overlap |
| `uuid_version_benchmark.py` | Database-generated UUIDv4 versus UUIDv7 | Insertion latency and adjacent identifier ordering |
| `concurrent_application_benchmark.py` | Complete application operations under concurrent workers | Worker count and independent/shared principal scenarios |
| `query_plan_diagnostics.py` | MariaDB execution plans for the active comparison and reconciliation query shapes | Access paths, materialization, grouping, and set-operation nodes; this is not timed |

### 9.2 Repeated trials and reported statistics

The timed benchmarks use warmup iterations before collecting measured observations. Warmups reduce the influence of first-use effects, such as initial connection and query execution behaviour, on the reported measurements.

Where the two implementations are compared, execution order is alternated or measurements are paired. Alternating order helps reduce systematic bias from always running one implementation first. Paired improvements are calculated from corresponding trials. They are therefore not necessarily equal to the percentage obtained by dividing the two independently reported median values.

The reports include medians and, depending on the benchmark, means, standard deviations, interquartile ranges, or latency percentiles. The median describes the centre of the observed measurements and is less sensitive to an unusually slow trial than the mean. The standard deviation and IQR help show how variable the measurements were. These statistics matter because the benchmark runs on a development machine where background activity and database scheduling can affect individual observations.

A reported percentage improvement should be read as a result from the specific paired experiment, not as a guaranteed speedup. Small differences should be interpreted cautiously, especially when the distributions overlap or the measured operation includes substantial fixed connection overhead.

### 9.3 Timing boundaries and what is excluded

The benchmarks deliberately document different timing boundaries. A number from one benchmark should not be compared directly with a number from another unless the measured work is equivalent.

**Application comparison**

`application_comparison.py` uses 25 measured rounds and 5 warmups. It measures complete `show_permissions()` and `reconcile()` operations. The timed interval includes connection setup, SQL execution, fetching, Python-side processing, and commit. Data preparation, state restoration, and correctness checks are outside the timed interval.

The benchmark also counts Python cursor API calls and rows fetched. A cursor call is an `execute()` or `executemany()` call made by the application. It is not necessarily one network round trip: a driver, connection, or server may handle communication differently. The counts are therefore useful for comparing application query structure, not for claiming an exact number of network exchanges.

**Set-operation application benchmark**

`set_operations_benchmark.py` uses 25 measured pairs and 5 warmup pairs. It tests collection sizes of 100, 1,000, and 5,000 permissions under identical, high-overlap, low-overlap, and disjoint input conditions. The order of the conventional and native measurements alternates. Before each reconciliation pair, the relevant database state is reset so that both implementations begin from equivalent data.

The benchmark measures the complete application operation rather than timing only an isolated SQL expression. It records cursor calls and fetched rows alongside latency so that a result can be interpreted in terms of both execution time and application/database interaction.

**Set-operation strategy benchmark**

`set_operation_strategies.py` compares three ways of calculating equivalent set results: two `SELECT` statements plus Python set operations, grouped `UNION ALL`, and explicit `EXCEPT`/`INTERSECT` queries. It uses 25 measured rounds and 5 warmups, with collection sizes of 100, 1,000, 5,000, and 10,000 and multiple overlap patterns.

The benchmark checks that the strategies produce equivalent results before timing them. Its timing includes query execution, fetching, and Python normalization of the returned values. Preparation and correctness checks are excluded. This experiment is intended to compare query shapes on the same database and input, not to compare different application workflows.

**DML `RETURNING` benchmark**

`returning_benchmark.py` uses 25 measured rounds and 5 warmups at batch sizes of 1, 10, 100, and 1,000 rows. Both implementations use matching `CHAR(36)` benchmark table definitions so that UUID storage is not a second variable in the comparison.

The conventional path uses a separate retrieval operation where the application needs the inserted or deleted records. The native path uses `INSERT ... RETURNING` or `DELETE ... RETURNING`. The timed interval includes connection setup, SQL execution, fetching, and commit. Data preparation and correctness verification are excluded.

**UUID storage and generation benchmark**

`uuid_benchmark.py` uses 15 measured rounds and 3 warmups, with 1,000 generated and inserted rows per trial. Connection setup is excluded from the generation/insertion timing; the measured work includes row generation/insertion and the documented cleanup/commit work. Lookup and join timings use their own documented query boundaries, with connection setup excluded and fetched results included.

The separate storage experiment uses 50,000 parent rows and 150,000 child rows. It reports estimated InnoDB page allocation for the relevant tables and indexes. This is an allocation estimate for the experiment's schema and data, not a direct measurement of the total database file size.

**UUIDv4 versus UUIDv7 benchmark**

`uuid_version_benchmark.py` uses 15 measured rounds and 3 warmups, inserting 10,000 rows per trial. Both tables use the same MariaDB UUID type, InnoDB, and primary-key structure; the UUID version is the variable under comparison. The timed interval includes multi-row INSERT execution and commit. Connection setup, table cleanup, and validation are excluded.

The ordering statistic measures the percentage of adjacent inserted UUIDs that are increasing. It is an indicator of generation-order locality, not a direct measurement of page splits, index fragmentation, or total database performance.

**Concurrent application benchmark**

`concurrent_application_benchmark.py` measures a complete application operation consisting of setting desired permissions, reconciling effective permissions, and showing permissions. It runs with 1, 2, 4, 8, and 16 workers under two scenarios:

- **Independent principals:** each worker operates on its own principal.
- **Shared principal:** all workers operate on the same principal.

Each configuration uses 3 measured rounds and 5 operations per worker per round. Warmup, setup, and cleanup are outside the timed interval. The benchmark records throughput, median latency, p95 latency, application errors, correctness, backend parity, and transient shared-principal mismatches. It produces both readable output and machine-readable JSON.

The shared-principal scenario intentionally uses separate application operations rather than wrapping the entire set-desired/reconcile/show sequence in one transaction. A different worker can update the principal between those operations. Intermediate observations can therefore differ from the state a worker previously requested. The benchmark records those mismatches separately and verifies final convergence after the workers finish.

### 9.4 Interpreting cursor calls and fetched rows

The application and set-operation benchmarks report cursor calls and fetched rows because latency alone does not explain how the implementations differ.

For example, the native implementation may use fewer cursor calls because a DML statement returns the affected rows directly. It may also fetch fewer rows because MariaDB performs part of the comparison before returning the result. Those are meaningful architectural differences.

However, cursor-call counts are not network-round-trip counts, and fewer fetched rows do not prove that the database performed less total work. A grouped query can require materialization, grouping, or sorting. A conventional implementation can be faster when its input collections are already small and inexpensive to fetch. The execution plan and the workload both matter.

The benchmark results are therefore presented with their timing boundaries, data sizes, overlap patterns, and query counts. This makes it possible to distinguish a reduction in application-side work from an actual reduction in elapsed time.

### 9.5 Running the benchmarks

Run the timed benchmarks sequentially, not concurrently, because simultaneous runs compete for the same MariaDB service and can distort one another's timings.

```bash
python -m benchmarks.uuid_benchmark
python -m benchmarks.set_operations_benchmark
python -m benchmarks.returning_benchmark
python -m benchmarks.application_comparison
python -m benchmarks.set_operation_strategies
python -m benchmarks.uuid_version_benchmark
python -m benchmarks.concurrent_application_benchmark --json-output results/concurrent_application_benchmark.json
```

Run the read-only plan diagnostic after initializing the native database and creating a principal:

```bash
python -m benchmarks.query_plan_diagnostics alice
```

Run the isolated replication experiment separately:

```bash
python scripts/replication_demo.py
```

All benchmark conclusions are limited to the tested host, MariaDB version, data sizes, schema, and timing boundaries. They are not a general performance ranking of MariaDB against other database systems. Repeating the experiments on other machines, server configurations, and workloads would be necessary before making broader performance claims.



## 10. Recorded benchmark results

The following measurements come from the completed `20261208-clean01` capture at source commit `6bfe4f5ed87812bed99f8cb00941c9795f81b8d3`. The corresponding raw outputs are preserved in `results/20261208-clean01/`.

These are measurements from one Windows development machine running MariaDB 11.8.9. They are evidence about the tested implementation and workloads, not universal performance guarantees. The timing boundaries differ by benchmark and are described in [Benchmark methodology](#9-benchmark-methodology).

### 10.1 Complete application comparison

The application comparison used 25 measured rounds and 5 warmups. Timings include connection setup, SQL execution, fetching, Python processing, and commit. Data preparation, state restoration, and correctness checks are excluded.

| Operation | Backend | Median (ms) | Cursor calls | Rows fetched |
|---|---|---:|---:|---:|
| Show permissions | Conventional | 51.429 | 3 | 6 |
| Show permissions | Native | 54.101 | 2 | 5 |
| Reconcile | Conventional | 55.423 | 8 | 9 |
| Reconcile | Native | 52.991 | 5 | 6 |


The median paired native improvement was **-2.22%** for `show_permissions()` and **+6.34%** for `reconcile()`. A negative improvement means the native implementation was slower in the paired comparison.

The native implementation used fewer cursor calls and fetched fewer rows for both operations. That did not make permission inspection faster in this run. Reconciliation, by contrast, was faster in the paired comparison. This illustrates why query counts and fetched rows should be considered alongside elapsed time rather than treated as substitutes for it.

Cursor calls count Python `execute()` and `executemany()` calls. They are not necessarily network round trips.

*Source: [application comparison log](results/20261208-clean01/application_comparison.txt).*

### 10.2 UUID storage and generation

The UUID generation/insertion benchmark used 15 measured rounds, 3 warmups, and 1,000 rows per trial. Connection setup is excluded from the generation/insertion timing.

| Measurement | Conventional (`CHAR(36)`) | Native (`UUID`) |
|---|---:|---:|
| Median generation/insertion | 55.297 ms | 50.076 ms |
| Mean | 68.979 ms | 49.897 ms |
| Standard deviation | 40.182 ms | 18.747 ms |
| IQR | 38.634 ms | 29.116 ms |

The median paired native improvement was **26.93%**. The paired improvement is calculated from corresponding trials, so it does not have to equal the percentage calculated from the two marginal medians.

Lookup and join timings were close:

| Measurement | Conventional | Native |
|---|---:|---:|
| Parent/child lookup median | 2.599 ms | 2.530 ms |
| Join median | 1.382 ms | 1.343 ms |

The paired native improvement was **2.82%** for lookup. For the join, the paired comparison was **-1.56%**, even though the marginal native median was slightly lower. This is possible because paired improvements use corresponding trial results, whereas the marginal medians summarize each implementation's measurements independently.

The storage experiment used 50,000 parent rows and 150,000 child rows:

| Estimated allocation | Conventional | Native |
|---|---:|---:|
| Parent table and index allocation | 13.12 MB | 9.06 MB |
| Child table and index allocation | 30.12 MB | 21.03 MB |
| Combined allocation | 43.25 MB | 30.09 MB |

The native UUID schema used approximately **30.4% less estimated InnoDB allocation** in this dataset. These values are allocation estimates for the tested tables and indexes, not exact on-disk database file sizes. The result depends on the schema, row counts, indexes, and storage configuration.

*Source: [UUID benchmark log](results/20261208-clean01/uuid_benchmark.txt).*

### 10.3 UUIDv4 versus UUIDv7: insertion latency and ordering

This is a separate experiment from the `CHAR(36)` versus native UUID storage comparison. Both tables use the same MariaDB `UUID` type, InnoDB, primary-key structure, and database-side generation. The UUID version is the variable under comparison.

The benchmark inserts 10,000 rows per trial, with 15 measured rounds and 3 warmups. Execution order alternates between UUIDv4 and UUIDv7. The timed section includes multi-row INSERT execution and commit; connection setup, table cleanup, and validation are excluded.

| Measurement | UUIDv4 | UUIDv7 |
|---|---:|---:|
| Median insertion time | 296.637 ms | 298.649 ms |
| Mean insertion time | 294.876 ms | 299.308 ms |
| Standard deviation | 19.567 ms | 16.073 ms |
| IQR | 24.432 ms | 27.891 ms |
| Adjacent inserted UUIDs in increasing order | 50.14% | 100.00% |

UUIDv7 produced completely increasing adjacent identifiers in this sequential insertion experiment, while UUIDv4 was approximately random with respect to insertion order. Their median insertion times were similar in this workload. The experiment therefore demonstrates the ordering property, but does not establish a meaningful insertion-latency advantage for UUIDv7 on this machine.

The ordering measurement compares each inserted UUID with the UUID from the preceding insertion sequence. It is an indicator of insertion-order locality, not a direct measurement of InnoDB page splits or index fragmentation.

The benchmark source is [`benchmarks/uuid_version_benchmark.py`](benchmarks/uuid_version_benchmark.py), and the complete captured output is [`results/20261208-clean01/uuid_version_benchmark.txt`](results/20261208-clean01/uuid_version_benchmark.txt).

### 10.4 Application-level set operations

The application-level set-operation benchmark used 25 measured pairs and 5 warmup pairs, with alternating implementation order. It tested collection sizes of 100, 1,000, and 5,000 permissions under identical, 90%-overlap, 10%-overlap, and disjoint conditions. Both databases were reset before each reconciliation pair.

The following table reports the 5,000-permission results:

| Overlap | Operation | Conventional median | Native median | Paired advantage |
|---|---|---:|---:|---|
| Identical | Show permissions | 105.334 ms | 97.567 ms | Native 5.5% |
| 90% | Show permissions | 91.021 ms | 109.087 ms | Conventional 22.1% |
| 10% | Show permissions | 97.847 ms | 119.342 ms | Conventional 29.4% |
| Disjoint | Show permissions | 94.770 ms | 118.359 ms | Conventional 25.2% |
| Identical | Reconciliation | 105.254 ms | 135.802 ms | Conventional 23.7% |
| 90% | Reconciliation | 155.013 ms | 147.170 ms | Native 0.1% |
| 10% | Reconciliation | 379.756 ms | 206.147 ms | Native 45.8% |
| Disjoint | Reconciliation | 402.108 ms | 198.529 ms | Native 49.9% |

The results show two different behaviours.

For displaying differences, the conventional Python-set implementation was faster in the 90%-overlap, 10%-overlap, and disjoint cases. The native implementation was faster for the identical-set case. This is consistent with the fact that both implementations ultimately need to produce the comparison result for the application, and Python set operations can be inexpensive when the collections have already been fetched.

For reconciliation, the native implementation showed its clearest advantage when the sets had low overlap or were disjoint. In those cases, performing the difference operations and modifications in MariaDB avoided transferring both complete collections to Python and reconstructing the changes there. For identical sets, the conventional implementation was faster. At 90% overlap, the paired difference was very small.

The conclusion is not that SQL set operations always outperform Python sets. The result depends on whether the operation is only displaying a comparison or actually changing database state, as well as on collection size and overlap.

*Source: [set-operation application benchmark log](results/20261208-clean01/set_operations_benchmark.txt).*

### 10.5 Set-operation strategy comparison

The separate strategy benchmark compares three ways of producing equivalent set-comparison results:

1. Two `SELECT` statements followed by Python set operations.
2. One grouped `UNION ALL` query.
3. Explicit `EXCEPT` and `INTERSECT` queries.

It used 25 measured rounds and 5 warmups, with collection sizes of 100, 1,000, 5,000, and 10,000 and multiple overlap patterns. The timed interval includes query execution, fetching, and Python normalization. Data preparation and correctness checks are excluded.

The following table shows the 5,000-value measurements:

| Input relationship | Python sets | Grouped `UNION ALL` | `EXCEPT`/`INTERSECT` |
|---|---:|---:|---:|
| Identical | 39.823 ms | 52.077 ms | 61.839 ms |
| 90% overlap | 40.705 ms | 67.401 ms | 72.135 ms |
| 10% overlap | 42.811 ms | 84.987 ms | 82.782 ms |
| Disjoint | 43.974 ms | 83.235 ms | 81.083 ms |

Python sets were fastest in all four 5,000-value cases. The grouped SQL and explicit set-operation strategies perform additional database-side query work, including grouping or set-operation processing. When the application can retrieve the collections cheaply, that database work can cost more than comparing the fetched values in Python.

At the smaller 100-value size, grouped `UNION ALL` performed better for identical and high-overlap inputs in the paired comparison. It was close to Python sets for disjoint inputs, while Python sets were slightly faster for low overlap. At the larger tested sizes, Python sets were faster across the measured strategy cases.

This benchmark is useful because it prevents an overly broad conclusion from the application-level reconciliation results. The native reconciliation path can be advantageous for large low-overlap or disjoint changes without implying that every SQL-side comparison strategy is faster than Python set operations.

*Source: [set-operation strategy benchmark log](results/20261208-clean01/set_operation_strategies.txt).*

### 10.6 DML `RETURNING`

The `RETURNING` benchmark used 25 measured rounds and 5 warmups per batch size. Both implementations used matching `CHAR(36)` benchmark table definitions to isolate the retrieval strategy from UUID storage differences. The timed interval includes connection setup, SQL execution, fetching, and commit.

| Operation | Batch | Conventional median | Native median | Median paired native improvement |
|---|---:|---:|---:|---:|
| INSERT | 1 | 58.768 ms | 58.174 ms | +0.82% |
| DELETE | 1 | 51.205 ms | 47.198 ms | +3.82% |
| INSERT | 10 | 49.685 ms | 46.601 ms | +1.58% |
| DELETE | 10 | 49.524 ms | 59.452 ms | -3.96% |
| INSERT | 100 | 52.139 ms | 55.073 ms | +0.17% |
| DELETE | 100 | 49.847 ms | 48.700 ms | +4.73% |
| INSERT | 1,000 | 72.166 ms | 73.859 ms | +8.78% |
| DELETE | 1,000 | 85.882 ms | 69.037 ms | +15.00% |

The timing differences are mixed. The native path was faster in several paired comparisons, while the conventional path was faster for the 10-row DELETE and 1,000-row INSERT cases. The results do not support claiming that `RETURNING` always reduces elapsed time.

Its architectural benefit is that the modifying statement returns the affected rows directly. Where the application needs those values, this avoids a separate retrieval statement and simplifies the code path. The measured latency still depends on batch size, connection overhead, execution, fetching, and commit.

*Source: [DML RETURNING benchmark log](results/20261208-clean01/returning_benchmark.txt).*

### 10.7 Concurrent application benchmark

The concurrent benchmark measures complete application operations: setting a principal's desired permissions, reconciling effective permissions, and reading the resulting permissions. It runs with 1, 2, 4, 8, and 16 workers in two scenarios:

- **Independent principals:** each worker operates on its own principal.
- **Shared principal:** workers concurrently update and reconcile the same principal.

Each configuration uses three measured rounds and five operations per worker per round, after a complete application-operation warmup. Setup and cleanup are outside the timed section. The conventional/native execution order alternates. The JSON output records throughput, latency percentiles, errors, correctness, parity, and transient shared-principal mismatches.

**Independent principals**

| Workers | Backend | Throughput (op/s) | Median (ms) | p95 (ms) |
|---:|---|---:|---:|---:|
| 1 | Conventional | 6.11 | 167.866 | 186.211 |
| 1 | Native | 5.99 | 169.468 | 196.381 |
| 2 | Conventional | 8.28 | 233.708 | 288.413 |
| 2 | Native | 8.27 | 234.828 | 280.013 |
| 4 | Conventional | 9.77 | 396.600 | 481.342 |
| 4 | Native | 9.64 | 407.765 | 496.300 |
| 8 | Conventional | 10.01 | 789.412 | 975.286 |
| 8 | Native | 10.20 | 767.050 | 953.267 |
| 16 | Conventional | 10.30 | 1519.810 | 1877.266 |
| 16 | Native | 10.31 | 1522.287 | 1847.002 |

**Shared principal**

| Workers | Backend | Throughput (op/s) | Median (ms) | p95 (ms) |
|---:|---|---:|---:|---:|
| 1 | Conventional | 6.11 | 162.419 | 187.144 |
| 1 | Native | 6.12 | 164.922 | 192.636 |
| 2 | Conventional | 8.27 | 232.393 | 286.816 |
| 2 | Native | 8.20 | 234.806 | 282.878 |
| 4 | Conventional | 9.64 | 410.245 | 485.817 |
| 4 | Native | 9.66 | 404.419 | 482.213 |
| 8 | Conventional | 9.98 | 781.763 | 969.318 |
| 8 | Native | 10.01 | 779.125 | 970.683 |
| 16 | Conventional | 10.15 | 1540.631 | 1848.248 |
| 16 | Native | 10.14 | 1537.469 | 1807.983 |

All 20 configurations recorded zero application errors, passed their correctness checks, and reported backend parity.

In the shared-principal scenario, the JSON also records transient read mismatches while workers are concurrently changing the same principal:

| Workers | Conventional mismatches | Native mismatches |
|---:|---:|---:|
| 1 | 0 | 0 |
| 2 | 5 | 9 |
| 4 | 10 | 11 |
| 8 | 69 | 42 |
| 16 | 98 | 53 |

These are intermediate observations, not failed final states. Setting desired permissions, reconciling, and reading permissions are separate application operations. Another worker can change the shared principal between those operations, so an individual read can observe a state that is immediately superseded. The benchmark checks final convergence after the workers finish; the recorded overall correctness result passed.

Throughput increased with worker count before levelling off around 10 operations per second on this captured environment. At higher worker counts, operation latency rose substantially. The conventional and native implementations had similar throughput in these tests. The measurements do not establish a general concurrency-performance advantage for either backend.

Sources: [readable benchmark output](results/20261208-clean01/concurrent_application_benchmark.txt) and [machine-readable JSON results](results/20261208-clean01/concurrent_application_benchmark.json).

### 10.8 Overall findings

The captured measurements support several specific conclusions:

- **UUID representation:** native UUID storage reduced estimated InnoDB allocation by approximately 30.4% in the tested parent/child schema. Native generation/insertion also had a lower median in the captured experiment, although the variability of the conventional measurements was higher.
- **UUID version:** UUIDv7 produced increasing adjacent identifiers in the sequential insertion experiment, while UUIDv4 did not. Their median insertion times were similar, so the experiment demonstrates ordering behaviour rather than a clear latency advantage.
- **Permission display:** Python set comparison was faster in most of the tested 5,000-value display scenarios. Grouped SQL comparison did not automatically improve elapsed time.
- **Permission reconciliation:** native reconciliation showed its clearest advantage for low-overlap and disjoint permission sets. It was not faster for every overlap pattern.
- **Set-operation strategies:** the Python-set strategy was fastest in all four 5,000-value strategy cases. The benchmark therefore supports selecting a query strategy based on workload rather than assuming SQL set operations are always faster.
- **DML `RETURNING`:** returning affected rows simplifies retrieval and avoids separate retrieval statements, but measured timing differences varied by operation and batch size.
- **Concurrency:** both implementations passed the recorded correctness and parity checks. Throughput was similar, and latency increased substantially as worker count rose.
- **Measurement interpretation:** fewer cursor calls and fewer fetched rows are useful architectural observations, but they do not by themselves prove lower latency.

Taken together, the results demonstrate practical uses of MariaDB-specific SQL while also showing where conventional application-side processing remains competitive. The project treats those mixed results as part of the evaluation rather than hiding them.



## 11. Query plans and operational interpretation

The project includes a read-only diagnostic that asks MariaDB to explain the query shapes used by the active native implementation. It prints `EXPLAIN FORMAT=JSON` output for the grouped comparison, `INTERSECT`, and `EXCEPT` queries.

Run it after initializing the native database and creating the principal to inspect:

```bash
python -m benchmarks.query_plan_diagnostics alice
```

The diagnostic is separate from the timed benchmarks. It examines the optimizer's selected plan; it does not measure the actual elapsed time of the query or replace the application-level benchmark.

### 11.1 What the captured plans show

The archived diagnostic for the small demonstration principal showed the following features:

- **Principal-scoped access:** the permission-table lookups use the principal identifier to restrict the rows being considered. The permission tables have composite primary keys beginning with `principal_id`, which support lookups scoped to one principal.
- **Grouped comparison materialization:** the grouped comparison query combines the two input streams and groups by permission value. The captured plan showed a materialized derived result and temporary-table/filesort work for grouping and ordering.
- **Set-operation nodes:** the plans for the reconciliation queries exposed MariaDB's `intersect` and `except` result nodes. This makes the database-side set operations visible in the diagnostic output rather than treating them as opaque application-side calculations.

These observations connect the SQL implementation to the relational schema. The composite permission keys support principal-scoped access, while the grouped comparison requires MariaDB to combine and classify values. The set-operation plans expose the corresponding database operators used by the native reconciliation helper.

### 11.2 Why the plan is not a performance result

An execution plan describes how the optimizer intends to execute a statement using the available schema, statistics, and server configuration. It is not itself a measurement of elapsed time.

In particular, the presence of a temporary table, materialized derived result, or filesort does not prove that the query is slower than an alternative. The cost depends on the amount of data processed, the distribution of permission values, the available indexes, memory limits, and the amount of data that would otherwise be transferred to Python.

The captured plan was produced for a small demonstration principal. It should not be assumed to represent the plan or relative cost for the 5,000-permission benchmark cases. Larger collections and different distributions can change optimizer estimates and the selected execution strategy.

The project therefore uses two complementary forms of evidence:

1. **`EXPLAIN FORMAT=JSON`** explains the access paths and intermediate operations selected by MariaDB for the inspected query shapes.
2. **The timed benchmarks** measure the actual application operations under defined data sizes, overlap patterns, and timing boundaries.

Neither replaces the other. The plan helps explain what MariaDB is doing; the benchmark establishes how the complete operation performed in the captured environment.

See [MariaDB EXPLAIN FORMAT=JSON](https://mariadb.com/docs/server/reference/sql-statements/administrative-sql-statements/analyze-and-explain-statements/explain-format-json) and the [captured query-plan diagnostic](results/20261208-clean01/query_plan_diagnostics.txt).

### 11.3 Choosing an approach

The project does not identify one implementation as the correct choice for every deployment. The appropriate strategy depends on where the data resides, which database features are available, and what the application needs to retrieve.

| Situation | Suitable approach | Reason |
|---|---|---|
| One MariaDB deployment where database-side identifier generation is useful | Native `UUID` with `UUID_v4()` or `UUID_v7()` | Uses MariaDB's UUID type and schema-level generation. UUID version selection should also consider ordering and the creation-time information exposed by UUIDv7. |
| Multiple database engines or portable schema migrations | Python-generated UUID with `CHAR(36)` | Keeps identifier generation and representation independent of MariaDB-specific functions and types. |
| Both compared collections are stored in MariaDB and transferring them would be expensive | `EXCEPT`, `INTERSECT`, or grouped `UNION ALL` | Allows MariaDB to perform comparison work before returning the result to the application. The query plan and workload still need to be measured. |
| Small collections have already been fetched by the application | Python set operations | Avoids additional SQL query processing when the values are already available in Python. |
| The application needs values from inserted or deleted rows | DML `RETURNING` | Returns affected values from the modifying statement and can avoid a separate retrieval query. |
| The target server does not support the required `RETURNING` syntax | Conventional INSERT/SELECT or SELECT/DELETE | Preserves compatibility with a more limited SQL feature set. |
| Reconciliation workloads have large low-overlap or disjoint sets | Measure the native reconciliation path against the conventional path | The captured workload showed a native advantage in these cases, but the result should be verified against the target deployment's data and server configuration. |

The purpose of the project is to demonstrate how MariaDB-specific capabilities can change the implementation of a real application operation, and to measure the consequences rather than assuming that a database-native solution is always faster.


## 12. Reproducibility and captured evidence

### Local capture

The Windows PowerShell capture script is `scripts/capture_results.ps1`. It requires a clean Git working tree so the recorded commit identifies the source being measured. Therefore, commit source changes **before** running a capture. It creates a new `results/<run-id>/` directory and refuses to reuse an existing run ID.

```powershell
# From the repository root, in Windows PowerShell
.\scripts\capture_results.ps1
```

The script leaves the `setup_demo.py` confirmation prompt interactive. It records environment details, both SQL tutorial outputs, the complete pytest output, all seven timed benchmark outputs, the concurrent benchmark JSON, query-plan diagnostics, and the isolated UUID replication experiment. It writes `CAPTURE_COMPLETE.txt` only after all capture commands succeed.

The completed local capture records source commit `6bfe4f5ed87812bed99f8cb00941c9795f81b8d3` and reports **80 passed in 12.72 seconds**. Its completion marker records a successful capture. The evidence directory contains both SQL tutorial outputs, all seven timed benchmark logs, query-plan diagnostics, the concurrent benchmark output and JSON, and the isolated UUID replication experiment.

#### Captured benchmark logs

All seven timed benchmark programs have individual logs in the capture directory:

- [UUID storage and generation](results/20261208-clean01/uuid_benchmark.txt)
- [Set-operation application benchmark](results/20261208-clean01/set_operations_benchmark.txt)
- [DML `RETURNING` benchmark](results/20261208-clean01/returning_benchmark.txt)
- [Conventional/native application comparison](results/20261208-clean01/application_comparison.txt)
- [Set-operation strategy comparison](results/20261208-clean01/set_operation_strategies.txt)
- [UUIDv4/UUIDv7 comparison](results/20261208-clean01/uuid_version_benchmark.txt)
- [Concurrent application benchmark](results/20261208-clean01/concurrent_application_benchmark.txt) and [machine-readable JSON](results/20261208-clean01/concurrent_application_benchmark.json)

The capture directory also contains the environment record, both SQL tutorial outputs, the pytest log, query-plan output, replication log, and `CAPTURE_COMPLETE.txt`. The [top-level evidence table](#verified-execution-evidence) links the principal verification artifacts.

The capture script is Windows-specific. The GitHub Actions evidence workflow provides the hosted Linux reproducibility path.

### Hosted CI and evidence

- `.github/workflows/tests.yml` runs on pushes and pull requests. It tests the pushed revision against MariaDB 11.8.9, executes both SQL tutorials, and runs pytest.
- `.github/workflows/evidence.yml` is manually dispatched. It runs the broader test/tutorial/benchmark/replication inventory and uploads an artifact containing the evidence logs and concurrency JSON.

The pull-request/push workflow and the manually dispatched evidence workflow provide hosted verification in addition to the archived Windows capture. Each hosted result is associated with the commit SHA shown in its GitHub Actions run summary; the evidence workflow artifact also includes that SHA in its name.

## 13. Security and limitations

- SQL values use parameterized queries. Dynamic SQL identifiers are validated because SQL parameters cannot substitute identifiers.
- Local credentials belong in `.env`, which must not be committed. The application uses a dedicated account with privileges scoped to the two application schemas.
- Primary keys, unique constraints, and foreign keys prevent duplicate permission rows and orphaned permission/audit records.
- Transactions, principal-row locks, and rollback tests protect consistency during state changes.
- UUIDs identify records; they are not authorization credentials or access-control secrets.
- The application maintains permission state but does not enforce authorization in external applications.
- The audit table is not a tamper-proof compliance system.
- Performance measurements come from a single development environment and should not be generalized without further machines, server configurations, and workload sizes.

## 14. Contribution

Keep conventional and native behaviour equivalent. Preserve parameterized SQL values, dynamic-identifier validation, transaction boundaries, rollback behaviour, principal-row locking, and audit consistency. Run the complete test suite against initialized MariaDB 11.8.9 databases before submitting changes. Execute the affected standalone SQL tutorial when changing SQL syntax.

Do not alter benchmark timing boundaries merely to improve a result. Document methodological changes and keep results from different methods separate. Add numerical claims only when supported by captured output with the source commit and environment recorded.

Never commit `.env`, passwords, access tokens, virtual environments, or generated caches.

**WK Team — solo submission**

**Kent Woiso — sole contributor**

Responsible for project proposal and design, MariaDB schema design, conventional and native Python backends, CLI and setup workflow, SQL feature integration, correctness/failure/concurrency tests, benchmark implementation and analysis, and project documentation.
