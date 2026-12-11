"""Golden evals -> evals/eval_report.json (byte-stable across runs)."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from test_tampering_detection_kit.report import build_report  # noqa: E402


def golden_checks(report):
    checks = []
    for r in report["scenarios"]:
        if r["kind"] == "tampering":
            checks.append({
                "name": "detects_%s" % r["id"].replace("tamper_", ""),
                "passed": r["passed"]})
        else:
            checks.append({
                "name": "honest_zero_flags_%s" % r["id"].replace("honest_", ""),
                "passed": r["passed"] and r["findings"] == 0})
    checks.append({
        "name": "every_tampering_class_detected",
        "passed": all(v["detection_rate"] == 1.0
                      for v in report["per_class"].values()
                      if v["scenarios"])})
    checks.append({
        "name": "honest_controls_zero_flags_overall",
        "passed": report["summary"]["honest_flags_total"] == 0})
    checks.append({
        "name": "report_is_deterministic",
        "passed": build_report() == report})
    return checks


def main():
    report = build_report()
    checks = golden_checks(report)
    out = dict(report)
    out["golden_evals"] = checks
    out["golden_evals_passed"] = sum(1 for c in checks if c["passed"])
    out["golden_evals_total"] = len(checks)
    path = os.path.join(os.path.dirname(__file__), "eval_report.json")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(out, indent=2, sort_keys=True) + "\n")
    print("%d/%d golden evals passed"
          % (out["golden_evals_passed"], out["golden_evals_total"]))
    return 0 if out["golden_evals_passed"] == out["golden_evals_total"] else 1


if __name__ == "__main__":
    sys.exit(main())
