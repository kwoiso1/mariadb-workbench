# Captured run results

This directory contains the successful local capture from **8 December 2026**, run ID `20261208-local02`.

The capture completed all commands successfully. `CAPTURE_COMPLETE.txt` was written only after setup, the SQL walkthrough, the complete pytest suite, all four timed benchmarks, and the query-plan diagnostic returned successfully.

## Files

- `environment.txt`: captured commit, working-tree state, Windows/CPU/RAM/storage details, Python packages, Docker resources, MariaDB version, and selected server variables.
- `mariadb_environment_query.txt`: MariaDB version and selected server-variable output.
- `sql_walkthrough.txt`: output from the standalone SQL walkthrough.
- `pytest.txt`: complete pytest output (`73 passed in 12.39s`).
- `uuid_benchmark.txt`, `set_operations_benchmark.txt`, `returning_benchmark.txt`, and `application_comparison.txt`: complete timed benchmark output, including distribution and paired-improvement statistics.
- `query_plan_diagnostics.txt`: read-only optimizer-plan output.
- `CAPTURE_COMPLETE.txt`: capture completion metadata.

The setup script was run interactively and its exit code was checked, but its console transcript was not archived. The `setup_demo.txt` file left by an earlier interrupted attempt was excluded because it was not the output of the successful capture. The two Docker Compose file-copy helper logs were also excluded; they contained PowerShell stderr formatting noise, while the subsequent MariaDB query and SQL walkthrough logs confirm the copied files were executed.

## Reproducibility qualification

`environment.txt` records `HEAD` as `f92ca1532b9cd5c5e4c6f48993ff9b526f90f3e9`, but the working tree was not clean. The modified and untracked paths are recorded there. This evidence describes the archived working-tree snapshot, not the commit SHA alone. A clean capture should be made after the final changes are committed.

The captured text logs have been converted from Windows PowerShell's UTF-16 output encoding to UTF-8 for easier inspection. Their textual contents have not been edited.
