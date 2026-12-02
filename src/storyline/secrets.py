"""The only module that talks to Secret Manager.

Values are fetched at startup, cached in memory for the life of the process, and
never written to disk, logged, or placed in an exception message. A missing
required secret raises; it never resolves to an empty string.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Protocol


class SecretMissingError(RuntimeError):
    """A required secret could not be resolved. Carries the name, never a value."""

    def __init__(self, name: str) -> None:
        super().__init__(f"secret {name!r} could not be resolved from Secret Manager")
        self.name = name


class SecretBackend(Protocol):
    """The slice of Secret Manager we depend on, so tests can substitute a fake."""

    def access(self, project_id: str, name: str) -> str: ...


class SecretManagerBackend:
    """Reads the `latest` version of a secret using Application Default Credentials."""

    def access(self, project_id: str, name: str) -> str:
        # The versioned package, not the `google.cloud.secretmanager` alias: the alias is
        # an untyped namespace attribute and does not type-check under --strict.
        from google.cloud import secretmanager_v1

        client = secretmanager_v1.SecretManagerServiceClient()
        path = f"projects/{project_id}/secrets/{name}/versions/latest"
        response = client.access_secret_version(request={"name": path})
        payload: bytes = response.payload.data
        return payload.decode("utf-8")


class SecretStore:
    """In-memory cache of resolved secret values, keyed by Secret Manager name."""

    def __init__(self, project_id: str, backend: SecretBackend | None = None) -> None:
        self._project_id = project_id
        self._backend: SecretBackend = backend or SecretManagerBackend()
        self._cache: dict[str, str] = {}

    def prefetch(self, names: Iterable[str]) -> None:
        """Resolve every name at startup so a missing secret fails before serving."""
        for name in names:
            self.get(name)

    def get(self, name: str) -> str:
        """Return a secret value, from cache when already resolved."""
        if name in self._cache:
            return self._cache[name]
        try:
            value = self._backend.access(self._project_id, name)
        except Exception as exc:  # the cause text could contain the value; it is never re-raised
            raise SecretMissingError(name) from exc
        if not value:
            raise SecretMissingError(name)
        self._cache[name] = value
        return value

    @property
    def resolved_names(self) -> tuple[str, ...]:
        """Names currently cached. Diagnostics only — never the values."""
        return tuple(sorted(self._cache))
