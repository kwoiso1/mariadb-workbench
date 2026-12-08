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

The capture script requires a clean Git working tree and records the committed source revision before running. Accordingly, `20261208-clean01` is a completed clean-checkout verification of commit `6bfe4f5ed87812bed99f8cb00941c9795f81b8d3`; its 80-test result and experiment logs are direct evidence for that revision.

### Captured terminal output

```text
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

The application uses four main tables:

| Table | Responsibility |
|---|---|
| `principals` | Principal identifier, username, and creation timestamp. |
| `desired_permissions` | Permission codes requested for a principal. |
| `effective_permissions` | Permission codes currently assigned to a principal. |
| `audit_events` | Application action, principal reference, metadata, and timestamp. |

The conventional schema stores principal identifiers as `CHAR(36)` and receives UUID strings generated by Python's `uuid.uuid4()`. The native schema uses MariaDB's `UUID` type with `UUID_v4()` as the column default. Related foreign-key columns use the corresponding identifier type in each database.

Desired and effective permissions are deliberately separate. A composite primary key on `(principal_id, permission_code)` prevents duplicate permission rows for a principal. Reconciliation inserts missing permissions and deletes obsolete ones. Once it succeeds, the effective set equals the desired set.

State-changing operations use transactions. Both backends lock the relevant principal row with `SELECT ... FOR UPDATE` before reading or changing that principal's permission state. Desired-permission updates and reconciliation acquire the same lock, serializing changes to one principal while allowing operations on different principals to proceed independently. Permission changes and their associated audit records commit or roll back together.

The audit table is an application-level history, not a tamper-proof compliance ledger against database users with sufficient privileges. The application stores permission state; it does not itself enforce authorization decisions in external services.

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

### 5.1 Native UUID storage and database-side generation

The conventional schema uses `CHAR(36)` and Python-generated UUID strings:

```python
principal_id = str(uuid.uuid4())
```

The native schema uses MariaDB's native UUID type and a database default:

```sql
principal_id UUID NOT NULL DEFAULT UUID_v4()
```

The native application can therefore insert a principal without generating and passing the identifier itself:

```sql
INSERT INTO principals (username)
VALUES (%s)
RETURNING principal_id, username;
```

MariaDB also provides `UUID_v7()` on the project's server baseline. The project keeps UUIDv4 as the application default and separately measures v4/v7 insertion latency and insertion-order locality. UUIDv7's time component makes values sortable by generation time, but also exposes approximate creation time. UUIDv4 avoids that ordering information but is random and not naturally time-ordered.

**Captured SQL output — conventional versus MariaDB-native UUIDs**

The following is actual output from the captured walkthrough on MariaDB 11.8.9.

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


In the captured storage experiment, native UUID storage used approximately **28.4% less estimated InnoDB allocation** across the tested parent and child tables than `CHAR(36)`. This is a result for the project's schema and row counts, not a universal storage ratio. The v4/v7 experiment is separate: its insertion-order percentage is a locality indicator, not a page-split counter.

MariaDB documents UUID generation functions as unsafe for statement-based replication because they are non-deterministic. The captured replication experiment records the warning under statement-based logging and then checks primary/replica equality using `MIXED` logging:

| Experiment | Statement-based logging | MIXED logging |
|---|---|---|
| UUIDv4 generated on primary | MariaDB emitted unsafe-statement warning 1592. | Primary and replica contained the same generated UUIDv4 value. |
| UUIDv7 generated on primary | MariaDB emitted unsafe-statement warning 1592. | Primary and replica contained the same generated UUIDv7 value. |
| Replication threads | — | I/O and SQL threads reported running. |

The captured log is [`uuid_replication_demo.txt`](results/20261208-clean01/uuid_replication_demo.txt). This demonstrates why statement-based logging is unsafe for non-deterministic UUID generation and records successful value replication with the tested `MIXED` configuration. It is an isolated correctness experiment, not a replication performance benchmark.

Run it with:

```bash
python scripts/replication_demo.py
```

It uses its own primary/replica containers and volumes, separate from the application Compose service. Clean up that isolated lab with:

```bash
python scripts/replication_demo.py --cleanup
```

**Trade-off:** native UUID storage and database-side generation reduce application responsibility and storage in the measured schema, but they couple the native backend to MariaDB. Application-generated UUIDs with a character representation remain more portable across database engines.

References: [UUID data type](https://mariadb.com/docs/server/reference/data-types/string-data-types/uuid-data-type), [`UUID_v4()`](https://mariadb.com/docs/server/reference/sql-functions/secondary-functions/miscellaneous-functions/uuid_v4), [`UUID_v7()`](https://mariadb.com/docs/server/reference/sql-functions/secondary-functions/miscellaneous-functions/uuid_v7), [unsafe statements for statement-based replication](https://mariadb.com/docs/server/ha-and-performance/standard-replication/unsafe-statements-for-statement-based-replication).

### 5.2 `EXCEPT`, `INTERSECT`, and grouped comparison

For desired set \(D\) and effective set \(E\):

- Missing permissions are \(D \ EXCEPT \ E\).
- Obsolete permissions are \(E \ EXCEPT \ D\).
- Unchanged permissions are \(D \ INTERSECT \ E\).

MariaDB's `EXCEPT` and `INTERSECT` use distinct set semantics by default. That matches the permission model: a permission either belongs to a principal's set or it does not. The composite primary key also prevents duplicate permission rows for a principal.

The conventional backend retrieves both collections and compares them in Python:

```python
desired = set(desired_permissions)
effective = set(effective_permissions)

missing = desired - effective
obsolete = effective - desired
unchanged = desired & effective
```

**Captured SQL output — permission set comparison**

The walkthrough compares the conventional application-side approach with MariaDB-native set operations.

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


The active native helper uses `UNION ALL` plus `GROUP BY` to classify membership for the display comparison. During reconciliation it uses `INTERSECT` and `EXCEPT` to identify unchanged and missing values, then applies DML and returns the changed rows.

These approaches are not interchangeable performance wins. Python sets can be faster when both small collections have already been fetched. SQL-side comparison is useful when the data is already in MariaDB and retrieving both complete collections would add transfer and application work.

The strategy benchmark compares three equivalent strategies on identical data: two SELECTs plus Python sets; one grouped `UNION ALL`; and separate `EXCEPT`/`INTERSECT` queries. It checks result equality before timing.

References: [MariaDB `EXCEPT`](https://mariadb.com/docs/server/reference/sql-statements/data-manipulation/selecting-data/set-operations/except), [MariaDB `INTERSECT`](https://mariadb.com/docs/server/reference/sql-statements/data-manipulation/selecting-data/set-operations/intersect).

### 5.3 DML `RETURNING`

`INSERT ... RETURNING` returns values from inserted rows. The native backend uses it when creating principals and audit events, so the application receives generated identifiers from the insert statement instead of issuing a separate retrieval query.

`DELETE ... RETURNING` returns values from deleted rows. During native reconciliation, obsolete permissions can be deleted and returned in one statement. The conventional backend first retrieves obsolete rows and then deletes them, retaining the retrieved values in Python.


**Captured SQL output — INSERT and DELETE RETURNING**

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


A shared helper in `app/features/returning.py` executes the DML statement and fetches its returned rows. The benchmark uses equivalent table definitions with `CHAR(36)` identifiers to isolate the effect of `RETURNING` from UUID storage differences.

The project targets MariaDB 11.8.9. It does not claim support for `UPDATE ... RETURNING` on that baseline; single-table `UPDATE ... RETURNING` is documented as a MariaDB 13.0 addition. The project therefore tests `INSERT` and `DELETE RETURNING`, not a newer syntax unsupported by its target server.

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

The project contains **seven timed benchmark programs**, one read-only query-plan diagnostic, and one isolated replication correctness experiment.

| Program | Question |
|---|---|
| `uuid_benchmark.py` | How do native UUID storage and database-side generation compare with `CHAR(36)` and Python generation? |
| `set_operations_benchmark.py` | How do the conventional and native application operations behave across collection sizes and overlap patterns? |
| `returning_benchmark.py` | What changes when inserted/deleted rows are returned by the DML statement? |
| `application_comparison.py` | How do complete conventional and native application operations compare? |
| `set_operation_strategies.py` | How do Python sets, grouped `UNION ALL`, and explicit `EXCEPT`/`INTERSECT` compare on identical input? |
| `uuid_version_benchmark.py` | How do UUIDv4 and UUIDv7 compare for insertion latency and insertion-order locality? |
| `concurrent_application_benchmark.py` | How do complete application operations behave with 1, 2, 4, 8, and 16 concurrent workers? |
| `query_plan_diagnostics.py` | What access paths and estimated intermediate operations does MariaDB report? This is not timed. |

Where applicable, benchmarks use warmups, repeated measured rounds, and alternating implementation order. They report medians and distribution statistics; paired improvements are calculated from corresponding trials and are not necessarily equal to percentages calculated from marginal medians. Data preparation, state restoration, and correctness checks are excluded from timed sections where appropriate.

Timing boundaries differ by benchmark. Application-level timings include connection setup, SQL execution, fetching, Python processing, and commit. UUID generation/insertion and lookup/join benchmarks use their documented query/insertion boundaries; the `RETURNING` benchmark includes connection setup, execution, fetching, and commit. The concurrent benchmark measures complete operations consisting of setting desired permissions, reconciling, and showing permissions. It tests independent-principal and shared-principal contention scenarios, checks errors and final convergence, emits JSON and readable output, and cleans up its benchmark principals.

Run the timed benchmarks sequentially, not concurrently, because simultaneous runs compete for the same MariaDB service:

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

All benchmark conclusions are limited to the tested host, MariaDB version, data sizes, schema, and timing boundaries. They are not a general performance ranking of MariaDB against other database systems.

## 10. Recorded benchmark results

The tables below report the project's recorded benchmark measurements from the Windows development environment described above. They are workload-specific observations, not a general performance ranking of MariaDB against other database systems. The test-verification result is reported separately in the authoritative execution evidence section.

### Application comparison

The benchmark used 25 measured rounds and 5 warmups. Timings include connection setup, SQL execution, fetching, Python processing, and commit.

| Operation | Backend | Median (ms) | Mean (ms) | Std. dev. (ms) | IQR (ms) | Cursor calls | Rows fetched |
|---|---|---:|---:|---:|---:|---:|---:|
| Show permissions | Conventional | 51.199 | 53.344 | 9.960 | 11.776 | 3 | 6 |
| Show permissions | Native | 52.231 | 56.670 | 17.348 | 10.716 | 2 | 5 |
| Reconcile | Conventional | 62.483 | 65.414 | 9.941 | 16.817 | 8 | 9 |
| Reconcile | Native | 57.935 | 62.127 | 13.326 | 10.640 | 5 | 6 |

The median paired native improvement was -3.68% for `show_permissions()` and +7.60% for `reconcile()`. The native backend used fewer cursor calls and fetched fewer rows, but permission inspection was not faster in this run. Cursor calls are Python `execute`/`executemany` calls, not necessarily network round trips.

### UUID storage and generation

The generation/insertion benchmark used 15 measured rounds, 3 warmups, and 1,000 rows per trial.

| Measurement | Conventional | Native |
|---|---:|---:|
| Median | 51.405 ms | 41.224 ms |
| Mean | 65.416 ms | 48.901 ms |
| Standard deviation | 37.716 ms | 17.864 ms |
| IQR | 20.122 ms | 34.436 ms |

The median paired native improvement was 18.85%. Lookup and join timings were close: parent/child lookup medians were 2.389 ms conventional and 2.428 ms native; join medians were 1.300 ms and 1.293 ms respectively.

The storage experiment used 50,000 parent rows and 150,000 child rows. Estimated InnoDB page allocation was 43.23 MB for the conventional tables/indexes and 30.94 MB for native UUID tables/indexes, a 28.4% reduction in this dataset. These are allocation estimates, not exact on-disk file sizes.

### UUIDv4 versus UUIDv7: insertion latency and ordering

This is a separate experiment from the `CHAR(36)` versus native UUID storage
comparison. Both tables use the same MariaDB `UUID` type, InnoDB, primary-key
structure, and database-side generation. The UUID version is the variable
under comparison.

The benchmark inserts 10,000 rows per trial, with 15 measured rounds and
3 warmups. Execution order alternates between UUIDv4 and UUIDv7. The timed
section includes multi-row INSERT execution and commit; connection setup,
table cleanup, and validation are excluded.

| Measurement | UUIDv4 | UUIDv7 |
|---|---:|---:|
| Median insertion time | 296.637 ms | 298.649 ms |
| Mean insertion time | 294.876 ms | 299.308 ms |
| Standard deviation | 19.567 ms | 16.073 ms |
| IQR | 24.432 ms | 27.891 ms |
| Adjacent inserted UUIDs in increasing order | 50.14% | 100.00% |

UUIDv7 produced completely increasing adjacent identifiers in this
sequential insertion experiment, while UUIDv4 was approximately random
with respect to insertion order. Their median insertion times were
similar in this workload.

The ordering measurement compares each inserted UUID with the UUID from
the preceding insertion sequence. It is an indicator of insertion-order
locality, not a direct measurement of InnoDB page splits or index
fragmentation.

The benchmark source is
[`benchmarks/uuid_version_benchmark.py`](benchmarks/uuid_version_benchmark.py),
and the complete captured output is
[`results/20261208-clean01/uuid_version_benchmark.txt`](results/20261208-clean01/uuid_version_benchmark.txt).

### Set operations

The benchmark used 25 measured pairs and 5 warmup pairs, with alternating order. At 5,000 permissions:

| Overlap | Operation | Conventional median | Native median | Paired advantage |
|---|---|---:|---:|---|
| Identical | Show permissions | 91.884 ms | 93.957 ms | Conventional 4.6% |
| 90% | Show permissions | 95.335 ms | 108.504 ms | Conventional 14.6% |
| 10% | Show permissions | 94.483 ms | 124.411 ms | Conventional 29.6% |
| Disjoint | Show permissions | 101.028 ms | 125.011 ms | Conventional 20.7% |
| Identical | Reconciliation | 113.881 ms | 139.500 ms | Conventional 22.5% |
| 90% | Reconciliation | 158.265 ms | 158.092 ms | Conventional 2.1% |
| 10% | Reconciliation | 372.882 ms | 204.156 ms | Native 45.9% |
| Disjoint | Reconciliation | 399.411 ms | 206.481 ms | Native 48.3% |

Python comparison was faster for displaying differences in all four 5,000-value scenarios. Native reconciliation was substantially faster for low-overlap and disjoint sets, while conventional reconciliation was faster for identical sets and marginally faster for 90% overlap. This is why the README does not claim that SQL set operations are always faster.

### DML `RETURNING`

The benchmark used 25 measured rounds and 5 warmups per batch size. Both implementations used matching `CHAR(36)` benchmark table definitions to isolate `RETURNING` from UUID storage.

| Operation | Batch | Conventional median | Native median | Median paired native improvement |
|---|---:|---:|---:|---:|
| INSERT | 1 | 49.329 ms | 58.546 ms | -0.01% |
| INSERT | 10 | 51.495 ms | 49.225 ms | +1.57% |
| INSERT | 100 | 58.999 ms | 55.666 ms | +5.58% |
| INSERT | 1,000 | 77.661 ms | 72.313 ms | +1.43% |
| DELETE | 1 | 48.531 ms | 51.422 ms | -1.28% |
| DELETE | 10 | 60.015 ms | 53.389 ms | +6.86% |
| DELETE | 100 | 50.393 ms | 52.276 ms | -0.59% |
| DELETE | 1,000 | 86.554 ms | 73.673 ms | +13.22% |

The timing differences are mixed at smaller batch sizes. The architectural benefit is that the modifying statement returns the affected rows, avoiding a separate retrieval operation when the application needs those values.

### Concurrent application benchmark

The concurrent benchmark measures complete application operations: setting a principal's desired permissions, reconciling the effective permissions, and reading the resulting permissions. It runs with 1, 2, 4, 8, and 16 workers in two scenarios:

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

The results show throughput increasing with worker count before levelling off around 10 operations per second on this captured environment. At higher worker counts, operation latency rises substantially. The conventional and native implementations have similar throughput in these tests; the measurements do not establish a general concurrency-performance advantage for either backend.

Sources: [readable benchmark output](results/20261208-clean01/concurrent_application_benchmark.txt) and [machine-readable JSON results](results/20261208-clean01/concurrent_application_benchmark.json).

### Overall findings

- Native UUIDs reduced estimated InnoDB allocation by 28.4% in the tested schema.
- Set operations and grouped SQL can reduce application-side comparison and transfer work, but Python sets were faster for the tested display-comparison workloads.
- Native reconciliation showed its clearest timing advantage for low-overlap and disjoint permission sets.
- `RETURNING` simplifies retrieval of affected rows; its timing benefit varied by operation and batch size.
- Fewer SQL calls or fewer fetched rows are useful architectural observations, but do not by themselves prove lower latency.

## 11. Query plans and operational interpretation

The read-only query-plan diagnostic prints `EXPLAIN FORMAT=JSON` plans for the active grouped comparison, `INTERSECT`, and `EXCEPT` queries. Run it with:

```bash
python -m benchmarks.query_plan_diagnostics alice
```

The archived plan for the small demo principal showed primary-key lookups on `principal_id` for the two permission tables. The grouped comparison also materialized a derived result and used temporary-table/filesort work for grouping and ordering. The set-operation plans exposed their respective `intersect` and `except` result nodes.

These are optimizer estimates for the demo dataset, not measured execution statistics. A plan does not establish that one strategy is faster. Access paths and estimates can change with row count, data distribution, indexes, MariaDB version, and server settings. See [MariaDB EXPLAIN FORMAT=JSON](https://mariadb.com/docs/server/reference/sql-statements/administrative-sql-statements/analyze-and-explain-statements/explain-format-json).

### Choosing an approach

| Situation | Suitable approach | Reason |
|---|---|---|
| One MariaDB deployment and database-side identifier generation is useful | Native `UUID` with `UUID_v4()` or `UUID_v7()` | Compact native representation and schema-level generation; choose version based on ordering and information exposure. |
| Multiple database engines or portable schema migrations | Python-generated UUID with `CHAR(36)` | Keeps generation and representation independent of MariaDB-specific features. |
| Both compared collections already reside in MariaDB | `EXCEPT` / `INTERSECT` or grouped `UNION ALL` | Can avoid transferring both collections to Python; measure the query shape. |
| Small collections are already fetched by the application | Python set operations | Simple and effective when transfer has already happened. |
| The application needs inserted/deleted rows | DML `RETURNING` | Returns affected values in the modifying statement. |
| The target server lacks the required `RETURNING` form | Conventional INSERT/SELECT or SELECT/DELETE | Preserves compatibility with the older SQL surface. |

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
