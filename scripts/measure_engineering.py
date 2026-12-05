"""Measure tests, coverage, type check, mutation score and the real headline for the README's
before-and-after table. Writes docs/build/v2/before_after.json.

  .venv/bin/python scripts/measure_engineering.py

The v0.1 column is copied from docs/build/v2/BASELINE.md, which was measured on main at 71790e2.
"""

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs/build/v2/before_after.json"
PY = sys.executable
V01 = {  # from docs/build/v2/BASELINE.md
    "Tests": "103 passed",
    "Line coverage on src/": "93%",
    "mypy --strict src/": "142 errors",
    "Mutation score": "no mutmut run",
    "Real-model runs": "none",
    "Headline number": "fake judge agreement with checker labels",
}


def run(cmd: list[str], timeout: int = 900) -> str:
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
    return p.stdout + p.stderr


def measure() -> dict[str, str]:
    with tempfile.TemporaryDirectory() as tmp:
        cov_json = Path(tmp) / "cov.json"
        out = run([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--cov=src/calibra_eval",
                   f"--cov-report=json:{cov_json}"])
        passed = re.search(r"(\d+) passed", out)
        failed = re.search(r"(\d+) failed", out)
        cov = json.loads(cov_json.read_text())["totals"]["percent_covered"] if cov_json.exists() else None
    tests = f"{passed.group(1) if passed else 0} passed" + (f", {failed.group(1)} failed" if failed else "")
    mypy = run([PY, "-m", "mypy", "--strict", "src/"])
    m = re.search(r"Found (\d+) errors?", mypy)
    mypy_text = "not run"
    if "Success: no issues found" in mypy:
        mypy_text = "clean"
    elif m:
        mypy_text = f"{m.group(1)} errors"
    mut_path = ROOT / "docs/build/v2/mutmut.json"
    mut = "no mutmut run"
    if mut_path.exists():
        runs = json.loads(mut_path.read_text())
        mut = ", ".join(f"{label} {r['caught']} of {r['total']} ({r['score']:.0%})"
                        for label, r in runs.items())
    real = sorted((ROOT / "results/real").glob("judge_*.json"))
    best = None
    for f in real:
        h = json.loads(f.read_text()).get("human_agreement")
        if h and (best is None or h["agreement_with_ties"]["value"] > best[1]):
            best = (json.loads(f.read_text())["judge"]["model"], h["agreement_with_ties"]["value"])
    return {
        "Tests": tests,
        "Line coverage on src/": "n/a" if cov is None else f"{cov:.0f}%",
        "mypy --strict src/": mypy_text,
        "Mutation score": mut,
        "Real-model runs": f"{len(real)} judges recorded" if real else "none",
        "Headline number": (f"{best[0]} agreement with MT-Bench humans {best[1]:.3f}" if best
                            else "fake judge agreement with checker labels"),
    }


def main() -> int:
    now = measure()
    rows = [{"measure": k, "v0.1": V01[k], "v0.2": now[k]} for k in V01]
    OUT.write_text(json.dumps({"rows": rows}, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
