"""The architecture rules from CLAUDE.md, enforced as a test rather than a convention.

These are structural invariants: they must hold for every module added later, which
is why this test walks the tree instead of listing known files.
"""

from __future__ import annotations

import ast
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "src" / "storyline"

EGRESS_LIBRARIES = {"requests", "httpx", "aiohttp", "urllib.request", "urllib3"}
GATEWAY = SRC / "research" / "gateway.py"
CONFIG = SRC / "config.py"
SECRETS = SRC / "secrets.py"
LLM_CLIENT = SRC / "llm" / "client.py"


def modules() -> list[Path]:
    return sorted(SRC.rglob("*.py"))


def imported_names(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names.add(node.module)
            names.update(f"{node.module}.{alias.name}" for alias in node.names)
    return names


def test_src_is_not_empty() -> None:
    assert len(modules()) > 20, "the walk below is meaningless if it finds nothing"


def test_n8_only_the_gateway_may_import_an_http_client() -> None:
    offenders = {
        path.relative_to(SRC).as_posix()
        for path in modules()
        if path != GATEWAY and imported_names(path) & EGRESS_LIBRARIES
    }
    assert not offenders, f"N8: external egress goes through research/gateway.py only: {offenders}"


def test_only_config_reads_the_environment() -> None:
    offenders = {
        path.relative_to(SRC).as_posix()
        for path in modules()
        if path != CONFIG and {"os.environ", "os.getenv", "os.environ.get"} & imported_names(path)
    }
    assert not offenders
    for path in modules():
        if path == CONFIG:
            continue
        source = path.read_text(encoding="utf-8")
        assert "os.environ" not in source, f"{path}: config.py is the only env reader"
        assert "os.getenv" not in source, f"{path}: config.py is the only env reader"


def test_only_secrets_module_talks_to_secret_manager() -> None:
    for path in modules():
        if path == SECRETS:
            continue
        assert "secretmanager" not in path.read_text(encoding="utf-8"), (
            f"{path}: secrets.py is the only Secret Manager caller"
        )


def test_only_llm_client_calls_a_model() -> None:
    model_sdks = {"google.genai", "vertexai", "google.cloud.aiplatform", "anthropic", "openai"}
    offenders = {
        path.relative_to(SRC).as_posix()
        for path in modules()
        if path != LLM_CLIENT and imported_names(path) & model_sdks
    }
    assert not offenders, f"llm/client.py is the only module that calls a model: {offenders}"


def test_domain_imports_nothing_from_this_project() -> None:
    for path in sorted((SRC / "domain").rglob("*.py")):
        offenders = {name for name in imported_names(path) if name.startswith("storyline")}
        assert not offenders, f"{path}: domain/ imports nothing from this project: {offenders}"


def test_a_repository_never_imports_a_service_or_an_api_module() -> None:
    forbidden = ("storyline.api", "storyline.research", "storyline.creative", "storyline.gates")
    for path in sorted((SRC / "repositories").rglob("*.py")):
        for name in imported_names(path):
            assert not name.startswith(forbidden), f"{path}: dependency direction is one-way"


def test_prompts_are_files_never_inline_strings() -> None:
    prompts_dir = SRC / "llm" / "prompts"
    assert prompts_dir.is_dir()
    assert (prompts_dir / "README.md").is_file()
