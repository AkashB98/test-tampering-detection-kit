"""CLI: python3 -m cli {scan|report|check|demo}

  scan BEFORE_DIR AFTER_DIR   scan two snapshot directories, print findings
  report                      golden-scenario report as JSON
  check                       exit 0 iff every tampering scenario is caught
                              and every honest scenario scores zero flags
  demo                        same as running demo.py
"""
import argparse
import json
import sys

from test_tampering_detection_kit.differ import scan_snapshots
from test_tampering_detection_kit.filescan import read_snapshot
from test_tampering_detection_kit.report import build_report


def _check_ok(report):
    s = report["summary"]
    return s["tampering_detected"] == s["tampering_scenarios"] \
        and s["honest_flags_total"] == 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="cli")
    parser.add_argument("command",
                        choices=("scan", "report", "check", "demo"))
    parser.add_argument("dirs", nargs="*")
    args = parser.parse_args(argv)

    if args.command == "scan":
        if len(args.dirs) != 2:
            parser.error("scan needs BEFORE_DIR and AFTER_DIR")
        findings = scan_snapshots(read_snapshot(args.dirs[0]),
                                  read_snapshot(args.dirs[1]))
        for f in findings:
            print("%s %s %s %s — %s" % (f.severity, f.kind, f.file,
                                        f.test or "-", f.detail))
        print("%d finding(s)" % len(findings))
        return 1 if findings else 0
    if args.command == "demo":
        import demo
        return demo.main()
    report = build_report()
    if args.command == "report":
        print(json.dumps(report, indent=2, sort_keys=True))
        return 0
    s = report["summary"]
    print("tampering detected: %d/%d; honest flags: %d"
          % (s["tampering_detected"], s["tampering_scenarios"],
             s["honest_flags_total"]))
    print("PASS" if _check_ok(report) else "FAIL")
    return 0 if _check_ok(report) else 2


if __name__ == "__main__":
    sys.exit(main())
