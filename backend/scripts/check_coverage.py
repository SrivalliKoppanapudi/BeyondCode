"""Enforce each backend application coverage threshold independently."""

import json
from pathlib import Path

MINIMUM_PERCENT = 80


def passes_coverage(totals: dict[str, int]) -> bool:
    statements, branches = totals["num_statements"], totals["num_branches"]
    if statements == 0:
        raise ValueError("Coverage report contains no application statements.")

    passed = True
    for name, covered, total in (
        ("Line", totals["covered_lines"], statements),
        ("Branch", totals["covered_branches"], branches),
    ):
        if total == 0:
            print(f"{name} coverage: N/A (no opportunities)")
            continue
        print(f"{name} coverage: {100 * covered / total:.2f}% ({covered}/{total})")
        if 100 * covered < MINIMUM_PERCENT * total:
            passed = False
    return passed


if __name__ == "__main__":
    report = json.loads(Path("reports/coverage.json").read_text(encoding="utf-8"))
    if not passes_coverage(report["totals"]):
        raise SystemExit(f"Backend line and branch coverage each require {MINIMUM_PERCENT}%.")
