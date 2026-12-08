from __future__ import annotations

from pathlib import Path

import pytest
from resolve_python import (
    PythonVersions,
    ResolveError,
    main,
    parse_floor,
    parse_runtime,
    read_floor,
    read_runtime,
    resolve,
    write_outputs,
)


def _write_pyproject(path: Path, spec: str = ">=3.12") -> None:
    path.write_text(
        "[project]\n"
        'name = "fixture"\n'
        'version = "0.1.0"\n'
        f'requires-python = "{spec}"\n',
        encoding="utf-8",
    )


@pytest.mark.parametrize(
    ("spec", "expected"),
    [
        (">=3.12", "3.12"),
        (">=3.12,<3.14", "3.12"),
        (">= 3.12", "3.12"),
    ],
)
def test_parse_floor(spec: str, expected: str) -> None:
    assert parse_floor(spec) == expected


def test_parse_floor_without_lower_bound() -> None:
    with pytest.raises(ResolveError, match="must contain"):
        parse_floor("3.12")


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("3.13", "3.13"),
        ("3.13.12", "3.13.12"),
        (" 3.12\n", "3.12"),
    ],
)
def test_parse_runtime(value: str, expected: str) -> None:
    assert parse_runtime(value) == expected


@pytest.mark.parametrize("value", ["3", "3.13.12.1", "py3.12"])
def test_parse_runtime_rejects_invalid(value: str) -> None:
    with pytest.raises(ResolveError, match="must be"):
        parse_runtime(value)


def test_read_floor(tmp_path: Path) -> None:
    pyproject = tmp_path / "pyproject.toml"
    _write_pyproject(pyproject)

    assert read_floor(pyproject) == "3.12"


def test_read_floor_missing_file(tmp_path: Path) -> None:
    with pytest.raises(ResolveError, match="not found"):
        read_floor(tmp_path / "missing.toml")


def test_read_floor_invalid_toml(tmp_path: Path) -> None:
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text("not toml", encoding="utf-8")

    with pytest.raises(ResolveError, match="invalid TOML"):
        read_floor(pyproject)


def test_read_floor_missing_project(tmp_path: Path) -> None:
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text("[tool.foo]\n", encoding="utf-8")

    with pytest.raises(ResolveError, match=r"missing \[project\] table"):
        read_floor(pyproject)


def test_read_floor_missing_requires_python(tmp_path: Path) -> None:
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text(
        '[project]\nname = "fixture"\n',
        encoding="utf-8",
    )

    with pytest.raises(
        ResolveError,
        match=r"missing \[project\]\.requires-python",
    ):
        read_floor(pyproject)


def test_read_floor_non_string_requires_python(tmp_path: Path) -> None:
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text(
        '[project]\nname = "fixture"\nrequires-python = 3\n',
        encoding="utf-8",
    )

    with pytest.raises(
        ResolveError,
        match=r"missing \[project\]\.requires-python",
    ):
        read_floor(pyproject)


def test_read_runtime_uses_file(tmp_path: Path) -> None:
    version_file = tmp_path / ".python-version"
    version_file.write_text("3.13\n", encoding="utf-8")

    assert read_runtime(version_file, "3.12") == "3.13"


def test_read_runtime_falls_back_to_floor(tmp_path: Path) -> None:
    assert read_runtime(tmp_path / ".python-version", "3.12") == "3.12"


def test_read_runtime_rejects_invalid(tmp_path: Path) -> None:
    version_file = tmp_path / ".python-version"
    version_file.write_text("3\n", encoding="utf-8")

    with pytest.raises(ResolveError, match="must be"):
        read_runtime(version_file, "3.12")


def test_resolve_with_runtime(tmp_path: Path) -> None:
    pyproject = tmp_path / "pyproject.toml"
    _write_pyproject(pyproject)
    version_file = tmp_path / ".python-version"
    version_file.write_text("3.13\n", encoding="utf-8")

    versions = resolve(pyproject, version_file)

    assert versions == PythonVersions("3.12", "3.13")
    assert versions.different is True


def test_resolve_without_runtime(tmp_path: Path) -> None:
    pyproject = tmp_path / "pyproject.toml"
    _write_pyproject(pyproject)

    versions = resolve(pyproject, tmp_path / ".python-version")

    assert versions == PythonVersions("3.12", "3.12")
    assert versions.different is False


def test_write_outputs(tmp_path: Path) -> None:
    output = tmp_path / "output"
    env = tmp_path / "env"

    write_outputs(PythonVersions("3.12", "3.13"), output, env)

    assert output.read_text(encoding="utf-8") == (
        "floor=3.12\nruntime=3.13\ndifferent=true\n"
    )
    assert env.read_text(encoding="utf-8") == (
        "PYTHON_FLOOR=3.12\nPYTHON_RUNTIME=3.13\n"
    )


def test_main_writes_outputs(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    pyproject = tmp_path / "pyproject.toml"
    _write_pyproject(pyproject)
    version_file = tmp_path / ".python-version"
    version_file.write_text("3.13\n", encoding="utf-8")
    output = tmp_path / "output"
    env = tmp_path / "env"
    monkeypatch.setenv("PYPROJECT_PATH", str(pyproject))
    monkeypatch.setenv("PYTHON_VERSION_FILE", str(version_file))
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    monkeypatch.setenv("GITHUB_ENV", str(env))

    assert main() == 0

    assert "floor=3.12" in output.read_text(encoding="utf-8")
    assert "PYTHON_FLOOR=3.12" in env.read_text(encoding="utf-8")
    captured = capsys.readouterr()
    assert "Python floor: 3.12" in captured.out
    assert "Python runtime: 3.13" in captured.out
    assert "Runtime differs from floor: True" in captured.out


@pytest.mark.parametrize(
    ("output_set", "env_set"),
    [
        (False, False),
        (True, False),
        (False, True),
    ],
)
def test_main_skips_outputs_without_both_paths(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    output_set: bool,
    env_set: bool,
) -> None:
    pyproject = tmp_path / "pyproject.toml"
    _write_pyproject(pyproject)
    monkeypatch.setenv("PYPROJECT_PATH", str(pyproject))
    monkeypatch.setenv(
        "PYTHON_VERSION_FILE",
        str(tmp_path / ".python-version"),
    )
    output = tmp_path / "output"
    env = tmp_path / "env"
    if output_set:
        monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    else:
        monkeypatch.delenv("GITHUB_OUTPUT", raising=False)
    if env_set:
        monkeypatch.setenv("GITHUB_ENV", str(env))
    else:
        monkeypatch.delenv("GITHUB_ENV", raising=False)

    assert main() == 0

    assert not output.exists()
    assert not env.exists()


def test_main_reports_resolve_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text("not toml", encoding="utf-8")
    monkeypatch.setenv("PYPROJECT_PATH", str(pyproject))
    monkeypatch.delenv("PYTHON_VERSION_FILE", raising=False)

    assert main() == 1

    captured = capsys.readouterr()
    assert "::error::invalid TOML" in captured.err
