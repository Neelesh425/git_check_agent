"""Offline unit tests (no network, no API keys):  python -m unittest discover -s tests -v"""
import json
import tempfile
import unittest
from pathlib import Path

from agent.core import Agent
from agent.faults import FaultInjector
from agent.llm import ChatLLM, OfflineLLM, extract_json
from agent.models import LLMError, Plan, Step, ToolError
from agent.tools import build_registry
from agent.tools.analysis import AnalyzeCode
from agent.tools.base import Registry, Tool, ToolContext
from agent.tools.calculator import Calculator
from agent.tools.files import ReadFile
from agent.tools.pyexec import PythonExec
from agent.tools.web import parse_ddg
from agent.trace import Tracer


class Ctx(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ctx = ToolContext(Path(self.tmp.name))

    def tearDown(self):
        self.tmp.cleanup()


class TestTools(Ctx):
    def test_calculator(self):
        c = Calculator(self.ctx)
        self.assertEqual(c.run("round(101/(9841/1000), 2)")["value"], 10.26)
        self.assertGreater(c.run("days_since('2020-01-01T00:00:00+00:00')")["value"], 1000)
        for bad in ("__import__('os').system('id')", "2**100000", "open('x')", "'a'*3"):
            with self.assertRaises(ToolError):
                c.run(bad)
        with self.assertRaises(ToolError):
            c.run("1/0")

    def test_path_confinement(self):
        with self.assertRaises(ToolError) as e:
            ReadFile(self.ctx).run("/etc/passwd")
        self.assertEqual(e.exception.kind, "forbidden")

    def test_python_exec(self):
        t = PythonExec(self.ctx)
        self.assertEqual(t.run("import json; print(json.dumps({'a': 1}))")["json"], {"a": 1})
        with self.assertRaises(ToolError):
            t.run("raise SystemExit(3)")
        with self.assertRaises(ToolError):
            t.run("while True: pass", timeout=1)

    def test_analyzer_finds_planted_issues(self):
        d = self.ctx.workdir / "repo"
        d.mkdir()
        (d / "bad.py").write_text(
            "def f(x, acc=[]):\n    try:\n        eval(x)\n    except:\n        pass\n"
            "    # TODO fix\n    return acc\n\n"
            "def g(a):\n" + "".join(f"    if a == {i}:\n        a += 1\n" for i in range(12)) + "    return a\n")
        (d / "broken.py").write_text("def (:\n")
        r = AnalyzeCode(self.ctx).run(str(d))
        for cat in ("mutable_default_arg", "bare_except", "eval_exec_use", "high_complexity", "todo_marker", "parse_error"):
            self.assertIn(cat, r["by_category"], cat)
        self.assertEqual(r["functions_complex"], 1)
        self.assertIsNone(AnalyzeCode(self.ctx).validate(r))

    def test_eval_in_tests_is_not_flagged(self):
        d = self.ctx.workdir / "r2"
        (d / "tests").mkdir(parents=True)
        (d / "tests" / "test_x.py").write_text("def test_a():\n    assert eval('1+1') == 2\n")
        (d / "app.py").write_text("x = eval('2')\n")
        r = AnalyzeCode(self.ctx).run(str(d))
        self.assertEqual(r["by_category"].get("eval_exec_use"), 1)

    def test_analyzer_validation_rejects_garbage_and_empty_tree(self):
        t = AnalyzeCode(self.ctx)
        self.assertIsNotNone(t.validate({"_garbage": "<html>"}))
        empty = self.ctx.workdir / "empty"
        empty.mkdir()
        self.assertIn("no source files", t.validate(t.run(str(empty))))

    def test_ddg_parser(self):
        page = ('<a rel="nofollow" class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.com%2Fx&amp;rut=1">'
                'Example <b>Title</b></a><a class="result__snippet" href="#">A &amp; B snippet</a>')
        self.assertEqual(parse_ddg(page, 5), [{"title": "Example Title", "url": "https://example.com/x", "snippet": "A & B snippet"}])


class TestFaults(unittest.TestCase):
    def test_counts_and_bad_spec(self):
        fi = FaultInjector(["x:timeout:2", "y:garbage:*"])
        self.assertTrue(fi.take("x") and fi.take("x"))
        self.assertIsNone(fi.take("x"))
        self.assertTrue(all(fi.take("y") for _ in range(5)))
        with self.assertRaises(ValueError):
            FaultInjector(["x:explode"])


# ---- control-loop tests with a scripted policy and fake tools
class Flaky(Tool):
    name, description, params, required = "flaky", "fails n times then works", {}, ("ok",)

    def __init__(self, ctx, fail_times=0, exc=None):
        super().__init__(ctx)
        self.n, self.exc, self.calls = fail_times, exc, 0

    def run(self, **kw):
        self.calls += 1
        if self.calls <= self.n:
            raise self.exc or ToolError("boom", transient=True, kind="timeout")
        return {"ok": True}


class Scripted:
    """Policy: for each step, try tools in `order`; give up when exhausted."""
    name = "scripted"

    def __init__(self, steps, order=("flaky",), replan=None):
        self.steps, self.order, self._replan = steps, order, replan or {"abort": False, "steps": None, "reason": "r"}

    def plan(self, goal, tools):
        return Plan(goal, [Step(s, s, tool_hint="flaky") for s in self.steps])

    def act(self, ctx):
        if any(c["ok"] for c in ctx.step_calls):
            return {"action": "finish_step", "summary": "ok"}
        tried = [c["tool"] for c in ctx.step_calls if not c["ok"]]
        remaining = [t for t in self.order if t not in tried]
        return {"action": "tool", "tool": remaining[0], "args": {}} if remaining else {"action": "give_up", "reason": "nothing left"}

    def replan(self, *a):
        return self._replan

    def synthesize(self, goal, plan, results, failures):
        return {"executive_summary": "s", "findings": [], "recommendations": [], "limitations": [], "confidence": "x"}


class TestAgentLoop(Ctx):
    def agent(self, llm, tools, **kw):
        kw.setdefault("sleep", lambda s: None)
        return Agent(llm, Registry(tools), Tracer(None, quiet=True), **kw)

    def test_transient_failure_is_retried(self):
        t = Flaky(self.ctx, fail_times=2)
        rep = self.agent(Scripted(["a"]), [t]).run("g")
        self.assertEqual(rep["status"], "success")
        self.assertEqual((t.calls, rep["metrics"]["retries"]), (3, 2))

    def test_retry_budget_exhausted_then_fails(self):
        t = Flaky(self.ctx, fail_times=99)
        rep = self.agent(Scripted(["a"], replan={"abort": True, "steps": None, "reason": "stop"}), [t], max_retries=2).run("g")
        self.assertEqual((t.calls, rep["status"]), (3, "failed"))
        self.assertEqual(rep["steps"][0]["status"], "failed")

    def test_switch_tool_after_permanent_error(self):
        bad = Flaky(self.ctx, fail_times=99, exc=ToolError("nope", kind="error"))
        bad.name = "bad"
        rep = self.agent(Scripted(["a"], order=("bad", "flaky")), [bad, Flaky(self.ctx)]).run("g")
        self.assertEqual(rep["status"], "success")
        self.assertEqual(len(rep["recoveries"]), 1)
        self.assertEqual(bad.calls, 1)  # permanent errors are not blindly retried

    def test_validation_failure_is_caught(self):
        t = Flaky(self.ctx)
        t.required = ("missing_key",)
        rep = self.agent(Scripted(["a"], replan={"abort": True, "steps": None, "reason": "x"}), [t]).run("g")
        self.assertEqual(rep["failures"][0]["kind"], "validation")

    def test_fault_injection_end_to_end(self):
        t = Flaky(self.ctx)
        rep = self.agent(Scripted(["a"]), [t], injector=FaultInjector(["flaky:timeout:1"])).run("g")
        self.assertEqual((rep["status"], rep["metrics"]["retries"]), ("success", 1))

    def test_tool_crash_does_not_kill_agent(self):
        t = Flaky(self.ctx, fail_times=1, exc=RuntimeError("bug"))
        rep = self.agent(Scripted(["a"], replan={"abort": True, "steps": None, "reason": "x"}), [t]).run("g")
        self.assertEqual(rep["failures"][0]["kind"], "tool_crash")

    def test_all_steps_failing_is_reported_as_failed(self):
        bad = Flaky(self.ctx, fail_times=99, exc=ToolError("x", kind="error"))
        llm = Scripted(["a", "b"])
        rep = self.agent(llm, [bad]).run("g")
        self.assertEqual(rep["status"], "failed")  # nothing succeeded

    def test_ambiguous_goal_asks_for_clarification(self):
        rep = self.agent(OfflineLLM(), list(build_registry(self.ctx.workdir)._tools.values())).run("review my repo please")
        self.assertEqual(rep["status"], "needs_clarification")
        self.assertEqual(rep["metrics"]["tool_calls"], 0)


class FakeBackend:
    name, model = "fake", "m"

    def __init__(self, replies):
        self.replies, self.prompts = list(replies), []

    def complete(self, system, user):
        self.prompts.append(user)
        return self.replies.pop(0)


class TestChatLLM(unittest.TestCase):
    def test_extract_json_handles_fences_and_prose(self):
        self.assertEqual(extract_json('Sure!\n```json\n{"a": 1}\n```'), {"a": 1})
        with self.assertRaises(ValueError):
            extract_json("no json here")

    def test_plan_repairs_malformed_output_once(self):
        good = json.dumps({"assumptions": ["a"], "clarification_needed": None,
                           "steps": [{"id": "s1", "title": "T", "tool_hint": "calculator", "success_criteria": "x"}]})
        b = FakeBackend(["I think the plan is...", good])
        p = ChatLLM(b).plan("goal", [{"name": "calculator", "description": "d", "params": {}}])
        self.assertEqual(p.steps[0].id, "s1")
        self.assertIn("not valid JSON", b.prompts[1])

    def test_two_bad_replies_raise_llm_error(self):
        with self.assertRaises(LLMError):
            ChatLLM(FakeBackend(["x", "y"])).plan("g", [])

    def test_clarification_passthrough(self):
        b = FakeBackend([json.dumps({"clarification_needed": "Which city?", "steps": []})])
        self.assertEqual(ChatLLM(b).plan("plan a trip", []).clarification_needed, "Which city?")


if __name__ == "__main__":
    unittest.main()
