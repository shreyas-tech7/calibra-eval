"""Client for a local Ollama server, using its native /api/chat so num_ctx can be fixed."""

import json
import urllib.error
import urllib.request
from typing import Any


class OllamaError(RuntimeError):
    pass


class OllamaClient:
    """Takes the repo's request dict and returns the repo's response dict."""

    def __init__(self, host: str = "http://127.0.0.1:11434", timeout_s: float = 600, opener: Any=None) -> None:
        if not host.startswith(("http://", "https://")):
            raise ValueError(f"host must start with http:// or https://, got {host!r}")
        self.url = host.rstrip("/") + "/api/chat"
        self.timeout_s = timeout_s
        self.opener = opener or urllib.request.urlopen

    def __call__(self, request: dict[str, Any]) -> dict[str, Any]:
        options = {"temperature": request.get("temperature", 0.0), "seed": request.get("seed", 0),
                   "num_predict": request.get("max_tokens", 256)}
        if "num_ctx" in request:
            options["num_ctx"] = request["num_ctx"]
        body = json.dumps({"model": request["model"], "messages": request["messages"],
                           "stream": False, "options": options}).encode("utf-8")
        req = urllib.request.Request(self.url, data=body, method="POST",
                                     headers={"Content-Type": "application/json"})
        try:
            with self.opener(req, timeout=self.timeout_s) as resp:  # noqa: S310 (scheme checked)
                data = json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            raise OllamaError(f"ollama call failed: {e}") from e
        return {
            "text": data["message"]["content"],
            "model": data.get("model", request["model"]),
            "prompt_tokens": int(data.get("prompt_eval_count", 0)),
            "completion_tokens": int(data.get("eval_count", 0)),
            "tokens_exact": "eval_count" in data,
        }
