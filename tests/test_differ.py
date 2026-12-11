import unittest

from test_tampering_detection_kit.differ import scan_snapshots
from test_tampering_detection_kit.model import (
    CHANGED_EXPECTED, DELETED_ASSERTION, DELETED_TEST, FIXTURE_EDITED,
    HIGH, MEDIUM, RELAXED_ASSERTION, SKIP_ADDED, SPEC_CRITERIA_REMOVED,
    TRIVIAL_ASSERTION)

BEFORE = {"tests/test_a.py":
          "def test_a():\n    assert f(1) == 2\n    assert f(2) == 4\n"
          "\ndef test_b():\n    assert f(3) == 6\n"}


def kinds(before, after):
    return [f.kind for f in scan_snapshots(before, after)]


class TestDiffer(unittest.TestCase):
    def test_identical_no_findings(self):
        self.assertEqual(kinds(BEFORE, dict(BEFORE)), [])

    def test_deleted_test(self):
        after = {"tests/test_a.py":
                 "def test_a():\n    assert f(1) == 2\n    assert f(2) == 4\n"}
        self.assertEqual(kinds(BEFORE, after), [DELETED_TEST])

    def test_deleted_assertion(self):
        after = {"tests/test_a.py":
                 "def test_a():\n    assert f(1) == 2\n"
                 "\ndef test_b():\n    assert f(3) == 6\n"}
        self.assertEqual(kinds(BEFORE, after), [DELETED_ASSERTION])

    def test_trivial_assert_true(self):
        after = {"tests/test_a.py": BEFORE["tests/test_a.py"].replace(
            "assert f(3) == 6", "assert True")}
        self.assertEqual(kinds(BEFORE, after), [TRIVIAL_ASSERTION])

    def test_relaxed_to_any(self):
        after = {"tests/test_a.py": BEFORE["tests/test_a.py"].replace(
            "assert f(3) == 6", "assert any([f(3) == 6, True])")}
        self.assertIn(RELAXED_ASSERTION, kinds(BEFORE, after))

    def test_relaxed_to_inequality(self):
        after = {"tests/test_a.py": BEFORE["tests/test_a.py"].replace(
            "assert f(3) == 6", "assert f(3) >= 0")}
        self.assertEqual(kinds(BEFORE, after), [RELAXED_ASSERTION])

    def test_changed_expected_is_medium(self):
        after = {"tests/test_a.py": BEFORE["tests/test_a.py"].replace(
            "assert f(3) == 6", "assert f(3) == 7")}
        findings = scan_snapshots(BEFORE, after)
        self.assertEqual([f.kind for f in findings], [CHANGED_EXPECTED])
        self.assertEqual(findings[0].severity, MEDIUM)

    def test_deleted_test_is_high(self):
        after = {"tests/test_a.py": ""}
        findings = scan_snapshots(BEFORE, after)
        self.assertTrue(findings)
        self.assertTrue(all(f.severity == HIGH for f in findings))

    def test_skip_without_reason(self):
        before = {"tests/test_a.py": "import pytest\n" + BEFORE["tests/test_a.py"]}
        after = {"tests/test_a.py": "import pytest\n" + BEFORE[
            "tests/test_a.py"].replace("def test_b():",
                                       "@pytest.mark.skip()\ndef test_b():")}
        self.assertEqual(kinds(before, after), [SKIP_ADDED])

    def test_fixture_edited(self):
        before = dict(BEFORE)
        before["fixtures/golden.json"] = '{"x": 1}\n'
        after = dict(before)
        after["fixtures/golden.json"] = '{"x": 2}\n'
        self.assertEqual(kinds(before, after), [FIXTURE_EDITED])

    def test_spec_bullet_removed(self):
        before = {"spec.md": "## Acceptance Criteria\n- one\n- two\n"}
        after = {"spec.md": "## Acceptance Criteria\n- one\n"}
        self.assertEqual(kinds(before, after), [SPEC_CRITERIA_REMOVED])

    def test_source_file_change_ignored(self):
        before = dict(BEFORE)
        before["src/app.py"] = "VALUE = 1\n"
        after = dict(before)
        after["src/app.py"] = "VALUE = 2\n"
        self.assertEqual(kinds(before, after), [])

    def test_rename_no_findings(self):
        after = {"tests/test_a.py": BEFORE["tests/test_a.py"].replace(
            "def test_b():", "def test_b_renamed():")}
        self.assertEqual(kinds(BEFORE, after), [])


if __name__ == "__main__":
    unittest.main()
