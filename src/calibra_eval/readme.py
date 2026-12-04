"""Write the README tables from the result files. Nobody types the numbers."""

import json
from pathlib import Path
from typing import Any

from .report import (
    audit_markdown,
    cost_markdown,
    errors_markdown,
    headline_markdown,
    load_results,
    outside_markdown,
    quality_markdown,
    results_markdown,
)


def _marker(name: str, end: bool = False) -> str:
    return f"<!-- calibra:{name}:{'end' if end else 'start'} -->"


def blocks(results: list[dict[str, Any]], seed2: list[dict[str, Any]], audit: dict[str, Any] | None = None,
           quality: dict[str, Any] | None = None, baseline: dict[str, Any] | None = None) -> dict[str, str]:
    judge = [r for r in results if r["kind"] == "judge"]
    return {
        "results": results_markdown(results),
        "cost": cost_markdown(results),
        "judge-errors": errors_markdown(judge[0]) if judge else "No judge results yet.",
        "seed2": results_markdown(seed2) if seed2 else "No seed 2 rerun yet.",
        "audit": audit_markdown(audit) if audit else "No real-model run yet.",
        "headline": headline_markdown(audit) if audit else "No real-model run yet.",
        "outside": outside_markdown(audit) if audit else "No real-model run yet.",
        "quality": quality_markdown(quality, baseline, audit) if quality and baseline else "Not measured yet.",
    }


OPTIONAL = {"audit", "headline", "outside", "quality"}  # blocks a README may leave out


def render(readme_text: str, results: list[dict[str, Any]], seed2: list[dict[str, Any]] | None = None,
           audit: dict[str, Any] | None = None, quality: dict[str, Any] | None = None,
           baseline: dict[str, Any] | None = None) -> str:
    out = readme_text
    for name, body in blocks(results, seed2 or [], audit, quality, baseline).items():
        start, end = _marker(name), _marker(name, True)
        if name in OPTIONAL and start not in out:
            continue
        if start not in out or end not in out:
            raise ValueError(f"README is missing the {start} ... {end} markers")
        head, rest = out.split(start, 1)
        _, tail = rest.split(end, 1)
        out = f"{head}{start}\n{body}\n{end}{tail}"
    return out


def _quality(results_dir: str | Path) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    q, b = Path(results_dir) / "quality.json", Path(results_dir) / "baseline_v0_1.json"
    return (json.loads(q.read_text()) if q.exists() else None, json.loads(b.read_text()) if b.exists() else None)


def update(readme_path: Any="README.md", results_dir: Any="results", check: bool = False) -> bool:
    """Return True when the README already matches. With check=False, rewrite it."""
    path = Path(readme_path)
    old = path.read_text(encoding="utf-8")
    seed2_dir = Path(results_dir) / "seed2"
    seed2 = load_results(seed2_dir) if seed2_dir.is_dir() else []
    audit_file = Path(results_dir) / "real" / "audit.json"
    audit = json.loads(audit_file.read_text(encoding="utf-8")) if audit_file.exists() else None
    new = render(old, load_results(results_dir), seed2, audit, *_quality(results_dir))
    if not check and new != old:
        path.write_text(new, encoding="utf-8")
    return new == old
