import os
import tempfile
import unittest
from pathlib import Path

from vitalog import config
from vitalog.cli import build_parser, main


class CliTest(unittest.TestCase):
    def test_help_without_command_returns_zero(self):
        self.assertEqual(main([]), 0)

    def test_parser_builds(self):
        self.assertEqual(build_parser().prog, "vitalog")


class ConfigTest(unittest.TestCase):
    def test_load_env_does_not_override_existing(self):
        with tempfile.TemporaryDirectory() as tmp:
            env_file = Path(tmp) / ".env"
            env_file.write_text("# Kommentar\nVITALOG_TEST_A=eins\nVITALOG_TEST_B='zwei'\n", encoding="utf-8")
            os.environ["VITALOG_TEST_A"] = "bleibt"
            try:
                config.load_env(env_file)
                self.assertEqual(os.environ["VITALOG_TEST_A"], "bleibt")
                self.assertEqual(os.environ["VITALOG_TEST_B"], "zwei")
            finally:
                os.environ.pop("VITALOG_TEST_A", None)
                os.environ.pop("VITALOG_TEST_B", None)

    def test_require_missing_raises(self):
        os.environ.pop("VITALOG_NICHT_DA", None)
        with self.assertRaises(RuntimeError):
            config.require("VITALOG_NICHT_DA")


if __name__ == "__main__":
    unittest.main()
