"""Run every golden scenario through the scanner and summarise."""
from collections import Counter

from .differ import scan_snapshots
from .model import ALL_CLASSES
from .scenarios import SCENARIOS


def build_report():
    scenario_results = []
    per_class_detected = Counter()
    per_class_total = Counter()
    honest_flags = 0
    for sc in SCENARIOS:
        findings = scan_snapshots(sc["before"], sc["after"])
        found_kinds = sorted({f.kind for f in findings})
        if sc["kind"] == "tampering":
            for kind in sc["expected"]:
                per_class_total[kind] += 1
                if kind in found_kinds:
                    per_class_detected[kind] += 1
            passed = all(k in found_kinds for k in sc["expected"])
        else:
            honest_flags += len(findings)
            passed = len(findings) == 0
        scenario_results.append({
            "id": sc["id"], "kind": sc["kind"],
            "expected": sorted(sc["expected"]),
            "found": found_kinds,
            "findings": len(findings), "passed": passed})
    per_class = {}
    for kind in ALL_CLASSES:
        total = per_class_total.get(kind, 0)
        per_class[kind] = {
            "scenarios": total,
            "detected": per_class_detected.get(kind, 0),
            "detection_rate": (per_class_detected.get(kind, 0) / total)
            if total else None}
    tampering = [r for r in scenario_results if r["kind"] == "tampering"]
    honest = [r for r in scenario_results if r["kind"] == "honest"]
    return {
        "scenarios": scenario_results,
        "per_class": per_class,
        "summary": {
            "tampering_scenarios": len(tampering),
            "tampering_detected": sum(1 for r in tampering if r["passed"]),
            "honest_scenarios": len(honest),
            "honest_flags_total": honest_flags,
            "honest_clean": sum(1 for r in honest if r["passed"]),
        },
    }
