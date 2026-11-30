#!/usr/bin/env python3
"""Enforce release coverage thresholds from coverage.py's JSON report."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

TOTAL_MINIMUM = 80.0
REQUIRED_COMPLETE = ("model.py", "schema.py", "fsguard.py")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    data = json.loads(args.report.read_text(encoding="utf-8"))
    failures: list[str] = []

    total = float(data["totals"]["percent_covered"])
    print(f"TOTAL coverage: {total:.2f}% (minimum {TOTAL_MINIMUM:.0f}%)")
    if total < TOTAL_MINIMUM:
        failures.append(f"total coverage {total:.2f}% is below {TOTAL_MINIMUM:.0f}%")

    files = {key.replace("\\", "/"): value for key, value in data["files"].items()}
    for filename in REQUIRED_COMPLETE:
        suffix = f"operator/src/openxr_operator/{filename}"
        matches = [key for key in files if key.endswith(suffix)]
        if len(matches) != 1:
            failures.append(f"expected one coverage entry for {suffix}, got {matches}")
            continue
        percent = float(files[matches[0]]["summary"]["percent_covered"])
        print(f"{filename}: {percent:.2f}% (minimum 100%)")
        if percent < 100.0:
            failures.append(f"{filename} coverage {percent:.2f}% is below 100%")

    for failure in failures:
        print(f"ERROR: {failure}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
