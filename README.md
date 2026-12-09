# GitHub Actions 🧰

[![CI](https://img.shields.io/github/actions/workflow/status/hugobatista/github-actions/ci.yml?label=CI)](https://go.hugobatista.com/github/github-actions/actions/workflows/ci.yml)
[![GitHub Tag](https://img.shields.io/github/v/tag/hugobatista/github-actions?logo=github&label=latest)](https://go.hugobatista.com/github/github-actions/releases)

Reusable [composite GitHub Actions](https://docs.github.com/en/actions/sharing-automations/creating-actions/creating-a-composite-action)
for common CI tasks.

## Available actions

| Action | What it does |
|--------|--------------|
| [`actionlint`](#actionlint) | Runs actionlint on workflow files using a checksum verified release binary. |
| [`resolve-python`](#resolve-python) | Resolves the Python floor and runtime from project files and exposes them to later steps. |

## `actionlint`

Downloads a release binary of [actionlint](https://github.com/rhysd/actionlint),
verifies it against the checksums published with that release, and runs it. It
is a Bash composite action with no third-party action and no runtime toolchain
beyond `curl`, `tar` and a SHA-256 utility.

### Why use it

The usual way to run actionlint in CI is a third-party wrapper action or a
toolchain install (`pipx`, `go install`, `uv`). Both add a dependency that can
change behaviour on its own. This action downloads a single pinned binary and
verifies its SHA-256 before executing it, so the version is always the one
declared in the workflow.

### Usage

```yaml
- name: Actionlint
  uses: hugobatista/github-actions/actionlint@7dbdaf2e4937bd652bbc5b8d6428c06e20a0e4a9
  with:
    # renovate: datasource=github-releases depName=rhysd/actionlint
    actionlint-version: 1.7.12
```

With no `files` input the action lints `.github/workflows` in the workspace.
Pass specific files or globs when the workflows live elsewhere:

```yaml
- name: Actionlint
  uses: hugobatista/github-actions/actionlint@7dbdaf2e4937bd652bbc5b8d6428c06e20a0e4a9
  with:
    actionlint-version: 1.7.12
    files: generated/*.yml
    flags: -ignore SC2086
```

When a later step calls actionlint itself, install only and reuse the binary:

```yaml
- name: Install actionlint
  id: actionlint
  uses: hugobatista/github-actions/actionlint@7dbdaf2e4937bd652bbc5b8d6428c06e20a0e4a9
  with:
    actionlint-version: 1.7.12
    download-only: true

- name: Lint rendered workflows
  env:
    ACTIONLINT: ${{ steps.actionlint.outputs.executable }}
  run: "$ACTIONLINT" -color build/*.yml
```

### Inputs

| Input | Required | Default | Description |
|-------|----------|---------|-------------|
| `actionlint-version` | Yes | — | actionlint release, with or without a leading `v`. |
| `files` | No | `.github/workflows` | Space separated files or globs to lint. |
| `flags` | No | — | Extra space separated actionlint flags. |
| `shellcheck` | No | `true` | Run shellcheck on `run:` scripts. Set to `false` to disable. |
| `matcher` | No | `true` | Annotate findings in the diff using a problem matcher. |
| `working-directory` | No | `.` | Directory to run actionlint from, relative to the workspace. |
| `download-only` | No | `false` | Install and expose the binary without running it. |

### Outputs

| Output | Description |
|--------|-------------|
| `executable` | Absolute path to the verified actionlint binary. |

### How it works

1. Maps the runner OS and architecture to the matching release asset.
2. Downloads the asset and the release checksums file.
3. Fails when the checksums file has no entry for the asset, or when the
   SHA-256 does not match. An empty or missing entry is an error, never a pass.
4. Extracts the binary, adds it to `PATH`, and exposes it as `executable`.
5. Registers the problem matcher and runs actionlint, propagating its exit code.

The action supports Linux and macOS runners on `amd64`, `arm64`, `armv6` and
`386`. Other platforms fail with a clear message instead of downloading
something unexpected. The matcher file is copied from
[rhysd/actionlint](https://github.com/rhysd/actionlint) (MIT).

## `resolve-python`

Python projects usually declare two versions:

- **Floor** — the oldest version the project supports, from
  `[project].requires-python` in `pyproject.toml` (for example `>=3.12`).
- **Runtime** — the version used for local development, from
  `.python-version` (for example `3.13`).

`resolve-python` reads both files and exports:

- `PYTHON_FLOOR` and `PYTHON_RUNTIME` to the job environment;
- `floor`, `runtime`, and `different` as step outputs.

Use it when CI needs to test both the floor and the runtime without hardcoding
either version. The action only reads files and writes outputs; it does not
install Python or change the runner.

### Why use it

Without this action, each workflow repeats the same parsing logic or hardcodes
a version. That drifts from `pyproject.toml`, `.python-version`, and the
versions used by uv. With `resolve-python`:

- `requires-python` remains the single source of truth for the floor;
- `.python-version` remains the single source of truth for local development;
- CI can test the floor and the runtime with the same workflow;
- invalid `requires-python` or `.python-version` values fail with a clear
  error.

### Requirements

- `python3` 3.11 or newer on the runner, because the action parses TOML with
  `tomllib`;
- a checked-out repository, so the action can read `pyproject.toml` and
  `.python-version`;
- `requires-python` must contain a `>=X.Y` lower bound.

### Usage

Pin the action to a released tag:

```yaml
- name: Resolve Python versions
  id: python
  uses: hugobatista/github-actions/resolve-python@v0.2.0
  with:
    pyproject-path: pyproject.toml
    python-version-file: .python-version
```

Or pin the full commit SHA for the strongest supply-chain guarantee:

```yaml
- name: Resolve Python versions
  id: python
  uses: hugobatista/github-actions/resolve-python@7dbdaf2e4937bd652bbc5b8d6428c06e20a0e4a9 # v0.2.0
  with:
    pyproject-path: pyproject.toml
    python-version-file: .python-version
```

A tag is easier to read and lets Renovate update it. A full commit SHA cannot
be moved, but it is harder to audit; keep the `# vX.Y.Z` comment.

Complete example:

```yaml
name: ci

on:
  push:
  pull_request:

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7

      - name: Resolve Python versions
        id: python
        uses: hugobatista/github-actions/resolve-python@v0.2.0

      - name: Use the resolved versions
        run: |
          echo "floor=$PYTHON_FLOOR"
          echo "runtime=$PYTHON_RUNTIME"
          echo "different=${{ steps.python.outputs.different }}"
```

The action writes `PYTHON_FLOOR` and `PYTHON_RUNTIME` to `GITHUB_ENV`, so later
steps can read them as environment variables. Use `steps.python.outputs.*` in
expressions. For example, run a step only when the runtime differs from the
floor:

```yaml
- name: Test on the runtime
  if: steps.python.outputs.different == 'true'
  run: ...
```

For a monorepo, point the inputs at the Python subdirectory:

```yaml
with:
  pyproject-path: backend/pyproject.toml
  python-version-file: backend/.python-version
```

### Inputs

| Input | Required | Default | Description |
|-------|----------|---------|-------------|
| `pyproject-path` | No | `pyproject.toml` | Path to the Python project file, relative to the workspace. |
| `python-version-file` | No | `.python-version` | Path to the runtime version file, relative to the workspace. |

### Outputs

| Output | Environment variable | Description |
|--------|----------------------|-------------|
| `floor` | `PYTHON_FLOOR` | Lower bound from `requires-python` (`X.Y`). |
| `runtime` | `PYTHON_RUNTIME` | Version from `.python-version` (`X.Y` or `X.Y.Z`). |
| `different` | — | `true` when the runtime differs from the floor. |

### How it works

1. Reads `[project].requires-python` from `pyproject.toml`.
2. Extracts the `>=X.Y` lower bound.
3. Reads `.python-version`; if the file is missing, uses the floor.
4. Writes `PYTHON_FLOOR` and `PYTHON_RUNTIME` to `GITHUB_ENV`.
5. Exposes `floor`, `runtime`, and `different` as action outputs.

The action fails with a clear error when `requires-python` has no `>=X.Y`
lower bound or when `.python-version` exists but is not a valid Python version.
It does not fall back to the floor when `.python-version` is invalid.

## Versioning

Releases use semantic versioning tags (`vX.Y.Z`). The current release is
`v0.2.0`. Consumers can pin an exact release tag (`@v0.1.0`) or a full commit
SHA with a version comment. Do not pin `@main`; it is not a stable interface.

Breaking changes to the action interface require a new major version once the
project reaches `1.0.0`.

## Development

Install [uv](https://docs.astral.sh/uv/), then sync the development
dependencies and run the checks:

```bash
uv sync --group dev
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run actionlint
shellcheck actionlint/*.sh
```

The actions are composite. `resolve-python` runs a standard-library Python
script; `actionlint` runs Bash scripts. Neither has a build step.

### Local CI with act

[act](https://github.com/nektos/act) runs the workflows in Docker, so you can
validate CI without pushing. It is a fast local approximation, not a
replacement for GitHub-hosted runners.

Prerequisites: Docker must be running, and `act` must be installed.

The default act runner image is too minimal for these workflows. Set a more
complete runner image once in your user-level act config (`~/.actrc`, or the
XDG config at `$XDG_CONFIG_HOME/act/actrc`, which defaults to
`~/.config/act/actrc`):

```text
-P ubuntu-latest=catthehacker/ubuntu:act-latest
```

If you prefer not to use a config file, pass the same `-P` flag on every
command.

Run the CI workflow:

```bash
act workflow_dispatch -W .github/workflows/ci.yml
```

Without the act config file, use:

```bash
act workflow_dispatch -W .github/workflows/ci.yml \
  -P ubuntu-latest=catthehacker/ubuntu:act-latest
```

`ci.yml` also runs on `push`, but only for `main`, `release/**`, and matching
paths. Running `act push` from a feature branch can therefore skip the
workflow. `workflow_dispatch` is declared in `ci.yml`, so it runs the same jobs
without those event filters.

> [!NOTE]
> act does not reproduce a GitHub-hosted runner exactly. Use it for quick
> feedback; the GitHub Actions run remains authoritative.

Use `act -l` to list the workflows and events that act can run.
