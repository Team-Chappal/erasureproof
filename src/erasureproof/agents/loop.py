"""A bounded tool-calling loop. The model acts only through registry tools; every call is audited.

Two disciplines keep a small model on task:
- nudges: if a required tool has not been called by a given step, a reminder is injected;
- history compression: tool results older than the last few are shortened, so long sessions
  do not resend every file the model has already read.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field

from erasureproof.llm import Llm, LlmUnavailable
from erasureproof.tools.registry import Registry

KEEP_FULL = 6
SHORT = 500


@dataclass
class Nudge:
    at_step: int
    unless_called: str  # tool name; the nudge is skipped once this tool has been called successfully
    message: str


@dataclass
class Transcript:
    role: str
    steps: list[dict] = field(default_factory=list)
    final: str = ""
    stopped: str = ""
    tokens: int = 0
    nudges: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "role": self.role,
            "steps": self.steps,
            "final": self.final,
            "stopped": self.stopped,
            "tokens": self.tokens,
            "nudges": self.nudges,
        }


def _compress(messages: list[dict]) -> None:
    tool_idx = [i for i, m in enumerate(messages) if m["role"] == "tool"]
    for i in tool_idx[:-KEEP_FULL]:
        c = messages[i]["content"]
        if len(c) > SHORT:
            messages[i]["content"] = c[:SHORT] + f' ..."[truncated {len(c) - SHORT} chars; call the tool again if needed]"'


def run_tool_loop(
    llm: Llm,
    reg: Registry,
    role: str,
    system: str,
    user: str,
    max_steps: int,
    on_step: Callable[[dict], None] | None = None,
    stop_when: Callable[[], bool] | None = None,
    wrap_up: str | None = None,
    nudges: list[Nudge] | None = None,
) -> Transcript:
    tools = [t.schema() for t in reg.tools.values() if role in t.roles]
    messages: list[dict] = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    tr = Transcript(role=role)
    start_tokens = llm.tokens_used
    called_ok: set[str] = set()
    for step in range(max_steps):
        for n in nudges or []:
            if step == n.at_step and n.unless_called not in called_ok:
                messages.append({"role": "user", "content": n.message})
                tr.nudges.append(f"step {step + 1}: {n.message[:80]}")
        if step == max_steps - 3 and wrap_up:
            messages.append({"role": "user", "content": wrap_up})
        _compress(messages)
        try:
            msg = llm.chat(messages, role=role, tools=tools)
        except LlmUnavailable as e:
            tr.stopped = f"llm_unavailable: {e}"
            break
        calls = msg.get("tool_calls") or []
        messages.append(
            {"role": "assistant", "content": msg.get("content") or "", **({"tool_calls": calls} if calls else {})}
        )
        if not calls:
            tr.final = (msg.get("content") or "").strip()
            tr.stopped = "final_answer"
            break
        for c in calls:
            fn = c.get("function", {})
            try:
                args = json.loads(fn.get("arguments") or "{}")
            except json.JSONDecodeError:
                args = {"_unparseable": fn.get("arguments", "")[:200]}
            result = reg.call(fn.get("name", ""), args, actor=role)
            if result.get("ok"):
                called_ok.add(fn.get("name", ""))
            rec = {
                "step": step + 1,
                "tool": fn.get("name"),
                "args": _short(args),
                "ok": result.get("ok"),
                "denied": result.get("denied", False),
                "error": result.get("error"),
                "tokens_so_far": llm.tokens_used - start_tokens,
            }
            tr.steps.append(rec)
            if on_step:
                on_step(rec)
            messages.append(
                {"role": "tool", "tool_call_id": c.get("id", ""), "content": json.dumps(result, default=str)[:4000]}
            )
        if stop_when and stop_when():
            tr.stopped = "goal_reached"
            break
    else:
        tr.stopped = "step_budget"
    tr.tokens = llm.tokens_used - start_tokens
    return tr


def _short(args: dict) -> dict:
    out = {}
    for k, v in args.items():
        s = v if isinstance(v, int | float | bool) else str(v)
        out[k] = s if not isinstance(s, str) or len(s) < 160 else s[:157] + "..."
    return out
