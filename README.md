# Agentic Repo Auditor - a small goal-driven agent

Give it a goal in plain English; it **plans**, **calls tools**, **self-corrects when things break**, and
produces a **structured report** (JSON + Markdown) explaining what it did and why.

Default task domain: *"Given a GitHub repository URL, identify code-quality issues and suggest fixes"*
(Appendix A, prompt 2). The agent core is domain-agnostic: the loop, retry/recovery logic and reporting know
nothing about GitHub; swap the tool set and prompts and it will do other goals (see "Other goals" below).

![architecture](docs/architecture.png)

*(Editable source: `docs/architecture.svg`.)*

## Requirements

* Python 3.9+ (tested on 3.12). **No third-party packages.**
* Internet access (data is fetched live from GitHub; nothing is bundled).
* Optional: an LLM API key. Without one the agent runs with a rule-based **offline stub** (see "Assumptions").

## Quick start

```bash
# no key needed (offline rule-based brain), live GitHub data:
python -m agent.cli "Review https://github.com/psf/requests for code quality issues and suggest fixes"

# with a real LLM brain (pick one):
export ANTHROPIC_API_KEY=sk-ant-...            # optional: LLM_MODEL=claude-sonnet-5-5
export OPENAI_API_KEY=sk-...                   # optional: LLM_BASE_URL=https://api.groq.com/openai/v1  LLM_MODEL=...
python -m agent.cli "Review https://github.com/psf/requests ..."   # --llm auto picks by env var

# optional, avoids the 60 req/hour unauthenticated GitHub REST quota:
export GITHUB_TOKEN=ghp_...
```

Each run writes `runs/<timestamp>-<slug>/` containing `transcript.txt` (the visible plan/act trace),
`trace.jsonl` (machine-readable events), `report.json`, `report.md`.
Exit codes: `0` success/partial, `1` failed, `2` bad configuration, `3` goal needs clarification.

### Deliberately inducing failures

```bash
# transient network timeout on the download: agent retries with exponential backoff and recovers
python -m agent.cli "Review https://github.com/psf/requests" --inject-fault github_download:timeout:1

# the analyzer keeps returning garbage: validation rejects it, agent retries, then switches tool
python -m agent.cli "Audit https://github.com/jazzband/tablib" --inject-fault analyze_code:garbage:*

# fatal error (repo does not exist): agent stops and reports honestly instead of inventing results
python -m agent.cli "Review https://github.com/no-such-user/no-such-repo"

# ambiguous goal: agent asks a clarifying question instead of guessing
python -m agent.cli "Review my repo for code quality issues"
```
Fault spec: `TOOL:MODE[:COUNT]`, MODE in `timeout http500 error garbage empty`, COUNT a number or `*`.

### Tests (offline, no network/keys)

```bash
python -m unittest discover -s tests -v      # 20 tests
```

## How it works (maps to the task requirements)

| Requirement | Where |
|---|---|
| (a) high-level goal in | `agent/cli.py` |
| (b) autonomous decomposition + visible plan | `Agent.run` -> `llm.plan()`; printed as `[PLAN]` with rationale, tool hint, success criteria and assumptions |
| (c) >= 2 distinct tools | `agent/tools/`: `github_repo_info`, `github_download`, `list_files`, `read_file`, `write_file`, `analyze_code`, `calculator`, `python_exec`, `web_search`, `fetch_url` (a typical run uses 5-6) |
| (d) self-correction | `Agent._call` (retry on transient errors, result validation) + `Agent._run_step` (errors fed back into the next `act` decision) + replanning in `Agent.run` |
| (e) structured final report | `Agent._report` (JSON) + `agent/report.py` (Markdown) |

**Control loop.** `PLAN` -> for each step: `ACT` (policy picks tool+args, or `finish_step`/`give_up`) -> `TOOL`
-> validate -> `OBSERVE` -> repeat -> on a failed step `REPLAN` (abort / keep plan / new steps) -> `SYNTHESIZE` -> `REPORT`.

**Three layers of failure handling**
1. *Transient* errors (timeouts, 5xx, 429): same call retried with exponential backoff (`--max-retries`, `--backoff`).
2. *Permanent or unexpected* results (HTTP 403/404, schema-invalid output, script crash): not blindly retried;
   the error goes back to the policy, which must change arguments, switch tool, or give up.
3. *Failed step*: the re-planner decides whether it is non-critical (continue degraded, flagged in report),
   or critical (abort and report honestly). A report is always produced, with a `status` of
   `success | partial | failed | needs_clarification`.

Safety rails: per-step and global tool-call budgets; file tools confined to the run workspace; zip-slip and
size caps on downloads; `fetch_url` refuses private/loopback addresses; calculator uses an AST whitelist (no `eval`).

## Sample runs (`samples/`)

Real executions against live GitHub (offline brain; see Assumptions). Each folder has `transcript.txt`,
`report.md`, `report.json`, `trace.jsonl`.

| Folder | Goal / fault | What it shows |
|---|---|---|
| `run1/` | review `psf/requests` + `github_download:timeout:1` | plan trace; **real** GitHub 403 rate limit on metadata -> judged non-critical, continue degraded; **injected** timeout -> backoff retry -> success; metrics via calculator |
| `run2/` | audit `jazzband/tablib` + `analyze_code:garbage:*` | schema validation rejects garbage twice -> **tool switch** to `python_exec` regex fallback -> `RECOVER`; report lowers confidence and states the limitation |
| `run3/` | review a nonexistent repo | 404 is non-retryable and critical -> **abort**, remaining steps skipped, honest `failed` report with no fabricated findings |
| `run4/` | "Review my repo..." (no URL) | **ambiguity** detected at planning time; zero tools run; asks which repo |

## Assumptions, mock data and simulated components (please read)

* **No dataset anywhere.** All repository data is fetched live at run time from GitHub's REST API and the
  `codeload.github.com` archive endpoint. Test fixtures in `tests/` are synthetic and generated in temp dirs.
* **The offline brain is a simulated LLM.** The sample transcripts were produced with `OfflineLLM`, a deterministic
  rule-based policy that only understands "review this GitHub repo" goals. It exists so the complete control loop can be
  run and tested without an API key, and every report labels the brain used. Tools, retries, validation, fallbacks,
  replanning and reporting are real code paths in both modes.
* **The LLM-backed brain (`ChatLLM`) was not run against a live model by me.** It is covered by unit tests with a
  scripted fake backend (JSON repair, clarification, parsing) but its prompts have not been tuned on a real model.
  Expect to iterate on `agent/llm.py` prompts if a model misbehaves.
* **`web_search` / `fetch_url`** are implemented (DuckDuckGo HTML scraping; the parser is unit-tested against a sample)
  but were not exercised live because outbound access in my build environment was limited to GitHub, PyPI and npm.
* **GitHub REST quota.** Unauthenticated calls are limited to 60/hour per IP. In my environment the quota was already
  exhausted, so `github_repo_info` failed with a genuine HTTP 403 in every sample run - which is why the metadata step shows as
  failed-but-non-critical. With `GITHUB_TOKEN` set that step succeeds. Commit recency is then taken from the archive
  (file timestamps in GitHub's zip equal the commit time).
* **Static analysis is heuristic.** Findings are leads for human review, not verdicts. Non-Python files only get
  size/TODO/line-length checks.
* `python_exec` is process isolation with a timeout and rlimits, **not** a hardened sandbox.

## Other goals

With an LLM key the same loop handles other goals using the same tools, e.g.
`"Research the latest on <topic> and summarise the top 3 developments"` (`web_search` + `fetch_url` + `calculator`).
Add a tool by subclassing `Tool` in `agent/tools/` and registering it in `agent/tools/__init__.py`; the planner sees it
automatically via its `description` and `params`.

## Layout

```
agent/core.py      control loop, retries, validation, replanning, report assembly
agent/llm.py       Anthropic / OpenAI-compatible backends, prompt protocol, offline stub
agent/tools/       tool implementations + registry
agent/faults.py    fault injector
agent/trace.py     console / transcript / jsonl tracer
agent/report.py    Markdown renderer
tests/             20 offline unit tests
samples/           4 recorded live runs
docs/              architecture diagram (svg + png)
WRITEUP.md         one-page write-up
```
