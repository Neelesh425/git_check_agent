"""Visible planning / execution trace: console + transcript.txt + trace.jsonl."""
from __future__ import annotations

import json
import time
from pathlib import Path

from .models import jsonable


class Tracer:
    def __init__(self, run_dir: Path | None = None, quiet: bool = False):
        self.t0 = time.time()
        self.quiet = quiet
        self.events: list = []
        self._txt = self._jsonl = None
        if run_dir:
            run_dir.mkdir(parents=True, exist_ok=True)
            self._txt = open(run_dir / "transcript.txt", "w", encoding="utf-8")
            self._jsonl = open(run_dir / "trace.jsonl", "w", encoding="utf-8")

    def emit(self, kind: str, msg: str = "", **data) -> None:
        dt = time.time() - self.t0
        lines = str(msg).splitlines() or [""]
        out = [f"[+{dt:6.2f}s] [{kind:<7}] {lines[0]}"] + [f"{'':>20}{l}" for l in lines[1:]]
        text = "\n".join(out)
        if not self.quiet:
            print(text, flush=True)
        ev = {"t": round(dt, 3), "kind": kind, "msg": msg, **jsonable(data)}
        self.events.append(ev)
        if self._txt:
            self._txt.write(text + "\n"); self._txt.flush()
        if self._jsonl:
            self._jsonl.write(json.dumps(ev) + "\n"); self._jsonl.flush()

    def close(self) -> None:
        for f in (self._txt, self._jsonl):
            if f:
                f.close()
