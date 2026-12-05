"""SIE access for every specialist role: extract, encode, score, classify, guard.

- one content-addressed cache entry per item, so repeated text is never billed twice and
  `EP_OFFLINE=1` replays every recorded answer without opening a socket;
- every call is written to the ledger with model, primitive, latency and credits;
- the SDK already honours `Retry-After` on 503 and backs off on 429.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any

from erasureproof.config import Config, canonical_json, sha256_text
from erasureproof.proof.ledger import current_ledger


class SieUnavailable(RuntimeError):
    pass


def _plain(obj: Any) -> Any:
    """SDK results contain numpy arrays and dataclass-like objects; reduce to JSON types."""
    if hasattr(obj, "tolist"):
        return obj.tolist()
    if isinstance(obj, dict):
        return {k: _plain(v) for k, v in obj.items()}
    if isinstance(obj, list | tuple):
        return [_plain(v) for v in obj]
    if hasattr(obj, "__dict__") and not isinstance(obj, type):
        return {k: _plain(v) for k, v in vars(obj).items()}
    return obj


def _credits(res: Any) -> int:
    try:
        req = res.get("request") or {}
        return int(req.get("credits_debited") or (res.get("usage") or {}).get("credits_charged") or 0)
    except AttributeError:
        return 0


class Sie:
    BATCH = 32

    def __init__(self, cfg: Config, offline: bool | None = None) -> None:
        self.cfg = cfg
        self.models = cfg.sie.models
        self.cache_dir = cfg.path(cfg.sie.cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.offline = offline if offline is not None else os.environ.get("EP_OFFLINE") == "1"
        self._client = None

    # ------------------------------------------------------------------ plumbing
    @property
    def client(self):
        if self.offline:
            raise SieUnavailable("offline mode: no recorded answer for this call")
        if self._client is None:
            key = os.environ.get(self.cfg.sie.api_key_env)
            if not key:
                raise SieUnavailable(f"{self.cfg.sie.api_key_env} is not set")
            from sie_sdk import SIEClient

            base = os.environ.get(self.cfg.sie.base_url_env) or None
            self._client = SIEClient(base) if base else SIEClient()
        return self._client

    def _key(self, primitive: str, model: str, payload: Any) -> Path:
        h = sha256_text(canonical_json({"p": primitive, "m": model, "x": payload})).split(":")[1]
        return self.cache_dir / h[:2] / f"{h}.json"

    def _get(self, path: Path) -> Any | None:
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
        return None

    def _put(self, path: Path, value: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value), encoding="utf-8")

    def _log(self, role, primitive, model, n, started, credits, cached, inp, out) -> None:
        current_ledger().record(
            provider="sie",
            role=role,
            primitive=primitive,
            model=model,
            items=n,
            latency_ms=round((time.time() - started) * 1000, 1),
            credits=credits,
            cached=cached,
            input_sha256=sha256_text(canonical_json(inp)),
            output_sha256=sha256_text(canonical_json(out)),
        )

    def _batched(self, role: str, primitive: str, model: str, payloads: list, call) -> list:
        """Per-item cache; uncached items are sent in batches; one ledger entry per network call."""
        results: list = [None] * len(payloads)
        missing: list[int] = []
        for i, p in enumerate(payloads):
            hit = self._get(self._key(primitive, model, p))
            if hit is not None:
                results[i] = hit
            else:
                missing.append(i)
        if len(missing) < len(payloads):
            t = time.time()
            self._log(
                role,
                primitive,
                model,
                len(payloads) - len(missing),
                t,
                0,
                True,
                [payloads[i] for i in range(len(payloads)) if i not in missing],
                "cache",
            )
        for start in range(0, len(missing), self.BATCH):
            idx = missing[start : start + self.BATCH]
            t = time.time()
            raw, credits = call([payloads[i] for i in idx])
            for i, r in zip(idx, raw, strict=True):
                results[i] = r
                self._put(self._key(primitive, model, payloads[i]), r)
            self._log(role, primitive, model, len(idx), t, credits, False, [payloads[i] for i in idx], raw)
        return results

    # ------------------------------------------------------------------ primitives
    def extract(self, texts: list[str], labels: list[str], role: str = "extract_pii") -> list[list[dict]]:
        from sie_sdk.types import Item

        model = self.models[role]

        def call(batch):
            res = self.client.extract(model, [Item(text=b["text"]) for b in batch], labels=labels)
            res = res if isinstance(res, list) else [res]
            credits = sum(_credits(r) for r in res)
            return [[_plain(e) for e in r["entities"]] for r in res], credits

        payloads = [{"text": t, "labels": labels} for t in texts]
        return self._batched(role, "extract", model, payloads, call)

    def classify(self, texts: list[str], labels: list[str], role: str = "classify") -> list[list[dict]]:
        """Zero-shot classification through the extract primitive (GLiClass / GLiGuard)."""
        from sie_sdk.types import Item

        model = self.models[role]

        def call(batch):
            res = self.client.extract(model, [Item(text=b["text"]) for b in batch], labels=labels)
            res = res if isinstance(res, list) else [res]
            return [[_plain(c) for c in r["classifications"]] for r in res], sum(_credits(r) for r in res)

        payloads = [{"text": t, "labels": labels} for t in texts]
        return self._batched(role, "extract", model, payloads, call)

    def embed(self, texts: list[str], is_query: bool = False, role: str = "embed") -> list[list[float]]:
        from sie_sdk.types import Item

        model = self.models["embed"]

        def call(batch):
            res = self.client.encode(model, [Item(text=b["text"]) for b in batch], is_query=is_query)
            res = res if isinstance(res, list) else [res]
            return [_plain(r["dense"]) for r in res], sum(_credits(r) for r in res)

        payloads = [{"text": t, "q": is_query} for t in texts]
        return self._batched(role, "encode", model, payloads, call)

    def sparse(self, texts: list[str], is_query: bool = False, role: str = "embed_sparse") -> list[dict]:
        from sie_sdk.types import Item

        model = self.models["embed"]

        def call(batch):
            res = self.client.encode(
                model, [Item(text=b["text"]) for b in batch], output_types=["sparse"], is_query=is_query
            )
            res = res if isinstance(res, list) else [res]
            out = []
            for r in res:
                sp = _plain(r["sparse"])
                out.append({"indices": [int(i) for i in sp["indices"]], "values": [float(v) for v in sp["values"]]})
            return out, sum(_credits(r) for r in res)

        payloads = [{"text": t, "q": is_query, "sparse": True} for t in texts]
        return self._batched(role, "encode", model, payloads, call)

    def rerank(self, query: str, docs: list[str], role: str = "rerank") -> list[float]:
        from sie_sdk.types import Item

        model = self.models["rerank"]
        payload = {"query": query, "docs": docs}
        path = self._key("score", model, payload)
        t = time.time()
        cached = self._get(path)
        if cached is not None:
            self._log(role, "score", model, len(docs), t, 0, True, payload, cached)
            return cached
        res = self.client.score(model, Item(text=query), [Item(text=d) for d in docs])
        res = _plain(res)
        by_id = {s["item_id"]: s["score"] for s in res["scores"]}
        scores = [float(by_id.get(f"item-{i}", 0.0)) for i in range(len(docs))]
        self._put(path, scores)
        self._log(role, "score", model, len(docs), t, _credits(res), False, payload, scores)
        return scores

    def chat(self, model: str, messages: list[dict], role: str, **kw) -> dict:
        """Chat completion through SIE (guard verdicts, and the SIE-hosted frontier fallback)."""
        payload = {"messages": messages, **kw}
        path = self._key("generate", model, payload)
        t = time.time()
        cached = self._get(path)
        if cached is not None:
            self._log(role, "generate", model, 1, t, 0, True, payload, cached)
            return cached
        res = _plain(self.client.chat_completions(model, messages, **kw))
        self._put(path, res)
        usage = res.get("usage") or {}
        current_ledger().record(
            provider="sie",
            role=role,
            primitive="generate",
            model=model,
            items=1,
            latency_ms=round((time.time() - t) * 1000, 1),
            credits=_credits(res),
            cached=False,
            prompt_tokens=usage.get("prompt_tokens", 0),
            completion_tokens=usage.get("completion_tokens", 0),
            input_sha256=sha256_text(canonical_json(payload)),
            output_sha256=sha256_text(canonical_json(res)),
        )
        return res

    def available_models(self) -> list[str]:
        return [m.get("id") if isinstance(m, dict) else str(m) for m in _plain(self.client.list_models())]
