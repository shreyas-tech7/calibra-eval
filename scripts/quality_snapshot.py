"""Measure the engineering signals and write results/quality.json.

Runs pytest with coverage, mypy --strict and (with --mutation) mutmut on stats.py and judge.py.
The README table comes from this file. Needs the dev extras: pip install -e ".[dev]".
"""

import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable


def run(cmd: list[str], timeout: int) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout)


def tests_and_coverage() -> dict[str, float | int]:
    cov = ROOT / ".coverage-snapshot.json"
    p = run([PY, "-m", "pytest", "--cov", f"--cov-report=json:{cov}", "-o", "addopts=", "-p", "no:cacheprovider"], 900)
    m = re.search(r"(\d+) passed", p.stdout)
    if p.returncode != 0 or not m:
        raise SystemExit(f"pytest failed:\n{p.stdout[-1500:]}")
    pct = json.loads(cov.read_text())["totals"]["percent_covered"]
    cov.unlink()
    return {"tests": int(m.group(1)), "line_coverage_pct": round(pct, 1)}


def mypy_errors() -> int:
    p = run([PY, "-m", "mypy", "--strict", "src"], 300)
    m = re.search(r"Found (\d+) errors", p.stdout)
    return int(m.group(1)) if m else 0


def mutation() -> dict[str, float | int]:
    run([PY, "-m", "mutmut", "run"], 1500)
    run([PY, "-m", "mutmut", "export-cicd-stats"], 120)
    stats = json.loads((ROOT / "mutants" / "mutmut-cicd-stats.json").read_text())
    total, killed = int(stats["total"]), int(stats["killed"])
    return {"mutants_total": total, "mutants_killed": killed, "mutants_survived": int(stats["survived"]),
            "score_pct": round(100 * killed / total, 1)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mutation", action="store_true")
    a = ap.parse_args()
    out_file = ROOT / "results" / "quality.json"
    old = json.loads(out_file.read_text()) if out_file.exists() else {}
    q = {"measured_on": time.strftime("%Y-%m-%d", time.gmtime()), **tests_and_coverage(),
         "mypy_strict_errors": mypy_errors(), "mutation": old.get("mutation", {})}
    if a.mutation:
        q["mutation"] = mutation()
    out_file.write_text(json.dumps(q, indent=2, sort_keys=True) + "\n")
    print(json.dumps(q))


if __name__ == "__main__":
    main()
