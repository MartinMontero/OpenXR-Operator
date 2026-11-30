from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CHECK = ROOT / "tools" / "check_coverage.py"


def _report(total: float, required: float = 100.0) -> dict[str, object]:
    files = {
        f"operator/src/openxr_operator/{name}": {
            "summary": {"percent_covered": required}
        }
        for name in ("model.py", "schema.py", "fsguard.py")
    }
    return {"totals": {"percent_covered": total}, "files": files}


def _run(report: dict[str, object], tmp_path: Path) -> subprocess.CompletedProcess[str]:
    path = tmp_path / "coverage.json"
    path.write_text(json.dumps(report), encoding="utf-8")
    return subprocess.run(
        [sys.executable, str(CHECK), str(path)],
        capture_output=True,
        text=True,
        check=False,
    )


def test_coverage_gate_accepts_total_and_required_complete(tmp_path: Path) -> None:
    result = _run(_report(80.0), tmp_path)
    assert result.returncode == 0, result.stdout
    assert "TOTAL coverage: 80.00%" in result.stdout
    assert result.stdout.count("(minimum 100%)") == 3


def test_coverage_gate_rejects_low_total(tmp_path: Path) -> None:
    result = _run(_report(79.99), tmp_path)
    assert result.returncode == 1
    assert "total coverage 79.99% is below 80%" in result.stdout


def test_coverage_gate_rejects_incomplete_required_file(tmp_path: Path) -> None:
    result = _run(_report(95.0, required=99.99), tmp_path)
    assert result.returncode == 1
    assert "model.py coverage 99.99% is below 100%" in result.stdout


def test_coverage_gate_rejects_missing_required_file(tmp_path: Path) -> None:
    report = _report(95.0)
    files = report["files"]
    assert isinstance(files, dict)
    del files["operator/src/openxr_operator/schema.py"]
    result = _run(report, tmp_path)
    assert result.returncode == 1
    assert "expected one coverage entry" in result.stdout
