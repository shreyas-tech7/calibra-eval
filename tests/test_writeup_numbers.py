"""docs/writeup.md: every decimal in a paragraph comes from a file that paragraph links to.

A number copied by hand, or left over from an older run, fails here.
"""

import json
import re
from itertools import permutations
from pathlib import Path

import pytest

from calibra_eval.diff import diff_judges

ROOT = Path(__file__).resolve().parent.parent
BLOB = "https://github.com/shreyas-tech7/calibra-eval/blob/main/"
DECIMAL = re.compile(r"(?<![\w.])[+-]?\d+\.\d{2,}(?!\w|\.\d)")


def _numbers(node):
    if isinstance(node, dict):
        for value in node.values():
            yield from _numbers(value)
    elif isinstance(node, list):
        for value in node:
            yield from _numbers(value)
    elif isinstance(node, (int, float)) and not isinstance(node, bool):
        yield float(node)


def _pool(paths):
    """The numbers a paragraph may quote: the linked files, one minus each share (a flip rate is one
    minus a consistency) and the paired comparison of any two linked judge results."""
    loaded = [json.loads((ROOT / p).read_text(encoding="utf-8")) for p in paths if p.endswith(".json")]
    pool = [x for data in loaded for x in _numbers(data)]
    pool += [1 - x for x in pool if 0 <= x <= 1]
    judges = [d for d in loaded if isinstance(d, dict) and d.get("kind") == "judge"]
    for a, b in permutations(judges, 2):
        for row in diff_judges(a, b):
            pool += list(_numbers(row))
    return pool


def _paragraphs():
    text = (ROOT / "docs/writeup.md").read_text(encoding="utf-8")
    return [p for p in re.split(r"\n\s*\n", text) if p.strip()]


def _links(paragraph):
    return re.findall(re.escape(BLOB) + r"([^)\s]+)", paragraph)


def unsupported(paragraph):
    """Decimals in the paragraph that none of its linked files can produce."""
    prose = re.sub(r"\]\([^)]*\)", "]", paragraph)
    pool = _pool(_links(paragraph))
    out = []
    for token in DECIMAL.findall(prose):
        value, half_unit = float(token), 0.5 * 10 ** -len(token.split(".")[1])
        if not any(abs(abs(x) - abs(value)) <= half_unit + 1e-9 for x in pool):
            out.append(token)
    return out


def test_every_linked_file_exists():
    missing = [p for para in _paragraphs() for p in _links(para) if not (ROOT / p).is_file()]
    assert not missing


def test_every_decimal_comes_from_a_linked_file():
    bad = {para[:60]: found for para in _paragraphs() if (found := unsupported(para))}
    assert not bad


@pytest.mark.parametrize("paragraph", [
    "Agreement was 0.987.",  # no link at all
    f"Agreement was 0.987 ([paper]({BLOB}examples/real/paper_reference.json)).",  # not in the file
])
def test_a_made_up_number_is_caught(paragraph):
    assert unsupported(paragraph) == ["0.987"]


def test_length_stays_in_range():
    words = len((ROOT / "docs/writeup.md").read_text(encoding="utf-8").split())
    assert 800 <= words <= 1500
