# Contributing

This repository is a small educational comparison project. Contributions should preserve the equivalence of the conventional and native application workflows and keep benchmark claims tied to reproducible measurements.

## Development setup

1. Install Python 3.13 and Docker Desktop with Docker Compose.
2. Copy `.env.example` to `.env` and set non-placeholder passwords.
3. Create and activate a virtual environment.
4. Install dependencies with `python -m pip install -r requirements.txt`.
5. Start and initialize the application with `python scripts/setup_demo.py`.

The setup script recreates the `alice` demonstration principal in both application databases after confirmation. Do not use `--yes` unless replacing those demo records is intentional.

## Before submitting a change

- Run `python -m pytest -v` against the initialized MariaDB 11.8.9 service.
- Run `sql/walkthrough.sql` if a change affects the SQL examples or supported MariaDB syntax.
- Keep SQL values parameterized. Validate any identifier that must be interpolated into SQL.
- Preserve transaction boundaries, rollback behaviour, principal row locking, and audit consistency.
- Keep conventional and native operations behaviourally equivalent.
- Do not change benchmark timing boundaries merely to improve a result. Document any methodological change and treat measurements from different methods as separate runs.
- Do not add benchmark numbers to the README unless they come from captured output. Record the commit, host, Python version, MariaDB version, and relevant server variables with each run.

## Pull requests

Describe the behaviour changed, the MariaDB-specific feature involved, the tests run, and any compatibility impact. Include relevant test output. For performance-related changes, include the complete benchmark output and explain whether the comparison is paired or comes from separate invocations.

Never commit `.env`, passwords, access tokens, or other credentials. Keep generated caches and virtual environments out of version control.
