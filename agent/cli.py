"""CLI:  python -m agent.cli "Review https://github.com/psf/requests for code quality issues" """
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

from .core import Agent
from .faults import FaultInjector
from .llm import select_llm
from .models import LLMError
from .report import to_markdown
from .tools import build_registry
from .trace import Tracer


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="agent", description="Goal-driven agent: plan, use tools, self-correct, report.")
    ap.add_argument("goal", help="natural-language goal")
    ap.add_argument("--llm", default="auto", choices=["auto", "anthropic", "openai", "offline"],
                    help="brain: auto picks by env keys, falling back to the offline rule-based policy")
    ap.add_argument("--inject-fault", action="append", default=[], metavar="TOOL:MODE[:COUNT]",
                    help="deliberately break a tool (modes: timeout http500 error garbage empty). Repeatable.")
    ap.add_argument("--runs-dir", default="runs")
    ap.add_argument("--max-retries", type=int, default=2)
    ap.add_argument("--backoff", type=float, default=1.0, help="base seconds for exponential retry backoff")
    ap.add_argument("--max-replans", type=int, default=2)
    ap.add_argument("--json", action="store_true", help="print the final JSON report to stdout")
    a = ap.parse_args(argv)
    try:
        llm = select_llm(a.llm)
        injector = FaultInjector(a.inject_fault)
    except (LLMError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    run_dir = Path(a.runs_dir) / (time.strftime("%Y%m%d-%H%M%S-") + (re.sub(r"[^a-z0-9]+", "-", a.goal.lower())[:30].strip("-") or "run"))
    tracer = Tracer(run_dir)
    agent = Agent(llm, build_registry(run_dir / "workspace"), tracer, max_retries=a.max_retries, backoff=a.backoff,
                  max_replans=a.max_replans, injector=injector)
    report = agent.run(a.goal)
    tracer.close()
    (run_dir / "report.json").write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    md = to_markdown(report)
    (run_dir / "report.md").write_text(md, encoding="utf-8")
    print("\n" + "=" * 78 + "\n" + md + "=" * 78 + f"\nartefacts: {run_dir}/ (report.md, report.json, trace.jsonl, transcript.txt)")
    if a.json:
        print(json.dumps(report, indent=2, default=str))
    return {"success": 0, "partial": 0, "needs_clarification": 3}.get(report["status"], 1)


if __name__ == "__main__":
    raise SystemExit(main())
