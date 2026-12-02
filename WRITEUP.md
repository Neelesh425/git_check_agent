# Write-up: Agentic Repo Auditor

**What it is.** A dependency-free Python agent that takes a goal ("review this GitHub repo"), writes a visible plan,
executes it with tools (GitHub REST + archive download, file inventory, AST static analyzer, safe calculator, sandboxed
code runner; plus web search/fetch), recovers from failures, and emits a structured JSON/Markdown report.

**Design decisions**
- *Plan, then act step-by-step (not one big ReAct loop).* A short plan with success criteria makes the trace
  readable, gives the re-planner something concrete to reason about, and bounds cost. Within a step the policy
  still chooses concrete tool arguments from live observations, so plans don't need brittle argument templates.
- *Recovery is layered and explicit.* Transient errors are retried mechanically (backoff) because an LLM call
  adds nothing there. Permanent or schema-invalid results go back to the policy as `last_error`, which must change
  approach (different args, different tool, or give up). A failed step triggers a re-plan that distinguishes
  non-critical (continue degraded, flagged) from critical (abort, report honestly).
- *Validate every tool result* (required keys, non-empty, sane values), so "unexpected result" is a first-class
  failure instead of silently poisoning later steps.
- *Honest reporting.* A report is always produced with a status (`success/partial/failed/needs_clarification`),
  every tool call and failure, confidence, and limitations. When nothing could be analysed the report says so
  instead of inventing findings.
- *Fault injection built in* (`--inject-fault`) so recovery paths are demonstrable and testable, not just claimed.
- *Swappable brain behind four methods* (`plan/act/replan/synthesize`): Anthropic, any OpenAI-compatible endpoint, or a
  rule-based offline stub so the loop runs and tests without keys.

**Limitations (honest list)**
- The sample runs use the **offline stub**, a simulated policy, not a real LLM. The real-LLM path is unit-tested with
  a fake backend only; its prompts are untuned. This is the biggest gap.
- Static analysis is heuristic and Python-centric; no test execution, dependency/security scanning or git-history analysis.
- GitHub's unauthenticated quota (60/h) was exhausted in my environment, so metadata failed in every sample run
  (a real failure, handled as non-critical). `web_search` could not be exercised live.
- `python_exec` is not a hardened sandbox; the agent is sequential (no parallel tool calls); no persistent memory
  across runs; no cost/token accounting.

**With more time**
1. Tune and evaluate the LLM prompts on several models; add structured-output / tool-calling APIs instead of JSON-in-text.
2. A small eval harness: seeded repos with known planted issues, scoring finding recall/precision and recovery rate
   under random fault injection.
3. Better analysis: run the repo's own linters/tests in a container, `git log` hotspot analysis, dependency CVE lookup,
   and propose concrete diffs for the top findings (then verify them by re-running the tests).
4. Parallelise independent steps, add result caching and token/latency budgets, and a streaming UI.
