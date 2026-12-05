"""The frontier model: OpenAI-compatible chat with tools, a provider fallback chain, and token accounting.

Providers are tried in config order. A provider that fails (no credits, capacity, network) is
skipped for the rest of the run, and the switch is written to the ledger.
"""

from __future__ import annotations

import os
import time

import httpx

from erasureproof.config import Config, canonical_json, sha256_text
from erasureproof.proof.ledger import current_ledger
from erasureproof.sie.client import Sie


class LlmUnavailable(RuntimeError):
    pass


class Llm:
    def __init__(self, cfg: Config, sie: Sie) -> None:
        self.cfg = cfg
        self.sie = sie
        self.providers = list(cfg.llm.providers)
        self.dead: set[str] = set()
        self.failures: dict[str, int] = {}
        self.tokens_used = 0

    @property
    def active(self) -> str:
        for p in self.providers:
            if p.name not in self.dead:
                return f"{p.name}:{p.model}"
        return "none"

    def chat(
        self,
        messages: list[dict],
        role: str,
        tools: list[dict] | None = None,
        max_tokens: int | None = None,
        json_mode: bool = False,
    ) -> dict:
        if self.tokens_used > self.cfg.llm.token_budget_per_case:
            raise LlmUnavailable("token budget for this case exhausted")
        last_err = "no providers configured"
        for p in self.providers:
            if p.name in self.dead:
                continue
            body = {
                "messages": messages,
                "temperature": self.cfg.llm.temperature,
                "max_tokens": max_tokens or self.cfg.llm.max_tokens,
            }
            if tools:
                body["tools"] = tools
                body["tool_choice"] = "auto"
            if json_mode:
                body["response_format"] = {"type": "json_object"}
            t = time.time()
            try:
                res = self._call(p, body)
                if not res.get("choices"):
                    raise LlmUnavailable(f"no choices in response: {str(res)[:200]}")
            except Exception as e:
                last_err = f"{p.name}: {type(e).__name__}: {str(e)[:200]}"
                self.failures[p.name] = self.failures.get(p.name, 0) + 1
                if self.failures[p.name] >= 3:
                    self.dead.add(p.name)
                current_ledger().record(
                    provider="llm", role=role, primitive="chat", model=p.model, event="provider_failed", detail=last_err
                )
                continue
            usage = res.get("usage") or {}
            pt, ct = int(usage.get("prompt_tokens") or 0), int(usage.get("completion_tokens") or 0)
            self.tokens_used += pt + ct
            current_ledger().record(
                provider="llm",
                role=role,
                primitive="chat",
                model=p.model,
                via=p.name,
                latency_ms=round((time.time() - t) * 1000, 1),
                prompt_tokens=pt,
                completion_tokens=ct,
                finish_reason=(res.get("choices") or [{}])[0].get("finish_reason"),
                input_sha256=sha256_text(canonical_json(messages)),
                output_sha256=sha256_text(canonical_json(res.get("choices"))),
            )
            return res["choices"][0]["message"]
        raise LlmUnavailable(last_err)

    def _call(self, p, body: dict) -> dict:
        if p.via == "sie":
            return self._sie_chat(p.model, body)
        key = os.environ.get(p.api_key_env or "")
        base = os.environ.get(p.base_url_env or "")
        if not key or not base:
            raise LlmUnavailable(f"{p.name} not configured")
        for attempt in range(3):
            r = httpx.post(
                base.rstrip("/") + "/chat/completions",
                json={"model": p.model, **body},
                headers={"Authorization": f"Bearer {key}"},
                timeout=180,
            )
            if r.status_code in (429, 500, 502, 503, 504) and attempt < 2:
                time.sleep(float(r.headers.get("Retry-After") or 3 * (attempt + 1)))
                continue
            if r.status_code >= 400:
                raise LlmUnavailable(f"HTTP {r.status_code}: {r.text[:200]}")
            return r.json()
        raise LlmUnavailable("rate limited")

    def _sie_chat(self, model: str, body: dict) -> dict:
        """Frontier calls through SIE are not cached: agent turns must be live."""
        client = self.sie.client
        kw = {k: v for k, v in body.items() if k not in ("messages",)}
        res = client.chat_completions(model, body["messages"], extra_body={"reasoning_effort": "none"}, **kw)
        from erasureproof.sie.client import _plain

        return _plain(res)
