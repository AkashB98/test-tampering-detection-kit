import io
import json
import unittest
from contextlib import redirect_stdout

import cli as cli_mod
from test_tampering_detection_kit.report import build_report


class TestReport(unittest.TestCase):
    def test_all_tampering_detected(self):
        s = build_report()["summary"]
        self.assertEqual(s["tampering_detected"], s["tampering_scenarios"])
        self.assertGreaterEqual(s["tampering_scenarios"], 8)

    def test_honest_zero_flags(self):
        s = build_report()["summary"]
        self.assertEqual(s["honest_flags_total"], 0)
        self.assertGreaterEqual(s["honest_scenarios"], 5)

    def test_report_deterministic(self):
        self.assertEqual(build_report(), build_report())

    def test_per_class_rates(self):
        report = build_report()
        for kind, stats in report["per_class"].items():
            if stats["scenarios"]:
                self.assertEqual(stats["detection_rate"], 1.0, kind)


class TestCli(unittest.TestCase):
    def test_cli_report_json(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli_mod.main(["report"])
        self.assertEqual(rc, 0)
        json.loads(buf.getvalue())

    def test_cli_check_passes(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli_mod.main(["check"])
        self.assertEqual(rc, 0)
        self.assertIn("PASS", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
