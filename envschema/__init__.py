"""Zero-dependency .env schema validation library."""

from .validator import ValidationResult, parse_env_content, parse_env_file, validate_env

__all__ = [
    "ValidationResult",
    "parse_env_content",
    "parse_env_file",
    "validate_env",
]
__version__ = "1.0.0"