"""N6: a secret value must never survive into a log line."""

from __future__ import annotations

import json
import logging

from storyline.logging import MASK, JsonFormatter, RedactingFilter, configure_logging, redact

# Assembled rather than written out, so no private-key literal exists in the repo —
# the detect-private-key hook is a gate we keep sharp rather than exclude a file from.
_PEM = "-----{} PRIVATE KEY-----"
FAKE_PRIVATE_KEY = f"{_PEM.format('BEGIN')}\nAAAA\nBBBB\n{_PEM.format('END')}"


def test_redacts_assignment_forms() -> None:
    assert "hunter2" not in redact("password=hunter2")
    assert "abc123" not in redact('{"api_key": "abc123"}')  # pragma: allowlist secret
    assert "xyz789" not in redact("client_secret = xyz789")
    assert MASK in redact("token=abc123")


def test_redacts_bearer_header() -> None:
    assert "ya29.abcdefghij" not in redact("Authorization: Bearer ya29.abcdefghij")


def test_redacts_private_key_block() -> None:
    assert "AAAA" not in redact(FAKE_PRIVATE_KEY)


def test_keeps_the_surrounding_message() -> None:
    assert "lane=audience" in redact("lane=audience token=abc123")


def test_filter_redacts_message_and_structured_fields() -> None:
    record = logging.LogRecord(
        name="t",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="calling youtube token=abc123",
        args=(),
        exc_info=None,
    )
    record.fields = {"youtube_api_key": "abc123", "lane": "creator"}  # pragma: allowlist secret
    RedactingFilter().filter(record)
    payload = json.loads(JsonFormatter().format(record))
    assert "abc123" not in json.dumps(payload)
    assert payload["lane"] == "creator"


def test_configure_logging_installs_one_redacting_handler() -> None:
    configure_logging("DEBUG")
    handlers = logging.getLogger().handlers
    assert len(handlers) == 1
    assert any(isinstance(f, RedactingFilter) for f in handlers[0].filters)
