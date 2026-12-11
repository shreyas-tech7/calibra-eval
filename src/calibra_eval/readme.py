"""Write the README tables from the result files. Nobody types the numbers."""

import json
from pathlib import Path
from typing import Any

from .realreport import (
    answers_markdown,
    bias_table,
    ensemble_table,
    gap_line,
    glance_table,
    headline,
    human_table,
    judge_table,
    judge_vs_judge,
    judges_of,
    load_reference,
    tricky_table,
)
from .report import cost_markdown, errors_markdown, load_results, md_table, results_markdown


def _marker(name: str, end: bool = False) -> str:
    return f"<!-- calibra:{name}:{'end' if end else 'start'} -->"


# Blocks the README may leave out. The docs site results page shows them in full.
OPTIONAL = {"judge-errors", "seed2", "real-answers", "real-ensembles", "real-glance", "real-tricky"}


def before_after(path: Path) -> str:
    if not path.is_file():
        return "Not measured yet. Run `scripts/measure_engineering.py`."
    rows = json.loads(path.read_text(encoding="utf-8"))["rows"]
    return md_table(["Measure", "v0.1", "v0.2"], [[r["measure"], r["v0.1"], r["v0.2"]] for r in rows])


def load_ensembles(real_dir: Path) -> dict[str, Any] | None:
    path = real_dir / "ensembles.json"
    if not path.is_file():
        return None
    data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    data["_file"] = path.as_posix()
    return data


def real_blocks(real: list[dict[str, Any]], ref_path: str | Path | None = None,
                ensembles: dict[str, Any] | None = None) -> dict[str, str]:
    ref = load_reference(ref_path)
    judges = judges_of(real)
    human = human_table(judges, ref)
    gap = gap_line(judges, ref)
    human += "\n\n" + gap if gap else ""
    pair = judge_vs_judge(judges)
    return {
        "real-headline": headline(real, ref),
        "real-glance": glance_table(judges),
        "real-human": human + ("\n\n" + pair if pair else ""),
        "real-judges": judge_table(judges) if judges else "No real judge results yet.",
        "real-bias": bias_table(judges) if judges else "No real judge results yet.",
        "real-answers": answers_markdown(real),
        "real-ensembles": ensemble_table(ensembles),
        "real-tricky": tricky_table(judges),
    }


def blocks(results: list[dict[str, Any]], seed2: list[dict[str, Any]],
           real: list[dict[str, Any]] | None = None, ref_path: str | Path | None = None,
           ensembles: dict[str, Any] | None = None) -> dict[str, str]:
    judge = [r for r in results if r["kind"] == "judge"]
    return {
        **real_blocks(real or [], ref_path, ensembles),
        "results": results_markdown(results),
        "cost": cost_markdown(results),
        "judge-errors": errors_markdown(judge[0]) if judge else "No judge results yet.",
        "seed2": results_markdown(seed2) if seed2 else "No seed 2 rerun yet.",
    }


def render(readme_text: str, results: list[dict[str, Any]], seed2: list[dict[str, Any]] | None = None,
           real: list[dict[str, Any]] | None = None, extra: dict[str, str] | None = None,
           ref_path: str | Path | None = None, ensembles: dict[str, Any] | None = None) -> str:
    out = readme_text
    filled = {**blocks(results, seed2 or [], real, ref_path, ensembles), **(extra or {})}
    for name, body in filled.items():
        start, end = _marker(name), _marker(name, True)
        if name in OPTIONAL and start not in out and end not in out:
            continue
        if start not in out or end not in out:
            raise ValueError(f"README is missing the {start} ... {end} markers")
        head, rest = out.split(start, 1)
        _, tail = rest.split(end, 1)
        out = f"{head}{start}\n{body}\n{end}{tail}"
    return out


def update(readme_path: str | Path = "README.md", results_dir: str | Path = "results",
           check: bool = False) -> bool:
    """Return True when the README already matches. With check=False, rewrite it."""
    path = Path(readme_path)
    old = path.read_text(encoding="utf-8")
    seed2_dir = Path(results_dir) / "seed2"
    seed2 = load_results(seed2_dir) if seed2_dir.is_dir() else []
    real_dir = Path(results_dir) / "real"
    real = load_results(real_dir) if real_dir.is_dir() else []
    root = path.resolve().parent
    ba = before_after(root / "docs/build/v2/before_after.json")
    # The paper numbers live next to the README, so an installed wheel finds them too.
    new = render(old, load_results(results_dir), seed2, real, {"before-after": ba},
                 root / "examples/real/paper_reference.json", load_ensembles(real_dir))
    if not check and new != old:
        path.write_text(new, encoding="utf-8")
    return new == old
