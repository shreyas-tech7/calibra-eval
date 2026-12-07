"""Check calibra's Inspect interop against the real inspect_ai library, offline.

inspect_ai is not a dependency, so run this in a throwaway environment:

    uv run --no-project --with inspect_ai==0.3.295 --with numpy python scripts/check_inspect_format.py

It makes a log with Inspect's mock model and imports it with calibra, then exports calibra results and
reads them back with Inspect. It exits with an error on the first mismatch.
"""

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from inspect_ai import Task, eval  # noqa: E402
from inspect_ai.dataset import Sample  # noqa: E402
from inspect_ai.log import read_eval_log  # noqa: E402
from inspect_ai.model import ModelOutput, get_model  # noqa: E402
from inspect_ai.scorer import match  # noqa: E402
from inspect_ai.solver import generate  # noqa: E402

from calibra_eval import inspect_io  # noqa: E402
from calibra_eval.cli import main  # noqa: E402


def check(ok: bool, what: str) -> None:
    if not ok:
        raise SystemExit(f"FAILED: {what}")
    print(f"ok: {what}")


def check_import(tmp: Path) -> None:
    task = Task(dataset=[Sample(id="a", input="say yes", target="yes"),
                         Sample(id="b", input="say no", target="no")],
                solver=generate(), scorer=match())
    # One right answer and one wrong answer, so a matching accuracy means something.
    replies = [ModelOutput.from_content("mockllm/model", "yes") for _ in range(2)]
    model = get_model("mockllm/model", custom_outputs=replies)
    log = eval(task, model=model, log_dir=str(tmp), log_format="json", display="none")[0]
    check(log.status == "success", "Inspect ran its mock model")
    path = next(tmp.glob("*.json"))
    res = inspect_io.import_log(path)
    accuracy = log.results.scores[0].metrics["accuracy"].value
    check(res["n_cases"] == 2, "import keeps every sample")
    check(accuracy == 0.5, "the mock run has one right and one wrong sample")
    check(abs(res["targets"][0]["pass_rate"]["value"] - accuracy) < 1e-9,
          f"import has Inspect's accuracy ({accuracy})")


def check_export(tmp: Path) -> None:
    judge = ROOT / "results/real/judge_qwen2.5-3b.json"
    cases = [("judge-checker", judge, []), ("judge-human", judge, ["--set", "human"]),
             ("eval", ROOT / "results/code_tasks.json", [])]
    for name, source, extra in cases:
        out = tmp / f"{name}.json"
        check(main(["export-inspect", str(source), "--out", str(out), *extra]) == 0, f"{name}: exported")
        log = read_eval_log(str(out))
        samples = log.samples or []
        right = sum(s.scores["calibra"].value == "C" for s in samples)
        value = log.results.scores[0].metrics["accuracy"].value
        check(len(samples) == log.results.total_samples, f"{name}: Inspect reads {len(samples)} samples")
        check(abs(right / len(samples) - value) < 1e-9, f"{name}: accuracy matches the sample scores")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as made, tempfile.TemporaryDirectory() as exported:
        check_import(Path(made))
        check_export(Path(exported))
