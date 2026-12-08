
[CmdletBinding()]
param(
    [string]$RunId = (Get-Date -Format "yyyyMMdd-HHmmss")
)

$ErrorActionPreference = "Stop"

$RepositoryRoot = Split-Path -Parent $PSScriptRoot
$ResultsRoot = Join-Path $RepositoryRoot "results"
$RunDirectory = Join-Path $ResultsRoot $RunId
$MariaDbSqlPath = Join-Path $env:TEMP ("mariadb-environment-" + [guid]::NewGuid().ToString("N") + ".sql")

if (Test-Path -LiteralPath $RunDirectory) {
    throw "Run directory already exists: $RunDirectory. Choose a new -RunId."
}

$GitStatus = (git -C $RepositoryRoot status --porcelain 2>&1 | Out-String).Trim()
if ($LASTEXITCODE -ne 0) {
    throw "Unable to inspect Git working-tree state."
}
if ($GitStatus) {
    throw "Capture requires a clean working tree so the recorded commit identifies the captured source. Commit or stash changes first."
}

Push-Location $RepositoryRoot

function Add-EnvironmentSection {
    param(
        [string]$Title,
        [string]$Content
    )

    Add-Content -Path (Join-Path $RunDirectory "environment.txt") -Value "`r`n=== $Title ==="
    Add-Content -Path (Join-Path $RunDirectory "environment.txt") -Value $Content
}

function Invoke-Captured {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Name,

        [Parameter(Mandatory = $true)]
        [scriptblock]$Command
    )

    $LogPath = Join-Path $RunDirectory "$Name.txt"

    Write-Host "`n--- $Name ---"

    # Prevent an earlier native command's exit code from being reused.
    $global:LASTEXITCODE = 0

    # Capture stdout and stderr in the log without piping native stderr
    # through Tee-Object (which produces NativeCommandError records in PS 5.1).
    & $Command *> $LogPath

    # Read the native exit code immediately, before running another command.
    $ExitCode = $global:LASTEXITCODE

    if (Test-Path -LiteralPath $LogPath) {
        Get-Content -LiteralPath $LogPath | ForEach-Object {
            Write-Host $_
        }
    }

    if ($ExitCode -ne 0) {
        throw "$Name failed with exit code $ExitCode. See $LogPath"
    }
}

try {
    New-Item -ItemType Directory -Path $RunDirectory | Out-Null
    $Commit = (git rev-parse HEAD 2>&1 | Out-String).Trim()
    $GitStatus = (git status --short 2>&1 | Out-String).Trim()

    @(
        "Run ID: $RunId"
        "Captured at (local): $(Get-Date -Format o)"
        "Commit: $Commit"
        "Git status --short:"
        "(clean working tree)"
    ) | Set-Content -Path (Join-Path $RunDirectory "environment.txt")

    Write-Host "`n--- setup_demo ---"
    $global:LASTEXITCODE = 0
    python scripts/setup_demo.py
    $SetupExitCode = $LASTEXITCODE

    if ($SetupExitCode -ne 0) {
        throw "setup_demo failed with exit code $SetupExitCode."
    }

    Add-EnvironmentSection "Windows" (
        (Get-CimInstance Win32_OperatingSystem |
            Format-List Caption, Version, BuildNumber, OSArchitecture |
            Out-String).Trim()
    )

    Add-EnvironmentSection "CPU" (
        (Get-CimInstance Win32_Processor |
            Format-List Name, NumberOfCores, NumberOfLogicalProcessors, MaxClockSpeed |
            Out-String).Trim()
    )

    Add-EnvironmentSection "Memory and system" (
        (Get-CimInstance Win32_ComputerSystem |
            Format-List Manufacturer, Model, TotalPhysicalMemory |
            Out-String).Trim()
    )

    Add-EnvironmentSection "Storage devices" (
        (Get-CimInstance Win32_DiskDrive |
            Format-Table Model, MediaType, Size, InterfaceType -AutoSize |
            Out-String).Trim()
    )

    Invoke-Captured "python_version" { python --version }
    Invoke-Captured "python_packages" { python -m pip freeze }
    Invoke-Captured "docker_version" { docker version }
    Invoke-Captured "docker_compose_version" { docker compose version }
    Invoke-Captured "docker_daemon_resources" {
        docker info --format '{{.OperatingSystem}}; CPUs={{.NCPU}}; MemoryBytes={{.MemTotal}}'
    }

    Add-EnvironmentSection "Python" (Get-Content -LiteralPath (Join-Path $RunDirectory "python_version.txt") -Raw)
    Add-EnvironmentSection "Python packages" (Get-Content -LiteralPath (Join-Path $RunDirectory "python_packages.txt") -Raw)
    Add-EnvironmentSection "Docker versions" (
        (Get-Content -LiteralPath (Join-Path $RunDirectory "docker_version.txt") -Raw) + "`r`n" +
        (Get-Content -LiteralPath (Join-Path $RunDirectory "docker_compose_version.txt") -Raw)
    )
    Add-EnvironmentSection "Docker daemon resources" (Get-Content -LiteralPath (Join-Path $RunDirectory "docker_daemon_resources.txt") -Raw)

    # Write SQL to a file instead of embedding it in nested shell quotes.
    @'
SELECT VERSION() AS version;

SHOW VARIABLES WHERE Variable_name IN (
    'sql_mode',
    'innodb_buffer_pool_size',
    'innodb_page_size',
    'innodb_flush_log_at_trx_commit',
    'sync_binlog',
    'tx_isolation',
    'binlog_format',
    'performance_schema',
    'max_connections',
    'character_set_server',
    'collation_server'
);
'@ | Set-Content -LiteralPath $MariaDbSqlPath -Encoding ASCII

    Invoke-Captured "copy_mariadb_environment_sql" {
        $copyOutput = & docker compose cp $MariaDbSqlPath db:/tmp/mariadb-environment.sql 2>&1
        $copyExitCode = $LASTEXITCODE

        $copyOutput | ForEach-Object { Write-Host $_ }

        if ($copyExitCode -ne 0) {
            throw "Failed to copy MariaDB environment SQL into the container (exit code: $copyExitCode)."
        }
    }

    Invoke-Captured "mariadb_environment_query" {
        docker compose exec -T db sh -lc 'mariadb -uroot -p"$MARIADB_ROOT_PASSWORD" < /tmp/mariadb-environment.sql'
    }

    $MariaDbOutput = Get-Content -LiteralPath (
        Join-Path $RunDirectory "mariadb_environment_query.txt"
    ) -Raw

    Add-EnvironmentSection "MariaDB version and selected server variables" $MariaDbOutput.Trim()

    Invoke-Captured "copy_sql_walkthrough" {
        docker compose cp sql/walkthrough.sql db:/tmp/mariadb-workbench-walkthrough.sql
    }

    Invoke-Captured "sql_walkthrough" {
        docker compose exec -T db sh -lc 'mariadb -uroot -p"$MARIADB_ROOT_PASSWORD" workbench_native < /tmp/mariadb-workbench-walkthrough.sql'
    }

    Invoke-Captured "copy_sql_comparison_tutorial" {
        docker compose cp sql/comparison_tutorial.sql db:/tmp/mariadb-workbench-comparison-tutorial.sql
    }
    Invoke-Captured "sql_comparison_tutorial" {
        docker compose exec -T db sh -lc 'mariadb -uroot -p"$MARIADB_ROOT_PASSWORD" workbench_native < /tmp/mariadb-workbench-comparison-tutorial.sql'
    }

    Invoke-Captured "pytest" {
        python -m pytest -v
    }

    Invoke-Captured "uuid_benchmark" {
        python -m benchmarks.uuid_benchmark
    }

    Invoke-Captured "set_operations_benchmark" {
        python -m benchmarks.set_operations_benchmark
    }

    Invoke-Captured "returning_benchmark" {
        python -m benchmarks.returning_benchmark
    }

    Invoke-Captured "application_comparison" {
        python -m benchmarks.application_comparison
    }

    Invoke-Captured "set_operation_strategies" {
        python -m benchmarks.set_operation_strategies
    }

    Invoke-Captured "uuid_version_benchmark" {
        python -m benchmarks.uuid_version_benchmark
    }

    Invoke-Captured "concurrent_application_benchmark" {
        python -m benchmarks.concurrent_application_benchmark --json-output (Join-Path $RunDirectory "concurrent_application_benchmark.json")
    }

    Invoke-Captured "uuid_replication_demo" {
        python scripts/replication_demo.py
    }

    Invoke-Captured "query_plan_diagnostics" {
        python -m benchmarks.query_plan_diagnostics alice
    }

    @(
        "Capture completed successfully."
        "Capture source commit: $Commit"
        "Benchmark logs contain measurements from this run."
        "The UUID replication log records the isolated primary/replica experiment."
        "Commit SHA recorded in environment.txt: $Commit"
    ) | Set-Content -Path (Join-Path $RunDirectory "CAPTURE_COMPLETE.txt")

    Write-Host "`nCapture completed: $RunDirectory"
    Write-Host "Local capture output is ignored by Git; the source commit remains unchanged."
}
finally {
    if (Test-Path -LiteralPath $MariaDbSqlPath) {
        Remove-Item -LiteralPath $MariaDbSqlPath -Force
    }

    Pop-Location
}
