"""JSON Schema loading and validation using only the Python standard library."""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any


SCHEMA_DIR = Path(__file__).resolve().parent.parent / "schemas"

SCHEMA_FILES = {
    "task": "task.schema.json",
    "result": "result.schema.json",
    "evidence": "evidence.schema.json",
    "candidate": "candidate.schema.json",
    "decision": "decision.schema.json",
}


class SchemaValidationError(ValueError):
    """Raised when a protocol payload does not match its schema."""

    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("; ".join(errors[:8]))


@lru_cache(maxsize=16)
def load_schema(name: str) -> dict[str, Any]:
    filename = SCHEMA_FILES.get(name, name)
    path = SCHEMA_DIR / filename
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _type_matches(value: Any, expected: str) -> bool:
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    if expected == "string":
        return isinstance(value, str)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "null":
        return value is None
    return False


def _validate(value: Any, schema: dict[str, Any], path: str, errors: list[str]) -> None:
    if "$ref" in schema:
        ref = schema["$ref"]
        if ref.startswith("evidence.schema.json"):
            _validate(value, load_schema("evidence"), path, errors)
            return
        errors.append(f"{path}: unsupported $ref {ref}")
        return

    expected_type = schema.get("type")
    if expected_type is not None:
        types = expected_type if isinstance(expected_type, list) else [expected_type]
        if not any(_type_matches(value, t) for t in types):
            errors.append(f"{path}: expected type {types}, got {type(value).__name__}")
            return

    if "const" in schema and value != schema["const"]:
        errors.append(f"{path}: must equal {schema['const']!r}")

    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: value {value!r} not in enum {schema['enum']}")

    if isinstance(value, str):
        if "minLength" in schema and len(value) < schema["minLength"]:
            errors.append(f"{path}: string shorter than minLength {schema['minLength']}")
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            errors.append(f"{path}: string longer than maxLength {schema['maxLength']}")
        if "pattern" in schema and not re.search(schema["pattern"], value):
            errors.append(f"{path}: does not match pattern {schema['pattern']}")

    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            errors.append(f"{path}: below minimum {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            errors.append(f"{path}: above maximum {schema['maximum']}")

    if isinstance(value, dict):
        for required in schema.get("required", []):
            if required not in value:
                errors.append(f"{path}: missing required field '{required}'")
        properties = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            for key in value:
                if key not in properties:
                    errors.append(f"{path}: unexpected field '{key}'")
        for key, subschema in properties.items():
            if key in value:
                _validate(value[key], subschema, f"{path}.{key}", errors)

    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            errors.append(f"{path}: fewer than minItems {schema['minItems']}")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            errors.append(f"{path}: more than maxItems {schema['maxItems']}")
        item_schema = schema.get("items")
        if isinstance(item_schema, dict):
            for index, item in enumerate(value):
                _validate(item, item_schema, f"{path}[{index}]", errors)

    if "anyOf" in schema:
        branch_errors = []
        for branch in schema["anyOf"]:
            current: list[str] = []
            _validate(value, branch, path, current)
            if not current:
                break
            branch_errors.append(current)
        else:
            errors.append(f"{path}: did not match any anyOf branch")


def validate_with_schema(name: str, value: Any) -> list[str]:
    errors: list[str] = []
    _validate(value, load_schema(name), "$", errors)
    return errors


def validate(name: str, value: Any) -> None:
    errors = validate_with_schema(name, value)
    if errors:
        raise SchemaValidationError(errors)


def validate_task(value: Any) -> None:
    validate("task", value)


def validate_result(value: Any) -> None:
    validate("result", value)


def validate_evidence(value: Any) -> None:
    validate("evidence", value)


def validate_candidate(value: Any) -> None:
    validate("candidate", value)


def validate_decision(value: Any) -> None:
    validate("decision", value)

