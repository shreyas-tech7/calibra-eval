# GitHub About box

Set these on the repo page (gear icon next to About), or with `gh api`.

**Description:** Check an LLM judge before you trust it: agreement with checker labels and MT-Bench human votes, position, length and self-preference bias, paired stats, full offline replay.

**Website:** https://shreyas-tech7.github.io/calibra-eval/

**Topics:** `llm-evaluation`, `evals`, `llm-as-a-judge`, `mt-bench`, `cohens-kappa`, `bootstrap`, `statistics`, `python`, `ollama`, `reproducibility`

**Social preview:** upload `docs/social-preview.png` (1280 x 640) under Settings, General, Social preview.

```bash
gh api -X PATCH repos/shreyas-tech7/calibra-eval -f description="Check an LLM judge before you trust it: agreement with checker labels and MT-Bench human votes, position, length and self-preference bias, paired stats, full offline replay." -f homepage="https://shreyas-tech7.github.io/calibra-eval/"
gh api -X PUT repos/shreyas-tech7/calibra-eval/topics -f "names[]=llm-evaluation" -f "names[]=evals" -f "names[]=llm-as-a-judge" -f "names[]=mt-bench" -f "names[]=cohens-kappa" -f "names[]=bootstrap" -f "names[]=statistics" -f "names[]=python" -f "names[]=ollama" -f "names[]=reproducibility"
```
