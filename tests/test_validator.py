import unittest

from envschema.validator import parse_env_content, validate_env


class TestEnvSchemaValidator(unittest.TestCase):
    def test_parse_env_content_handles_quotes_comments_and_export(self) -> None:
        raw = """
        # Database config
        export PORT=8080 # inline comment
        APP_NAME="envschema demo"
        SECRET='s3cr3t#value'
        """
        parsed = parse_env_content(raw)
        self.assertEqual(parsed["PORT"], "8080")
        self.assertEqual(parsed["APP_NAME"], "envschema demo")
        self.assertEqual(parsed["SECRET"], "s3cr3t#value")

    def test_valid_env_passes_and_applies_defaults(self) -> None:
        schema = {
            "PORT": {"type": "int", "required": True, "min": 1, "max": 65535},
            "DEBUG": {"type": "bool", "default": False},
            "API_URL": {"type": "url", "required": True},
            "ENV": {"type": "str", "choices": ["dev", "staging", "prod"], "required": True},
        }
        env = {
            "PORT": "8000",
            "API_URL": "https://api.example.com",
            "ENV": "prod",
        }
        result = validate_env(env, schema)
        self.assertTrue(result.valid)
        self.assertEqual(result.resolved["PORT"], 8000)
        self.assertIs(result.resolved["DEBUG"], False)

    def test_missing_required_and_invalid_types_fail(self) -> None:
        schema = {
            "PORT": {"type": "int", "required": True, "min": 1024},
            "DEBUG": {"type": "bool", "required": True},
            "API_URL": {"type": "url", "required": True},
            "TOKEN": {"type": "str", "required": True},
        }
        env = {
            "PORT": "80",
            "DEBUG": "maybe",
            "API_URL": "not-a-url",
        }
        result = validate_env(env, schema)
        self.assertFalse(result.valid)
        self.assertEqual(len(result.errors), 4)

    def test_strict_mode_flags_unknown_variables(self) -> None:
        schema = {"ENV": {"type": "str", "required": True}}
        env = {"ENV": "dev", "EXTRA_KEY": "unexpected"}
        result = validate_env(env, schema, strict=True)
        self.assertFalse(result.valid)
        self.assertIn("EXTRA_KEY", result.errors[0])


if __name__ == "__main__":
    unittest.main()