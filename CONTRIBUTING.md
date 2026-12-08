# Contributing to github-actions

Thank you for considering contributing to `github-actions`! Before diving in,
please read these guidelines carefully.

## Before You Write Any Code

**Open an issue first.** For anything beyond a small bug fix, typo, or
documentation improvement, please open an issue and wait for a response before
writing code. This can save you hours of work on something that won't be
merged.

If an issue already exists, comment on it to signal your intent so work isn't
duplicated.

## Pull Request Size

**Keep PRs small and focused on a single concern.**

- **Target under ~300 lines changed** (excluding lock files and generated code)
- **One PR = one thing.** Don't bundle a bug fix with a refactor with a new
  feature
- If your change is naturally large, break it into a chain of smaller PRs

PRs that are too large to review efficiently will be asked to be split.

## Prerequisites

- **Python** — see `pyproject.toml` for the supported floor
- **uv** (installed globally) — see
  [docs.astral.sh/uv](https://docs.astral.sh/uv/)

## Getting Started

1. **Fork the repository** on GitHub
2. **Clone your fork** locally:

   ```bash
   git clone https://github.com/YOUR_USERNAME/github-actions.git
   ```

3. **Create a branch** with a descriptive name:

   ```bash
   git checkout -b fix/description-of-fix
   # or
   git checkout -b feat/description-of-feature
   ```

4. **Install dependencies:**

   ```bash
   uv sync --group dev
   ```

5. **Make your changes** and validate before pushing:

   ```bash
   uv run pytest
   uv run ruff check .
   uv run ruff format --check .
   uv run mypy
   uv run actionlint
   ```

6. **Push and open a PR** against `main`, filling in the PR template
   completely.

## Dependency Updates

Dependency and runtime updates are managed by Renovate. See `renovate.json` and
the shared presets for the policy. Do not hardcode Python versions in
workflows.

## Release Process

1. Bump `[project].version` in `pyproject.toml`.
2. Run the `create_draft_release` workflow manually.
3. Review the draft release and publish it.

Publishing the draft creates the version tag. Do not publish a release without
maintainer approval.

## Response Time Expectations

Reviews may take a few days depending on availability. A PR sitting without a
response is not a rejection. Please feel free to leave a polite ping after a
week if there's been no activity.

## Thank You

Every contribution makes a real difference. Thank you for taking the time to
improve `github-actions`.
