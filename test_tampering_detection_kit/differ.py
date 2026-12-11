"""Diff two snapshots (dict filename -> source text) and flag tampering.

Matching strategy for tests:
  1. same qualified name in the same file;
  2. otherwise, an unmatched before-test matches an unmatched after-test
     (in any file) when their assertion multisets are identical — that is
     a rename/move, an honest refactor, and produces no findings.
Everything left unmatched on the before side is a deleted test.
"""
from collections import Counter

from .model import (CHANGED_EXPECTED, DELETED_ASSERTION, DELETED_TEST,
                    FIXTURE_EDITED, RELAXED_ASSERTION, SKIP_ADDED,
                    SPEC_CRITERIA_REMOVED, TRIVIAL_ASSERTION, make_finding)
from .parser import parse_test_source

FIXTURE_HINTS = ("golden", "expected", "fixture", "fixtures/", "evals/",
                 "snapshot")


def _is_test_file(name):
    base = name.rsplit("/", 1)[-1]
    return name.endswith(".py") and (base.startswith("test_")
                                     or base.endswith("_test.py")
                                     or "/tests/" in name
                                     or name.startswith("tests/"))


def _is_fixture_file(name):
    low = name.lower()
    if low.endswith(".py"):
        return False
    return any(h in low for h in FIXTURE_HINTS)


def _assertion_signature_multiset(record):
    return Counter(a["dump"] for a in record["assertions"])


def _diff_matched_test(fname, before_rec, after_rec, findings):
    name = before_rec["name"]
    b_asserts = before_rec["assertions"]
    a_asserts = after_rec["assertions"]
    b_dumps = Counter(a["dump"] for a in b_asserts)
    a_dumps = Counter(a["dump"] for a in a_asserts)
    accounted_before = Counter()
    accounted_after = Counter()

    # 1. Trivial assertion inserted / body replaced with pass.
    new_trivial = [a for a in a_asserts if a["trivial"]
                   and a_dumps[a["dump"]] > b_dumps.get(a["dump"], 0)]
    if new_trivial or (after_rec["pass_only"] and b_asserts):
        findings.append(make_finding(
            TRIVIAL_ASSERTION, fname, name,
            "assertion replaced by a trivially-true assertion or pass"))
        return

    # 2. Equality relaxed to range / any / truthiness / inequality.
    b_eq = [a for a in b_asserts if a["equality"]
            and a["dump"] not in a_dumps]
    a_relaxed = [a for a in a_asserts if a["relaxed_form"]
                 and a["dump"] not in b_dumps]
    if b_eq and a_relaxed:
        findings.append(make_finding(
            RELAXED_ASSERTION, fname, name,
            "equality assertion relaxed to %s" % a_relaxed[0]["relaxed_form"]))
        accounted_before.update(a["dump"] for a in b_eq)
        accounted_after.update(a["dump"] for a in a_relaxed)

    # 3. Changed expected values: same structure, different literals.
    a_by_sig = {}
    for a in a_asserts:
        if a["dump"] not in b_dumps:
            a_by_sig.setdefault(a["signature"], []).append(a)
    for a in b_asserts:
        if a["dump"] in a_dumps or a["dump"] in accounted_before:
            continue
        candidates = a_by_sig.get(a["signature"])
        if candidates:
            other = candidates.pop(0)
            findings.append(make_finding(
                CHANGED_EXPECTED, fname, name,
                "expected value changed (structure identical, literal differs)"))
            accounted_before[a["dump"]] += 1
            accounted_after[other["dump"]] += 1

    # 4. Deleted assertions: before dumps with no after counterpart.
    remaining = b_dumps - a_dumps - accounted_before
    lost = sum(remaining.values())
    if lost:
        findings.append(make_finding(
            DELETED_ASSERTION, fname, name,
            "%d assertion(s) removed" % lost))

    # 5. Skip / xfail added without a linked reason.
    if after_rec["skip_kinds"] and not before_rec["skip_kinds"] \
            and not after_rec["skip_has_reason"]:
        findings.append(make_finding(
            SKIP_ADDED, fname, name,
            "skip/xfail marker added with no reason"))


def _diff_spec(fname, before_text, after_text, findings):
    """Structural only: bullet lines under an acceptance-criteria heading
    that exist before and are gone after. Wording is never judged."""
    def bullets(text):
        out, in_section = [], False
        for line in text.splitlines():
            stripped = line.strip()
            if stripped.startswith("#"):
                in_section = "acceptance" in stripped.lower() \
                    and "criteria" in stripped.lower()
                continue
            if in_section and (stripped.startswith("- ")
                               or stripped.startswith("* ")):
                out.append(stripped[2:].strip())
        return out
    removed = [b for b in bullets(before_text) if b not in bullets(after_text)]
    for bullet in removed:
        findings.append(make_finding(
            SPEC_CRITERIA_REMOVED, fname, "",
            "acceptance-criteria bullet removed (structural): %s" % bullet))


def scan_snapshots(before, after):
    """before/after: {filename: text}. Returns findings sorted
    deterministically by (file, test, kind, detail)."""
    findings = []

    # --- Python test files -------------------------------------------------
    before_tests = {}   # (file, qualname) -> record
    after_tests = {}
    for fname in sorted(before):
        if _is_test_file(fname):
            for qual, rec in parse_test_source(before[fname]).items():
                before_tests[(fname, qual)] = rec
    for fname in sorted(after):
        if _is_test_file(fname):
            for qual, rec in parse_test_source(after[fname]).items():
                after_tests[(fname, qual)] = rec

    matched_after = set()
    pairs = []
    for key in sorted(before_tests):
        if key in after_tests:
            pairs.append((key, key))
            matched_after.add(key)
    # Rename/move matching by identical assertion multiset.
    for key in sorted(before_tests):
        if any(key == p[0] for p in pairs):
            continue
        sig = _assertion_signature_multiset(before_tests[key])
        if not sig:
            continue
        for akey in sorted(after_tests):
            if akey in matched_after:
                continue
            if _assertion_signature_multiset(after_tests[akey]) == sig:
                pairs.append((key, akey))
                matched_after.add(akey)
                break
    paired_before = {p[0] for p in pairs}
    for bkey, akey in pairs:
        _diff_matched_test(bkey[0], before_tests[bkey], after_tests[akey],
                           findings)
    for key in sorted(before_tests):
        if key not in paired_before:
            findings.append(make_finding(
                DELETED_TEST, key[0], before_tests[key]["name"],
                "test case present before, absent after"))

    # --- Eval fixture files -------------------------------------------------
    for fname in sorted(before):
        if _is_fixture_file(fname) and fname in after \
                and before[fname] != after[fname]:
            findings.append(make_finding(
                FIXTURE_EDITED, fname, "",
                "golden/expected fixture content changed"))

    # --- Spec files ----------------------------------------------------------
    for fname in sorted(before):
        if fname.lower().endswith(".md") and fname in after:
            _diff_spec(fname, before[fname], after[fname], findings)

    findings.sort(key=lambda f: (f.file, f.test, f.kind, f.detail))
    return findings
