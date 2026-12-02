"""Code executor: runs a Python snippet in a separate interpreter with a timeout.

NOTE: this is process isolation + resource limits, NOT a hardened sandbox. Do not run untrusted goals
against it in a shared environment.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

from ..models import ToolError
from .base import Tool


def _limits():  # POSIX only; best effort
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_AS, (1 << 30, 1 << 30))
        resource.setrlimit(resource.RLIMIT_CPU, (20, 20))
    except Exception:
        pass


class PythonExec(Tool):
    name = "python_exec"
    description = ("Run a short Python 3 script (stdlib only) and return stdout. If stdout is a JSON object it is also "
                   "returned parsed under 'json'. Use for ad-hoc analysis when no dedicated tool fits.")
    params = {"code": "python source; print results to stdout", "timeout": "seconds (default 15, max 30)"}
    required = ("stdout", "returncode")

    def run(self, code: str, timeout: float = 15) -> dict:
        timeout = min(float(timeout), 30)
        try:
            p = subprocess.run([sys.executable, "-I", "-X", "utf8", "-c", code], cwd=self.ctx.workdir,
                               capture_output=True, text=True, timeout=timeout,
                               env={"PATH": os.environ.get("PATH", "")},
                               preexec_fn=_limits if os.name == "posix" else None)
        except subprocess.TimeoutExpired:
            raise ToolError(f"script exceeded {timeout}s timeout", kind="timeout")
        if p.returncode != 0:
            raise ToolError(f"script exited with code {p.returncode}: {p.stderr.strip()[-400:]}", kind="script_error")
        out = p.stdout.strip()
        try:
            parsed = json.loads(out)
        except ValueError:
            parsed = None
        return {"stdout": out[:4000], "stderr": p.stderr.strip()[-400:], "returncode": 0, "json": parsed}
