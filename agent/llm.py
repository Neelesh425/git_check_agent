"""LLM layer.

Three interchangeable 'brains' behind one interface (plan / act / replan / synthesize):
  * ChatLLM(AnthropicBackend | OpenAICompatBackend) - the real thing, prompt-driven JSON protocol.
  * OfflineLLM - a deterministic, rule-based policy for GitHub-repo-review goals. It exists so the whole
    control loop (tools, retries, fallbacks, replanning, reporting) can be run and tested with no API key.
    It is a *simulated* LLM and is labelled as such in every report.
"""
from __future__ import annotations

import json
import os
import re

from .models import ActContext, LLMError, Plan, Step, ToolError
from .tools.http import http_get


def compact(obj, limit: int = 1500) -> str:
    s = obj if isinstance(obj, str) else json.dumps(obj, default=str, ensure_ascii=False)
    return s if len(s) <= limit else s[: limit - 12] + " ...[cut]"


def extract_json(text: str) -> dict:
    t = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    a, b = t.find("{"), t.rfind("}")
    if a < 0 or b <= a:
        raise ValueError("no JSON object found")
    return json.loads(t[a: b + 1])


# --------------------------------------------------------------------------- backends
class AnthropicBackend:
    name = "anthropic"

    def __init__(self, api_key: str, model: str | None = None):
        self.key, self.model = api_key, model or os.environ.get("LLM_MODEL", "claude-sonnet-5-5")

    def complete(self, system: str, user: str) -> str:
        payload = {"model": self.model, "max_tokens": 3000, "system": system,
                   "messages": [{"role": "user", "content": user}]}
        try:
            _, _, body = http_get("https://api.anthropic.com/v1/messages", timeout=90, data=json.dumps(payload).encode(),
                                  headers={"x-api-key": self.key, "anthropic-version": "2023-06-01",
                                           "content-type": "application/json"})
            d = json.loads(body)
            return "".join(b.get("text", "") for b in d.get("content", []) if b.get("type") == "text")
        except (ToolError, ValueError) as e:
            raise LLMError(f"Anthropic API call failed: {e}")


class OpenAICompatBackend:
    """Works with OpenAI, Groq, OpenRouter, Ollama, Gemini's OpenAI-compatible endpoint, ... via LLM_BASE_URL."""
    name = "openai-compatible"

    def __init__(self, api_key: str, model: str | None = None, base_url: str | None = None):
        self.key = api_key
        self.model = model or os.environ.get("LLM_MODEL", "gpt-4o-mini")
        self.base = (base_url or os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1")).rstrip("/")

    def complete(self, system: str, user: str) -> str:
        payload = {"model": self.model, "temperature": 0.2,
                   "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        try:
            _, _, body = http_get(f"{self.base}/chat/completions", timeout=90, data=json.dumps(payload).encode(),
                                  headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"})
            return json.loads(body)["choices"][0]["message"]["content"]
        except (ToolError, ValueError, KeyError, IndexError) as e:
            raise LLMError(f"OpenAI-compatible API call failed: {e}")


# --------------------------------------------------------------------------- prompt-driven LLM
def _tools_text(tools: list) -> str:
    return "\n".join(f"- {t['name']}({', '.join(f'{k}: {v}' for k, v in t['params'].items())}): {t['description']}"
                     for t in tools)


class ChatLLM:
    def __init__(self, backend):
        self.backend = backend
        self.name = f"{backend.name}:{backend.model}"

    def _json(self, role: str, user: str) -> dict:
        system = (f"You are the {role} module of an autonomous agent. Reply with exactly ONE JSON object and nothing "
                  "else: no prose, no markdown fences. Never invent data that tools have not returned.")
        text = self.backend.complete(system, user)
        try:
            return extract_json(text)
        except ValueError:
            # self-correct malformed output once
            text = self.backend.complete(system, user + "\n\nYour previous reply was not valid JSON. "
                                                       "Reply again with ONLY the JSON object.")
            try:
                return extract_json(text)
            except ValueError as e:
                raise LLMError(f"{role}: model did not return valid JSON twice ({e})")

    def plan(self, goal: str, tools: list) -> Plan:
        d = self._json("PLANNER", f"""Goal: {goal}

Available tools:
{_tools_text(tools)}

Decompose the goal into 3-7 ordered steps that tools can accomplish.
Schema: {{"assumptions": [str], "clarification_needed": null | str,
 "steps": [{{"id": "s1_short_name", "title": str, "rationale": str, "tool_hint": "<tool name or empty>", "success_criteria": str}}]}}
If something essential is missing or ambiguous (e.g. no repository URL, no city), set clarification_needed to ONE
specific question and return an empty steps list. Do not guess missing inputs.""")
        steps = [Step.from_dict(s, i + 1) for i, s in enumerate(d.get("steps") or [])]
        if not steps and not d.get("clarification_needed"):
            raise LLMError("planner returned neither steps nor a clarification question")
        return Plan(goal, steps, list(d.get("assumptions") or []), d.get("clarification_needed"))

    def act(self, ctx: ActContext) -> dict:
        done = {k: {"tool": v["tool"], "result": compact(v["result"], 1200)} for k, v in ctx.results.items()}
        calls = [{k: (compact(v, 1500) if k == "result" else v) for k, v in c.items() if k != "_result"} |
                 ({"result": compact(c["_result"], 1500)} if c.get("ok") else {}) for c in ctx.step_calls]
        d = self._json("EXECUTOR", f"""Overall goal: {ctx.goal}
Plan: {json.dumps([s.brief() for s in ctx.plan.steps])}
CURRENT STEP: {json.dumps(ctx.step.brief())}
Rationale: {ctx.step.rationale}

Results of earlier steps (compacted): {json.dumps(done)}
Tool calls already made in THIS step: {json.dumps(calls)}
Most recent error: {ctx.last_error}

Available tools:
{_tools_text(ctx.tools)}

Choose ONE next action. Schema:
{{"thought": "short reasoning", "action": "tool" | "finish_step" | "give_up",
 "tool": "<name>", "args": {{...}}, "summary": "<for finish_step: what was achieved>", "reason": "<for give_up>"}}
Rules: if a tool failed, read the error and CHANGE approach (different args, different tool, or give_up if the step is
non-essential/impossible); never repeat an identical failing call. Use finish_step only when the success criteria are met.
Use exact values (paths, URLs) from earlier results.""")
        return d

    def replan(self, goal: str, plan: Plan, failed: Step, results: dict) -> dict:
        d = self._json("RE-PLANNER", f"""Goal: {goal}
Plan: {json.dumps([s.brief() for s in plan.steps])}
FAILED STEP: {json.dumps(failed.brief())}  failure: {failed.summary}
Completed results: {json.dumps({k: compact(v['result'], 600) for k, v in results.items()})}

Decide how to continue. Schema:
{{"reason": str, "abort": bool, "steps": null | [replacement list for ALL remaining unexecuted steps, same schema as the plan]}}
abort=true only if the goal cannot meaningfully be achieved. steps=null keeps the remaining plan unchanged.""")
        return d

    def synthesize(self, goal: str, plan: Plan, results: dict, failures: list) -> dict:
        d = self._json("REPORT-WRITER", f"""Goal: {goal}
Step outcomes: {json.dumps([{**s.brief(), 'summary': s.summary} for s in plan.steps])}
Tool results: {json.dumps({k: compact(v['all'], 2500) for k, v in results.items()})}
Failures encountered: {json.dumps(failures)}

Write the final report. Schema:
{{"executive_summary": str, "findings": [{{"title": str, "severity": "high|medium|low|info", "evidence": str,
 "recommendation": str}}], "recommendations": [str, prioritised], "limitations": [str], "confidence": "high|medium|low"}}
Only claim what the tool results support. State clearly which steps failed and how that limits the conclusions.""")
        return d


# --------------------------------------------------------------------------- offline (simulated) brain
FALLBACK_SCRIPT = r'''
import os, re, json
SKIP = {".git", "node_modules", "venv", ".venv", "__pycache__"}
PATTERNS = [("bare_except", "high", re.compile(r"^\s*except\s*:")),
            ("eval_exec_use", "high", re.compile(r"(?<![\w.])(eval|exec)\(")),
            ("todo_marker", "low", re.compile(r"\b(TODO|FIXME|HACK|XXX)\b")),
            ("long_line", "low", None)]
files = loc = 0
cats, sev, per, sample = {}, {}, {}, []
for dp, dns, fns in os.walk(ROOT):
    dns[:] = [d for d in dns if d not in SKIP]
    for fn in fns:
        if not fn.endswith(".py"):
            continue
        rel = os.path.relpath(os.path.join(dp, fn), ROOT)
        try:
            lines = open(os.path.join(dp, fn), encoding="utf-8", errors="replace").read().splitlines()
        except OSError:
            continue
        files += 1
        for i, l in enumerate(lines, 1):
            if l.strip():
                loc += 1
            for cat, sv, rx in PATTERNS:
                if cat == "eval_exec_use" and "test" in rel.lower():
                    continue  # eval() in tests is not a production risk
                hit = (len(l) > 120) if rx is None else rx.search(l)
                if hit:
                    cats[cat] = cats.get(cat, 0) + 1
                    sev[sv] = sev.get(sv, 0) + 1
                    per[rel] = per.get(rel, 0) + 1
                    if len(sample) < 12 and sv == "high":
                        sample.append({"file": rel, "line": i, "category": cat, "severity": sv, "message": l.strip()[:80]})
print(json.dumps({"files_analyzed": files, "python_files": files, "loc": loc, "functions_total": 0,
                  "functions_complex": 0, "issues_total": sum(cats.values()), "by_category": cats, "by_severity": sev,
                  "top_complex_functions": [], "worst_files": [{"file": f, "weighted_score": s} for f, s in
                  sorted(per.items(), key=lambda kv: -kv[1])[:5]], "sample_issues": sample, "parse_errors": [],
                  "note": "regex fallback: no AST checks (complexity, mutable defaults, docstrings)"}))
'''

FINDINGS = {
    "bare_except": ("Bare `except:` clauses", "Catch specific exception types (or at least `Exception`) and log them."),
    "swallowed_exception": ("Exceptions silently swallowed (`except Exception: pass`)", "Log or re-raise; silent failure hides bugs."),
    "eval_exec_use": ("Dynamic code execution via eval()/exec()", "Replace with ast.literal_eval / explicit dispatch; audit inputs."),
    "mutable_default_arg": ("Mutable default arguments", "Use `None` as default and create the object inside the function."),
    "high_complexity": ("Functions with high cyclomatic complexity (>10)", "Split the worst offenders into smaller helpers and add tests first."),
    "long_function": ("Very long functions (>60 lines)", "Extract cohesive blocks into named helpers."),
    "very_large_file": ("Very large source files (>1000 lines)", "Split by responsibility into modules."),
    "parse_error": ("Files the Python parser could not read", "Check for Python 2 syntax or templated files; exclude or fix."),
    "star_import": ("Wildcard imports", "Import names explicitly to keep namespaces readable."),
    "missing_docstring": ("Public functions without docstrings", "Document public API first; enforce with a linter (pydocstyle/ruff D rules)."),
    "todo_marker": ("Open TODO/FIXME/HACK markers", "Triage into tracked issues or remove stale ones."),
    "long_line": ("Lines longer than 120 characters", "Adopt a formatter (black/ruff format) to normalise."),
}


class OfflineLLM:
    name = "offline-rule-based (simulated LLM)"
    _URL = re.compile(r"github\.com[/:][\w.-]+/[\w.-]+")

    # -- planning
    def plan(self, goal: str, tools: list) -> Plan:
        m = self._URL.search(goal)
        if not m:
            return Plan(goal, [], clarification_needed=(
                "Which repository should I review? The goal contains no GitHub URL "
                "(offline mode only understands 'review/audit this GitHub repo' goals; configure an LLM key for open-ended goals)."))
        S = Step
        return Plan(goal, [
            S("s1_metadata", "Fetch repository metadata", "Language mix, licence and activity frame how to read the audit.",
              "github_repo_info", "Metadata object with full_name and pushed_at"),
            S("s2_download", "Download source snapshot", "Static analysis needs the code locally; the archive endpoint avoids REST quota.",
              "github_download", "repo_dir exists with >0 files"),
            S("s3_inventory", "Inventory files", "Know what languages/sizes are present before analysing.",
              "list_files", "Extension histogram and largest files"),
            S("s4_analysis", "Static code-quality analysis", "Core of the audit: risky constructs, complexity, size, hygiene.",
              "analyze_code", "files_analyzed > 0 with issue counts by category"),
            S("s5_metrics", "Quantify and normalise", "Raw counts mislead; normalise per KLOC and compute staleness.",
              "calculator", "issues_per_kloc, complex_function_pct, days_since_last_commit"),
        ], assumptions=["Default branch snapshot is representative", "Heuristic checks approximate, not replace, human review",
                        "Only the first 600 source files are analysed"])

    # -- acting
    def act(self, ctx: ActContext) -> dict:
        sid, calls = ctx.step.id, ctx.step_calls
        ok = [c for c in calls if c["ok"]]
        bad = [c for c in calls if not c["ok"]]
        url = "https://" + self._URL.search(ctx.goal).group(0)
        res = ctx.results

        def tool(name, args, thought):
            return {"action": "tool", "tool": name, "args": args, "thought": thought}

        def finish(s):
            return {"action": "finish_step", "summary": s}

        def give_up(r):
            return {"action": "give_up", "reason": r}

        repo_dir = (res.get("s2_download") or {}).get("result", {}).get("repo_dir")
        if sid == "s1_metadata":
            if ok:
                r = ok[-1]["_result"]
                return finish(f"{r['full_name']}: {r.get('stars')} stars, licence {r.get('license')}, last push {r.get('pushed_at')}")
            if bad:
                return give_up(f"metadata unavailable ({bad[-1]['error']}); it is optional for a code audit, "
                               "so continue and take commit recency from the archive instead")
            return tool("github_repo_info", {"url": url}, "Metadata gives context (language mix, licence, activity) for the audit.")
        if sid == "s2_download":
            if ok:
                r = ok[-1]["_result"]
                return finish(f"extracted {r['files_count']} files to {r['repo_dir']}")
            if bad and (bad[-1]["error_kind"] in ("not_found", "bad_input") or len(bad) >= 2):
                return give_up(f"cannot obtain source: {bad[-1]['error']}")
            return tool("github_download", {"url": url},
                        "Download the default-branch archive." if not bad else "Retry once; the failure may be transient.")
        if not repo_dir:
            return give_up("no source snapshot is available from an earlier step")
        if sid == "s3_inventory":
            if ok:
                return finish(f"{ok[-1]['_result']['total_files']} files inventoried")
            return give_up(f"inventory failed: {bad[-1]['error']}") if len(bad) >= 2 else \
                tool("list_files", {"path": repo_dir}, "Inventory the tree before analysing.")
        if sid == "s4_analysis":
            if ok:
                r = ok[-1]["_result"]
                r = r.get("json") if ok[-1]["tool"] == "python_exec" else r
                if not r or not r.get("files_analyzed"):
                    return give_up("fallback script produced no usable analysis")
                return finish(f"{r['issues_total']} flagged items over {r['loc']} LOC in {r['files_analyzed']} files"
                              + (" (regex fallback)" if ok[-1]["tool"] == "python_exec" else ""))
            primary_fails = [c for c in bad if c["tool"] == "analyze_code"]
            if len(primary_fails) >= 2:
                if any(c["tool"] == "python_exec" for c in bad):
                    return give_up("both the analyzer and the fallback script failed")
                return tool("python_exec", {"code": "ROOT = " + repr(repo_dir) + "\n" + FALLBACK_SCRIPT},
                            f"analyze_code failed twice ({primary_fails[-1]['error']}); degrade to a regex-based script "
                            "via python_exec so the audit still yields numbers.")
            if primary_fails:
                return tool("analyze_code", {"path": repo_dir},
                            f"Unexpected output ({primary_fails[-1]['error']}); retry once before switching tools.")
            return tool("analyze_code", {"path": repo_dir}, "Run the AST-based analyzer over the snapshot.")
        if sid == "s5_metrics":
            a = self._analysis(res)
            if not a:
                return give_up("no analysis results to normalise")
            meta = (res.get("s1_metadata") or {}).get("result") or {}
            ts = meta.get("pushed_at") or res["s2_download"]["result"].get("last_commit_utc")
            todo = [("issues_per_kloc", f"round({a['issues_total']}/({a['loc']}/1000), 2)")]
            if a.get("functions_total"):
                todo.append(("complex_function_pct", f"round(100*{a['functions_complex']}/{a['functions_total']}, 1)"))
            if ts:
                todo.append(("days_since_last_commit", f"days_since('{ts}')"))
            if len(bad) >= 2:
                return give_up(f"calculator kept failing: {bad[-1]['error']}")
            if len(ok) >= len(todo):
                return finish("; ".join(f"{c['_result']['label']}={c['_result']['value']}" for c in ok))
            label, expr = todo[len(ok)]
            return tool("calculator", {"expression": expr, "label": label}, f"Compute {label}.")
        return give_up(f"offline policy has no behaviour for step {sid}")

    @staticmethod
    def _analysis(results: dict):
        r = results.get("s4_analysis")
        if not r:
            return None
        return r["result"].get("json") if r["tool"] == "python_exec" else r["result"]

    def replan(self, goal, plan, failed: Step, results) -> dict:
        critical = failed.id in ("s2_download", "s4_analysis")
        if critical:
            return {"abort": True, "steps": None,
                    "reason": f"'{failed.title}' is essential - without it no meaningful audit is possible; stop and report honestly."}
        return {"abort": False, "steps": None,
                "reason": f"'{failed.title}' is non-essential and later steps do not depend on it; continue in degraded mode."}

    # -- reporting
    def synthesize(self, goal, plan, results, failures) -> dict:
        lim = [f"{s.title}: {s.status} - {s.summary}" for s in plan.steps if s.status in ("failed", "skipped")]
        a = self._analysis(results)
        if not a:
            return {"executive_summary": "No code analysis could be performed, so no quality conclusions are drawn.",
                    "findings": [], "recommendations": ["Fix the failure(s) listed under limitations and re-run."],
                    "limitations": lim or ["analysis did not run"], "confidence": "low"}
        metrics = {c["args"].get("label"): c["result"]["value"] for c in (results.get("s5_metrics") or {}).get("all", [])
                   if c["tool"] == "calculator" and c["args"].get("label")}
        fell_back = results["s4_analysis"]["tool"] == "python_exec"
        if fell_back:
            lim.append("Analysis used a regex-based fallback script: no AST checks (complexity, mutable defaults, docstrings, long functions).")
        lim.append("Heuristic static analysis only; findings need human triage. Tests were not executed.")
        repo = self._URL.search(goal).group(0).split("github.com/")[-1]
        sev_rank = {"high": 0, "medium": 1, "low": 2}
        cats = sorted(a["by_category"].items(), key=lambda kv: (sev_rank[self._sev(kv[0])], -kv[1]))
        findings = []
        for cat, n in cats[:7]:
            title, rec = FINDINGS.get(cat, (cat, "Review manually."))
            ex = next((i for i in a["sample_issues"] if i["category"] == cat), None)
            ev = f"{n} occurrence(s)" + (f"; e.g. {ex['file']}:{ex['line']} - {ex['message']}" if ex else "")
            if cat == "high_complexity" and a["top_complex_functions"]:
                t = a["top_complex_functions"][0]
                ev += f"; worst: {t['name']}() in {t['file']} (complexity {t['complexity']})"
            findings.append({"title": title, "severity": self._sev(cat), "evidence": ev, "recommendation": rec})
        dens = metrics.get("issues_per_kloc")
        summ = (f"Analysed {a['files_analyzed']} source files ({a['loc']:,} LOC) of {repo}: {a['issues_total']} flagged items"
                + (f" ({dens} per KLOC)" if dens is not None else "")
                + f", of which {a['by_severity'].get('high', 0)} high-severity.")
        if "days_since_last_commit" in metrics:
            summ += f" Latest commit is {metrics['days_since_last_commit']} days old."
        recs = [f"{f['title']}: {f['recommendation']}" for f in findings if f["severity"] in ("high", "medium")][:5]
        return {"executive_summary": summ, "findings": findings, "metrics": metrics,
                "recommendations": recs or ["No high/medium findings; adopt a formatter + linter to keep it that way."],
                "limitations": lim, "confidence": "low" if fell_back else "medium"}

    @staticmethod
    def _sev(cat):
        from .tools.analysis import SEVERITY
        return SEVERITY.get(cat, "low")


def select_llm(choice: str = "auto"):
    ant, oai = os.environ.get("ANTHROPIC_API_KEY"), os.environ.get("OPENAI_API_KEY") or os.environ.get("LLM_API_KEY")
    if choice == "offline" or (choice == "auto" and not ant and not oai):
        return OfflineLLM()
    if choice == "anthropic" or (choice == "auto" and ant):
        if not ant:
            raise LLMError("ANTHROPIC_API_KEY is not set")
        return ChatLLM(AnthropicBackend(ant))
    if choice == "openai" or (choice == "auto" and oai):
        if not oai:
            raise LLMError("OPENAI_API_KEY (or LLM_API_KEY) is not set")
        return ChatLLM(OpenAICompatBackend(oai))
    raise LLMError(f"unknown --llm choice {choice!r}")
