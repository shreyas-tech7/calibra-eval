# Proposals

Ideas that the brief does not list. The owner picks what gets built. Done in v0.2: self-preference probe,
`calibra diff`, stratified and cluster bootstrap.

- OpenTelemetry GenAI trace export. Pin the semantic conventions version, because they are still marked as
  in development.
- Judge prompt sensitivity: rerun the human-pair audit with three rewordings of the judge prompt and report how much
  agreement moves.
- Larger reference judge: add one hosted model through a free provider key as an extra row, clearly labeled.
- Reference-guided judging: give the judge the checker's answer for math items and measure the change in kappa.
- Chain-of-thought judge: let the judge write a short reasoning before the verdict and measure agreement and cost.
- Verify the paper's S1 numbers in `docs/DATA.md` from the PDF table and add them to the README comparison.

## Small fixes left from the release check

The reviewer flagged these. None of them changes a committed number.

- Drop the unused `FixtureStore.__len__` and the `else 0.0` kappa branch that cannot run.
- Score bootstrap resamples with a single label carefully on small task-type subsets.
- Build cost rows once and reuse them, so a model name with `|` cannot break the table.
- Make the model request seed collision-free past 1000 samples.
- Check in `_pairs` that the right and wrong answers share a question, and warn on extra cases.
- Resolve `_file` paths against the results folder, so `readme --check` works from any folder.
- Say "and N more" when the judge error list is cut at 12 rows.
- Check the `record.yml` model input against a regex before `sed` writes it into TOML.
- Replace the wall-clock assert in `test_runner.py` and tighten the kappa CI test.
