# Monitoring Report & Telemetry Dashboard

Generated from structured `trace.jsonl` event streams, `report.json` run metrics, and the offline `unittest` suite.

## 1. Executive Health Snapshot

| Indicator | Value | Scope |
|---|---|---|
| Unit Test Gate (`tests/test_agent.py`) | **20/20 PASS** (`1.124s`) | Offline deterministic suite |
| Monitored Runs | **16** (4 archived + 4 live + 8 synthetic) | All telemetry cohorts |
| Total Tool Invocations | **42** (`7` retries, `14` failed calls) | Across all 16 runs |
| Autonomous Recoveries | **3** tool-switch recoveries | `SYN-03`, `samples/run2`, `live/run2_tablib` |
| Wall-Clock Latency (Live Runs) | min `0.0s` / avg `1.828s` / max `4.2s` | Live GitHub + CLI runs |

## 2. Cohort Comparison

| Cohort | Runs | `success` | `partial` | `failed` | `needs_clarification` | Steps Done / Total | Tool Calls | Retries | Failed Calls | Recoveries | Total Time (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Archived Reference (`samples/run1-4`) | 4 | 0 | 2 | 1 | 1 | 8/15 | 17 | 1 | 6 | 1 | 2.38 |
| Live Verification (`live/run1-4`) | 4 | 2 | 0 | 1 | 1 | 10/15 | 17 | 1 | 4 | 1 | 7.31 |
| Synthetic Test Runs (`SYN-01..08`) | 8 | 4 | 0 | 3 | 1 | 4/7 | 8 | 5 | 4 | 1 | 0.01 |
| **Combined Total** | 16 | 6 | 2 | 5 | 3 | 22/37 | 42 | 7 | 14 | 3 | 9.7 |

## 3. Run-by-Run Telemetry (Archived + Live Runs)

| Run ID | Goal (truncated) | Status | Brain | Confidence | Steps Done | Tool Calls | Retries | Failed Calls | Wall Time |
|---|---|---|---|---|---:|---:|---:|---:|---:|
| `samples/run1` | Review https://github.com/psf/requests for c... | `partial` | `offline-rule-based (simulated LLM)` | `medium` | 4/5 | 7 | 1 | 1 | 1.7s |
| `samples/run2` | Audit https://github.com/jazzband/tablib and... | `partial` | `offline-rule-based (simulated LLM)` | `low` | 4/5 | 8 | 0 | 3 | 0.34s |
| `samples/run3` | Review https://github.com/definitely-not-a-u... | `failed` | `offline-rule-based (simulated LLM)` | `low` | 0/5 | 2 | 0 | 2 | 0.34s |
| `samples/run4` | Review my repo for code quality issues | `needs_clarification` | `offline-rule-based (simulated LLM)` | `n/a` | 0/0 | 0 | 0 | 0 | 0.0s |
| `live/run1_requests` | Review https://github.com/psf/requests for c... | `success` | `offline-rule-based (simulated LLM)` | `medium` | 5/5 | 7 | 1 | 0 | 4.2s |
| `live/run2_tablib` | Audit https://github.com/jazzband/tablib and... | `success` | `offline-rule-based (simulated LLM)` | `low` | 5/5 | 8 | 0 | 2 | 2.24s |
| `live/run3_404` | Review https://github.com/definitely-not-a-u... | `failed` | `offline-rule-based (simulated LLM)` | `low` | 0/5 | 2 | 0 | 2 | 0.87s |
| `live/run4_clarify` | Review my repo for code quality issues | `needs_clarification` | `offline-rule-based (simulated LLM)` | `n/a` | 0/0 | 0 | 0 | 0 | 0.0s |

## 4. Tool Usage & Reliability Dashboard

```text
TOOL INVOCATIONS (ALL 16 MONITORED RUNS)
  calculator         [################] 10 calls (0 failed)
  analyze_code       [###########.....]  7 calls (4 failed)
  github_repo_info   [##########......]  6 calls (4 failed)
  github_download    [##########......]  6 calls (2 failed)
  flaky              [##########......]  6 calls (3 failed)
  list_files         [######..........]  4 calls (0 failed)
  python_exec        [###.............]  2 calls (0 failed)
  bad                [##..............]  1 calls (1 failed)

FAILURE TAXONOMY (BY ERROR KIND)
  validation         [################]  5 events
  not_found          [#############...]  4 events
  rate_limited       [######..........]  2 events
  timeout            [###.............]  1 events
  error              [###.............]  1 events
  tool_crash         [###.............]  1 events
```

### Per-Tool Table (Live + Archived Runs Only)

| Tool | Calls | Failed Calls | Success Rate | Observed Error Kinds |
|---|---:|---:|---:|---|
| `calculator` | 10 | 0 | 100.0% | - |
| `github_repo_info` | 6 | 4 | 33.3% | not_found, rate_limited |
| `github_download` | 6 | 2 | 66.7% | not_found |
| `analyze_code` | 6 | 4 | 33.3% | validation |
| `list_files` | 4 | 0 | 100.0% | - |
| `python_exec` | 2 | 0 | 100.0% | - |

## 5. Trace Event Volume (`trace.jsonl`)

| Event Kind | Archived (`samples/`) | Live (`live/`) | Synthetic (`SYN-01..08`) | Total |
|---|---:|---:|---:|---:|
| `CLARIFY` | 1 | 1 | 1 | 3 |
| `DONE` | 8 | 10 | 4 | 22 |
| `FAIL` | 10 | 6 | 7 | 23 |
| `GOAL` | 4 | 4 | 8 | 16 |
| `INFO` | 7 | 7 | 15 | 29 |
| `INJECT` | 3 | 3 | 1 | 7 |
| `OBS` | 11 | 13 | 4 | 28 |
| `PLAN` | 4 | 4 | 8 | 16 |
| `RECOVER` | 1 | 1 | 1 | 3 |
| `REPLAN` | 4 | 2 | 3 | 9 |
| `REPORT` | 4 | 4 | 8 | 16 |
| `RETRY` | 1 | 1 | 5 | 7 |
| `STEP` | 12 | 12 | 7 | 31 |
| `THINK` | 17 | 17 | 0 | 34 |
| `TOOL` | 17 | 17 | 8 | 42 |

## 6. Failure, Retry, and Recovery Audit Log (Archived + Live)

| Run ID | Event (`t`) | Kind | Detail |
|---|---|---|---|
| `samples/run1` | `+0.13s` | `FAIL` | github_repo_info: HTTP 403: rate limit exhausted (resets at epoch 1796209860); set GITHUB_TOKEN for a highe... |
| `samples/run1` | `+0.14s` | `FAIL` | s1_metadata: gave up - metadata unavailable (HTTP 403: rate limit exhausted (resets at epoch 1796209860); s... |
| `samples/run1` | `+0.14s` | `REPLAN` | 'Fetch repository metadata' is non-essential and later steps do not depend on it; continue in degraded mode. |
| `samples/run1` | `+0.14s` | `INJECT` | fault 'timeout' injected into github_download |
| `samples/run1` | `+0.14s` | `RETRY` | transient failure ([injected] request timed out after 20s); retry 1/2 in 1.0s |
| `samples/run2` | `+0.05s` | `FAIL` | github_repo_info: HTTP 403: rate limit exhausted (resets at epoch 1796211029); set GITHUB_TOKEN for a highe... |
| `samples/run2` | `+0.06s` | `FAIL` | s1_metadata: gave up - metadata unavailable (HTTP 403: rate limit exhausted (resets at epoch 1796211029); s... |
| `samples/run2` | `+0.06s` | `REPLAN` | 'Fetch repository metadata' is non-essential and later steps do not depend on it; continue in degraded mode. |
| `samples/run2` | `+0.31s` | `INJECT` | fault 'garbage' injected into analyze_code |
| `samples/run2` | `+0.31s` | `FAIL` | analyze_code: unexpected result: result is missing expected keys ['files_analyzed', 'loc', 'issues_total', ... |
| `samples/run2` | `+0.31s` | `INJECT` | fault 'garbage' injected into analyze_code |
| `samples/run2` | `+0.31s` | `FAIL` | analyze_code: unexpected result: result is missing expected keys ['files_analyzed', 'loc', 'issues_total', ... |
| `samples/run2` | `+0.34s` | `RECOVER` | s4_analysis recovered: 'python_exec' succeeded after earlier failure (unexpected result: result is missing ... |
| `samples/run3` | `+0.22s` | `FAIL` | github_repo_info: HTTP 404 not found: https://api.github.com/repos/definitely-not-a-user-xyz/no-such-repo-4... |
| `samples/run3` | `+0.22s` | `FAIL` | s1_metadata: gave up - metadata unavailable (HTTP 404 not found: https://api.github.com/repos/definitely-no... |
| `samples/run3` | `+0.22s` | `REPLAN` | 'Fetch repository metadata' is non-essential and later steps do not depend on it; continue in degraded mode. |
| `samples/run3` | `+0.34s` | `FAIL` | github_download: HTTP 404 not found: https://codeload.github.com/definitely-not-a-user-xyz/no-such-repo-404... |
| `samples/run3` | `+0.34s` | `FAIL` | s2_download: gave up - cannot obtain source: HTTP 404 not found: https://codeload.github.com/definitely-not... |
| `samples/run3` | `+0.34s` | `REPLAN` | 'Download source snapshot' is essential - without it no meaningful audit is possible; stop and report hones... |
| `samples/run4` | `+0.00s` | `CLARIFY` | cannot start - ambiguous goal: Which repository should I review? The goal contains no GitHub URL (offline m... |
| `live/run1_requests` | `+1.01s` | `INJECT` | fault 'timeout' injected into github_download |
| `live/run1_requests` | `+1.01s` | `RETRY` | transient failure ([injected] request timed out after 20s); retry 1/2 in 1.0s |
| `live/run2_tablib` | `+1.68s` | `INJECT` | fault 'garbage' injected into analyze_code |
| `live/run2_tablib` | `+1.68s` | `FAIL` | analyze_code: unexpected result: result is missing expected keys ['files_analyzed', 'loc', 'issues_total', ... |
| `live/run2_tablib` | `+1.68s` | `INJECT` | fault 'garbage' injected into analyze_code |
| `live/run2_tablib` | `+1.68s` | `FAIL` | analyze_code: unexpected result: result is missing expected keys ['files_analyzed', 'loc', 'issues_total', ... |
| `live/run2_tablib` | `+2.25s` | `RECOVER` | s4_analysis recovered: 'python_exec' succeeded after earlier failure (unexpected result: result is missing ... |
| `live/run3_404` | `+0.47s` | `FAIL` | github_repo_info: HTTP 404 not found: https://api.github.com/repos/definitely-not-a-user-xyz/no-such-repo-4... |
| `live/run3_404` | `+0.47s` | `FAIL` | s1_metadata: gave up - metadata unavailable (HTTP 404 not found: https://api.github.com/repos/definitely-no... |
| `live/run3_404` | `+0.47s` | `REPLAN` | 'Fetch repository metadata' is non-essential and later steps do not depend on it; continue in degraded mode. |
| `live/run3_404` | `+0.88s` | `FAIL` | github_download: HTTP 404 not found: https://codeload.github.com/definitely-not-a-user-xyz/no-such-repo-404... |
| `live/run3_404` | `+0.88s` | `FAIL` | s2_download: gave up - cannot obtain source: HTTP 404 not found: https://codeload.github.com/definitely-not... |
| `live/run3_404` | `+0.88s` | `REPLAN` | 'Download source snapshot' is essential - without it no meaningful audit is possible; stop and report hones... |
| `live/run4_clarify` | `+0.00s` | `CLARIFY` | cannot start - ambiguous goal: Which repository should I review? The goal contains no GitHub URL (offline m... |

## 7. Operational Alerts & Observations

- **GitHub Unauthenticated Rate Limit (`403`):** Observed in `samples/run1` and `samples/run2` when `GITHUB_TOKEN` was unset and IP quota was exhausted; handled gracefully as non-critical (`REPLAN` degraded mode, status `partial`). In `live/run1_requests` and `live/run2_tablib`, quota was available and both succeeded with `status=success`.
- **Schema Validation + Fallback Path:** Both `samples/run2` and `live/run2_tablib` rejected malformed `analyze_code` outputs (`kind=validation`), switched to `python_exec`, and downgraded report confidence to `low`.
- **Non-Existent Target Handling:** Both `samples/run3` and `live/run3_404` detected `HTTP 404` (`kind=not_found`) on `github_download`, aborted remaining steps without fabricating findings, and exited cleanly (`status=failed`).
- **Blind Spot / Monitoring Gap:** All monitored runs used `offline-rule-based` or synthetic test policies (`ChatLLM` token usage, API latency, and live LLM failure rates are not yet instrumented).
