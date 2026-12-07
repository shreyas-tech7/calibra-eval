"""Result files must be strict JSON, so the docs explorer and other readers can parse them."""
import json

from calibra_eval.suite import _round, write_json


def test_round_turns_nan_into_none():
    out = _round({"a": float("nan"), "b": [1.0, float("nan")], "c": 0.1234567})
    assert out == {"a": None, "b": [1.0, None], "c": 0.123457}


def test_write_json_has_no_nan(tmp_path):
    p = tmp_path / "r.json"
    write_json(_round({"value": float("nan")}), p)
    text = p.read_text(encoding="utf-8")
    assert "NaN" not in text
    assert json.loads(text) == {"value": None}


def test_committed_results_are_strict_json():
    from pathlib import Path

    def no_nan(x):
        raise ValueError(f"non-standard constant {x}")

    for path in sorted(Path("results").rglob("*.json")):
        json.loads(path.read_text(encoding="utf-8"), parse_constant=no_nan)
