"""N6, as a repository-wide check: no credential file and no .env is ever committed."""

from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

FORBIDDEN_SUFFIXES = (".pem", ".p12")
FORBIDDEN_NAMES = (".env",)
# A credential arrives as data, not as prose: the marker check applies to data files, so
# that a doc *about* service accounts does not trip it.
CREDENTIAL_MARKERS = ("service-account", "credentials", "-key")
DATA_SUFFIXES = (".json", ".yaml", ".yml", ".txt", ".ini", ".cfg")


def tracked_files() -> list[str]:
    result = subprocess.run(
        ["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True
    )
    return [line for line in result.stdout.splitlines() if line]


def test_no_credential_file_is_tracked() -> None:
    offenders = [
        path
        for path in tracked_files()
        if path.endswith(FORBIDDEN_SUFFIXES)
        or Path(path).name in FORBIDDEN_NAMES
        or (
            path.endswith(DATA_SUFFIXES)
            and any(marker in Path(path).name for marker in CREDENTIAL_MARKERS)
        )
    ]
    assert not offenders, f"N6: credential material must never be committed: {offenders}"


def test_env_example_carries_names_only() -> None:
    """Every assignment in .env.example is either empty or a Secret Manager name."""
    lines = (ROOT / ".env.example").read_text(encoding="utf-8").splitlines()
    for line in lines:
        stripped = line.split("#", 1)[0].strip()
        if "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        if not value:
            continue
        assert key.startswith("SECRET_NAME_") or key in {"APP_ENV", "LOG_LEVEL"}, (
            f".env.example must carry names only, found a value for {key}"
        )


def test_gitignore_covers_credential_patterns() -> None:
    ignored = (ROOT / ".gitignore").read_text(encoding="utf-8")
    for pattern in (".env", "*.pem", "*service-account*.json", "*credentials*.json"):
        assert pattern in ignored
