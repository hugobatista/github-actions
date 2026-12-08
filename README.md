# GitHub Actions 🧰

[![CI](https://img.shields.io/github/actions/workflow/status/hugobatista/github-actions/ci.yml?label=CI)](https://go.hugobatista.com/github/github-actions/actions/workflows/ci.yml)
[![GitHub Tag](https://img.shields.io/github/v/tag/hugobatista/github-actions?logo=github&label=latest)](https://go.hugobatista.com/github/github-actions/releases)

Reusable [composite GitHub Actions](https://docs.github.com/en/actions/sharing-automations/creating-actions/creating-a-composite-action)
for common CI tasks. The actions are public and can be used by any repository;
no service or repository-specific setup is required.

## Available actions

| Action | What it does |
|--------|--------------|
| [`resolve-python`](#resolve-python) | Resolves the Python floor and runtime from project files and exposes them to later steps. |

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
  uses: hugobatista/github-actions/resolve-python@v0.1.0
  with:
    pyproject-path: pyproject.toml
    python-version-file: .python-version
```

Or pin the full commit SHA for the strongest supply-chain guarantee:

```yaml
- name: Resolve Python versions
  id: python
  uses: hugobatista/github-actions/resolve-python@8671e59603ac685ea502f62c1860c27aab449e6d # v0.1.0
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
        uses: hugobatista/github-actions/resolve-python@v0.1.0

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
`v0.1.0`. Consumers can pin an exact release tag (`@v0.1.0`) or a full commit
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
```

The action is composite and uses a standard-library Python script; there is no
build step.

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

`create_draft_release` is a maintainer workflow, not local CI. It pushes a
`release/vX.Y.Z` branch to the real remote and creates a draft release. Prefer
running it from the GitHub Actions UI after bumping the version. If you need
to run it locally for debugging, remember that act does not sandbox those
remote operations, and the container must be able to push to `origin`:

```bash
act workflow_dispatch -W .github/workflows/create_draft_release.yml \
  -s GITHUB_TOKEN
```

Use `-s GITHUB_TOKEN` without `=...` so act reads the value from the environment
or prompts for it, instead of putting it in shell history. The token needs write
access to the repository: a GitHub classic PAT with `repo` scope, or a
fine-grained token with `Contents: Read and write`. Only run this command when
you intend to create a release.

Use `act -l` to list the workflows and events that act can run.
