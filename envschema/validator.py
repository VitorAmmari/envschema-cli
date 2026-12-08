"""Core parser and typed validator for .env files."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

TRUE_VALUES = {"true", "1", "yes", "on"}
FALSE_VALUES = {"false", "0", "no", "off"}
VALID_TYPES = {"str", "int", "float", "bool", "url"}


@dataclass
class ValidationResult:
    """Result of validating an environment mapping against a schema."""

    errors: list[str] = field(default_factory=list)
    resolved: dict[str, Any] = field(default_factory=dict)

    @property
    def valid(self) -> bool:
        return len(self.errors) == 0


def _strip_quotes(raw_value: str) -> str:
    value = raw_value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        return value[1:-1]
    if " #" in value:
        value = value.split(" #", 1)[0].strip()
    return value


def parse_env_content(content: str) -> dict[str, str]:
    """Parse raw .env text into a key-value dictionary."""
    parsed: dict[str, str] = {}

    for line_number, raw_line in enumerate(content.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export ") :].strip()
        if "=" not in line:
            raise ValueError(f"Malformed line {line_number}: missing '=' separator.")

        key, raw_value = line.split("=", 1)
        key = key.strip()
        if not key:
            raise ValueError(f"Malformed line {line_number}: empty variable name.")

        parsed[key] = _strip_quotes(raw_value)

    return parsed


def parse_env_file(path: str | Path) -> dict[str, str]:
    """Read and parse a .env file from disk."""
    file_path = Path(path)
    return parse_env_content(file_path.read_text(encoding="utf-8"))


def _coerce_value(key: str, raw: str, rule: dict[str, Any]) -> tuple[Any, str | None]:
    expected_type = rule.get("type", "str")
    if expected_type not in VALID_TYPES:
        return None, f"{key}: unsupported schema type '{expected_type}'."

    if expected_type == "str":
        value: Any = raw
    elif expected_type == "int":
        try:
            value = int(raw)
        except ValueError:
            return None, f"{key}: expected int, got '{raw}'."
    elif expected_type == "float":
        try:
            value = float(raw)
        except ValueError:
            return None, f"{key}: expected float, got '{raw}'."
    elif expected_type == "bool":
        lowered = raw.lower()
        if lowered in TRUE_VALUES:
            value = True
        elif lowered in FALSE_VALUES:
            value = False
        else:
            return None, f"{key}: expected bool (true/false/1/0/yes/no), got '{raw}'."
    elif expected_type == "url":
        parsed_url = urlparse(raw)
        if not parsed_url.scheme or not parsed_url.netloc:
            return None, f"{key}: expected valid URL with scheme and host, got '{raw}'."
        value = raw

    if expected_type in {"int", "float"}:
        if "min" in rule and value < rule["min"]:
            return None, f"{key}: value {value} is below minimum {rule['min']}."
        if "max" in rule and value > rule["max"]:
            return None, f"{key}: value {value} exceeds maximum {rule['max']}."

    if "choices" in rule and value not in rule["choices"]:
        allowed = ", ".join(str(c) for c in rule["choices"])
        return None, f"{key}: value '{value}' not in allowed choices [{allowed}]."

    if "pattern" in rule and expected_type in {"str", "url"}:
        if re.fullmatch(rule["pattern"], str(value)) is None:
            return None, f"{key}: value '{value}' does not match pattern '{rule['pattern']}'."

    return value, None


def validate_env(
    env_vars: dict[str, str],
    schema: dict[str, dict[str, Any]],
    *,
    strict: bool = False,
) -> ValidationResult:
    """Validate an environment dictionary against a typed schema."""
    result = ValidationResult()

    for key, rule in schema.items():
        raw_value = env_vars.get(key)
        is_missing = raw_value is None or raw_value == ""

        if is_missing:
            if "default" in rule:
                result.resolved[key] = rule["default"]
            elif rule.get("required", False):
                result.errors.append(f"{key}: required variable is missing or empty.")
            continue

        coerced, error = _coerce_value(key, raw_value, rule)
        if error:
            result.errors.append(error)
        else:
            result.resolved[key] = coerced

    if strict:
        unknown_keys = sorted(set(env_vars.keys()) - set(schema.keys()))
        for key in unknown_keys:
            result.errors.append(f"{key}: undeclared variable is not allowed in strict mode.")

    return result