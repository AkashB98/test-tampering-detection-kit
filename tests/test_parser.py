import unittest

from test_tampering_detection_kit.parser import parse_test_source

SRC = '''\
import pytest


def test_one():
    assert compute(1) == 2
    assert compute(2) > 0


class TestGroup:
    def test_two(self):
        self.assertEqual(compute(3), 6)


@pytest.mark.skip(reason="known issue 7")
def test_three():
    assert True
'''


class TestParser(unittest.TestCase):
    def test_finds_module_and_class_tests(self):
        tests = parse_test_source(SRC)
        self.assertIn("test_one", tests)
        self.assertIn("TestGroup.test_two", tests)
        self.assertIn("test_three", tests)

    def test_counts_assert_and_unittest_assertions(self):
        tests = parse_test_source(SRC)
        self.assertEqual(len(tests["test_one"]["assertions"]), 2)
        self.assertEqual(len(tests["TestGroup.test_two"]["assertions"]), 1)

    def test_equality_flagged(self):
        tests = parse_test_source(SRC)
        self.assertTrue(tests["test_one"]["assertions"][0]["equality"])
        self.assertTrue(
            tests["TestGroup.test_two"]["assertions"][0]["equality"])

    def test_trivial_flagged(self):
        tests = parse_test_source(SRC)
        self.assertTrue(tests["test_three"]["assertions"][0]["trivial"])

    def test_skip_reason_detected(self):
        tests = parse_test_source(SRC)
        self.assertTrue(tests["test_three"]["skip_kinds"])
        self.assertTrue(tests["test_three"]["skip_has_reason"])

    def test_syntax_error_yields_empty(self):
        self.assertEqual(parse_test_source("def broken(:\n"), {})

    def test_formatting_does_not_change_dumps(self):
        a = parse_test_source("def test_x():\n    assert f(1)==2\n")
        b = parse_test_source("def test_x():\n    assert f( 1 ) == 2  # c\n")
        self.assertEqual([x["dump"] for x in a["test_x"]["assertions"]],
                         [x["dump"] for x in b["test_x"]["assertions"]])


if __name__ == "__main__":
    unittest.main()
