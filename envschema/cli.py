"""Command-line interface for envschema-cli."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .validator import parse_env_file, validate_env


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="envschema",
        description="Validate .env files against typed JSON schemas.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    subparsers = parser.add_subparsers(dest="command", required=True)

    check_parser = subparsers.add_parser("check", help="Validate a .env file against a schema.")
    check_parser.add_argument("--env", default=".env", help="Path to the .env file (default: .env)")
    check_parser.add_argument(
        "--schema",
        default="env.schema.json",
        help="Path to the JSON schema file (default: env.schema.json)",
    )
    check_parser.add_argument(
        "--strict",
        action="store_true",
        help="Fail when undeclared variables exist in the .env file.",
    )
    check_parser.add_argument(
        "--json",
        dest="as_json",
        action="store_true",
        help="Output validation result as JSON.",
    )

    return parser


def run_check(env_path: str, schema_path: str, strict: bool, as_json: bool) -> int:
    try:
        env_vars = parse_env_file(env_path)
        schema = json.loads(Path(schema_path).read_text(encoding="utf-8"))
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        if as_json:
            print(json.dumps({"valid": False, "errors": [str(exc)]}, indent=2))
        else:
            print(f"Error: {exc}", file=sys.stderr)
        return 2

    if not isinstance(schema, dict):
        msg = "Schema root must be a JSON object mapping variable names to rules."
        if as_json:
            print(json.dumps({"valid": False, "errors": [msg]}, indent=2))
        else:
            print(f"Error: {msg}", file=sys.stderr)
        return 2

    result = validate_env(env_vars, schema, strict=strict)

    if as_json:
        print(
            json.dumps(
                {"valid": result.valid, "errors": result.errors, "checked_keys": len(schema)},
                indent=2,
            )
        )
    elif result.valid:
        print(f"OK: {env_path} passed schema validation ({len(schema)} rules checked).")
    else:
        print(f"FAILED: {len(result.errors)} validation error(s) found:", file=sys.stderr)
        for err in result.errors:
            print(f"  - {err}", file=sys.stderr)

    return 0 if result.valid else 1


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "check":
        return run_check(args.env, args.schema, args.strict, args.as_json)

    return 2


if __name__ == "__main__":
    raise SystemExit(main())