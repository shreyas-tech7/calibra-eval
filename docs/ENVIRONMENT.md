# Environment

Probed on 2026-12-04 from the cloud build VM (4 cores, Python 3.13, uv 0.11). Command: `curl -sS -o /dev/null -w '%{http_code}' -m 10 <url>`. A code of 000 means the proxy refused the connection.

| Host | Result |
| --- | --- |
| https://api.groq.com | blocked (000) |
| https://openrouter.ai | blocked (000) |
| https://huggingface.co | blocked (000) |
| https://registry.ollama.ai | blocked (000) |
| https://api.osv.dev | blocked (000) |
| https://semgrep.dev | blocked (000) |
| https://pypi.org/pypi/calibra-eval/json | 404, the name is free |

Real-model runs and Hugging Face downloads therefore happen on GitHub Actions runners, which have open internet. See `.github/workflows/record.yml`. The Hugging Face connector in the session could read dataset cards and file lists, which is how the dataset license was checked.

No provider keys are set. Nothing in the repo needs one.
