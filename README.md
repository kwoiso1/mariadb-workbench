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

The script does not print passwords. It requires `MARIADB_ROOT_PASSWORD`, `MARIADB_PASSWORD`, and matching `DB_PASSWORD` values in `.env`, with `DB_USER=project`, `DB_HOST=127.0.0.1`, and `DB_PORT=3307`. It uses only the project's existing dependencies.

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
├── query_plan_diagnostics.py
├── returning_benchmark.py
├── set_operations_benchmark.py
└── uuid_benchmark.py

sql/
├── conventional/
│   └── 01_schema.sql
├── native/
│   └── 01_schema.sql
└── walkthrough.sql

tests/
├── test_backend_parity.py
├── test_concurrency.py
├── test_database.py
├── test_failure_modes.py
├── test_query_plan_diagnostics.py
├── test_set_operation_semantics.py
└── test_set_operations_validation.py

scripts/
├── capture_results.ps1
└── setup_demo.py

.github/
└── workflows/
    ├── evidence.yml
    └── tests.yml

CONTRIBUTING.md
results/
└── README.md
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
    Benchmarks[Four timed benchmark programs] --> Conventional
    Benchmarks --> Native
    SQL[sql/walkthrough.sql] --> MariaDB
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

The storage benchmark is particularly relevant here: in the tested dataset, the native UUID implementation used approximately 30% less estimated InnoDB allocation across the parent and child tables. This is a measurement of the native type against `CHAR(36)` in this schema; it does not measure v4 against v7 insertion locality.

**Trade-offs**

The conventional approach is more portable because UUID generation is handled by Python and the database uses a character column. The native approach relies on MariaDB-specific functionality. Applications that need to support multiple database systems may prefer application-generated UUIDs and a portable representation. Integrations, exports, replication topologies, and migration tooling must agree on how native UUID values are represented and converted; a native type does not remove those interoperability requirements.

References: [MariaDB UUID data type](https://mariadb.com/docs/server/reference/data-types/string-data-types/uuid-data-type), [`UUID_v4()`](https://mariadb.com/docs/server/reference/sql-functions/secondary-functions/miscellaneous-functions/uuid_v4), and [`UUID_v7()`](https://mariadb.com/docs/server/reference/sql-functions/secondary-functions/miscellaneous-functions/uuid_v7).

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

This approach can reduce intermediate/result rows compared with the earlier query shape. In a historical 5,000-value identical-set comparison, the grouped implementation returned 5,001 rows, compared with 15,001 from the earlier helper. The earlier helper is no longer included in this checkout, so this is a historical observation rather than a currently reproducible benchmark comparison.

An earlier revision used a different native comparison helper. That helper is no longer included in this checkout and is not executed by the current benchmark suite. Historical measurements from that earlier implementation are labelled separately below and are not directly reproducible from the current source tree.

**SQL set operations during reconciliation**

The reconciliation workload is distinct from displaying permission differences. It modifies the effective permission table and returns information about the records that were inserted or deleted.

The native reconciliation helper uses SQL set operations to identify unchanged and missing permissions. It also uses DML operations to remove obsolete permissions and insert missing ones. The returned records are used to construct the reconciliation result.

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

Historical measurements from an earlier native comparison implementation showed avoidable overhead. The current checkout retains the grouped comparison as the active native implementation; its present trade-offs are compared with the conventional backend in the current benchmark results.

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

### 6.6 Standalone SQL tutorial

The repository includes [`sql/walkthrough.sql`](sql/walkthrough.sql), a single-session walkthrough of the selected MariaDB features. After starting the Compose service and configuring `.env`, run it from the repository root:

```bash
mariadb --host 127.0.0.1 --port 3307 --user project --password workbench_native < sql/walkthrough.sql
```

The client prompts for the application password. The script:

1. Creates a temporary principal table using MariaDB's native `UUID` type and `UUID_v4()` default, then inserts a row with `INSERT ... RETURNING`.
2. Creates temporary desired/effective permission tables and demonstrates `EXCEPT` and `INTERSECT`, including duplicate input rows to make distinct set semantics visible.
3. Demonstrates `INSERT ... RETURNING` and `DELETE ... RETURNING` on a temporary auto-increment table.
4. Displays the resulting rows and a final zero-row count, then explicitly drops every temporary table.

Expected permission results are `documents.write` and `users.read` for missing permissions, `users.delete` for obsolete permissions, and `documents.read` once for unchanged permissions. The UUID and auto-increment values are generated by MariaDB and therefore vary between runs.

The script uses only temporary tables. It does not modify the application's persistent tables or require either application schema to be reinitialized. If the client disconnects before the final cleanup statements, MariaDB removes the session's temporary tables automatically. The normal CI workflow executes this script against MariaDB 11.8.9 as a smoke test.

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

Use the pytest summary from the current checkout for the authoritative test count.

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

`.github/workflows/tests.yml` runs on pushes and pull requests. It starts MariaDB 11.8.9, installs Python 3.13 and the project requirements, initializes both application databases, grants the `project` account access to those schemas, executes `sql/walkthrough.sql`, and runs the complete test suite with `python -m pytest -v`.

**Recorded successful run:** GitHub Actions run [Database tests #2](https://github.com/kwoiso1/mariadb-workbench/actions/runs/46160188935) completed successfully on `main` on 28 November 2026. It tested commit [`bc8c965f6f9d35dbe0c233ef96130adeabc82a40`](https://github.com/kwoiso1/mariadb-workbench/commit/bc8c965f6f9d35dbe0c233ef96130adeabc82a40); the job took 34 seconds and the full run took 38 seconds. The run had one non-blocking Node.js 20 deprecation warning for the then-configured `actions/checkout@v4` and `actions/setup-python@v5` actions.

The workflow in this checkout updates those actions to Node.js 24-compatible major versions. That updated workflow, and the final documentation/setup-script changes in this checkout, have not yet been run by GitHub Actions. The earlier successful run must not be interpreted as CI verification of this later revision.

#### Archived test and benchmark evidence

The manually dispatched `.github/workflows/evidence.yml` workflow is intended to produce a single inspectable artifact for the exact commit on which it is run. It records the commit SHA, runner/OS details, CPU and memory information, Python and package versions, MariaDB version and selected server variables; it then runs the full test suite, the SQL tutorial, the query-plan diagnostic, and the four timed benchmark programs sequentially. The resulting logs are uploaded as a GitHub Actions artifact.

This workflow is a reproduction mechanism, not evidence that a run has already succeeded. It has not yet been executed for this revision. After the changes are pushed, dispatch it from the Actions tab on the final `main` commit and retain the successful run's artifact link here. Until that run exists, the earlier CI run and the local test output below remain separate evidence.


### Captured local verification — 8 December 2026

A complete local capture was performed on the Windows development machine. The completion marker is [`results/20261208-local02/CAPTURE_COMPLETE.txt`](results/20261208-local02/CAPTURE_COMPLETE.txt).

```text
Python 3.13.3
pytest 9.2.0
MariaDB 11.8.9-MariaDB-ubu2404

collected 73 items
73 passed in 12.39s
```

The run included backend-parity, concurrency, database-feature, failure-mode, query-plan, set-operation-semantics, and identifier-validation tests. The standalone SQL walkthrough also completed and its output is archived in `results/20261208-local02/sql_walkthrough.txt`. The four timed benchmark programs and query-plan diagnostic have separate complete logs in the same directory.

**Reproducibility qualification:** the capture recorded `HEAD` as `f92ca1532b9cd5c5e4c6f48993ff9b526f90f3e9`, but `git status --short` was not clean. The modified and untracked paths are listed in `environment.txt`. Therefore, these results describe the captured working-tree snapshot, not that commit in isolation and not a clean-commit verification. The archived source files represent the working-tree version used for this capture. A clean final-commit capture should be made after the remaining changes are committed.

The setup script was run interactively and its exit code was checked by the capture script. Its full console transcript was not archived in this run. The completion marker was written only after setup, the SQL walkthrough, tests, benchmarks, and query-plan diagnostic returned successfully.

This local run is separate from the historical GitHub Actions run described above. It does not establish that the current workflows passed on the final revision or that the project reproduces on a second machine.

Correctness checks are also performed in the benchmarks. Benchmark data is prepared outside the timed sections, and the implementations' results are checked for parity so that a faster result is not accepted at the expense of incorrect behaviour.

### Reproducing from a clean checkout

The following is the documented reproduction procedure; it is not a claim that a clean checkout was executed during this final documentation pass.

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

The project uses four timed benchmark programs and one read-only query-plan diagnostic:

| Benchmark | Main question |
|---|---|
| `uuid_benchmark.py` | How do native UUID storage and database-side generation compare with character UUID storage and Python generation? |
| `returning_benchmark.py` | What is the effect of retrieving inserted and deleted records using `RETURNING`? |
| `application_comparison.py` | How do the complete conventional and native application operations compare? |
| `set_operations_benchmark.py` | How do Python set comparisons and native SQL comparisons behave across different dataset sizes and overlap patterns? |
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

The benchmarks run in a single development environment. They are intended as controlled comparisons of these implementations, not as a general performance evaluation of MariaDB.

### 9.3 Capturing a reproducibility record

On Windows PowerShell, from the repository root, run:

```powershell
.\scripts\capture_results.ps1
```

The setup step runs interactively and asks before recreating the `alice` demonstration principal in both application databases. The script then records the working-tree state, Windows build, CPU, RAM, storage-device details, Python package versions, Docker information, MariaDB `VERSION()`, selected server variables, SQL walkthrough output, complete pytest output, four timed benchmark outputs, and the query-plan diagnostic. Each run is stored in a separate `results/<run-id>/` directory.

Use a new run ID for each attempt. Review `CAPTURE_COMPLETE.txt` and every substantive output log before committing a run. Do not combine output files from different runs. A run with a failed command is not complete evidence. The setup command is interactive; its console transcript may not be present in the result directory, so the completion marker and checked exit status should be considered alongside the other logs.

### 9.4 Reproducing the benchmark runs

After configuring `.env`, starting MariaDB, and initializing both application databases, run each benchmark separately from the repository root:

```bash
python -m benchmarks.uuid_benchmark
python -m benchmarks.set_operations_benchmark
python -m benchmarks.returning_benchmark
python -m benchmarks.application_comparison
python -m benchmarks.query_plan_diagnostics alice
```

The first four commands run the timed benchmarks. The final command is a read-only diagnostic and does not add a timing result. Each benchmark prepares and cleans up its own data. Run them sequentially rather than concurrently because simultaneous runs compete for the same MariaDB server and can affect timings.

The current set-operation benchmark compares the conventional backend with the active native backend, which imports `set_operations_optimized.py`. It does not execute the earlier native helper. The results in this README are from the captured active implementation; older helper measurements are not mixed into the current-run tables.

The standalone SQL walkthrough can be run in one command:

```bash
mariadb --host 127.0.0.1 --port 3307 --user project --password workbench_native < sql/walkthrough.sql
```

The client prompts for the `project` account password. The walkthrough uses temporary tables only and does not modify the application's persistent tables.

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

The following measurements come from the single captured run `20261208-local02` on 8 December 2026. The complete raw output for every benchmark is archived under [`results/20261208-local02/`](results/20261208-local02/).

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

The project does not establish that MariaDB-native operations are universally faster than application-side alternatives. It demonstrates three distinct benefits:

1. **Moving responsibility into the database:** native UUID generation and storage.
2. **Moving data comparison and reconciliation into SQL:** `EXCEPT`, `INTERSECT`, and the active grouped comparison query.
3. **Reducing separate retrieval operations:** DML `RETURNING`.

The most useful implementation depends on where the data resides, the amount of data being processed, the overlap between compared collections, and whether the application needs affected records returned.

## 12. Limitations, Security Considerations, and Future Improvements

### 12.1 Benchmark Limitations

The benchmark results should be interpreted within the limits of the captured environment and methodology.

- All measurements in this result set were performed on one Windows 11 development machine using Docker Desktop and a MariaDB 11.8.9 container. They have not been independently reproduced on a second machine.
- The capture recorded the exact host, Docker resources, MariaDB version, and selected server variables, but it does not represent a separately tuned production configuration.
- The captured working tree was not clean. `environment.txt` records the `HEAD` commit and all modified/untracked paths. The measurements therefore describe the archived working-tree snapshot, not the commit SHA alone. A clean capture should be made after the final changes are committed.
- The setup command was run interactively and its exit code was checked, but its full console transcript was not archived in this run.
- Timing variation was present, particularly in operations involving database connections and larger datasets. The complete logs report medians, means, standard deviations, IQR, and min/max values where applicable.
- The benchmarks include different amounts of connection, driver, fetching, and Python-processing overhead. They do not isolate MariaDB server execution time in every case.
- Cursor execution-call counts are not equivalent to network round trips.
- Paired improvement is calculated from corresponding trials and summarized independently of the marginal medians. It may differ from the percentage calculated directly from the displayed medians.
- UUID storage results are estimates of InnoDB allocation, not exact database file sizes.
- The tested dataset sizes and overlap patterns do not represent every possible permission workload.

A production deployment could produce different results depending on its hardware, database configuration, indexes, connection management, data distribution, and workload.

### 12.2 Security Considerations

The project manages permission records, but it is important to distinguish permission management from authorization enforcement.

The application stores and reconciles permission state. It does not, by itself, enforce authorization decisions in external applications or services.

The main security considerations are:

- **SQL injection:** Values should be passed through parameterized queries. Dynamic table and column identifiers require validation because SQL parameters cannot safely substitute identifiers. Identifiers should also be restricted to the intended set of tables and columns.
- **Database credentials:** Local credentials should remain outside version control. The application should use a dedicated database account with only the privileges it needs rather than relying on the root account.
- **Data integrity:** Primary keys, unique constraints, and foreign keys help prevent inconsistent permission and audit records.
- **Transactions and concurrency:** Desired-permission updates and reconciliation lock the principal row before accessing that principal's permission state. They use the same lock order (principal first, then permission/audit rows), and commit permission changes with their audit event. Independent principals use different row locks. Deadlock and lock-timeout retries are not implemented; such failures roll back and are surfaced to the caller.
- **Audit limitations:** `audit_events` is an application-level audit log. It should not be considered tamper-proof or a compliance-grade record because database users with sufficient privileges may still modify or delete it.
- **UUID limitations:** UUIDs provide identifiers, not access control. Knowing or guessing an identifier must never be treated as proof of authorization.

### 12.3 Known Limitations and Possible Improvements

Possible future improvements include:

- Adding automatic retries for transient deadlocks or lock-wait timeouts. The current implementation relies on MariaDB transaction rollback and reports the database error to the caller.
- Evaluating query plans and server-side execution costs for additional dataset sizes.
- Testing a broader range of permission distributions and database configurations.
- Adding more detailed operational logging and deployment guidance.

These are possible extensions rather than requirements for the current implementation. The current project focuses on the selected MariaDB capabilities and their practical effects on application code and database operations.

---

## 13. Team and Contributions

Development and contribution conventions are documented in [`CONTRIBUTING.md`](CONTRIBUTING.md).

**WK Team — solo submission**

**Kent Woiso — sole contributor**

Responsible for the project proposal and design; MariaDB schema design; conventional and native Python backends; CLI and setup workflow; SQL feature integration; correctness, failure-mode and concurrency tests; benchmark implementation and analysis; and project documentation. No additional team members contributed to the submitted implementation.
