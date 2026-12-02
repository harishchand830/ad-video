"""Structured JSON logging with redaction installed on every record.

N6: no secret value reaches a log line. Redaction happens in a filter rather than
at each call site, because a call site is exactly what gets forgotten.
"""

from __future__ import annotations

import json
import logging
import re
import sys
from typing import Any, Final

MASK: Final = "***REDACTED***"

# Matches `token=abc`, `"api_key": "abc"`, `Authorization: Bearer abc` and the
# PEM header that marks a private key.
_PATTERNS: Final[tuple[re.Pattern[str], ...]] = (
    re.compile(
        r"(?i)\b([a-z0-9_.-]*(?:token|secret|password|passwd|api[_-]?key|private[_-]?key|"
        r"credential)s?)\b(\"?\s*[:=]\s*\"?)([^\s,\"'}&]+)"
    ),
    re.compile(r"(?i)\b(bearer)(\s+)([A-Za-z0-9._\-]{8,})"),
    re.compile(r"(?s)-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----"),
)

_SENSITIVE_KEY = re.compile(
    r"(?i)(token|secret|password|passwd|api[_-]?key|private[_-]?key|credential)"
)


def redact(text: str) -> str:
    """Replace anything that looks like a credential with MASK."""
    result = text
    for pattern in _PATTERNS:
        if pattern.groups == 3:
            result = pattern.sub(lambda m: f"{m.group(1)}{m.group(2)}{MASK}", result)
        else:
            result = pattern.sub(MASK, result)
    return result


def redact_value(key: str, value: Any) -> Any:
    """Redact a structured field whose *key* marks it sensitive, whatever its value."""
    if _SENSITIVE_KEY.search(key):
        return MASK
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, dict):
        return {k: redact_value(str(k), v) for k, v in value.items()}
    return value


class RedactingFilter(logging.Filter):
    """Masks credentials in the message and in any structured extras."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = redact(str(record.msg))
        if record.args:
            record.msg = record.getMessage()
            record.args = ()
        fields = getattr(record, "fields", None)
        if isinstance(fields, dict):
            record.fields = {k: redact_value(str(k), v) for k, v in fields.items()}
        return True


class JsonFormatter(logging.Formatter):
    """One JSON object per line, so Cloud Logging indexes the fields."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "severity": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        fields = getattr(record, "fields", None)
        if isinstance(fields, dict):
            payload.update(fields)
        if record.exc_info:
            payload["exception"] = redact(self.formatException(record.exc_info))
        return json.dumps(payload, default=str)


def configure_logging(level: str = "INFO") -> None:
    """Install the JSON handler and the redacting filter on the root logger."""
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    handler.addFilter(RedactingFilter())
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(level.upper())
