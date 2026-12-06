"""Write examples/real/math_cases.jsonl: 80 arithmetic questions whose answers come from code.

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
                    "checker": {"type": "regex", "pattern": r"Final answer:\s*\**\s*(-?\d+)"},
                    "ground_truth": str(value), "meta": {"expr": expr}})
    return out


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(c, sort_keys=True) + "\n" for c in build()), encoding="utf-8")
    print(f"wrote {OUT}")
