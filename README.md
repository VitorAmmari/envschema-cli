# envschema-cli

A lightweight, zero-dependency Python CLI and library to validate `.env` files against strict typed schemas during local development and CI/CD runs.

## Why envschema-cli?

Silent configuration errors—missing keys, malformed URLs, or wrong numeric ranges—often surface only after deployment. `envschema-cli` catches them deterministically before your build or container starts, using only the Python standard library.

## Features

- **Zero external dependencies** (Python 3.10+ standard library only)
- **Strict type validation:** `str`, `int`, `float`, `bool`, and `url`
- **Constraint rules:** `required`, `default`, `min`, `max`, `choices`, and regex `pattern`
- **Strict mode:** optionally fail when undeclared variables are present
- **CI-friendly output:** clear exit codes (`0` valid, `1` validation error, `2` I/O or schema error) and `--json` output

## Installation

```bash
pip install -e .