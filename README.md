A project for area 1, "SQL that saves you work" for the MariaDB student database projects, 2026-09.

Project brief: [MariaDB Student Database Projects, 2026-09](https://mariadb.org/bachelor_hackathon_2026-09/).

# MariaDB Workbench: Permission Management and Reconciliation

## 1. Project Overview

MariaDB Workbench is a permission-management and reconciliation application implemented in Python and MariaDB. It manages principals, their desired permissions, their currently effective permissions, and an audit history of application operations.

The application supports five main operations:

- Creating and listing principals.
- Assigning desired permissions to principals.
- Comparing desired permissions with effective permissions.
- Reconciling effective permissions to match the desired state.
- Inspecting the audit history of a principal.

The project contains two implementations of the same application:

| Implementation | Approach |
|---|---|
| Conventional | Uses standard SQL and Python application logic to generate identifiers, compare permission collections, and retrieve affected records. |
| MariaDB-native | Uses MariaDB-specific SQL capabilities to move selected operations into the database. |

Both implementations expose the same command-line interface and are expected to produce equivalent application results. They use separate databases so their schemas and data can be tested independently.

The objective is not to make every operation faster by moving it into SQL. Instead, the project examines whether particular MariaDB features can reduce application-side work, simplify database interactions, or improve storage efficiency. It also identifies situations where those benefits do not materialise.

### Selected MariaDB capabilities

The project demonstrates three capability families across four concrete applications:

1. **Native UUID storage and database-side UUID generation**
   - MariaDB `UUID` data type.
   - `UUID_v4()` as a column default.

2. **SQL set operations**
   - `EXCEPT` and `INTERSECT` for permission comparison and reconciliation.
   - An alternative optimized comparison using `UNION ALL` and `GROUP BY`.

3. **DML `RETURNING`**
   - `INSERT ... RETURNING` for newly inserted records.
   - `DELETE ... RETURNING` for removed permission records.

The conventional implementation provides a reference point for each capability. The benchmarks examine both individual feature behaviour and complete application operations.

## Quick start

For a local Docker-based demonstration, clone the repository, install the Python requirements, configure `.env`, and run the existing setup script. The script initializes both backends and runs the same demonstration against each.

```bash
git clone https://github.com/kwoiso1/mariadb-workbench.git
cd mariadb-workbench
python -m venv .venv
```

Activate the environment (`.venv\Scripts\Activate.ps1` in PowerShell, or `source .venv/bin/activate` on Linux/macOS), then run:

```bash
python -m pip install -r requirements.txt
```

Copy `.env.example` to `.env`, replace the placeholder passwords, and run `python scripts/setup_demo.py`. Use `Copy-Item .env.example .env` in PowerShell or `cp .env.example .env` on Linux/macOS. The full setup requirements and the confirmation behaviour for the `alice` demo principal are described in Section 3.

---

## 2. Requirements and Tested Environment

### Requirements

- Python 3.10 or later.
- MariaDB 11.8.9.
- Docker and Docker Compose.
- The Python dependencies listed in `requirements.txt`.

### Tested environment

The following host and runtime details were captured during the 8 December 2026 run.

| Component | Captured configuration |
|---|---|
| Host OS | Windows 11 Home, build 26300, 64-bit |
| Host CPU | AMD Ryzen 7 8845HS, 8 cores / 16 logical processors |
| Host memory | 16 GB |
| Host storage | MTFDKBA1T0QFM-1BD1AABGB, approximately 1.02 TB |
| Python | 3.13.3 |
| pytest | 9.2.0 |
| MariaDB runtime | `11.8.9-MariaDB-ubu2404` |
| Compose image | `mariadb:11.8.9` |
| Docker Desktop | 4.91.0; Docker Engine 29.8.0 |
| Docker Compose | v5.5.1 |
| Docker daemon resources | 16 CPUs; approximately 7.39 GiB memory |
| Database deployment | Docker Compose; host port `3307` mapped to container port `3306` |
| Storage engine | InnoDB (project tables) |
| Python database driver | PyMySQL 1.2.4 |

The Compose service uses a named data volume and the MariaDB image's default server configuration. No custom MariaDB configuration file, server command-line tuning, or container CPU/memory limits are defined in `compose.yaml`. Docker Desktop's resource allocation is separate from MariaDB server tuning.

The captured MariaDB settings included:

| Variable | Captured value |
|---|---|
| `innodb_buffer_pool_size` | `134217728` bytes (128 MiB) |
| `innodb_page_size` | `16384` bytes (16 KiB) |
| `innodb_flush_log_at_trx_commit` | `1` |
| `sync_binlog` | `0` |
| `tx_isolation` | `REPEATABLE-READ` |
| `binlog_format` | `MIXED` |
| `performance_schema` | `OFF` |
| `max_connections` | `151` |
| `character_set_server` | `utf8mb4` |
| `collation_server` | `utf8mb4_uca1400_ai_ci` |
| `sql_mode` | `STRICT_TRANS_TABLES,ERROR_FOR_DIVISION_BY_ZERO,NO_AUTO_CREATE_USER,NO_ENGINE_SUBSTITUTION` |

These are observed settings from the captured container, not custom benchmark tuning. The full environment record is in [`results/20261208-local02/environment.txt`](results/20261208-local02/environment.txt).

The native implementation depends on MariaDB-specific functionality. It is not intended to be a database-independent replacement for the conventional implementation.

---

##  3. Installation and Setup

### 3.1 Clone the repository

```bash
git clone https://github.com/kwoiso1/mariadb-workbench.git
cd mariadb-workbench
```

### 3.2 Create a Python virtual environment

The project requires Python 3.10 or later.

**Windows PowerShell:**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**Linux/macOS:**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3.3 Configure environment variables

Copy `.env.example` to `.env` in the project root.

**Windows PowerShell:**

```powershell
Copy-Item .env.example .env
```

**Linux/macOS:**

```bash
cp .env.example .env
```

Edit `.env` and replace the example passwords with local credentials.

| Variable | Purpose |
|---|---|
| `MARIADB_ROOT_PASSWORD` | Password for the MariaDB root account inside the container |
| `MARIADB_PASSWORD` | Password assigned to the application database user |
| `DB_HOST` | Database host used by Python |
| `DB_PORT` | Published MariaDB port |
| `DB_USER` | Database user used by Python |
| `DB_PASSWORD` | Application connection password |
| `REPLICATION_USER` | User created in the isolated primary/replica demonstration |
| `REPLICATION_PASSWORD` | Password for that replication user; required by `scripts/replication_demo.py` |

**Important:** Set `DB_PASSWORD` and `MARIADB_PASSWORD` to the same value. The application uses `DB_PASSWORD` (falling back to `MARIADB_PASSWORD`), while `tests/test_database.py` reads `MARIADB_PASSWORD` directly.

The `.env` file contains local credentials and must not be committed to version control.

### 3.4 MariaDB service

The Compose configuration starts MariaDB 11.8.9 and publishes its database port as `3307` on the host. It creates the application database user `project`, which the Python application uses instead of root.

The one-command setup in Section 3.5 starts the service automatically. To start it separately for manual CLI work, use `docker compose up -d`.

### 3.5 One-command setup and demonstration

After creating `.env` and installing the Python requirements, run:

```bash
python scripts/setup_demo.py
```

The script performs the local Docker Compose workflow in this order:

1. Starts the pinned `mariadb:11.8.9` service.
2. Waits for MariaDB to accept an administrative connection.
3. Initializes `workbench_conventional` and `workbench_native` from their respective SQL schema files using the root credentials already stored in `.env`.
4. Grants the `project` account privileges limited to those two application databases. It does not grant global privileges or use the root account for application operations.
5. Runs the existing CLI demonstration against both implementations, preserving the conventional/native comparison.

The script does not print passwords. It requires `MARIADB_ROOT_PASSWORD`, `MARIADB_PASSWORD`, and matching `DB_PASSWORD` values in `.env`, with `DB_USER=project`, `DB_HOST=127.0.0.1`, and `DB_PORT=3307`. The separate replication demonstration also requires `REPLICATION_PASSWORD` (and uses `REPLICATION_USER`, defaulting to `replication_demo`). It uses only the project's existing dependencies.

**Important:** The demonstration deletes and recreates the principal named `alice` in each application database. It leaves other principals untouched. The script asks for confirmation before doing this. Use `python scripts/setup_demo.py --yes` only when you have checked that replacing the two demo principals is acceptable.

The script is specific to the included Docker Compose setup. For an externally managed MariaDB server, a DBA must create the two application databases and grant the `project` account the required database-scoped privileges before initialization and demonstration. Do not put an administrator password in a command-line argument or commit it to the repository.

### 3.6 Verify the setup

Check the service:

```bash
docker compose ps
```

Run the complete test suite:

```bash
python -m pytest -v
```

The identifier-validation tests run without MariaDB. `test_database.py` uses the Compose-created `workbench` database; the parity, concurrency, failure-mode, set-semantics, and query-plan tests use the initialized conventional/native databases and the `project` credentials in `.env`.

### 3.7 Stop MariaDB

When finished:

```bash
docker compose down
```

This stops and removes the container while preserving the database volume.

To remove the database volume and its stored data as well:

```bash
docker compose down -v
```

**Warning:** Removing the volume permanently deletes the databases stored in it.


## 4. Data Model and Schema Design

The application uses four main tables.

| Table | Responsibility |
|---|---|
| `principals` | Stores application users and their identifiers. |
| `desired_permissions` | Stores the permissions each principal should have. |
| `effective_permissions` | Stores the permissions currently assigned to each principal. |
| `audit_events` | Records application actions and associated metadata. |

### 4.1 Principals

The `principals` table stores a principal's identifier, username, and creation timestamp.

The two implementations differ in how the identifier is represented and generated.

**Conventional schema**

- `principal_id` uses `CHAR(36)`.
- Python generates the UUID using `uuid.uuid4()`.
- The generated UUID string is supplied in the `INSERT` statement.

**Native schema**

- `principal_id` uses MariaDB's native `UUID` data type.
- The column has a `UUID_v4()` default.
- The database generates the identifier when a principal is inserted without an explicit identifier.

The identifier is referenced by the permission and audit tables. Those foreign-key columns use the corresponding identifier type in each database.

The rest of the table structure and its constraints are kept equivalent between implementations.

### 4.2 Desired and Effective Permissions

The application deliberately separates desired permissions from effective permissions.

- **Desired permissions** represent the permissions a principal should have.
- **Effective permissions** represent the permissions currently assigned to that principal.

Both tables use a composite primary key consisting of `principal_id` and `permission_code`. This prevents the same permission from being stored more than once for a principal.

For example, consider the following state:

| Permission | Desired | Effective |
|---|---|---|
| `documents.read` | Yes | Yes |
| `documents.write` | Yes | No |
| `users.read` | No | Yes |

The comparison produces:

- Missing: `documents.write`
- Obsolete: `users.read`
- Unchanged: `documents.read`

Reconciliation inserts missing permissions and removes obsolete ones. Once reconciliation succeeds, the effective permission set matches the desired permission set.

### 4.3 Audit Events

The `audit_events` table records application actions, including principal creation, permission updates, and reconciliation.

Each event contains an identifier, principal reference, action, metadata, and timestamp. The metadata is serialized as JSON by Python and stored in a `LONGTEXT` column.

The JSON metadata is an application-level representation, not a separate MariaDB feature being evaluated in this project.

### 4.4 Schema Constraints

The schemas use primary keys, unique constraints, foreign keys, and cascading deletion where appropriate.

These constraints enforce important parts of the data model independently of the Python application:

- Usernames must be unique.
- Permission entries cannot be duplicated for the same principal.
- Permission and audit records must reference an existing principal.
- Deleting a principal also removes its associated permission and audit records.

The two schemas intentionally differ in their principal identifier type. This is necessary to compare `CHAR(36)` storage against MariaDB's native `UUID` representation.

---

## 5. Application Architecture

The project separates the command-line interface, database configuration, implementation backends, and reusable feature helpers.

```text
app/
├── cli.py
├── config.py
├── db.py
├── initialize.py
├── conventional.py
├── native.py
└── features/
    ├── __init__.py
    ├── returning.py
    └── set_operations_optimized.py

benchmarks/
├── application_comparison.py
├── concurrent_application_benchmark.py
├── query_plan_diagnostics.py
├── returning_benchmark.py
├── set_operation_strategies.py
├── set_operations_benchmark.py
├── uuid_benchmark.py
└── uuid_version_benchmark.py

sql/
├── conventional/
│   └── 01_schema.sql
├── native/
│   └── 01_schema.sql
├── comparison_tutorial.sql
└── walkthrough.sql

replication/
└── compose.yaml

tests/
├── test_backend_parity.py
├── test_concurrency.py
├── test_concurrent_application_benchmark.py
├── test_database.py
├── test_failure_modes.py
├── test_query_plan_diagnostics.py
├── test_replication_credentials.py
├── test_set_operation_semantics.py
└── test_set_operations_validation.py

scripts/
├── capture_results.ps1
├── replication_demo.py
└── setup_demo.py

.github/
└── workflows/
    ├── evidence.yml
    └── tests.yml

results/
├── 20261208-local01/
└── 20261208-local02/
```

### Architecture at a glance

```mermaid
flowchart TB
    User[User / CLI] --> CLI[app/cli.py]
    CLI --> Config[app/config.py and app/db.py]
    CLI --> Conventional[Conventional backend]
    CLI --> Native[Native backend]
    Conventional --> CDB[(workbench_conventional)]
    Native --> NDB[(workbench_native)]
    Native --> UUID[Native UUID and UUID_v4]
    Native --> Sets[EXCEPT / INTERSECT and grouped comparison]
    Native --> Returning[INSERT / DELETE RETURNING]
    CDB --> MariaDB[(MariaDB 11.8.9 / InnoDB)]
    NDB --> MariaDB
    Tests[pytest suite] --> Conventional
    Tests --> Native
    Benchmarks[Seven timed benchmark programs] --> Conventional
    Benchmarks --> Native
    SQL[Native and side-by-side SQL tutorials] --> MariaDB
    Replication[Two-node UUID replication lab] --> MariaDB
```

The diagram shows the main runtime and verification paths. The two application schemas are separate databases on the same MariaDB service; tests and benchmarks exercise the two backend implementations.

The conventional backend implements operations using standard SQL and Python application logic. The native backend uses MariaDB-specific SQL where it provides a useful alternative.

The CLI selects the backend using the `--implementation` argument. Both backends expose the same application operations, allowing equivalent scenarios to be executed against either database.

### Feature helpers

The `app/features/` directory contains reusable database operations:

- `returning.py` provides `execute_returning()`, which executes a DML statement with `RETURNING` and collects the returned rows.
- `set_operations_optimized.py` is the active native helper. Its `compare_sets()` uses `UNION ALL` and `GROUP BY`; its `reconcile_set()` uses MariaDB set operations and DML `RETURNING`.

**The native backend imports `app.features.set_operations_optimized`.** The current benchmark suite compares the conventional backend with this active native implementation; it does not load a second, archived native helper.

State-changing permission operations use transactions. Both backends lock the relevant `principals` row with `SELECT ... FOR UPDATE` before reading or changing that principal's desired/effective permission state. Desired-permission updates and reconciliation acquire the same lock first, so they serialize for one principal while operations on different principals can proceed independently. Permission changes and their audit records commit or roll back together.

---

## 6. MariaDB Features and Their Application

This section describes the selected MariaDB capabilities, their conventional alternatives, and the work they remove or relocate in the application.

### 6.1 Native UUID Storage and Database-Side Generation

**Purpose**

UUIDs provide identifiers that can be generated without relying on a central sequential identifier. MariaDB supports a native `UUID` data type and the `UUID_v4()` function for generating version 4 UUID values.

**Conventional implementation**

The conventional backend generates an identifier in Python:

```python
principal_id = str(uuid.uuid4())
```

It then inserts the generated string into a `CHAR(36)` column.

The application is therefore responsible for generating the identifier and supplying it to the database.

**MariaDB-native implementation**

The native schema defines the principal identifier as:

```sql
principal_id UUID NOT NULL DEFAULT UUID_v4()
```

The application can insert a principal without supplying an identifier:

```sql
INSERT INTO principals (username)
VALUES (%s)
RETURNING principal_id, username;
```

MariaDB generates the UUID using the column default. The inserted identifier is returned to the application as part of the same operation.

The two supported generation styles can be inspected directly on MariaDB 11.8.9:

```sql
SELECT UUID_v4() AS random_uuid, UUID_v7() AS time_ordered_uuid;
```

The application uses the v4 default; the query illustrates the available alternative without changing the schema or benchmark configuration.

**Practical benefit**

Database-side generation moves identifier generation into the database schema. This removes the need for the native application backend to generate and supply a UUID before inserting a principal.

The native type also provides a different storage representation from a conventional 36-character UUID string. MariaDB's native UUID representation is compact compared with storing the textual 36-character form, which can reduce the space used by the identifier column and by indexes or child-table foreign-key values that repeat it. The benchmark measures the resulting InnoDB allocation for this project's parent and child tables; it does not establish a universal percentage for other schemas.

The application uses UUID version 4. UUID v4 values are generated from random data (with the version and variant bits reserved), so generation does not depend on a central sequence or clock. They are not naturally ordered by creation time. On a large, write-heavy primary-key index, random insertion positions can reduce locality and increase index-page churn.

MariaDB 11.7 and later also provide `UUID_v7()`. UUID v7 places a time component in the higher-order bits, so values are sortable by generation time and may improve insertion locality for indexed keys. That ordering also exposes approximate creation time. UUID v4 is therefore a reasonable choice when avoiding a time component is more important than chronological ordering; UUID v7 is worth evaluating when index locality is a priority. The application retains v4 so the benchmark remains focused on the implemented feature rather than changing the project's identifier policy.

MariaDB documents that statements using `UUID_v4()` are not safe for statement-based replication. Deployments using that replication mode should review their binary-log and replication configuration before adopting database-side UUID generation. UUID values are identifiers, not authentication secrets, and v4 values should not be treated as unpredictable tokens.

The storage benchmark is particularly relevant here: in the tested dataset, the native UUID implementation used approximately 28.4% less estimated InnoDB allocation across the parent and child tables. This is a measurement of the native type against `CHAR(36)` in this schema; it does not measure v4 against v7 insertion locality.

**UUID version experiment**

`benchmarks/uuid_version_benchmark.py` creates equivalent InnoDB tables using the same native `UUID` type and payloads, with `UUID_v4()` and `UUID_v7()` as the respective defaults. It alternates 15 measured insertion trials after 3 warmups. It reports insertion latency and the percentage of adjacent inserted UUIDs that are increasing when read in insertion sequence. That percentage is a locality indicator, not a direct page-split counter. Run it with:

```bash
python -m benchmarks.uuid_version_benchmark
```

**Replication behaviour**

MariaDB documents `UUID_v4()` and `UUID_v7()` statements as unsafe for statement-based replication because the functions are non-deterministic. With `binlog_format=STATEMENT`, the server warns about the unsafe statement; with `MIXED`, MariaDB switches unsafe statements to row-based logging; with `ROW`, row changes are logged directly. This matters when the generated identifier is part of a replicated primary key: the replica must receive the generated value, not independently generate a different one.

The isolated replication lab in `replication/compose.yaml` starts its own MariaDB 11.8.9 primary and replica on ports 3310 and 3311. `scripts/replication_demo.py` captures the statement-format warning in a rolled-back transaction, then inserts UUIDv4 and UUIDv7 rows in `MIXED` mode and verifies that the primary and replica contain the same generated identifiers:

```bash
python scripts/replication_demo.py
```

The lab recreates only its own named volumes. Remove its containers and data with:

```bash
python scripts/replication_demo.py --cleanup
```

**Trade-offs**

The conventional approach is more portable because UUID generation is handled by Python and the database uses a character column. The native approach relies on MariaDB-specific functionality. Applications that need to support multiple database systems may prefer application-generated UUIDs and a portable representation. Integrations, exports, replication topologies, and migration tooling must agree on how native UUID values are represented and converted; a native type does not remove those interoperability requirements.

References: [MariaDB UUID data type](https://mariadb.com/docs/server/reference/data-types/string-data-types/uuid-data-type), [`UUID_v4()`](https://mariadb.com/docs/server/reference/sql-functions/secondary-functions/miscellaneous-functions/uuid_v4), [`UUID_v7()`](https://mariadb.com/docs/server/reference/sql-functions/secondary-functions/miscellaneous-functions/uuid_v7), [unsafe statements for statement-based replication](https://mariadb.com/docs/server/ha-and-performance/standard-replication/unsafe-statements-for-statement-based-replication), and [binary-log formats](https://mariadb.com/docs/server/ha-and-performance/standard-replication/replication-and-binary-log-system-variables).

### 6.2 SQL Set Operations for Permission Comparison and Reconciliation

**Purpose**

SQL set operations compare the results of queries.

- `EXCEPT` returns distinct values present in the first result but absent from the second.
- `INTERSECT` returns distinct values present in both results.

MariaDB's set operators use duplicate-eliminating set semantics unless the `ALL` form is requested. Therefore repeated copies of a value do not produce repeated output rows. The optimized comparison has the same effective set semantics: `UNION ALL` initially preserves input rows, while `GROUP BY value` collapses them and `MAX(in_left)` / `MAX(in_right)` records whether each value appeared in either input. In this application, the permission tables' composite primary keys already prevent duplicate permission codes for one principal, but the helper's classification still behaves as a set comparison if its input queries produce duplicates.

For example, this query returns one row, not two, because `INTERSECT` removes duplicates by default:

```sql
SELECT value
FROM (SELECT 'documents.read' AS value UNION ALL SELECT 'documents.read') AS desired
INTERSECT
SELECT value
FROM (SELECT 'documents.read' AS value UNION ALL SELECT 'documents.read') AS effective
ORDER BY value;
```

Use `INTERSECT ALL` or `EXCEPT ALL` only when multiplicity is meaningful; the permission model is a set, so the distinct forms are intentional here. The test suite checks both the set-operator behaviour and the grouped helper's duplicate handling. See MariaDB's [`EXCEPT`](https://mariadb.com/docs/server/reference/sql-statements/data-manipulation/selecting-data/set-operations/except) and [`INTERSECT`](https://mariadb.com/docs/server/reference/sql-statements/data-manipulation/selecting-data/set-operations/intersect) references for the `ALL` and `DISTINCT` forms.

**Conventional implementation**

The conventional backend retrieves the desired and effective permissions separately. Python then converts the results into sets:

```python
desired = set(desired_permissions)
effective = set(effective_permissions)

missing = desired - effective
obsolete = effective - desired
unchanged = desired & effective
```

The application receives both collections and performs the comparison itself.

**Active native implementation**

The active native backend imports `app/features/set_operations_optimized.py`.

Its `compare_sets()` implementation combines the two input queries using `UNION ALL` and classifies membership using `GROUP BY`. Its `reconcile_set()` implementation still uses MariaDB set operations: `INTERSECT` identifies unchanged permissions, while `EXCEPT` identifies missing permissions. DML `RETURNING` retrieves inserted and deleted records.

**How the grouped comparison works**

The native backend uses `app/features/set_operations_optimized.py` for permission comparison. The helper combines the two input queries with `UNION ALL`, then groups by the value and takes the maximum of each membership flag. This means each distinct value is represented once, even if an input query contains duplicates.

The grouped query returns one row per distinct permission value, with two membership flags. The strategy benchmark compares this query shape with Python sets and explicit `EXCEPT`/`INTERSECT` queries using the same generated input data.

**SQL set operations during reconciliation**

The reconciliation workload is distinct from displaying permission differences. It modifies the effective permission table and returns information about the records that were inserted or deleted.

The native reconciliation helper uses SQL set operations to identify unchanged and missing permissions. It also uses DML operations to remove obsolete permissions and insert missing ones. The returned records are used to construct the reconciliation result.

**Comparing the SQL strategies directly**

The application-level benchmark compares the conventional Python backend with the active native backend. A separate `benchmarks/set_operation_strategies.py` isolates three comparison shapes on the same MariaDB session and identical temporary-table data:

1. Two `SELECT` statements, fetching both collections and calculating Python set difference/intersection.
2. One `UNION ALL` plus `GROUP BY` query that classifies membership.
3. Three set-operation queries: `EXCEPT` for missing values, reverse `EXCEPT` for obsolete values, and `INTERSECT` for unchanged values.

It runs 25 measured rounds after 5 warmups for sizes 100, 1,000, 5,000, and 10,000, across identical, 90%, 10%, and disjoint overlap patterns. Data preparation and correctness checks are outside the timed section. The benchmark checks that all three strategies return identical results before timing them. Run it with:

```bash
python -m benchmarks.set_operation_strategies
```

**Practical benefit**

The main architectural benefit is that the database can compare collections that already exist in its tables without requiring the application to retrieve both complete collections for local comparison.

In the application comparison benchmark, the native implementation used fewer cursor execution calls:

| Operation | Conventional | Native |
|---|---:|---:|
| Show permissions | 3 | 2 |
| Reconcile | 8 | 5 |

These are Python cursor API calls, not necessarily individual server executions or network round trips.

**Trade-offs**

SQL set operations are not automatically faster than Python sets. The benchmark results show that Python comparison can be faster, particularly for larger display-comparison workloads.

The grouped query reduces the application to one database result set, while the explicit set-operator approach expresses each classification directly. The strategy benchmark measures these alternatives alongside the conventional Python implementation.

The choice depends on where the data resides, how much data needs to be transferred, the query plan, and the cost of processing the results.

The permission model also makes set semantics appropriate: a permission should appear at most once for a principal. Duplicate values are therefore not meaningful comparison results.

**Inspecting query plans**

The read-only diagnostic prints `EXPLAIN FORMAT=JSON` plans for the active grouped comparison, the `INTERSECT` query, and the `EXCEPT` query. Initialize the native database and create at least one principal first, then run:

```bash
python -m benchmarks.query_plan_diagnostics alice
```

The standalone SQL walkthrough can be run with a local MariaDB client in one command:

```bash
mariadb --host 127.0.0.1 --port 3307 --user project --password workbench_native < sql/walkthrough.sql
```

The client prompts for the `project` account password. The script uses temporary tables only.

Omit `alice` to inspect the first principal by username. Review the table access type, selected key, estimated rows, and any temporary-table or sorting work in the JSON output. These are optimizer estimates, not actual execution timings or proof of a performance advantage. Plans can change with indexes, table statistics, server version, and data distribution; the diagnostic output is archived separately from timed benchmark output and must not be interpreted as a measured execution time. See MariaDB's [`EXPLAIN FORMAT=JSON` reference](https://mariadb.com/docs/server/reference/sql-statements/administrative-sql-statements/analyze-and-explain-statements/explain-format-json).

### 6.3 INSERT ... RETURNING

**Purpose**

`INSERT ... RETURNING` allows MariaDB to return values from rows inserted by an `INSERT` statement.

Without it, an application may need a separate query to retrieve generated identifiers or database-assigned values.

**Conventional implementation**

The conventional backend inserts a principal using a UUID generated in Python. For audit events, it inserts the record and retrieves its generated identifier separately when that value is required.

The insertion and retrieval are separate database operations.

**MariaDB-native implementation**

The native backend uses `INSERT ... RETURNING` when creating principals:

```sql
INSERT INTO principals (username)
VALUES (%s)
RETURNING principal_id, username;
```

It also uses `INSERT ... RETURNING` when writing audit events to retrieve the generated event identifier.

The shared `execute_returning()` helper executes the statement and collects the returned rows:

```python
def execute_returning(cursor, sql, params=()):
    cursor.execute(sql, params)
    return list(cursor.fetchall())
```

**Practical benefit**

The application receives the inserted row directly from the modifying statement. It does not need a separate retrieval query to obtain the returned values.

This is particularly useful when the database generates identifiers or applies defaults that the application needs immediately.

**Trade-offs**

`RETURNING` does not remove the need for transactions or error handling. It is useful when the application needs information about the inserted rows; if no returned values are needed, a normal insert may be sufficient.

The feature also introduces MariaDB-specific SQL into the native backend, so the conventional implementation remains useful where portability matters.

### 6.4 DELETE ... RETURNING

**Purpose**

`DELETE ... RETURNING` allows MariaDB to return values from rows deleted by a `DELETE` statement.

It provides the application with information about deleted records without requiring a separate retrieval query.

**Conventional implementation**

During reconciliation, the conventional backend first retrieves the obsolete effective permission records. It then deletes them and retains the previously retrieved values in Python so that the application can report the changes.

This requires a retrieval operation in addition to the deletion.

**MariaDB-native implementation**

The native reconciliation helper uses `DELETE ... RETURNING` to remove obsolete permissions and retrieve the deleted rows in the same statement.

The returned records are collected using `execute_returning()` and used in the reconciliation result.

**Practical benefit**

The database performs the deletion and returns the affected records as one operation. The application does not need to retrieve the obsolete records in a separate query before deleting them.

The returned rows also correspond directly to the records affected by the deletion statement.

**Trade-offs**

This is useful when the application needs to report or audit which records were removed. If deleted records are not needed, a normal `DELETE` statement may be simpler.

As with `INSERT ... RETURNING`, the feature introduces MariaDB-specific SQL and should be considered alongside portability requirements.

### 6.5 Version boundary: UPDATE ... RETURNING

The application targets MariaDB 11.8.9, and the CI service uses the same release series. MariaDB's 13.0 release announcement lists single-table `UPDATE ... RETURNING` as a new feature. It is therefore outside the server baseline used by this project and is not included in the application or its 11.8 tests. The project does not claim that this syntax works on MariaDB 11.8.9.

Adding it would require a separate MariaDB 13.0 compatibility target and corresponding CI coverage. Raising the minimum server version solely to add another `RETURNING` example would change the project's current deployment requirement, so the existing `INSERT` and `DELETE` coverage is retained. See the [MariaDB 13.0 release announcement](https://mariadb.com/resources/blog/announcing-mariadb-community-server-13-0-ga/).

### 6.6 Standalone SQL tutorials

The repository includes two single-session SQL tutorials. Both use temporary tables and leave the application's persistent tables unchanged.

**Native feature walkthrough** — [`sql/walkthrough.sql`](sql/walkthrough.sql) demonstrates native UUID generation, `EXCEPT`, `INTERSECT`, `INSERT ... RETURNING`, and `DELETE ... RETURNING`:

```bash
mariadb --host 127.0.0.1 --port 3307 --user project --password workbench_native < sql/walkthrough.sql
```

**Side-by-side comparison** — [`sql/comparison_tutorial.sql`](sql/comparison_tutorial.sql) shows the conventional and MariaDB-native query shapes for identifier creation, set comparison, insertion, and deletion. It displays the application-supplied identifier, the conventional fetch-and-compare steps, and the extra retrieval statements avoided by `RETURNING`:

```bash
mariadb --host 127.0.0.1 --port 3307 --user project --password workbench_native < sql/comparison_tutorial.sql
```

The client prompts for the application password. Both tutorials can be run repeatedly; their temporary tables are dropped at the end and are also removed automatically when the connection closes.

## 7. Running the Application

All commands use the same CLI. Replace `native` with `conventional` to run the same operation against the conventional implementation.

### Initialize a database

```powershell
python -m app.cli --implementation native init
```

### Create a principal

```powershell
python -m app.cli --implementation native principal create alice
```

### List principals

```powershell
python -m app.cli --implementation native principal list
```

### Set desired permissions

```powershell
python -m app.cli --implementation native permissions set alice documents.read documents.write users.read
```

### Show permission differences

```powershell
python -m app.cli --implementation native permissions show alice
```

### Reconcile effective permissions

```powershell
python -m app.cli --implementation native reconcile alice
```

### View audit history

```powershell
python -m app.cli --implementation native history alice
```

The same commands can be executed against the conventional implementation:

```powershell
python -m app.cli --implementation conventional permissions show alice
python -m app.cli --implementation conventional reconcile alice
```

The two implementations use separate databases. Initialize and populate the selected database before running operations against it.

### 7.1 Complete CLI Demonstration

The application includes a `demo` command that demonstrates the complete reconciliation workflow.

Run it against the native implementation:

```bash
python -m app.cli --implementation native demo
```

The command resets the demonstration principal `alice` in the selected database and creates the following initial state.

**Desired permissions:**

- `documents.read`
- `documents.write`
- `users.read`

**Currently effective permissions:**

- `documents.read`
- `users.delete`

The reconciliation should produce the following changes:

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

The audit event identifier is generated by the database and will differ between executions.

The same demonstration can be run against the conventional implementation:

```bash
python -m app.cli --implementation conventional demo
```

Both implementations should produce equivalent permission changes, although they use different database operations internally.

**Note:** The CLI demonstration deletes and recreates the principal named `alice` in the selected project database. The setup script runs it against both project databases. Do not use either demonstration against databases containing an `alice` principal whose data you intend to preserve.


## 8. Testing and Correctness

The project includes tests for database operations and behavioural parity between the conventional and native implementations.

The parity suite runs equivalent scenarios against both databases and checks that the implementations produce equivalent application-level results.

The parity test suite covers:

- Principal creation.
- Duplicate principal rejection.
- Permission comparison.
- Permission reconciliation.
- Reconciliation idempotence.
- Empty and overlapping permission sets.
- Duplicate permission input normalization.
- Audit history.
- Missing principal errors.
- Invalid usernames.
- Invalid permissions.
- Transaction rollback after a failed audit operation.
- Principal identifier schema types.

Additional tests validate dynamic SQL identifiers, confirm duplicate-elimination semantics for `EXCEPT` and `INTERSECT`, and exercise real concurrent operations using independent connections and threads. The concurrency suite covers simultaneous reconciliations, a desired-permission update racing with reconciliation, idempotence and audit consistency, rollback after an injected failure, and independence between locks on different principals.

The query-plan test runs all three diagnostic statements against MariaDB in CI and checks that each returns a plan. The failure-mode suite installs a temporary InnoDB trigger that rejects one permission during reconciliation. It verifies that the preceding deletion/insertion work is rolled back, the previously effective permission set remains intact, and no reconciliation audit event is committed. The desired-permission update is a separate, earlier transaction and remains committed; this leaves a visible desired/effective difference that can be reconciled after the database-side failure is corrected. The experiment runs against both backends. The database feature tests also check that the native default produces a UUID v4 value, that `UUID_v7()` returns a version-7 value, and that schema constraints reject invalid data.

The suite contains 80 tests: the 73 tests represented in the 8 December archived run plus seven tests covering replication credential loading and concurrent benchmark correctness, cleanup, and validation.

Run the parity suite independently with:

```bash
python -m pytest -v tests/test_backend_parity.py
```

Run the complete test suite after initializing both application databases:

```bash
python -m pytest -v
```

The identifier-validation tests do not require MariaDB. The database, parity, set-semantics, failure-mode, query-plan, and concurrency tests require the configured MariaDB databases. The failure-mode tests create and drop a temporary trigger in each application database; the `project` account therefore needs the database-scoped trigger privilege granted by the included setup script and CI workflow.

### Continuous integration

`.github/workflows/tests.yml` runs on pushes and pull requests. It starts MariaDB 11.8.9, installs Python 3.13 and the project requirements, initializes both application databases, grants the `project` account access to those schemas, executes both SQL tutorials (`sql/walkthrough.sql` and `sql/comparison_tutorial.sql`), and runs the complete test suite with `python -m pytest -v`.

Push and pull-request runs are associated with the exact commit shown in the GitHub Actions run summary. The workflow uses `actions/checkout@v5` and `actions/setup-python@v6` and the same pinned MariaDB image as the local Compose setup.

#### Archived test and benchmark evidence

The manually dispatched `.github/workflows/evidence.yml` workflow checks out the selected commit and produces an inspectable artifact named `mariadb-workbench-evidence-<commit-sha>`. It records the commit SHA, runner/OS details, CPU and memory information, Python and package versions, MariaDB version and selected server variables; executes both SQL tutorials and the full test suite; runs the query-plan diagnostic, all seven timed benchmark programs, and the two-node UUID replication lab; then uploads the logs and the concurrency benchmark JSON report as a GitHub Actions artifact.


### Captured local verification — 8 December 2026

A complete local capture was performed on the Windows development machine. The completion marker is [`results/20261208-local02/CAPTURE_COMPLETE.txt`](results/20261208-local02/CAPTURE_COMPLETE.txt).

```text
Python 3.13.3
pytest 9.2.0
MariaDB 11.8.9-MariaDB-ubu2404

collected 73 items
73 passed in 12.39s
```

The run included backend-parity, concurrency, database-feature, failure-mode, query-plan, set-operation-semantics, and identifier-validation tests. The standalone SQL walkthrough completed and its output is archived in `results/20261208-local02/sql_walkthrough.txt`. Four timed benchmark programs (`uuid_benchmark`, `set_operations_benchmark`, `returning_benchmark`, and `application_comparison`) and the query-plan diagnostic have separate logs in the same directory.

This archived capture predates the expanded capture inventory. It contains the files listed above; it does not contain a side-by-side tutorial log, the later two benchmark logs, or the concurrent application benchmark. The current capture procedure records both SQL tutorials, the six feature-specific timed benchmarks, and the concurrent application benchmark in a new run directory.

Correctness checks are also performed in the benchmarks. Benchmark data is prepared outside the timed sections, and the implementations' results are checked for parity so that a faster result is not accepted at the expense of incorrect behaviour.

### Reproducing from a clean checkout

Follow these steps to reproduce the project from a fresh checkout:

```bash
git clone https://github.com/kwoiso1/mariadb-workbench.git
cd mariadb-workbench
python -m venv .venv
```

Activate the environment (`.venv\Scripts\Activate.ps1` in Windows PowerShell, or `source .venv/bin/activate` on Linux/macOS), then run:

```bash
python -m pip install -r requirements.txt
```

Copy `.env.example` to `.env` (`Copy-Item .env.example .env` in PowerShell, or `cp .env.example .env` on Linux/macOS), replace both example passwords with local values, and ensure `DB_PASSWORD` matches `MARIADB_PASSWORD`. Then run:

```bash
python scripts/setup_demo.py
python -m pytest -v
```

The setup script starts the included Compose service, initializes both schemas, applies database-scoped privileges, and demonstrates both backends. The test command runs the local test suite against the initialized databases. A successful reproduction on a different machine still depends on Docker being available and the local environment meeting the documented requirements.

---

## 9. Benchmark Methodology

The project includes six feature-specific timed benchmark programs plus one concurrent application benchmark (seven timed programs in total), one read-only query-plan diagnostic, and an isolated two-node replication experiment:

| Benchmark | Main question |
|---|---|
| `uuid_benchmark.py` | How do native UUID storage and database-side generation compare with character UUID storage and Python generation? |
| `returning_benchmark.py` | What is the effect of retrieving inserted and deleted records using `RETURNING`? |
| `application_comparison.py` | How do the complete conventional and native application operations compare? |
| `set_operations_benchmark.py` | How do the complete conventional and native application operations behave across dataset sizes and overlap patterns? |
| `set_operation_strategies.py` | How do Python sets, one grouped `UNION ALL` query, and separate `EXCEPT`/`INTERSECT` queries compare on identical input data? |
| `uuid_version_benchmark.py` | How do database-generated UUIDv4 and UUIDv7 values compare for insert latency and insertion-order locality? |
| `concurrent_application_benchmark.py` | How do complete conventional and native application operations behave with 1, 2, 4, 8, and 16 concurrent workers? |
| `query_plan_diagnostics.py` | What access paths and estimated intermediate operations does MariaDB report for the active native comparison queries? |

### 9.1 Measurement Approach

Where applicable, the benchmarks use warmup rounds followed by repeated measured rounds. Implementations are executed in alternating order to reduce systematic ordering effects.

Results include medians and additional distribution statistics such as means, standard deviations, and interquartile ranges. Paired improvement values are calculated from corresponding conventional and native measurements.

The benchmarks distinguish between data preparation and timed operations. Preparation, state restoration, and correctness verification are excluded where appropriate.

### 9.2 What the Timings Include

The timing boundaries differ by benchmark:

- **UUID generation and insertion:** connection setup is excluded; deletion, insertion, and commits are included.
- **UUID lookup and joins:** connection setup is excluded; query execution and fetching are included.
- **RETURNING:** connection setup, SQL execution, fetching, and commit are included. Data preparation and correctness verification are excluded.
- **Application comparison:** connection setup, SQL execution, fetching, Python processing, and commit are included. State restoration and correctness verification are excluded.
- **Set operations:** connection setup, query execution, fetching, Python processing, and commit are included. Dataset preparation and state restoration are excluded.

The concurrent application benchmark measures a complete application operation consisting of `set_desired_permissions`, `reconcile`, and `show_permissions`. It tests two scenarios: one principal per worker, and one shared principal for all workers. In the shared-principal scenario, each worker repeatedly applies its own permission set, creating competing updates to the same locked principal. Each scenario runs at 1, 2, 4, 8, and 16 workers, with a warmup operation per worker and three measured rounds of five operations per worker by default. Conventional/native execution order alternates between cases. Principal creation, warmup, final convergence checks, and deletion are outside timed intervals. Throughput is calculated from total completed operations divided by the summed measured-round duration; latency statistics are calculated from individual operation durations. The benchmark reports errors, counts transient desired/effective mismatches observed during shared-principal contention, and verifies that final desired and effective permissions converge in both databases. It writes JSON as well as readable console output and removes its benchmark principals in a `finally` cleanup path.

The benchmarks run in a single development environment. They are intended as controlled comparisons of these implementations, not as a general performance evaluation of MariaDB.

### 9.3 Capturing a reproducibility record

On Windows PowerShell, from the repository root, run:

```powershell
.\scripts\capture_results.ps1
```

Run the capture after committing and pushing the source changes. The script requires a clean working tree, records the source commit and host/database environment, and creates a new `results/<run-id>/` directory. Its setup step remains interactive and asks before recreating the `alice` demonstration principal in both application databases. It then records both SQL tutorial outputs, the complete pytest output, all seven timed benchmark outputs (six feature-specific benchmarks plus the concurrent application benchmark), the concurrency benchmark JSON report, the query-plan diagnostic, and the two-node UUID replication experiment. The setup prompt and its output remain visible in the terminal.

Use a unique run ID for each capture. The script refuses to reuse an existing run directory and writes `CAPTURE_COMPLETE.txt` only after every command succeeds. New local capture directories are ignored by Git; the checked-in historical runs remain part of the repository. This keeps generated measurements separate from the source commit whose SHA is recorded in the capture. Do not combine output files from different runs.

### 9.4 Reproducing the benchmark runs

After configuring `.env`, starting MariaDB, and initializing both application databases, run each benchmark separately from the repository root:

```bash
python -m benchmarks.uuid_benchmark
python -m benchmarks.set_operations_benchmark
python -m benchmarks.returning_benchmark
python -m benchmarks.application_comparison
python -m benchmarks.set_operation_strategies
python -m benchmarks.uuid_version_benchmark
python -m benchmarks.concurrent_application_benchmark --json-output results/concurrent_application_benchmark.json
python -m benchmarks.query_plan_diagnostics alice
python scripts/replication_demo.py
```

The first six commands run the feature-specific timed benchmarks; the seventh runs the concurrent application benchmark. The query-plan command is a read-only diagnostic. The replication command starts an isolated two-node MariaDB lab on ports 3310 and 3311; it does not use the application database volume. Each benchmark prepares and cleans up its own data. Run the timed programs sequentially rather than concurrently because simultaneous runs compete for the same MariaDB server and can affect timings.

The current set-operation benchmark compares the conventional backend with the active native backend, which imports `set_operations_optimized.py`. It does not execute the earlier native helper. The results in this README are from the captured active implementation; older helper measurements are not mixed into the current-run tables.

The standalone SQL walkthrough can be run in one command:

```bash
mariadb --host 127.0.0.1 --port 3307 --user project --password workbench_native < sql/walkthrough.sql
```

The client prompts for the `project` account password. The walkthrough uses temporary tables only and does not modify the application's persistent tables. The side-by-side tutorial uses the same invocation pattern with `sql/comparison_tutorial.sql`.

#### Recorded query-plan diagnostic

The following command was run against the `alice` demonstration principal on MariaDB `11.8.9-MariaDB-ubu2404`:

```bash
python -m benchmarks.query_plan_diagnostics alice
```

The diagnostic printed JSON plans for the active grouped comparison, `INTERSECT`, and `EXCEPT`. In the captured run:

- The grouped `UNION ALL` comparison accessed both `desired_permissions` and `effective_permissions` through `ref` lookups on their `PRIMARY` keys using `principal_id`. MariaDB estimated three rows from each table (six combined rows), then showed a materialized derived result, a temporary table, and filesort operations for grouping and ordering.
- The `INTERSECT` plan showed an `<intersect1,2>` result. Both input branches used `ref` access through the `PRIMARY` key on `principal_id`, with three rows estimated from each branch.
- The `EXCEPT` plan showed an `<except1,2>` result and the same primary-key lookup pattern for the two input branches.

These are optimizer estimates for the small `alice` demonstration dataset, not measured execution statistics. The diagnostic does not time the queries and does not establish that one query shape is faster. The chosen plan and estimates may change with table size, data distribution, indexes, MariaDB version, and server settings.

---

## 10. Benchmark Results

The following measurements come from the single captured run `20261208-local02` on 8 December 2026. The archived raw output for the measurements shown here is stored under [`results/20261208-local02/`](results/20261208-local02/). The capture inventory is documented in this README; each run directory contains the outputs generated by that capture version.

A positive paired native improvement means the native implementation was faster; a negative value means the conventional implementation was faster. Paired improvement is calculated from corresponding trials and summarized separately from the two implementations' marginal medians. Therefore, it will not necessarily equal the percentage obtained by dividing the displayed medians.

### 10.1 Application-Level Comparison

The application benchmark executes the actual `show_permissions()` and `reconcile()` functions in both backends. It used 25 measured rounds and 5 warmup rounds. Timings include application connection setup, SQL execution, fetching, Python processing, and commit.

| Operation | Implementation | Median (ms) | Mean (ms) | Std. dev. (ms) | IQR (ms) | Cursor calls | Rows fetched |
|---|---|---:|---:|---:|---:|---:|---:|
| Show permissions | Conventional | 51.199 | 53.344 | 9.960 | 11.776 | 3 | 6 |
| Show permissions | Native | 52.231 | 56.670 | 17.348 | 10.716 | 2 | 5 |
| Reconcile | Conventional | 62.483 | 65.414 | 9.941 | 16.817 | 8 | 9 |
| Reconcile | Native | 57.935 | 62.127 | 13.326 | 10.640 | 5 | 6 |

The median paired native improvement was **-3.68%** for `show_permissions()` and **+7.60%** for `reconcile()`. The native backend used fewer SQL cursor calls and fetched fewer rows in both operations, but this did not make permission inspection faster in this run. Cursor calls count Python `execute`/`executemany` calls, not network round trips.

### 10.2 UUID Benchmark

The UUID benchmark used 15 measured rounds and 3 warmup rounds. Generation and insertion used 1,000 rows per trial.

**Generation and insertion**

| Measurement | Conventional | Native |
|---|---:|---:|
| Median | 51.405 ms | 41.224 ms |
| Mean | 65.416 ms | 48.901 ms |
| Standard deviation | 37.716 ms | 17.864 ms |
| IQR | 20.122 ms | 34.436 ms |

The median paired native improvement was **18.85%**. The standard deviations show that these measurements varied, so the timing difference should not be treated as a guaranteed speedup.

**Lookup and join**

| Operation | Conventional median | Native median | Median paired native improvement |
|---|---:|---:|---:|
| Parent and child lookup | 2.389 ms | 2.428 ms | -1.06% |
| Parent-child join | 1.300 ms | 1.293 ms | +1.60% |

Lookup and join timings were effectively close in this run; neither result establishes a reliable performance advantage.

**Estimated InnoDB allocation**

The storage comparison used 50,000 parent records and 150,000 child records. These values are estimated InnoDB page allocations, not exact on-disk file sizes.

| Table group | Conventional | Native | Native reduction |
|---|---:|---:|---:|
| Parent table and indexes | 13.11 MB | 9.91 MB | 24.4% |
| Child table and indexes | 30.12 MB | 21.03 MB | 30.2% |
| **Combined** | **43.23 MB** | **30.94 MB** | **28.4%** |

The strongest UUID result was the lower estimated storage allocation in this dataset. It demonstrates a difference for the tested schema and row counts, not a universal reduction for every UUID workload.

### 10.3 Set-Operations Benchmark

The set-operations benchmark used 25 measured pairs and 5 warmup pairs, with alternating execution order. It tested 100, 1,000, and 5,000 permissions under identical, 90%-overlap, 10%-overlap, and disjoint scenarios. Dataset preparation and state restoration were excluded from the timed sections.

The table below shows the 5,000-value results. Times are marginal medians; the paired advantage column reports the benchmark's median paired improvement.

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

The result depends on the operation. For displaying differences, conventional Python set comparison had the advantage in all four 5,000-value scenarios. For reconciliation, the native implementation had a large advantage when overlap was low or absent, while the conventional implementation was faster for identical sets and marginally ahead for 90% overlap.

The complete log contains results for all 12 size/overlap combinations, including means, standard deviations, IQR, minimum/maximum values, paired-improvement variation, cursor calls, and rows fetched. These results do not support the claim that SQL set comparison is always faster; they show that database-side reconciliation is particularly useful for the tested low-overlap workloads.

### 10.4 RETURNING Benchmark

The RETURNING benchmark used 25 measured rounds and 5 warmup rounds for each batch size. Timings include connection setup, SQL execution, fetching, and commit. Data preparation and correctness verification are excluded. Both implementations use identical benchmark table definitions, including `CHAR(36)` identifiers, to isolate the effect of `RETURNING` from UUID storage differences.

| Operation | Batch size | Conventional median | Native median | Median paired native improvement |
|---|---:|---:|---:|---:|
| INSERT | 1 | 49.329 ms | 58.546 ms | -0.01% |
| INSERT | 10 | 51.495 ms | 49.225 ms | +1.57% |
| INSERT | 100 | 58.999 ms | 55.666 ms | +5.58% |
| INSERT | 1,000 | 77.661 ms | 72.313 ms | +1.43% |
| DELETE | 1 | 48.531 ms | 51.422 ms | -1.28% |
| DELETE | 10 | 60.015 ms | 53.389 ms | +6.86% |
| DELETE | 100 | 50.393 ms | 52.276 ms | -0.59% |
| DELETE | 1,000 | 86.554 ms | 73.673 ms | +13.22% |

The paired improvements are mixed at smaller batch sizes. At 1,000 rows, `DELETE ... RETURNING` showed the clearest paired improvement in this run; the INSERT result was positive but modest. The feature's architectural benefit is that affected rows are returned by the modifying statement rather than retrieved in a separate application operation. The timings do not establish that `RETURNING` is faster for every batch size.

---

## 11. Overall Findings

The captured results show that MariaDB-native functionality can reduce application-side work, but the performance effect depends on the operation and workload.

### UUID

The native UUID implementation moves identifier generation into MariaDB and uses the native UUID column type. The tested dataset used **28.4% less estimated InnoDB allocation** with native UUIDs. Generation and insertion also favoured the native implementation by paired median, while lookup and join performance were effectively tied.

### Set operations

SQL set operations are particularly useful during reconciliation because the database can identify and modify permission differences without transferring both complete collections to Python. In the 5,000-value test, native reconciliation was substantially faster for low-overlap and disjoint sets. Conventional processing was faster for identical sets and for displaying differences in all four 5,000-value scenarios.

### RETURNING

`INSERT ... RETURNING` and `DELETE ... RETURNING` retrieve affected records as part of the modifying statement. The paired timing results were mixed at smaller batch sizes. The clearest measured benefit was for 1,000-row deletion; the 1,000-row insertion improvement was modest.

### Main conclusion

The measured performance depends on the workload. The project demonstrates three distinct benefits:

1. **Moving responsibility into the database:** native UUID generation and storage.
2. **Moving data comparison and reconciliation into SQL:** `EXCEPT`, `INTERSECT`, and the active grouped comparison query.
3. **Reducing separate retrieval operations:** DML `RETURNING`.

The most useful implementation depends on where the data resides, the amount of data being processed, the overlap between compared collections, and whether the application needs affected records returned.

## 12. Operational Guidance and Security Model

### 12.1 Reading the benchmark results

The 8 December measurements were captured on the Windows 11 host and MariaDB 11.8.9 configuration recorded in `results/20261208-local02/environment.txt`. The four timed benchmark programs in that historical capture report medians and distribution statistics; paired improvements are calculated from corresponding trials, separately from marginal medians. The measurements include application, driver, fetching, and Python work according to the timing boundaries described in Section 9.

The set-operation results should be read by operation and overlap pattern. Python sets are effective for displaying differences when both collections are already fetched. Database-side reconciliation avoids transferring both collections to Python and is particularly useful for low-overlap and disjoint cases. The strategy benchmark isolates Python sets, grouped `UNION ALL`, and `EXCEPT`/`INTERSECT` on the same MariaDB session so their query shapes can be compared directly.

UUID storage allocation is an InnoDB page-allocation estimate for the tested schema, not a universal storage ratio. The UUID version benchmark separately measures v4/v7 insertion timing and insertion-order locality. The replication lab examines binary-log safety and the value applied to a replica; it is a correctness experiment rather than a throughput benchmark.

### 12.2 Choosing a feature

| Situation | Suitable approach | Reason |
|---|---|---|
| One MariaDB deployment, identifiers generated in the database | Native `UUID` with `UUID_v4()` or `UUID_v7()` | Compact native storage and a schema-level generation default; choose v4 or v7 according to ordering and privacy requirements. |
| Multiple database engines or portable schema migrations | Application-generated UUID in `CHAR(36)` | Keeps generation and representation independent of MariaDB-specific types and functions. |
| Compare two collections already stored in MariaDB | `EXCEPT` and `INTERSECT`, or grouped `UNION ALL` | Keeps comparison close to the data; measure the query shape for the actual collection sizes and overlap. |
| Collections are small and already fetched by the application | Python set operations | Simple and effective when transfer has already happened and application-side processing is not a bottleneck. |
| The application needs the rows changed by an INSERT or DELETE | `INSERT ... RETURNING` or `DELETE ... RETURNING` | Returns affected rows as part of the modifying statement instead of a separate retrieval query. |
| The application must support a server version without the selected `RETURNING` form | Conventional INSERT/SELECT or SELECT/DELETE workflow | Preserves compatibility with the older server's SQL surface. |

UUIDv4/v7 generation functions are non-deterministic and are not suitable for statement-based replication. Use a replication format that logs unsafe changes as row events (`MIXED` or `ROW`) and verify the generated identifier on the replica. The included replication lab demonstrates the statement warning and the replicated value.

### 12.3 Security considerations

The application stores and reconciles permission state. It does not, by itself, enforce authorization decisions in external applications or services.

- **SQL injection:** Values are passed through parameterized queries. Dynamic table and column identifiers are validated because SQL parameters cannot substitute identifiers.
- **Database credentials:** Local credentials remain in `.env`, which is excluded from version control. The application uses a dedicated database account with privileges scoped to the two application schemas.
- **Data integrity:** Primary keys, unique constraints, and foreign keys prevent duplicate permission rows and orphaned permission/audit records.
- **Transactions and concurrency:** Desired-permission updates and reconciliation lock the principal row before changing permission state. Permission changes and their audit records commit or roll back together.
- **Audit model:** `audit_events` is an application-level audit log. It is not a tamper-proof compliance record against database users with sufficient privileges.
- **UUID model:** UUIDs identify records; they do not prove authorization and must not be used as access-control secrets.

## 13. Team and Contributions

### Contribution and development conventions

Keep conventional and native application behaviour equivalent. Preserve parameterized SQL values, validate dynamic SQL identifiers, and maintain transaction boundaries, rollback behaviour, principal-row locking, and audit consistency. Run the complete test suite against the initialized MariaDB 11.8.9 databases before submitting changes. For SQL syntax changes, execute the affected standalone tutorial. Do not change benchmark timing boundaries merely to improve a result; document methodological changes and keep measurements from different methods separate. Add benchmark measurements to this README only when they come from captured output with the source commit, host, Python version, MariaDB version, and relevant server variables recorded. Pull requests should describe the behaviour changed, MariaDB feature involved, tests run, and compatibility impact. Never commit `.env`, passwords, access tokens, virtual environments, or generated caches.

**WK Team — solo submission**

**Kent Woiso — sole contributor**

Responsible for the project proposal and design; MariaDB schema design; conventional and native Python backends; CLI and setup workflow; SQL feature integration; correctness, failure-mode and concurrency tests; benchmark implementation and analysis; and project documentation. No additional team members contributed to the submitted implementation.
