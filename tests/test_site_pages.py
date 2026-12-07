import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build_site_pages", ROOT / "scripts/build_site_pages.py")
assert spec is not None and spec.loader is not None
site = importlib.util.module_from_spec(spec)
spec.loader.exec_module(site)


def test_explorer_data_joins_votes_and_judge(tmp_path):
    (tmp_path / "data/mt_bench_human").mkdir(parents=True)
    (tmp_path / "results/real").mkdir(parents=True)
    vote = {"id": "v1", "question": "Q" * 2000, "answer_a": "a", "answer_b": "b",
            "model_a": "m1", "model_b": "m2", "category": "math", "question_id": 101}
    unused = dict(vote, id="v2")
    (tmp_path / "data/mt_bench_human/sample.jsonl").write_text(
        json.dumps(vote) + "\n" + json.dumps(unused) + "\n", encoding="utf-8")
    report = {"judge": {"model": "j:1b"}, "human_agreement": {
        "agreement_with_ties": {"point": 0.5}, "agreement_without_ties": {"point": 1.0},
        "votes": [{"id": "v1", "judge": "model_a", "human": "model_b"}]}}
    (tmp_path / "results/real/judge_x.json").write_text(json.dumps(report), encoding="utf-8")
    data = site.explorer_data(tmp_path)
    assert [j["name"] for j in data["judges"]] == ["j:1b"]
    assert data["judges"][0]["verdicts"] == {"v1": "model_a"}
    assert list(data["votes"]) == ["v1"]
    assert len(data["votes"]["v1"]["question"]) == site.SNIPPET


def test_explorer_data_empty_without_results(tmp_path):
    data = site.explorer_data(tmp_path)
    assert data["judges"] == [] and data["votes"] == {}


def test_site_pages_are_current():
    assert site.main(["--check"]) == 0


def test_explorer_page_uses_text_not_html():
    page = (ROOT / "docs/explorer/index.html").read_text(encoding="utf-8")
    assert "innerHTML" not in page
    assert 'fetch("data.json")' in page


def test_every_recorded_judge_has_a_card_on_the_site():
    names = {f.stem.removeprefix("judge_") for f in (ROOT / "results/real").glob("judge_*.json")}
    pages = {p.relative_to(ROOT / "docs").as_posix() for p in site.outputs()}
    assert {f"cards/{n}.md" for n in names} | {f"cards/{n}.json" for n in names} <= pages
    index = site.outputs()[ROOT / "docs/cards/index.md"]
    assert all(f"({n}.md)" in index for n in names)
