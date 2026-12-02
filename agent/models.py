"""Plain data containers shared across the agent."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Step:
    id: str
    title: str
    rationale: str = ""
    tool_hint: str = ""
    success_criteria: str = ""
    status: str = "pending"  # pending | running | done | failed | skipped
    summary: str = ""
    calls: list = field(default_factory=list)  # one dict per tool call (see Agent._run_step)

    @classmethod
    def from_dict(cls, d: dict, idx: int) -> "Step":
        return cls(
            id=str(d.get("id") or f"s{idx}"),
            title=str(d.get("title") or f"Step {idx}"),
            rationale=str(d.get("rationale") or ""),
            tool_hint=str(d.get("tool_hint") or ""),
            success_criteria=str(d.get("success_criteria") or ""),
        )

    def brief(self) -> dict:
        return {"id": self.id, "title": self.title, "tool_hint": self.tool_hint,
                "success_criteria": self.success_criteria, "status": self.status}


@dataclass
class Plan:
    goal: str
    steps: list
    assumptions: list = field(default_factory=list)
    clarification_needed: str | None = None
    version: int = 1


@dataclass
class ActContext:
    """Everything the 'act' policy (LLM or offline stub) is allowed to see."""
    goal: str
    plan: Plan
    step: Step
    step_calls: list          # calls made so far *in this step* (incl. failures, with results)
    results: dict             # step_id -> {"tool", "result", "all": [...]} for successful calls
    last_error: str | None
    tools: list               # tool specs


class ToolError(Exception):
    """Raised by tools. `transient=True` means 'worth retrying with the same arguments'."""

    def __init__(self, message: str, transient: bool = False, kind: str = "error"):
        super().__init__(message)
        self.transient = transient
        self.kind = kind


class LLMError(Exception):
    pass


def jsonable(obj: Any) -> Any:
    """Best-effort conversion so traces never crash on odd objects."""
    if isinstance(obj, (str, int, float, bool)) or obj is None:
        return obj
    if isinstance(obj, dict):
        return {str(k): jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [jsonable(v) for v in obj]
    return str(obj)
