"""The one tool surface. Internal agents and external MCP clients call the same functions.

Every call: validate arguments (pydantic) -> kill switch for writes -> policy rules ->
approval bound to the payload hash -> run -> append to the hash-chained audit log.
A denied call is logged with the rule that denied it and is never silently dropped.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ValidationError

from erasureproof.config import canonical_json, sha256_text
from erasureproof.policy.rules import PolicyDenied, kill_engaged


@dataclass
class ToolSpec:
    name: str
    description: str
    args: type[BaseModel]
    handler: Callable[..., Any]
    write: bool = False
    roles: tuple[str, ...] = ()  # which agent roles may see it; MCP clients see all

    def schema(self) -> dict:
        return {
            "type": "function",
            "function": {"name": self.name, "description": self.description, "parameters": self.args.model_json_schema()},
        }


class ToolError(RuntimeError):
    pass


class Registry:
    def __init__(self, ws) -> None:
        self.ws = ws
        self.tools: dict[str, ToolSpec] = {}

    def add(self, spec: ToolSpec) -> None:
        self.tools[spec.name] = spec

    def for_role(self, role: str) -> list[ToolSpec]:
        return [t for t in self.tools.values() if role in t.roles]

    def call(self, name: str, args: dict | None, actor: str) -> dict:
        args = args or {}
        audit = self.ws.audit
        args_sha = sha256_text(canonical_json(args))
        spec = self.tools.get(name)
        if spec is None:
            audit.append(actor=actor, tool=name, args_sha256=args_sha, decision="denied", rule="unknown_tool")
            return {"ok": False, "error": f"unknown tool {name}"}
        try:
            parsed = spec.args.model_validate(args)
        except ValidationError as e:
            audit.append(
                actor=actor, tool=name, args_sha256=args_sha, decision="denied", rule="schema", detail=str(e.errors()[:3])
            )
            return {"ok": False, "error": f"invalid arguments: {e.errors()[:3]}"}
        if spec.write and kill_engaged(self.ws.cfg.path(self.ws.cfg.policy.kill_file)):
            audit.append(actor=actor, tool=name, args_sha256=args_sha, decision="denied", rule="kill_switch")
            return {"ok": False, "error": "kill switch engaged: all writes halted"}
        try:
            result = spec.handler(self.ws, parsed, actor)
        except PolicyDenied as e:
            audit.append(actor=actor, tool=name, args_sha256=args_sha, decision="denied", rule=e.rule, detail=e.detail)
            return {"ok": False, "denied": True, "rule": e.rule, "error": e.detail}
        except ToolError as e:
            audit.append(actor=actor, tool=name, args_sha256=args_sha, decision="error", detail=str(e)[:500])
            return {"ok": False, "error": str(e)}
        except Exception as e:  # an unexpected failure is still audited, never silent
            audit.append(
                actor=actor,
                tool=name,
                args_sha256=args_sha,
                decision="error",
                detail=f"{type(e).__name__}: {str(e)[:400]}",
                write=spec.write,
            )
            return {"ok": False, "error": f"{type(e).__name__}: {str(e)[:300]}"}
        result = {"ok": True, **(result or {})}
        audit.append(
            actor=actor,
            tool=name,
            args_sha256=args_sha,
            decision="allowed",
            write=spec.write,
            result_sha256=sha256_text(canonical_json(result)),
            **({"approval": result.pop("_approval")} if "_approval" in result else {}),
        )
        return result
