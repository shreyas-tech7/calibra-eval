# Security policy

## Supported versions

Only the latest release of calibra-eval gets fixes.

## Report a problem

Please report a vulnerability privately with GitHub's
[private vulnerability reporting](https://github.com/shreyas-tech7/calibra-eval/security/advisories/new).
Do not open a public issue. You should get a reply within 7 days.

## What is in scope

- Secret handling: keys are read only from environment variables and never written to results,
  fixtures or logs.
- The fixture cache: a cache file must never make calibra call a model or run code it did not ask for.
- The GitHub workflows: least-privilege permissions, pinned actions, no `pull_request_target`, and the
  record workflow never runs on pull requests.

## What is not in scope

The `unittest` checker runs candidate code in a subprocess with a timeout and a clean environment.
It is not a sandbox. Do not point calibra at untrusted code on a machine that holds secrets.
