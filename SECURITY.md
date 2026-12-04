# Security policy

## Supported versions

Only the latest release gets fixes.

## Reporting a problem

Use GitHub private vulnerability reporting: open the repository's Security tab and choose "Report a vulnerability". Please do not open a public issue for a security problem. You can expect a first reply within a week.

## Things to know

- The code checkers run model-written code in a subprocess with a timeout and a clean environment. That is not a sandbox. Only record against models whose code you are willing to run.
- API keys are read from environment variables only and are never written to fixtures or results.
- The record workflow runs on pushes to this repository and by hand. It never runs on pull requests from forks.
