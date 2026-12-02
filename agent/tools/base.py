"""Tool interface + registry."""
from __future__ import annotations

from pathlib import Path

from ..models import ToolError


class ToolContext:
    def __init__(self, workdir: Path):
        self.workdir = Path(workdir).resolve()
        self.workdir.mkdir(parents=True, exist_ok=True)

    def resolve(self, path: str) -> Path:
        """Resolve `path` and refuse anything outside the workdir (no path traversal)."""
        p = Path(path)
        p = (p if p.is_absolute() else self.workdir / p).resolve()
        if self.workdir != p and self.workdir not in p.parents:
            raise ToolError(f"path {path!r} is outside the agent workspace", kind="forbidden")
        return p


class Tool:
    name = ""
    description = ""
    params: dict = {}          # arg name -> human description (also shown to the LLM)
    required: tuple = ()       # keys a *valid* result must contain

    def __init__(self, ctx: ToolContext):
        self.ctx = ctx

    def run(self, **kwargs) -> dict:
        raise NotImplementedError

    def validate(self, result) -> str | None:
        """Return a problem description if the result is unusable, else None."""
        if not isinstance(result, dict) or not result:
            return "tool returned an empty or non-object result"
        missing = [k for k in self.required if k not in result]
        return f"result is missing expected keys {missing}" if missing else None

    def spec(self) -> dict:
        return {"name": self.name, "description": self.description, "params": self.params}


class Registry:
    def __init__(self, tools: list):
        self._tools = {t.name: t for t in tools}

    def get(self, name: str) -> Tool:
        if name not in self._tools:
            raise ToolError(f"unknown tool {name!r}; available: {sorted(self._tools)}", kind="unknown_tool")
        return self._tools[name]

    def specs(self) -> list:
        return [t.spec() for t in self._tools.values()]

    def names(self) -> list:
        return sorted(self._tools)
