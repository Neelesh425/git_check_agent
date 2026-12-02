"""Render the structured report dict as Markdown."""
from __future__ import annotations

esc = lambda x: str(x).replace("|", "\\|").replace("\n", " ")
ICON = {"done": "OK", "failed": "FAILED", "skipped": "SKIPPED", "pending": "-", "running": "..."}


def to_markdown(r: dict) -> str:
    s, m = r["synthesis"], r["metrics"]
    o = [f"# Agent report", "", f"**Goal:** {r['goal']}", "",
         f"**Status:** `{r['status']}` &nbsp;|&nbsp; **Brain:** {r['brain']} &nbsp;|&nbsp; "
         f"**Confidence:** {s.get('confidence', 'n/a')}", "", "## Executive summary", "", s.get("executive_summary", ""), ""]
    if s.get("metrics"):
        o += ["## Key metrics", "", "| metric | value |", "|---|---|"] + [f"| {k} | {v} |" for k, v in s["metrics"].items()] + [""]
    if s.get("findings"):
        o += ["## Findings", "", "| # | severity | finding | evidence | recommendation |", "|---|---|---|---|---|"]
        for i, f in enumerate(s["findings"], 1):
            o.append(f"| {i} | {esc(f.get('severity'))} | {esc(f.get('title'))} | {esc(f.get('evidence'))} | {esc(f.get('recommendation'))} |")
        o.append("")
    if s.get("recommendations"):
        o += ["## Prioritised recommendations", ""] + [f"{i}. {x}" for i, x in enumerate(s["recommendations"], 1)] + [""]
    o += ["## What the agent did and why", ""]
    if r.get("assumptions"):
        o += ["Assumptions: " + "; ".join(r["assumptions"]), ""]
    for st in r["steps"]:
        o.append(f"### {st['id']} - {st['title']}  [{ICON.get(st['status'], st['status'])}]")
        o.append(f"*Why:* {st['rationale']}  \n*Done when:* {st['success_criteria']}  \n*Outcome:* {st['summary']}")
        for c in st["calls"]:
            flag = "ok" if c["ok"] else f"ERROR ({c['error_kind']}): {c['error']}"
            o.append(f"- `{c['tool']}` -> {flag}" + (f" (after {c['retries']} retr{'y' if c['retries'] == 1 else 'ies'})" if c["retries"] else ""))
        o.append("")
    if r["failures"] or r["recoveries"]:
        o += ["## Failures and recoveries", ""]
        o += [f"- FAIL `{f['tool']}` in {f['step']}: {f['error']}" for f in r["failures"]]
        o += [f"- RECOVERED: {x}" for x in r["recoveries"]]
        o.append("")
    if s.get("limitations"):
        o += ["## Limitations", ""] + [f"- {x}" for x in s["limitations"]] + [""]
    o += ["## Run metrics", "", "```", *(f"{k}: {v}" for k, v in m.items()), "```", ""]
    return "\n".join(o)
