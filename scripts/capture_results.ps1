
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

# Windows PowerShell 5.1 converts native stderr into ErrorRecord objects.
# Keep native-command stderr non-terminating and check each process exit code
# explicitly. This is used consistently for Git, Python, and Docker commands.
$PreviousErrorActionPreference = $ErrorActionPreference
try {
    $ErrorActionPreference = "Continue"
    $GitStatus = (& git -C $RepositoryRoot status --porcelain 2>&1 | Out-String).Trim()
    $GitStatusExitCode = $LASTEXITCODE
}
finally {
    $ErrorActionPreference = $PreviousErrorActionPreference
}
if ($GitStatusExitCode -ne 0) {
    throw "Unable to inspect Git working-tree state (git exit code $GitStatusExitCode)."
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

function Invoke-DockerComposeCopy {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Source,

        [Parameter(Mandatory = $true)]
        [string]$Destination
    )

    $DockerPath = (Get-Command docker.exe -ErrorAction Stop).Source
    $StdoutPath = Join-Path $env:TEMP ("docker-out-" + [guid]::NewGuid().ToString("N") + ".txt")
    $StderrPath = Join-Path $env:TEMP ("docker-err-" + [guid]::NewGuid().ToString("N") + ".txt")

    try {
        $Arguments = 'compose cp "{0}" "{1}"' -f $Source, $Destination

        $Process = Start-Process `
            -FilePath $DockerPath `
            -ArgumentList $Arguments `
            -RedirectStandardOutput $StdoutPath `
            -RedirectStandardError $StderrPath `
            -NoNewWindow `
            -Wait `
            -PassThru `
            -ErrorAction Stop

        if (Test-Path $StdoutPath) {
            Get-Content -LiteralPath $StdoutPath -ErrorAction Stop | Write-Output
        }

        if (Test-Path $StderrPath) {
            Get-Content -LiteralPath $StderrPath -ErrorAction Stop | Write-Output
        }

        if ($Process.ExitCode -ne 0) {
            throw "docker compose cp failed with exit code $($Process.ExitCode)."
        }
    }
    finally {
        Remove-Item $StdoutPath, $StderrPath -Force -ErrorAction SilentlyContinue
    }
}

function Invoke-Captured {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Name,

        [Parameter(Mandatory = $true)]
        [scriptblock]$Command
    )

    $LogPath = Join-Path $RunDirectory "$Name.txt"
    $StdOutPath = Join-Path $RunDirectory ".$Name.stdout.tmp"
    $StdErrPath = Join-Path $RunDirectory ".$Name.stderr.tmp"

    Write-Host "`n--- $Name ---"

    # Use one native-command pattern for every captured step:
    #   1. Temporarily make native stderr non-terminating in Windows PowerShell 5.1.
    #   2. Redirect stdout and stderr separately to files (never merge native
    #      stderr into the PowerShell error pipeline).
    #   3. Read LASTEXITCODE immediately after the command block.
    #   4. Fail explicitly on a non-zero process exit code.
    #
    # The preference is local to this function invocation and is restored
    # even if the command fails. Explicit throws and terminating errors still
    # stop the capture.
    $PreviousErrorActionPreference = $ErrorActionPreference
    $global:LASTEXITCODE = 0

    try {
        $ErrorActionPreference = "Continue"
        & $Command 1> $StdOutPath 2> $StdErrPath
        $ExitCode = $global:LASTEXITCODE

        $LogLines = @()
        if (Test-Path -LiteralPath $StdOutPath) {
            $LogLines += @(Get-Content -LiteralPath $StdOutPath -ErrorAction Stop)
        }
        if (Test-Path -LiteralPath $StdErrPath) {
            $LogLines += @(Get-Content -LiteralPath $StdErrPath -ErrorAction Stop)
        }

        if ($LogLines.Count -gt 0) {
            $LogLines | Set-Content -LiteralPath $LogPath -Encoding UTF8 -ErrorAction Stop
            foreach ($Line in $LogLines) {
                Write-Host $Line
            }
        }
        else {
            Set-Content -LiteralPath $LogPath -Value "" -Encoding UTF8 -ErrorAction Stop
        }

        if ($ExitCode -ne 0) {
            throw "$Name failed with exit code $ExitCode. See $LogPath"
        }
    }
    finally {
        $ErrorActionPreference = $PreviousErrorActionPreference
        foreach ($TemporaryPath in @($StdOutPath, $StdErrPath)) {
            if (Test-Path -LiteralPath $TemporaryPath) {
                Remove-Item -LiteralPath $TemporaryPath -Force -ErrorAction Stop
            }
        }
    }
}

try {
    New-Item -ItemType Directory -Path $RunDirectory | Out-Null
    $PreviousErrorActionPreference = $ErrorActionPreference
    try {
        $ErrorActionPreference = "Continue"

        $Commit = (& git rev-parse HEAD 2>&1 | Out-String).Trim()
        $CommitExitCode = $LASTEXITCODE

        $GitStatus = (& git status --short 2>&1 | Out-String).Trim()
        $GitStatusExitCode = $LASTEXITCODE
    }
    finally {
        $ErrorActionPreference = $PreviousErrorActionPreference
    }

    if ($CommitExitCode -ne 0) {
        throw "Unable to read the capture commit (git exit code $CommitExitCode)."
    }
    if ($GitStatusExitCode -ne 0) {
        throw "Unable to recheck Git working-tree state (git exit code $GitStatusExitCode)."
    }
    if ($GitStatus) {
        throw "The working tree changed after the initial check. Commit or stash changes before capturing."
    }

    @(
        "Run ID: $RunId"
        "Captured at (local): $(Get-Date -Format o)"
        "Commit: $Commit"
        "Git status --short:"
        "(clean working tree)"
    ) | Set-Content -Path (Join-Path $RunDirectory "environment.txt")

    Write-Host "`n--- setup_demo ---"
    # Keep this command attached to the console so setup_demo.py's confirmation
    # prompt remains visible and interactive. Only change the native-stderr
    # preference for this invocation; always check Python's real exit code.
    $PreviousErrorActionPreference = $ErrorActionPreference
    try {
        $ErrorActionPreference = "Continue"
        $global:LASTEXITCODE = 0
        python scripts/setup_demo.py
        $SetupExitCode = $LASTEXITCODE
    }
    finally {
        $ErrorActionPreference = $PreviousErrorActionPreference
    }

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
        Invoke-DockerComposeCopy `
            -Source $MariaDbSqlPath `
            -Destination "db:/tmp/mariadb-environment.sql"
    }

    Invoke-Captured "mariadb_environment_query" {
        docker compose exec -T db sh -lc 'mariadb -uroot -p"$MARIADB_ROOT_PASSWORD" < /tmp/mariadb-environment.sql'
    }

    $MariaDbOutput = Get-Content -LiteralPath (
        Join-Path $RunDirectory "mariadb_environment_query.txt"
    ) -Raw

    Add-EnvironmentSection "MariaDB version and selected server variables" $MariaDbOutput.Trim()

    Invoke-Captured "copy_sql_walkthrough" {
        Invoke-DockerComposeCopy `
            -Source "sql/walkthrough.sql" `
            -Destination "db:/tmp/mariadb-workbench-walkthrough.sql"
    }

    Invoke-Captured "sql_walkthrough" {
        docker compose exec -T db sh -lc 'mariadb -uroot -p"$MARIADB_ROOT_PASSWORD" workbench_native < /tmp/mariadb-workbench-walkthrough.sql'
    }

    Invoke-Captured "copy_sql_comparison_tutorial" {
        Invoke-DockerComposeCopy `
            -Source "sql/comparison_tutorial.sql" `
            -Destination "db:/tmp/mariadb-workbench-comparison-tutorial.sql"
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
