"""Deliberate fault injection so recovery behaviour can be demonstrated on demand.

Spec format:  TOOL:MODE[:COUNT]      e.g.  github_download:timeout:1   analyze_code:garbage:*
  MODE   timeout | http500 | error | garbage | empty
  COUNT  number of calls to break (default 1); '*' = every call
"""
from __future__ import annotations

from .models import ToolError

MODES = {"timeout", "http500", "error", "garbage", "empty"}


class Fault:
    def __init__(self, tool: str, mode: str, remaining: int | None):
        self.tool, self.mode, self.remaining = tool, mode, remaining

    def fire(self):
        if self.mode == "timeout":
            raise ToolError("[injected] request timed out after 20s", transient=True, kind="timeout")
        if self.mode == "http500":
            raise ToolError("[injected] upstream returned HTTP 503", transient=True, kind="http_5xx")
        if self.mode == "error":
            raise ToolError("[injected] permanent tool failure", transient=False, kind="error")
        if self.mode == "garbage":
            return {"_garbage": "<html><body>502 Bad Gateway</body></html>"}
        return {}  # 'empty'


class FaultInjector:
    def __init__(self, specs=None):
        self.faults: list = []
        for s in specs or []:
            parts = s.split(":")
            if len(parts) < 2 or parts[1] not in MODES:
                raise ValueError(f"bad fault spec {s!r}; expected TOOL:MODE[:COUNT] with MODE in {sorted(MODES)}")
            count = parts[2] if len(parts) > 2 else "1"
            self.faults.append(Fault(parts[0], parts[1], None if count in ("*", "always") else int(count)))

    def take(self, tool: str):
        for f in self.faults:
            if f.tool == tool and (f.remaining is None or f.remaining > 0):
                if f.remaining is not None:
                    f.remaining -= 1
                return f
        return None
