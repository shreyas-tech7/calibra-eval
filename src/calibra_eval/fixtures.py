"""Record and replay. Each model call is saved under the SHA-256 of its canonical request."""

import gzip
import json
import os
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .canon import canonical_json, request_key


class MissingFixture(KeyError):
    """Replay mode met a request that was never recorded."""


class FixtureStore:
    """A JSON Lines file of {key, request, response}, written sorted by key."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self._lock = threading.Lock()
        self._items: dict[str, dict[str, Any]] = {}
        self.dirty = False
        if self.path.exists():
            raw = self.path.read_bytes()
            if self.path.suffix == ".gz":
                raw = gzip.decompress(raw)
            for line in raw.decode("utf-8").splitlines():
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
            data = ("\n".join(lines) + ("\n" if lines else "")).encode("utf-8")
            if self.path.suffix == ".gz":  # mtime 0, so the bytes match on every machine
                data = gzip.compress(data, compresslevel=9, mtime=0)
            self.path.write_bytes(data)
            self.dirty = False


def _shard() -> tuple[int, int] | None:
    """CALIBRA_SHARD="i/n" makes record mode call the model only for requests whose key falls in
    share i of n. Parallel record jobs split one suite this way. Their reports are partial."""
    value = os.environ.get("CALIBRA_SHARD", "")
    if not value:
        return None
    i, n = (int(x) for x in value.split("/"))
    if not 0 <= i < n:
        raise ValueError(f"CALIBRA_SHARD must be i/n with 0 <= i < n, got {value!r}")
    return i, n


class CachedModel:
    """Wrap a model client. Replay reads fixtures only. Record calls the client for new requests."""

    def __init__(self, client: Callable[[dict[str, Any]], dict[str, Any]] | None, store: FixtureStore,
                 mode: str = "replay", recorded_on: str = "") -> None:
        if mode not in ("replay", "record"):
            raise ValueError(f"mode must be replay or record, not {mode!r}")
        self.client = client
        self.store = store
        self.mode = mode
        self.recorded_on = recorded_on or time.strftime("%Y-%m-%d", time.gmtime())
        self.shard = _shard() if mode == "record" else None

    def __call__(self, request: dict[str, Any]) -> dict[str, Any]:
        if request in self.store:
            return self.store.get(request)
        if self.mode == "replay":
            raise MissingFixture(
                f"replay mode: no fixture for request key {request_key(request)}. "
                "Run with --record to create it."
            )
        if self.shard and int(request_key(request), 16) % self.shard[1] != self.shard[0]:
            return {"text": "", "model": request.get("model", ""), "skipped": True}
        if self.client is None:
            raise MissingFixture(f"no model client to record request key {request_key(request)}")
        start = time.perf_counter()
        response = self.client(request)
        response = dict(response)
        response["latency_ms"] = round((time.perf_counter() - start) * 1000, 3)
        response["recorded_on"] = self.recorded_on
        self.store.put(request, response)
        return response
