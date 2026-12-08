"""Resolve Python floor and runtime versions for GitHub Actions."""

from __future__ import annotations

import os
import re
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

_FLOOR_PATTERN = re.compile(r">=\s*(\d+\.\d+)")
_RUNTIME_PATTERN = re.compile(r"\d+\.\d+(?:\.\d+)?")


class ResolveError(ValueError):
    """Raised when Python versions cannot be resolved."""


@dataclass(frozen=True)
class PythonVersions:
    """Resolved Python floor and runtime."""

    floor: str
    runtime: str

    @property
    def different(self) -> bool:
        """Return whether the runtime differs from the floor."""
        return self.runtime != self.floor


def parse_floor(spec: str) -> str:
    """Extract the ``>=X.Y`` lower bound from a requires-python spec."""
    match = _FLOOR_PATTERN.search(spec)
    if match is None:
        msg = f"requires-python must contain >=X.Y, got {spec!r}"
        raise ResolveError(msg)
    return match.group(1)


def parse_runtime(value: str) -> str:
    """Validate a .python-version value."""
    runtime = value.strip()
    if _RUNTIME_PATTERN.fullmatch(runtime) is None:
        msg = f".python-version must be X.Y or X.Y.Z, got {value!r}"
        raise ResolveError(msg)
    return runtime


def read_floor(pyproject_path: Path) -> str:
    """Read the Python floor from pyproject.toml."""
    try:
        with pyproject_path.open("rb") as handle:
            data = tomllib.load(handle)
    except FileNotFoundError as exc:
        msg = f"pyproject.toml not found: {pyproject_path}"
        raise ResolveError(msg) from exc
    except tomllib.TOMLDecodeError as exc:
        msg = f"invalid TOML in {pyproject_path}: {exc}"
        raise ResolveError(msg) from exc

    project = data.get("project")
    if not isinstance(project, dict):
        msg = f"missing [project] table in {pyproject_path}"
        raise ResolveError(msg)

    spec = project.get("requires-python")
    if not isinstance(spec, str):
        msg = f"missing [project].requires-python in {pyproject_path}"
        raise ResolveError(msg)
    return parse_floor(spec)


def read_runtime(version_file: Path, floor: str) -> str:
    """Read the runtime from .python-version, falling back to the floor."""
    if not version_file.exists():
        return floor
    return parse_runtime(version_file.read_text(encoding="utf-8"))


def resolve(pyproject_path: Path, version_file: Path) -> PythonVersions:
    """Resolve the floor and runtime for a project."""
    floor = read_floor(pyproject_path)
    runtime = read_runtime(version_file, floor)
    return PythonVersions(floor=floor, runtime=runtime)


def write_outputs(
    versions: PythonVersions,
    output_path: Path,
    env_path: Path,
) -> None:
    """Write GitHub Actions outputs and environment variables."""
    with output_path.open("a", encoding="utf-8") as handle:
        handle.write(f"floor={versions.floor}\n")
        handle.write(f"runtime={versions.runtime}\n")
        handle.write(f"different={str(versions.different).lower()}\n")
    with env_path.open("a", encoding="utf-8") as handle:
        handle.write(f"PYTHON_FLOOR={versions.floor}\n")
        handle.write(f"PYTHON_RUNTIME={versions.runtime}\n")


def main() -> int:
    """Run the action from environment variables."""
    pyproject_path = Path(os.environ.get("PYPROJECT_PATH", "pyproject.toml"))
    version_file = Path(
        os.environ.get("PYTHON_VERSION_FILE", ".python-version")
    )
    try:
        versions = resolve(pyproject_path, version_file)
    except ResolveError as exc:
        print(f"::error::{exc}", file=sys.stderr)
        return 1

    print(f"Python floor: {versions.floor}")
    print(f"Python runtime: {versions.runtime}")
    print(f"Runtime differs from floor: {versions.different}")

    output_path = os.environ.get("GITHUB_OUTPUT")
    env_path = os.environ.get("GITHUB_ENV")
    if output_path and env_path:
        write_outputs(versions, Path(output_path), Path(env_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
