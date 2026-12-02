"""The agent control loop:  PLAN -> (ACT -> OBSERVE -> VALIDATE -> RECOVER)* per step -> REPLAN on failure -> REPORT."""
from __future__ import annotations

import time

from .faults import FaultInjector
from .llm import compact
from .models import ActContext, LLMError, Plan, Step, ToolError
from .tools.base import Registry
from .trace import Tracer


class Agent:
    def __init__(self, llm, registry: Registry, tracer: Tracer, *, max_calls_per_step: int = 5, max_retries: int = 2,
                 backoff: float = 1.0, max_replans: int = 2, max_total_calls: int = 30,
                 injector: FaultInjector | None = None, sleep=time.sleep):
        self.llm, self.registry, self.trace = llm, registry, tracer
        self.max_calls_per_step, self.max_retries, self.backoff = max_calls_per_step, max_retries, backoff
        self.max_replans, self.max_total_calls = max_replans, max_total_calls
        self.injector, self.sleep = injector, sleep
        self.results: dict = {}       # step_id -> {"tool","result","all":[{tool,args,result}]}
        self.failures: list = []      # every failed tool call (for the report)
        self.recoveries: list = []
        self.total_calls = 0
        self.retries = 0

    # ------------------------------------------------------------------ public API
    def run(self, goal: str) -> dict:
        t0 = time.time()
        T = self.trace
        T.emit("GOAL", goal)
        T.emit("INFO", f"brain: {self.llm.name} | tools: {', '.join(self.registry.names())}")
        try:
            plan = self.llm.plan(goal, self.registry.specs())
        except LLMError as e:
            T.emit("FATAL", f"planning failed: {e}")
            return self._report(goal, Plan(goal, []), "failed", {"executive_summary": f"Planning failed: {e}",
                                "findings": [], "recommendations": [], "limitations": [str(e)], "confidence": "low"}, t0)
        self._show_plan(plan)
        if plan.clarification_needed:
            T.emit("CLARIFY", f"cannot start - ambiguous goal: {plan.clarification_needed}")
            return self._report(goal, plan, "needs_clarification",
                                {"executive_summary": "Execution was not started because the goal is ambiguous.",
                                 "findings": [], "recommendations": [plan.clarification_needed],
                                 "limitations": ["No tools were run."], "confidence": "n/a"}, t0)
        i, replans, aborted = 0, 0, False
        while i < len(plan.steps):
            step = plan.steps[i]
            self._run_step(plan, step)
            if step.status == "failed":
                if replans < self.max_replans:
                    replans += 1
                    try:
                        d = self.llm.replan(goal, plan, step, self.results)
                    except LLMError as e:
                        d = {"abort": False, "steps": None, "reason": f"re-planner unavailable ({e}); keeping plan"}
                    T.emit("REPLAN", d.get("reason", ""), abort=bool(d.get("abort")))
                    if d.get("abort"):
                        for s in plan.steps[i + 1:]:
                            s.status, s.summary = "skipped", "skipped after abort decision"
                        aborted = True
                        break
                    if d.get("steps") is not None:
                        new = [Step.from_dict(x, n + 1) for n, x in enumerate(d["steps"])]
                        plan.steps = plan.steps[: i + 1] + new
                        plan.version += 1
                        self._show_plan(plan)
                else:
                    T.emit("REPLAN", "re-plan budget exhausted; continuing with remaining steps unchanged")
            i += 1
        T.emit("INFO", "all steps processed; synthesising final report")
        try:
            synth = self.llm.synthesize(goal, plan, self.results, self.failures)
        except LLMError as e:
            synth = {"executive_summary": f"Report synthesis failed ({e}); see execution log.", "findings": [],
                     "recommendations": [], "limitations": [str(e)], "confidence": "low"}
        done = sum(s.status == "done" for s in plan.steps)
        status = "failed" if aborted or done == 0 else "partial" if done < len(plan.steps) else "success"
        return self._report(goal, plan, status, synth, t0)

    # ------------------------------------------------------------------ one step
    def _run_step(self, plan: Plan, step: Step) -> None:
        T = self.trace
        step.status = "running"
        T.emit("STEP", f"{step.id}: {step.title}")
        last_error, n_calls = None, 0
        while True:
            if n_calls >= self.max_calls_per_step or self.total_calls >= self.max_total_calls:
                step.status, step.summary = "failed", f"tool-call budget exhausted (last error: {last_error})"
                T.emit("FAIL", f"{step.id}: {step.summary}")
                return
            ctx = ActContext(plan.goal, plan, step, step.calls, self.results, last_error, self.registry.specs())
            try:
                a = self.llm.act(ctx)
            except LLMError as e:
                step.status, step.summary = "failed", f"LLM error while choosing an action: {e}"
                T.emit("FAIL", f"{step.id}: {step.summary}")
                return
            if a.get("thought"):
                T.emit("THINK", a["thought"])
            kind = a.get("action")
            if kind == "finish_step":
                step.status, step.summary = "done", str(a.get("summary", ""))
                T.emit("DONE", f"{step.id}: {step.summary}")
                return
            if kind == "give_up":
                step.status, step.summary = "failed", str(a.get("reason", "gave up"))
                T.emit("FAIL", f"{step.id}: gave up - {step.summary}")
                return
            n_calls += 1
            if kind != "tool" or not isinstance(a.get("args", {}), dict) or not a.get("tool"):
                last_error = f"invalid action from policy: {compact(a, 200)}"
                step.calls.append({"n": n_calls, "tool": str(a.get("tool")), "args": {}, "ok": False, "error": last_error,
                                   "error_kind": "invalid_action", "retries": 0, "duration_s": 0})
                T.emit("FAIL", last_error)
                continue
            self.total_calls += 1
            rec = self._call(n_calls, a["tool"], a.get("args", {}))
            step.calls.append(rec)
            if rec["ok"]:
                entry = self.results.setdefault(step.id, {"all": []})
                entry.update(tool=rec["tool"], result=rec["_result"])
                entry["all"].append({"tool": rec["tool"], "args": rec["args"], "result": rec["_result"]})
                T.emit("OBS", compact(rec["_result"], 260))
                if last_error:
                    msg = f"{step.id} recovered: '{rec['tool']}' succeeded after earlier failure ({last_error[:90]})"
                    self.recoveries.append(msg)
                    T.emit("RECOVER", msg)
                last_error = None
            else:
                last_error = rec["error"]
                self.failures.append({"step": step.id, "tool": rec["tool"], "error": rec["error"], "kind": rec["error_kind"]})
                T.emit("FAIL", f"{rec['tool']}: {rec['error']}  [kind={rec['error_kind']}]")

    # ------------------------------------------------------------------ one tool call (retry + validation)
    def _call(self, n: int, name: str, args: dict) -> dict:
        T = self.trace
        T.emit("TOOL", f"{name}({compact(args, 200)})")
        rec = {"n": n, "tool": name, "args": args, "ok": False, "error": None, "error_kind": None, "retries": 0}
        t0, attempt = time.time(), 0
        while True:
            try:
                tool = self.registry.get(name)
                fault = self.injector.take(name) if self.injector else None
                if fault:
                    T.emit("INJECT", f"fault '{fault.mode}' injected into {name}")
                    result = fault.fire()
                else:
                    try:
                        result = tool.run(**args)
                    except TypeError as e:
                        raise ToolError(f"bad arguments for {name}: {e}", kind="bad_input")
                problem = tool.validate(result)
                if problem:
                    raise ToolError(f"unexpected result: {problem}", kind="validation")
                rec.update(ok=True, _result=result, retries=attempt)
                break
            except ToolError as e:
                if e.transient and attempt < self.max_retries:
                    attempt += 1
                    self.retries += 1
                    delay = self.backoff * 2 ** (attempt - 1)
                    T.emit("RETRY", f"transient failure ({e}); retry {attempt}/{self.max_retries} in {delay:.1f}s")
                    self.sleep(delay)
                    continue
                rec.update(error=str(e), error_kind=e.kind, retries=attempt)
                break
            except Exception as e:  # a tool bug must not crash the agent
                rec.update(error=f"{type(e).__name__}: {e}", error_kind="tool_crash", retries=attempt)
                break
        rec["duration_s"] = round(time.time() - t0, 2)
        return rec

    # ------------------------------------------------------------------ helpers
    def _show_plan(self, plan: Plan) -> None:
        lines = [f"plan v{plan.version} - {len(plan.steps)} step(s)"]
        for a in plan.assumptions:
            lines.append(f"  assumption: {a}")
        for s in plan.steps:
            lines.append(f"  {s.id:<14} {s.title}  (tool: {s.tool_hint or '-'})")
            lines.append(f"  {'':<14} why: {s.rationale}  | done when: {s.success_criteria}")
        self.trace.emit("PLAN", "\n".join(lines))

    def _report(self, goal: str, plan: Plan, status: str, synth: dict, t0: float) -> dict:
        tools_used: dict = {}
        steps = []
        for s in plan.steps:
            calls = [{k: v for k, v in c.items() if not k.startswith("_")} for c in s.calls]
            for c in calls:
                tools_used[c["tool"]] = tools_used.get(c["tool"], 0) + 1
            steps.append({**s.brief(), "rationale": s.rationale, "summary": s.summary, "calls": calls})
        rep = {"goal": goal, "status": status, "brain": self.llm.name,
               "assumptions": plan.assumptions, "clarification_needed": plan.clarification_needed,
               "plan_version": plan.version, "steps": steps, "synthesis": synth,
               "failures": self.failures, "recoveries": self.recoveries,
               "metrics": {"steps_total": len(plan.steps), "steps_done": sum(s.status == "done" for s in plan.steps),
                           "steps_failed": sum(s.status == "failed" for s in plan.steps),
                           "tool_calls": self.total_calls, "retries": self.retries, "failed_calls": len(self.failures),
                           "tools_used": tools_used, "wall_time_s": round(time.time() - t0, 2)}}
        self.trace.emit("REPORT", f"status={status} | steps {rep['metrics']['steps_done']}/{rep['metrics']['steps_total']} done | "
                                  f"{self.total_calls} tool calls, {self.retries} retries, {len(self.failures)} failed calls")
        return rep
