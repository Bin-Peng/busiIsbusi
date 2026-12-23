"""Redacted execution logging for ODE runs."""

from __future__ import annotations

import json
import os
from typing import Any

from .util import iso, redact_obj, redact_text, sanitize_external_text


class RunLogger:
    """Append-only JSONL log with all fields passed through redaction."""

    def __init__(self, log_path: str):
        self.path = log_path
        os.makedirs(os.path.dirname(os.path.abspath(log_path)), exist_ok=True)

    def log(self, event: str, **fields: Any) -> dict[str, Any]:
        record = {"ts": iso(), "event": event, **redact_obj(fields)}
        # Ensure external text fields never carry control characters.
        if isinstance(record.get("detail"), str):
            record["detail"] = sanitize_external_text(record["detail"])
        with open(self.path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        return record

    def info(self, event: str, detail: str = "", **fields: Any) -> dict[str, Any]:
        return self.log(event, detail=detail, **fields)

    def read_all(self) -> list[dict[str, Any]]:
        if not os.path.exists(self.path):
            return []
        out = []
        with open(self.path, "r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if line:
                    out.append(json.loads(line))
        return out


def safe_detail(text: str) -> str:
    return redact_text(text)

