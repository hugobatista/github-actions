# GitHub Actions 🧰

[![CI](https://img.shields.io/github/actions/workflow/status/hugobatista/github-actions/ci.yml?label=CI)](https://go.hugobatista.com/github/github-actions/actions/workflows/ci.yml)
[![GitHub Tag](https://img.shields.io/github/v/tag/hugobatista/github-actions?logo=github&label=latest)](https://go.hugobatista.com/github/github-actions/releases)

Shared composite GitHub Actions for [hugobatista](https://github.com/hugobatista)
repositories.

## Available actions

### `resolve-python`

Resolves the Python floor from `pyproject.toml` (`requires-python`) and the
runtime from `.python-version`. It exports `PYTHON_FLOOR` and
`PYTHON_RUNTIME` to the workflow environment and exposes the values as
outputs.

## Usage

Pin the action to a full commit SHA. Renovate can update the SHA when a new
release is available.

```yaml
- name: Resolve Python versions
  id: python
  uses: hugobatista/github-actions/resolve-python@8671e59603ac685ea502f62c1860c27aab449e6d # v0.1.0
  with:
    pyproject-path: pyproject.toml
    python-version-file: .python-version

- name: Show the resolved versions
  run: |
    echo "floor=${{ steps.python.outputs.floor }}"
    echo "runtime=${{ steps.python.outputs.runtime }}"
```

For a monorepo, point the inputs at the Python subdirectory:

```yaml
with:
  pyproject-path: backend/pyproject.toml
  python-version-file: backend/.python-version
```

## Inputs

| Input | Required | Default | Description |
|-------|----------|---------|-------------|
| `pyproject-path` | No | `pyproject.toml` | Path to the Python project file. |
| `python-version-file` | No | `.python-version` | Path to the runtime version file. |

## Outputs

| Output | Description |
|--------|-------------|
| `floor` | Lower bound from `requires-python` (`X.Y`). |
| `runtime` | Version from `.python-version` (`X.Y` or `X.Y.Z`). |
| `different` | `true` when the runtime differs from the floor. |

## How it works

1. Reads `[project].requires-python` from the `pyproject.toml`.
2. Extracts the `>=X.Y` lower bound.
3. Reads `.python-version`; if the file is missing, uses the floor.
4. Writes `PYTHON_FLOOR` and `PYTHON_RUNTIME` to `GITHUB_ENV`.
5. Exposes `floor`, `runtime`, and `different` as action outputs.

The action fails with a clear error when `requires-python` has no `>=X.Y`
lower bound or when `.python-version` is not a valid Python version.

## Versioning

Releases use semantic versioning tags (`vX.Y.Z`). The current release is
`v0.1.0`. Consumers should pin a full commit SHA for security; the version
comment makes the release easy to identify. Breaking changes to the action
interface require a new major version once the project reaches `1.0.0`.

## Development

```bash
uv sync --group dev
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run actionlint
```

The action is composite and uses a standard-library Python script; there is
no build step.

### Local CI with act

Requires [act](https://github.com/nektos/act) and a modern runner image:

```bash
# One-time setup
act -P ubuntu-latest=catthehacker/ubuntu:act-latest
```

```bash
# Lint and tests (triggered on push)
act -P ubuntu-latest=catthehacker/ubuntu:act-latest -W .github/workflows/ci.yml

# Create draft release (workflow_dispatch — needs GITHUB_TOKEN)
act workflow_dispatch -W .github/workflows/create_draft_release.yml \
  -s GITHUB_TOKEN=<token>
```

Replace `<token>` with a GitHub classic PAT with `repo` scope.
