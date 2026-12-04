"""Record and replay. Each model call is saved under the SHA-256 of its canonical request."""

import gzip
import json
import threading
import time
from pathlib import Path
from typing import Any

from .canon import canonical_json, request_key


class MissingFixture(KeyError):
    """Replay mode met a request that was never recorded."""


class FixtureStore:
    """A JSON Lines file of {key, request, response}, written sorted by key."""

    def __init__(self, path: Any) -> None:
        self.path = Path(path)
        self._lock = threading.Lock()
        self._items: dict[str, dict[str, Any]] = {}
        self.dirty = False
        if self.path.exists():
            self.update_from(self.path)

    @staticmethod
    def _read(path: Path) -> str:
        if path.suffix == ".gz":
            return gzip.decompress(path.read_bytes()).decode("utf-8")
        return path.read_text(encoding="utf-8")

    def update_from(self, path: Any) -> None:
        """Add every fixture of another file (plain or .gz). Later files win on equal keys."""
        for line in self._read(Path(path)).splitlines():
            if line.strip():
                item = json.loads(line)
                self._items[item["key"]] = item

    def __len__(self) -> int:
        return len(self._items)

    def __contains__(self, request: dict[str, Any]) -> bool:
        return request_key(request) in self._items

    def get(self, request: dict[str, Any]) -> dict[str, Any]:
        key = request_key(request)
        with self._lock:
            if key not in self._items:
                raise MissingFixture(f"no fixture for request key {key}")
            response: dict[str, Any] = self._items[key]["response"]
            return response

    def put(self, request: dict[str, Any], response: dict[str, Any]) -> None:
        key = request_key(request)
        with self._lock:
            self._items[key] = {"key": key, "request": request, "response": response}
            self.dirty = True

    def dates(self) -> list[str]:
        """The distinct recorded_on dates of the stored responses."""
        found = {item["response"].get("recorded_on", "") for item in self._items.values()}
        return sorted(found - {""})

    def save(self) -> None:
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            lines = [canonical_json(self._items[k]) for k in sorted(self._items)]
            text = "\n".join(lines) + ("\n" if lines else "")
            if self.path.suffix == ".gz":  # mtime=0 keeps the bytes the same on every save
                self.path.write_bytes(gzip.compress(text.encode("utf-8"), mtime=0))
            else:
                self.path.write_text(text, encoding="utf-8")
            self.dirty = False


class CachedModel:
    """Wrap a model client. Replay reads fixtures only. Record calls the client for new requests."""

    def __init__(self, client: Any, store: FixtureStore, mode: str = "replay", recorded_on: str = "") -> None:
        if mode not in ("replay", "record"):
            raise ValueError(f"mode must be replay or record, not {mode!r}")
        self.client = client
        self.store = store
        self.mode = mode
        self.recorded_on = recorded_on or time.strftime("%Y-%m-%d", time.gmtime())

    def __call__(self, request: dict[str, Any]) -> dict[str, Any]:
        if request in self.store:
            return self.store.get(request)
        if self.mode == "replay":
            raise MissingFixture(
                f"replay mode: no fixture for request key {request_key(request)}. "
                "Run with --record to create it."
            )
        start = time.perf_counter()
        response = self.client(request)
        response = dict(response)
        response["latency_ms"] = round((time.perf_counter() - start) * 1000, 3)
        response["recorded_on"] = self.recorded_on
        self.store.put(request, response)
        return response
