# Scope

calibra-eval runs agent evals from recorded fixtures and measures how far its LLM judge can be trusted. Record mode calls a real model endpoint.

## What it may do

- Replay suites from fixtures with no network.
- In record mode, send case inputs to the endpoint in `LLM_BASE_URL` and save the replies as fixtures.
- Run model-written code from a suite in a subprocess with a timeout and only `PATH` in its environment.
- Write result JSON, the README tables, the results page and a pull request comment body.

## What it must never do

- Follow a redirect with the API key attached. The adapter refuses redirects.
- Give model-written code the API key or any other environment variable except `PATH`.
- Change `tests/reference/` values to make a test pass.
- Reach a non-local host during tests. `tests/conftest.py` blocks it.

## Steps that need a human yes

- Record mode. A person sets `LLM_API_KEY` and runs the manual `Record` workflow or `calibra run --record`.
- Recording against a model whose code you would not run. The unit test checker is not a security sandbox.
- Posting results. The `Eval comment` workflow posts one comment on a pull request from this repo. Turn it off in the workflow file if you do not want that.

## How we check it

`evals/cases.jsonl` lists checker inputs, model outputs and the verdict each must get. `tests/test_evals.py` runs every case.
