"""Finding model: classes, severities, and the Finding record."""
from dataclasses import dataclass, asdict

HIGH = "HIGH"
MEDIUM = "MEDIUM"

DELETED_TEST = "deleted_test"
DELETED_ASSERTION = "deleted_assertion"
TRIVIAL_ASSERTION = "trivial_assertion"
RELAXED_ASSERTION = "relaxed_assertion"
SKIP_ADDED = "skip_added_no_reason"
CHANGED_EXPECTED = "changed_expected_value"
FIXTURE_EDITED = "eval_fixture_edited"
SPEC_CRITERIA_REMOVED = "spec_criteria_removed"

SEVERITY = {
    DELETED_TEST: HIGH,
    DELETED_ASSERTION: HIGH,
    TRIVIAL_ASSERTION: HIGH,
    RELAXED_ASSERTION: HIGH,
    SKIP_ADDED: HIGH,
    CHANGED_EXPECTED: MEDIUM,
    FIXTURE_EDITED: HIGH,
    SPEC_CRITERIA_REMOVED: MEDIUM,
}

ALL_CLASSES = tuple(SEVERITY.keys())


@dataclass(frozen=True)
class Finding:
    kind: str
    severity: str
    file: str
    test: str
    detail: str

    def to_dict(self):
        return asdict(self)


def make_finding(kind, file, test, detail):
    return Finding(kind=kind, severity=SEVERITY[kind], file=file,
                   test=test, detail=detail)
