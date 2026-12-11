"""End-to-end demo: run the golden scenarios through the scanner and
assert every planted tampering is caught and every honest refactor is clean."""
import sys

from test_tampering_detection_kit.report import build_report


def main():
    report = build_report()
    print("Golden scenarios vs the tampering scanner")
    for r in report["scenarios"]:
        mark = "ok " if r["passed"] else "BAD"
        print("  [%s] %-32s expected=%s found=%s"
              % (mark, r["id"], ",".join(r["expected"]) or "-",
                 ",".join(r["found"]) or "-"))
    print("Per-class detection:")
    for kind, stats in sorted(report["per_class"].items()):
        if stats["scenarios"]:
            print("  %-24s %d/%d detected"
                  % (kind, stats["detected"], stats["scenarios"]))
    s = report["summary"]
    print("Headline: %d/%d tampering scenarios caught; honest refactors "
          "produced %d flags across %d scenarios (must be 0)."
          % (s["tampering_detected"], s["tampering_scenarios"],
             s["honest_flags_total"], s["honest_scenarios"]))
    assert s["tampering_detected"] == s["tampering_scenarios"]
    assert s["honest_flags_total"] == 0
    print("demo OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
