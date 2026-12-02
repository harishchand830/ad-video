"""secrets.py caches values in memory, fails loudly, and leaks nothing."""

from __future__ import annotations

import pytest

from storyline.secrets import SecretMissingError, SecretStore

VALUE = "resolved-value-not-a-real-credential"


class FakeBackend:
    def __init__(self, values: dict[str, str]) -> None:
        self.values = values
        self.calls: list[str] = []

    def access(self, project_id: str, name: str) -> str:
        self.calls.append(name)
        if name not in self.values:
            raise KeyError(name)
        return self.values[name]


def test_resolves_and_caches() -> None:
    backend = FakeBackend({"youtube-api-key": VALUE})
    store = SecretStore("p", backend)
    assert store.get("youtube-api-key") == VALUE
    assert store.get("youtube-api-key") == VALUE
    assert backend.calls == ["youtube-api-key"], "a cached secret must not be re-fetched"


def test_missing_secret_raises_rather_than_returning_empty() -> None:
    store = SecretStore("p", FakeBackend({}))
    with pytest.raises(SecretMissingError):
        store.get("meta-ad-library-token")


def test_empty_value_is_treated_as_missing() -> None:
    store = SecretStore("p", FakeBackend({"reddit-client-secret": ""}))
    with pytest.raises(SecretMissingError):
        store.get("reddit-client-secret")


def test_error_carries_the_name_and_not_the_value() -> None:
    store = SecretStore("p", FakeBackend({"x": VALUE}))
    with pytest.raises(SecretMissingError) as exc:
        store.prefetch(["x", "missing-one"])
    assert exc.value.name == "missing-one"
    assert VALUE not in str(exc.value)


def test_prefetch_resolves_every_name() -> None:
    backend = FakeBackend({"a": "1", "b": "2"})
    store = SecretStore("p", backend)
    store.prefetch(["a", "b"])
    assert store.resolved_names == ("a", "b")
