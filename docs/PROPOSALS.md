# Proposals

Ideas that the brief does not list. The owner picks what gets built.

- Harder answer set for self-preference. The v0.2 probe exists, but the answer models made almost no
  mistakes (llama 0, qwen 3 wrong of 96), so the bonus within wrong answers is empty. Harder math
  (multi-step word problems) or harder code tasks would give both families wrong answers to compare.
- A 7B or 8B judge in the record workflow, to see how agreement with humans grows with size.
- A judge prompt that asks for one short reason before the verdict, to test whether it helps arithmetic,
  where all three 3B judges sat near chance.
- OpenTelemetry GenAI trace export (the brief's stretch item). Pin the semantic conventions
  version, because they are still marked as in development.

Built in v0.2.0: the self-preference probe across two families, the `calibra diff` command, the stratified bootstrap by task type and the cluster bootstrap for repeated samples.

Open as issues: OpenTelemetry export (#4), judge prompt sensitivity (#5), dead code (#6, good first issue), reference-guided math judging (#7).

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
- Mark a shard result as partial when some of its requests failed, so `calibra diff` never compares a half run.
- Let `calibra diff` take a single file and print its summary instead of failing.
