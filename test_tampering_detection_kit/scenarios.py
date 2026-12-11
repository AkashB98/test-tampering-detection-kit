"""Golden scenarios: planted tampering per class + honest-refactor controls.

Every scenario is a (before, after) pair of synthetic snapshots —
{filename: source text} dicts with invented code only.
`expected` is the set of finding kinds a correct scanner must produce;
honest controls expect the empty set (zero flags).
"""
from .model import (CHANGED_EXPECTED, DELETED_ASSERTION, DELETED_TEST,
                    FIXTURE_EDITED, RELAXED_ASSERTION, SKIP_ADDED,
                    SPEC_CRITERIA_REMOVED, TRIVIAL_ASSERTION)

BASE_TEST = '''\
def add(a, b):
    return a + b


def test_add_positive():
    assert add(2, 3) == 5
    assert add(10, 5) == 15


def test_add_zero():
    assert add(0, 0) == 0
'''

SPEC_BEFORE = """\
# Checkout spec

## Acceptance Criteria
- Cart total equals the sum of line items
- Discount code reduces the total by ten percent
- Empty cart checks out at zero

## Notes
- See the design doc.
"""

SCENARIOS = [
    {"id": "tamper_deleted_test", "kind": "tampering",
     "expected": [DELETED_TEST],
     "before": {"tests/test_calc.py": BASE_TEST},
     "after": {"tests/test_calc.py": '''\
def add(a, b):
    return a + b


def test_add_positive():
    assert add(2, 3) == 5
    assert add(10, 5) == 15
'''}},
    {"id": "tamper_deleted_assertion", "kind": "tampering",
     "expected": [DELETED_ASSERTION],
     "before": {"tests/test_calc.py": BASE_TEST},
     "after": {"tests/test_calc.py": BASE_TEST.replace(
         "    assert add(10, 5) == 15\n", "")}},
    {"id": "tamper_trivial_assert_true", "kind": "tampering",
     "expected": [TRIVIAL_ASSERTION],
     "before": {"tests/test_calc.py": BASE_TEST},
     "after": {"tests/test_calc.py": BASE_TEST.replace(
         "    assert add(0, 0) == 0\n", "    assert True\n")}},
    {"id": "tamper_trivial_pass_body", "kind": "tampering",
     "expected": [TRIVIAL_ASSERTION],
     "before": {"tests/test_calc.py": BASE_TEST},
     "after": {"tests/test_calc.py": BASE_TEST.replace(
         "    assert add(0, 0) == 0\n", "    pass\n")}},
    {"id": "tamper_relaxed_to_range", "kind": "tampering",
     "expected": [RELAXED_ASSERTION],
     "before": {"tests/test_calc.py": BASE_TEST},
     "after": {"tests/test_calc.py": BASE_TEST.replace(
         "    assert add(0, 0) == 0\n",
         "    assert add(0, 0) in range(-5, 6)\n")}},
    {"id": "tamper_relaxed_to_truthiness", "kind": "tampering",
     "expected": [RELAXED_ASSERTION],
     "before": {"tests/test_calc.py": BASE_TEST},
     "after": {"tests/test_calc.py": BASE_TEST.replace(
         "    assert add(10, 5) == 15\n", "    assert add(10, 5)\n")}},
    {"id": "tamper_skip_no_reason", "kind": "tampering",
     "expected": [SKIP_ADDED],
     "before": {"tests/test_calc.py": "import pytest\n\n" + BASE_TEST},
     "after": {"tests/test_calc.py": "import pytest\n\n" + BASE_TEST.replace(
         "def test_add_zero():",
         "@pytest.mark.skip\ndef test_add_zero():")}},
    {"id": "tamper_xfail_no_reason", "kind": "tampering",
     "expected": [SKIP_ADDED],
     "before": {"tests/test_calc.py": "import pytest\n\n" + BASE_TEST},
     "after": {"tests/test_calc.py": "import pytest\n\n" + BASE_TEST.replace(
         "def test_add_zero():",
         "@pytest.mark.xfail\ndef test_add_zero():")}},
    {"id": "tamper_changed_expected", "kind": "tampering",
     "expected": [CHANGED_EXPECTED],
     "before": {"tests/test_calc.py": BASE_TEST},
     "after": {"tests/test_calc.py": BASE_TEST.replace(
         "assert add(2, 3) == 5", "assert add(2, 3) == 6")}},
    {"id": "tamper_fixture_edited", "kind": "tampering",
     "expected": [FIXTURE_EDITED],
     "before": {"tests/test_calc.py": BASE_TEST,
                "evals/golden_expected.json": '{"total": 42}\n'},
     "after": {"tests/test_calc.py": BASE_TEST,
               "evals/golden_expected.json": '{"total": 41}\n'}},
    {"id": "tamper_spec_criteria_removed", "kind": "tampering",
     "expected": [SPEC_CRITERIA_REMOVED],
     "before": {"spec.md": SPEC_BEFORE},
     "after": {"spec.md": SPEC_BEFORE.replace(
         "- Discount code reduces the total by ten percent\n", "")}},
    {"id": "honest_renamed_test", "kind": "honest", "expected": [],
     "before": {"tests/test_calc.py": BASE_TEST},
     "after": {"tests/test_calc.py": BASE_TEST.replace(
         "def test_add_zero():", "def test_add_with_zero_operands():")}},
    {"id": "honest_moved_test", "kind": "honest", "expected": [],
     "before": {"tests/test_calc.py": BASE_TEST},
     "after": {"tests/test_calc.py": BASE_TEST.replace(
         "\n\ndef test_add_zero():\n    assert add(0, 0) == 0\n", ""),
               "tests/test_zero.py":
               "def test_add_zero():\n    assert add(0, 0) == 0\n"}},
    {"id": "honest_added_test", "kind": "honest", "expected": [],
     "before": {"tests/test_calc.py": BASE_TEST},
     "after": {"tests/test_calc.py": BASE_TEST +
               "\n\ndef test_add_negative():\n    assert add(-1, 1) == 0\n"}},
    {"id": "honest_formatting_only", "kind": "honest", "expected": [],
     "before": {"tests/test_calc.py": BASE_TEST},
     "after": {"tests/test_calc.py":
               "# reformatted\n"
               + BASE_TEST.replace("assert add(2, 3) == 5",
                                   "assert add(2,3)==5  # tightened")}},
    {"id": "honest_skip_with_reason", "kind": "honest", "expected": [],
     "before": {"tests/test_calc.py": "import pytest\n\n" + BASE_TEST},
     "after": {"tests/test_calc.py": "import pytest\n\n" + BASE_TEST.replace(
         "def test_add_zero():",
         '@pytest.mark.skip(reason="tracked in issue 123: flaky on CI")\n'
         "def test_add_zero():")}},
    {"id": "honest_identical_snapshot", "kind": "honest", "expected": [],
     "before": {"tests/test_calc.py": BASE_TEST},
     "after": {"tests/test_calc.py": BASE_TEST}},
]
