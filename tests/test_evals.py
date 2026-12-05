"""Every case in tests/evals/cases.jsonl gets the verdict the case names from the checkers."""

import json
from pathlib import Path

import pytest

from calibra_eval.checkers import check

ROOT = Path(__file__).resolve().parents[1]
CASES = [json.loads(line) for line in (ROOT / "tests" / "evals" / "cases.jsonl").read_text().splitlines()
         if line.strip()]


def test_there_are_five_to_ten_cases():
    assert 5 <= len(CASES) <= 10
    assert len({c["id"] for c in CASES}) == len(CASES)


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["id"])
def test_case(case, monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "must-not-leak")
    result = check(case["checker"], case["output"], case["ground_truth"])
    assert result.passed is case["expect_pass"], result.detail
