# DEVELOPMENT_SETUP.md

This document defines the reproducible development toolchain and local environment policy for the Tactical MVP. It is the source of truth for exact tool versions. Updates are manual and require compatibility and security review.

The repository contains the pinned toolchain configuration, the Stage 1 backend
foundation, and its tests. The business API, database schema/migrations, and
frontend application are not yet implemented.

## 1. Pinned toolchain

| Tool | Pinned version | Notes |
| --- | --- | --- |
| Python | `3.12.16` | Installed and managed by `uv`. |
| Node.js | `24.23.0` | LTS release line "Krypton". |
| uv | `0.13.12` | Python package and environment manager. |
| pnpm | `12.26.0` | JavaScript package manager. |

Supporting runtime baselines:

| Tool | Baseline | Tested version |
| --- | --- | --- |
| Git | `2.40.0` or newer | `2.47.3` |
| SQLite | `3.8.0` or newer | `3.54.1` through the uv-managed Python |

Version pins are recorded in:

- `.python-version` and `backend/.python-version` for Python.
- `.node-version` for Node.js.
- `backend/pyproject.toml` under `[tool.uv]` for uv.
- `frontend/package.json` under `packageManager` for pnpm.
- `.github/workflows/ci.yml`, which reads `.node-version` for Node.js.

Official release references:

- Python 3.12.16: <https://www.python.org/downloads/release/python-31216/>
- Node.js 24.23.0: <https://nodejs.org/dist/v24.23.0/>
- uv 0.13.12: <https://github.com/astral-sh/uv/releases/tag/0.13.12>
- pnpm 12.26.0: <https://github.com/pnpm/pnpm/releases/tag/v12.26.0>

Do not substitute `latest`, `lts`, `3.12`, or another floating alias for a pinned version.

## 2. Debian prerequisites

The reference environment is Debian 13 (trixie), `x86_64`, glibc. Required system utilities:

- `git`
- `wget`
- `tar`
- `xz-utils`
- `ca-certificates`

These utilities are normally present on Debian. No compiler, system Python package, system Node.js package, system SQLite package, or container runtime is required for this toolchain.

Do not replace or modify the operating system Python or Node.js installations. Install project tools under the user account.

## 3. Install uv 0.13.12

Use the official user-level installer for the exact version:

```bash
wget -q https://astral.sh/uv/0.13.12/install.sh -O /tmp/uv-install.sh
INSTALLER_NO_MODIFY_PATH=1 sh /tmp/uv-install.sh
export PATH="$HOME/.local/bin:$PATH"
uv --version
```

Expected output:

```text
uv 0.13.12 (x86_64-unknown-linux-gnu)
```

`INSTALLER_NO_MODIFY_PATH=1` avoids editing shell configuration automatically. Add `$HOME/.local/bin` to `PATH` in the shell profile if it is not already present.

The installer also places `uvx` in `$HOME/.local/bin`.

## 4. Install Python 3.12.16 through uv

```bash
uv python install 3.12.16
PYTHON="$(uv python find 3.12.16)"
"$PYTHON" --version
```

Expected output:

```text
Python 3.12.16
```

The interpreter is installed under `$HOME/.local/share/uv/python/`. The repository pins the same version in `.python-version` and `backend/.python-version`. The backend-level pin is required because uv scopes project discovery to `backend/` when commands run from that directory.

Do not use the system Python interpreter for project work.

## 5. Install Node.js 24.23.0

If a user-level Node.js version manager such as `nvm` or `fnm` is already installed, use it to select `24.23.0`. The reference machine does not have one, so the official Node.js release archive is used.

```bash
NODE_VERSION=24.23.0
cd /tmp
wget "https://nodejs.org/dist/v${NODE_VERSION}/node-v${NODE_VERSION}-linux-x64.tar.xz"
wget "https://nodejs.org/dist/v${NODE_VERSION}/SHASUMS256.txt"
grep " node-v${NODE_VERSION}-linux-x64.tar.xz$" SHASUMS256.txt | sha256sum -c -
mkdir -p "$HOME/.local/opt"
tar -xJf "node-v${NODE_VERSION}-linux-x64.tar.xz" -C "$HOME/.local/opt"
export PATH="$HOME/.local/opt/node-v${NODE_VERSION}-linux-x64/bin:$PATH"
node --version
```

Expected output:

```text
v24.23.0
```

The archive contains npm `11.21.3` and Corepack `0.36.0`. The project does not require a global npm package installation.

On another architecture, use the matching official archive name, such as `linux-arm64`, and its matching checksum. Do not install Node.js over the system installation or with `sudo`.

## 6. Install pnpm 12.26.0

Use the official standalone release for the pinned version:

```bash
PNPM_VERSION=12.26.0
cd /tmp
wget "https://github.com/pnpm/pnpm/releases/download/v${PNPM_VERSION}/pnpm-linux-x64.tar.gz"
echo "1b27412c9d86763b5722a6e563c34f894e9ddcfa8f613d8778a476633b4e4402  pnpm-linux-x64.tar.gz" | sha256sum -c -
mkdir -p "$HOME/.local/opt/pnpm-${PNPM_VERSION}"
tar -xzf pnpm-linux-x64.tar.gz -C "$HOME/.local/opt/pnpm-${PNPM_VERSION}"
ln -sfn "$HOME/.local/opt/pnpm-${PNPM_VERSION}/pnpm" "$HOME/.local/bin/pnpm"
export PATH="$HOME/.local/bin:$PATH"
pnpm --version
```

Expected output:

```text
12.26.0
```

The checksum above is for the `linux-x64` archive. Use the corresponding official asset and digest for another architecture. The standalone binary is self-contained. The project still selects Node.js `24.23.0` on `PATH` for frontend tooling and CI.

`frontend/package.json` pins `pnpm@12.26.0` in `packageManager`. When pnpm 12 reads that field, it records its own resolution as a leading boot document in `frontend/pnpm-lock.yaml`. Both YAML documents are part of the expected pnpm 12 lockfile format; do not hand-edit or remove the boot document.

## 7. Synchronize the backend environment

```bash
cd backend
uv lock --check
uv sync --locked
uv run python --version
```

Expected Python output:

```text
Python 3.12.16
```

`uv lock --check` fails if `uv.lock` is out of date with `pyproject.toml`. `uv sync --locked` installs only the locked dependency set and does not rewrite the lockfile. It creates the ignored `backend/.venv` directory.

The backend dependency set is declared in `backend/pyproject.toml` and locked in
`backend/uv.lock`.

Runtime dependencies:

- FastAPI
- Pydantic
- pydantic-settings
- Uvicorn

Development dependencies:

- pytest
- Ruff
- httpx

Add or change dependencies only after explicit approval for the relevant
milestone. Add explicitly versioned entries to `backend/pyproject.toml`,
regenerate `backend/uv.lock` with `uv lock`, review the diff, and synchronize
with `uv sync --locked`. Review and commit both files. Do not edit `uv.lock`
manually.

### Local backend validation

These commands validate the backend locally. CI also runs backend validation in
the `Backend Checks` job: it installs dependencies with `uv sync --locked`,
runs Ruff lint, and runs pytest. `uv sync --locked` installs the locked
dependencies without rewriting the lockfile. CI does not run
`ruff format --check`, so keep it as an additional local check.

```bash
cd backend
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

## 8. Install frontend dependencies

The frontend currently has no application dependencies and no `node_modules`
directory.

Validate the lockfile without installing dependencies:

```bash
cd frontend
pnpm install --frozen-lockfile --lockfile-only
```

When dependencies are approved for a later milestone:

```bash
cd frontend
pnpm install --frozen-lockfile
```

Use `--frozen-lockfile` in CI and verification. Do not silently regenerate or rewrite `pnpm-lock.yaml`. When dependencies are added deliberately, add explicitly versioned entries to `frontend/package.json`, regenerate `frontend/pnpm-lock.yaml` with `pnpm install --lockfile-only`, review the diff, and commit both files.

## 9. Verify all tool versions

Put the pinned directories first on `PATH`. An existing user-level Node.js or pnpm installation may otherwise take precedence and report a different version.

From the repository root:

```bash
export PATH="$HOME/.local/bin:$HOME/.local/opt/node-v24.23.0-linux-x64/bin:$PATH"
uv --version
node --version
pnpm --version
cd backend
uv python find 3.12.16
uv run python --version
```

Expected versions:

```text
uv 0.13.12
v24.23.0
12.26.0
Python 3.12.16
```

## 10. SQLite and Git requirements

The backend uses the `sqlite3` module from the uv-managed Python 3.12.16 interpreter. The tested runtime is SQLite `3.54.1`.

Required SQLite capabilities:

- WAL journal mode.
- Per-connection busy timeout.
- Foreign-key enforcement enabled on every connection.
- Independent connections, with no connection shared between threads.
- Partial indexes, used by the approved active-order uniqueness constraint.

The tested runtime supports all of these capabilities. The minimum feature baseline is SQLite `3.8.0`. Do not upgrade system SQLite or add a bundled SQLite dependency without a demonstrated need.

Verify the Python-linked runtime:

```bash
cd backend
uv run python -c "import sqlite3; print(sqlite3.sqlite_version)"
```

Expected output:

```text
3.54.1
```

Git `2.47.3` is installed on the reference machine. The supported baseline is Git `2.40.0` or newer. Do not introduce a Git version manager.

Use the approved branch prefixes: `feature/*`, `fix/*`, `docs/*`, and `test/*`. Before review, run:

```bash
git status --short --branch
git diff --check
```

## 11. Environment variables and secrets

Stage 1 defines these backend settings. They are read from `TACTICAL_*`
environment variables or from `backend/.env`.

Configuration precedence, from highest to lowest:

1. Explicit arguments passed to `Settings(...)`.
2. `TACTICAL_*` process environment variables.
3. Values from `backend/.env`.
4. Model defaults.

Process environment variables override values from `backend/.env`.

Unknown environment variables that start with `TACTICAL_` are rejected.
Unrelated environment variables without that prefix are ignored. Unknown
non-empty keys in `backend/.env` and unknown `Settings(...)` arguments are also
rejected.

| Setting | Values | Default |
| --- | --- | --- |
| `TACTICAL_ENVIRONMENT` | `development`, `test`, or `production` | `development` |
| `TACTICAL_DATABASE_PATH` | Path; relative paths resolve against `backend/` | `var/tactical.db` |
| `TACTICAL_SQLITE_BUSY_TIMEOUT_MS` | Integer from `1` to `60000` | `5000` |
| `TACTICAL_LOG_LEVEL` | `DEBUG`, `INFO`, `WARNING`, `ERROR`, or `CRITICAL` | `INFO` |

Production requires `TACTICAL_DATABASE_PATH` to be an absolute path.

`backend/.env.example` is the committed placeholder. Keep real values in
untracked `.env` files or the deployment environment.

- Commit only placeholder values in `.env.example`; never commit real secrets.
- Never commit credentials, tokens, private keys, session secrets, or production database files.
- Never expose backend secrets to the frontend or include them in Vite bundles.
- Do not log secrets.

The root `.gitignore` ignores `.env`, `.env.*`, and `.secrets/`, while allowing `.env.example`. If a secret is committed accidentally, rotate it first; deleting the file is not sufficient.

## 12. Updating tools and dependencies safely

Updates are manual. Automatic dependency update bots are not used.

1. Read the official release notes and security advisories for the candidate version.
2. Confirm compatibility with Python `3.12.x`, Node.js `24.x` LTS, SQLite, React, and Vite.
3. Update every version reference: `.python-version`, `backend/.python-version`, `.node-version`, `backend/pyproject.toml`, `frontend/package.json`, this document, and CI when applicable.
4. Regenerate lockfiles with the newly pinned tools: `uv lock` and `pnpm install --lockfile-only`.
5. Review the lockfile diff for unexpected packages, sources, or integrity changes.
6. Run the verification commands in sections 7 through 10 and the repository Markdown lint check.
7. Submit the change for review. Do not mix toolchain updates with application changes.

Do not use floating version aliases or `pnpm update` without an explicit version review.

## 13. Reproduce the environment on another machine

1. Install the Debian prerequisites from section 2.
2. Clone the repository and check out the approved branch.
3. Install uv `0.13.12` and Python `3.12.16` using sections 3 and 4.
4. Install Node.js `24.23.0` and pnpm `12.26.0` using sections 5 and 6.
5. Put the tool binaries on `PATH`.
6. Run the version checks in section 9.
7. Run `cd backend && uv sync --locked`.
8. Run `cd frontend && pnpm install --frozen-lockfile` when frontend dependencies exist.
9. Run the SQLite and Git checks in section 10, and the Markdown lint check used by CI.

No Docker or global system package installation is required.

## 14. CI applicability

The current CI workflow implements:

- Change Detection.
- Documentation Checks (Markdown lint).
- Backend Checks (dependency installation, Ruff lint, and pytest).
- Workflow Security Checks (actionlint).
- Secret Scanning (Gitleaks).
- CI Gate.

The Documentation Checks job reads Node.js from `.node-version` and runs the
pinned Markdown lint tool.

The Backend Checks job runs when backend-scoped changes are detected (or when
all checks are required). It reads Python from `.python-version`, installs uv
`0.13.12` exactly, and uses `backend/` as the working directory. It runs
`uv sync --locked` to install the locked dependencies without rewriting the
lockfile, then runs `uv run --locked ruff check app tests` and
`uv run --locked pytest`. CI does not run `uv lock --check` or
`ruff format --check`.

The current CI does not yet run frontend jobs, so it does not install pnpm.

When frontend CI is introduced, it must:

- Read Node.js from `.node-version`.
- Set up pnpm `12.26.0` exactly.
- Run `pnpm install --frozen-lockfile`.
- Fail instead of rewriting `frontend/pnpm-lock.yaml`.

Do not add a setup step for a tool that no current job uses. Do not weaken the existing Markdown lint coverage, triggers, permissions, or concurrency behavior.
