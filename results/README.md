# Captured run results

Each subdirectory is one execution of `scripts/capture_results.ps1`. The run ID identifies the capture. `environment.txt` records the source revision, working-tree state, host/runtime details, and MariaDB configuration. The `CAPTURE_COMPLETE.txt` marker is written after all commands in that capture finish successfully.

The 8 December 2026 local run (`20261208-local02`) contains the environment record, native SQL walkthrough, full pytest output, four timed benchmark logs, and the query-plan diagnostic. Its test log records 73 passing tests in 12.39 seconds.

Captures made with the current script also include the side-by-side SQL tutorial, direct set-operation strategy benchmark, UUIDv4/v7 benchmark, and the isolated two-node UUID replication demonstration. Each command has its own output file. Review the files in a run directory together; do not combine logs from different run IDs or edit captured measurements by hand.
