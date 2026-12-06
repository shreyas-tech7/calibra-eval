"""The judge card: one page that says when a judge can be trusted, with rules stated on the page."""

import json
from pathlib import Path

import pytest

from calibra_eval import card
from calibra_eval.cli import main

ROOT = Path(__file__).parent.parent


def _real(model="qwen2.5:3b"):
    slug = model.replace(":", "-")
    return json.loads((ROOT / f"results/real/judge_{slug}.json").read_text(encoding="utf-8"))


def _edit(r, **changes):
    for path, value in changes.items():
        node = r
        *keys, last = path.split("__")
        for k in keys:
            node = node[k]
        node[last] = value
    return r


def test_card_holds_the_numbers_of_the_result_file():
    r = _real()
    c = card.judge_card(r)
    assert c["judge"]["model"] == "qwen2.5:3b" and c["judge"]["digest"] == r["judge"]["info"]["digest"]
    assert c["human_agreement"]["with_ties"] == r["human_agreement"]["agreement_with_ties"]
    assert c["checker_agreement"]["kappa"] == r["calibration"]["kappa"]
    assert c["failure"]["calls"] == r["cost"]["calls"]
    assert c["failure"]["unreadable"] == (r["invalid_verdicts"] + r["human_agreement"]["unreadable_verdicts"]
                                          + r["self_preference"]["unreadable_verdicts"]
                                          + r.get("tricky_pairs", {}).get("unreadable_verdicts", 0))
    assert c["cost"]["tokens_per_call"] == pytest.approx(
        (r["cost"]["prompt_tokens"] + r["cost"]["completion_tokens"]) / r["cost"]["calls"])
    assert set(c["biases"]) == {"position", "length", "self_preference"}
    assert c["recommended_use"] and c["do_not_use"]


def test_weak_agreement_forbids_the_uses_it_cannot_support():
    r = _edit(_real(), calibration__kappa={"value": 0.2, "ci95_bootstrap": [0.0, 0.4]},
              human_agreement__agreement_with_ties={"value": 0.30, "n": 400,
                                                    "ci95_cluster_bootstrap": [0.25, 0.36]})
    c = card.judge_card(r)
    text = " ".join(c["do_not_use"]).lower()
    assert "only pass or fail grader" in text
    assert "choosing between two chat answers" in text
    assert not any("pass or fail screen" in x for x in c["recommended_use"])


def test_strong_agreement_allows_screening():
    r = _edit(_real(), calibration__kappa={"value": 0.9, "ci95_bootstrap": [0.8, 0.97]},
              human_agreement__agreement_with_ties={"value": 0.66, "n": 400,
                                                    "ci95_cluster_bootstrap": [0.61, 0.71]})
    c = card.judge_card(r)
    assert any("pass or fail screen" in x for x in c["recommended_use"])
    assert not any("only pass or fail grader" in x for x in c["do_not_use"])
    assert not any("replacing human raters" in x for x in c["do_not_use"])


def test_slot_bias_and_tie_habit_are_named():
    r = _edit(_real(), position_probe__picks_A_rate={"value": 0.9, "ci95_bootstrap": [0.8, 0.95]},
              human_agreement__judge_ties=399, human_agreement__n_votes=400)
    text = " ".join(card.judge_card(r)["do_not_use"])
    assert "single order" in text and "tie" in text


def test_markdown_is_one_page_and_states_the_rules():
    md = card.card_markdown(card.judge_card(_real()), "results/real/judge_qwen2.5-3b.json")
    for heading in ("# Judge card: qwen2.5:3b", "## Human agreement", "## Biases", "## Failure rate",
                    "## Cost", "## Recommended use", "## Do not use for", "## Rules behind this card"):
        assert heading in md
    assert "results/real/judge_qwen2.5-3b.json" in md and len(md.splitlines()) <= 70


def test_cli_writes_markdown_and_json(tmp_path):
    assert main(["card", "qwen2.5:3b", "--results", str(ROOT / "results/real"), "--out", str(tmp_path)]) == 0
    assert (tmp_path / "qwen2.5-3b.md").read_text().startswith("# Judge card: qwen2.5:3b")
    assert json.loads((tmp_path / "qwen2.5-3b.json").read_text())["judge"]["model"] == "qwen2.5:3b"


def test_cli_names_the_judges_it_has(tmp_path, capsys):
    assert main(["card", "nope:1b", "--results", str(ROOT / "results/real"), "--out", str(tmp_path)]) == 2
    assert "qwen2.5:3b" in capsys.readouterr().err
