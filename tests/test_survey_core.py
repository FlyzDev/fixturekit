import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("survey_core", Path(__file__).resolve().parents[1] / "scripts/survey_core.py")
survey_core = importlib.util.module_from_spec(spec)
spec.loader.exec_module(survey_core)


class SurveyTests(unittest.TestCase):
    def test_inventory(self):
        rows = survey_core.survey([
            "homeassistant/components/demo/manifest.json",
            "homeassistant/components/demo/diagnostics.py",
            "tests/components/demo/test_diagnostics.py",
            "tests/components/demo/fixtures/x.json",
            "tests/components/demo/fixtures/sub/x.xml",
            "tests/components/demo/notfixtures/x.json",
            "homeassistant/components/empty/manifest.json",
            "tests/components/unknown/fixtures/x.json",
        ])
        self.assertEqual(rows, [
            {"domain": "demo", "diagnostics": True, "diagnostics_test": True,
             "fixture_files": 2, "json_fixtures": 1, "other_fixtures": 1},
            {"domain": "empty", "diagnostics": False, "diagnostics_test": False,
             "fixture_files": 0, "json_fixtures": 0, "other_fixtures": 0},
        ])
