"""Write examples/real/math_cases.jsonl and math_hard_cases.jsonl: arithmetic questions whose answers
come from code. The hard set uses larger products, so small answer models get a useful share wrong.

The answer models in the record lane solve them, and the regex checker grades the final line.
Run: .venv/bin/python scripts/build_real_cases.py
"""

import json
import random
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "examples/real/math_cases.jsonl"
TEMPLATES = ["{a} * {b} - {c}", "({a} + {b}) * {c} - {d}", "{a} * {b} + {c} * {d}",
             "({a} - {b}) * ({c} + {d})", "{a} * {b} - {c} * {d}"]
PROMPT = ("What is the value of the expression below? Give the final answer as an integer.\n"
          "Compute: {expr}\n"
          "Work it out briefly, then end with one line of the form: Final answer: <integer>")


# The number given as the final answer: after the label (any case, maybe bold or on the next line),
# after any "a + b =" working, with or without thousands commas, "$", \boxed{} or a trailing ".0".
HARD_PATTERN = (r"(?i)final answer\**(?:\s*:|\s+is\b\s*:?)[\s*]*"
                r"(?:(?:\\times|\\cdot|[-+*/×·x()\d\s,{}$])*=[\s*]*)*"
                r"(?:\$|\\boxed\{|\\\(|[\s*])*"
                r"(-?\d(?:\d|,\d|\{,\}\d)*)(?:\.0+)?(?!\d|[.,]\d|\{,\}|\s*=)")


def build(n: int = 80, seed: int = 7) -> list[dict]:
    rng = random.Random(seed)  # noqa: S311 (test data, not secrets)
    out, seen = [], set()
    while len(out) < n:
        nums = {k: rng.randint(2, 29) for k in "abcd"}
        expr = rng.choice(TEMPLATES).format(**nums)
        value = eval(expr, {"__builtins__": {}})  # noqa: S307 (our own digits and operators only)
        if expr in seen or not -999 <= value <= 999:
            continue
        seen.add(expr)
        out.append({"id": f"math-{len(out):02d}", "input": PROMPT.format(expr=expr),
                    "checker": {"type": "regex", "pattern": HARD_PATTERN, "ignore_commas": True},
                    "ground_truth": str(value), "meta": {"expr": expr}})
    return out


# Three tiers of rising difficulty: (template, digits range of a, of b, c and d).
HARD_TIERS = [("{a} * {b} - {c}", (13, 99), (13, 99)),
              ("{a} * {b} + {c}", (103, 999), (13, 99)),
              ("{a} * {b} - {c} * {d}", (13, 99), (13, 99))]
def build_hard(n: int = 80, seed: int = 11) -> list[dict]:
    rng = random.Random(seed)  # noqa: S311 (test data, not secrets)
    out: list[dict] = []
    seen: set[str] = set()
    while len(out) < n:
        template, big, small = HARD_TIERS[len(out) % len(HARD_TIERS)]
        nums = {"a": rng.randint(*big), "b": rng.randint(*small), "c": rng.randint(*small),
                "d": rng.randint(*small)}
        expr = template.format(**nums)
        value = eval(expr, {"__builtins__": {}})  # noqa: S307 (our own digits and operators only)
        if expr in seen:
            continue
        seen.add(expr)
        out.append({"id": f"hard-{len(out):02d}", "input": PROMPT.format(expr=expr),
                    "checker": {"type": "regex", "pattern": HARD_PATTERN, "ignore_commas": True},
                    "ground_truth": str(value), "meta": {"expr": expr}})
    return out


def _write(path: Path, cases: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(c, sort_keys=True) + "\n" for c in cases), encoding="utf-8")
    print(f"wrote {path}")


if __name__ == "__main__":
    _write(OUT, build())
    _write(OUT.with_name("math_hard_cases.jsonl"), build_hard())
