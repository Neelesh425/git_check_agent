# Synthetic & Test Traces (Labeled)

Generated directly by executing the project's control loop, tools, fault injector, and policy adapters against synthetic test inputs (`tests/test_agent.py` scenarios plus a synthetic planted-issue repository).

## Trace Index & Ground-Truth Labels

| Trace ID | Scenario | Fault / Input Condition | Ground-Truth Label | Expected Status | Observed Status | Verification |
|---|---|---|---|---|---|---|
| SYN-01 | Transient Failure Retried with Exponential Backoff | `transient_timeout_x2` | `PASS_AFTER_RETRY` | `success` | `success` | PASS |
| SYN-02 | Retry Budget Exhausted -> Step Fails and Replanner Aborts | `persistent_transient_timeout` | `FAIL_RETRY_EXHAUSTED` | `failed` | `failed` | PASS |
| SYN-03 | Permanent Error -> Autonomous Tool Switch Recovery | `permanent_tool_error` | `RECOVER_VIA_TOOL_SWITCH` | `success` | `success` | PASS |
| SYN-04 | Output Schema Validation Failure Caught | `schema_validation_missing_key` | `FAIL_VALIDATION_REJECTED` | `failed` | `failed` | PASS |
| SYN-05 | FaultInjector End-to-End Timeout Recovery | `injected:flaky:timeout:1` | `RECOVER_INJECTED_TIMEOUT` | `success` | `success` | PASS |
| SYN-06 | Unhandled Tool Exception Contained as tool_crash | `unhandled_runtime_error` | `CONTAINED_TOOL_CRASH` | `failed` | `failed` | PASS |
| SYN-07 | Ambiguous Goal Detection (OfflineLLM) | `none` | `CLARIFY_AMBIGUOUS_GOAL` | `needs_clarification` | `needs_clarification` | PASS |
| SYN-08 | Synthetic Planted-Issue Repo Static Analysis (True Positives + Test Exclusion) | `planted_bugs` | `PLANTED_ISSUES_DETECTED_NO_TEST_FP` | `success` | `success` | PASS |
| SYN-09 | ChatLLM Malformed JSON Repair (FakeBackend) | `malformed_first_reply_prose` | `JSON_REPAIRED_ON_RETRY` | `Plan(s1)` | `Plan(s1)` | PASS |

---

## SYN-01: Transient Failure Retried with Exponential Backoff

**Ground-Truth Labels:**
```json
{
  "scenario_type": "synthetic_control_loop",
  "fault_mode": "transient_timeout_x2",
  "expected_status": "success",
  "expected_retries": 2,
  "expected_failed_calls": 0,
  "expected_recoveries": 0,
  "label": "PASS_AFTER_RETRY"
}
```

**Observed Summary & Metrics:**
```json
{
  "status": "success",
  "metrics": {
    "steps_total": 1,
    "steps_done": 1,
    "steps_failed": 0,
    "tool_calls": 1,
    "retries": 2,
    "failed_calls": 0,
    "tools_used": {
      "flaky": 1
    },
    "wall_time_s": 0.0
  },
  "steps": [
    {
      "id": "a",
      "status": "done",
      "summary": "ok"
    }
  ],
  "failures": [],
  "recoveries": []
}
```

**Human-Readable Transcript (`transcript.txt`):**
```text
[+  0.00s] [GOAL   ] synthetic transient retry goal
[+  0.00s] [INFO   ] brain: scripted | tools: flaky
[+  0.00s] [PLAN   ] plan v1 - 1 step(s)
                      a              a  (tool: flaky)
                                     why:   | done when: 
[+  0.00s] [STEP   ] a: a
[+  0.00s] [TOOL   ] flaky({})
[+  0.00s] [RETRY  ] transient failure (boom); retry 1/2 in 1.0s
[+  0.00s] [RETRY  ] transient failure (boom); retry 2/2 in 2.0s
[+  0.00s] [OBS    ] {"ok": true}
[+  0.00s] [DONE   ] a: ok
[+  0.00s] [INFO   ] all steps processed; synthesising final report
[+  0.00s] [REPORT ] status=success | steps 1/1 done | 1 tool calls, 2 retries, 0 failed calls
```

**Structured Event Trace (`trace.jsonl`):**
```jsonl
{"t": 0.001, "kind": "GOAL", "msg": "synthetic transient retry goal"}
{"t": 0.001, "kind": "INFO", "msg": "brain: scripted | tools: flaky"}
{"t": 0.001, "kind": "PLAN", "msg": "plan v1 - 1 step(s)\n  a              a  (tool: flaky)\n                 why:   | done when: "}
{"t": 0.001, "kind": "STEP", "msg": "a: a"}
{"t": 0.001, "kind": "TOOL", "msg": "flaky({})"}
{"t": 0.001, "kind": "RETRY", "msg": "transient failure (boom); retry 1/2 in 1.0s"}
{"t": 0.001, "kind": "RETRY", "msg": "transient failure (boom); retry 2/2 in 2.0s"}
{"t": 0.001, "kind": "OBS", "msg": "{\"ok\": true}"}
{"t": 0.001, "kind": "DONE", "msg": "a: ok"}
{"t": 0.001, "kind": "INFO", "msg": "all steps processed; synthesising final report"}
{"t": 0.001, "kind": "REPORT", "msg": "status=success | steps 1/1 done | 1 tool calls, 2 retries, 0 failed calls"}
```

---

## SYN-02: Retry Budget Exhausted -> Step Fails and Replanner Aborts

**Ground-Truth Labels:**
```json
{
  "scenario_type": "synthetic_control_loop",
  "fault_mode": "persistent_transient_timeout",
  "expected_status": "failed",
  "expected_retries": 2,
  "expected_step_status": "failed",
  "expected_replan_abort": true,
  "label": "FAIL_RETRY_EXHAUSTED"
}
```

**Observed Summary & Metrics:**
```json
{
  "status": "failed",
  "metrics": {
    "steps_total": 1,
    "steps_done": 0,
    "steps_failed": 1,
    "tool_calls": 1,
    "retries": 2,
    "failed_calls": 1,
    "tools_used": {
      "flaky": 1
    },
    "wall_time_s": 0.0
  },
  "steps": [
    {
      "id": "a",
      "status": "failed",
      "summary": "nothing left"
    }
  ],
  "failures": [
    {
      "step": "a",
      "tool": "flaky",
      "error": "boom",
      "kind": "timeout"
    }
  ],
  "recoveries": []
}
```

**Human-Readable Transcript (`transcript.txt`):**
```text
[+  0.00s] [GOAL   ] synthetic retry exhaustion goal
[+  0.00s] [INFO   ] brain: scripted | tools: flaky
[+  0.00s] [PLAN   ] plan v1 - 1 step(s)
                      a              a  (tool: flaky)
                                     why:   | done when: 
[+  0.00s] [STEP   ] a: a
[+  0.00s] [TOOL   ] flaky({})
[+  0.00s] [RETRY  ] transient failure (boom); retry 1/2 in 1.0s
[+  0.00s] [RETRY  ] transient failure (boom); retry 2/2 in 2.0s
[+  0.00s] [FAIL   ] flaky: boom  [kind=timeout]
[+  0.00s] [FAIL   ] a: gave up - nothing left
[+  0.00s] [REPLAN ] critical step exhausted retries
[+  0.00s] [INFO   ] all steps processed; synthesising final report
[+  0.00s] [REPORT ] status=failed | steps 0/1 done | 1 tool calls, 2 retries, 1 failed calls
```

**Structured Event Trace (`trace.jsonl`):**
```jsonl
{"t": 0.001, "kind": "GOAL", "msg": "synthetic retry exhaustion goal"}
{"t": 0.001, "kind": "INFO", "msg": "brain: scripted | tools: flaky"}
{"t": 0.001, "kind": "PLAN", "msg": "plan v1 - 1 step(s)\n  a              a  (tool: flaky)\n                 why:   | done when: "}
{"t": 0.001, "kind": "STEP", "msg": "a: a"}
{"t": 0.001, "kind": "TOOL", "msg": "flaky({})"}
{"t": 0.001, "kind": "RETRY", "msg": "transient failure (boom); retry 1/2 in 1.0s"}
{"t": 0.001, "kind": "RETRY", "msg": "transient failure (boom); retry 2/2 in 2.0s"}
{"t": 0.001, "kind": "FAIL", "msg": "flaky: boom  [kind=timeout]"}
{"t": 0.001, "kind": "FAIL", "msg": "a: gave up - nothing left"}
{"t": 0.001, "kind": "REPLAN", "msg": "critical step exhausted retries", "abort": true}
{"t": 0.001, "kind": "INFO", "msg": "all steps processed; synthesising final report"}
{"t": 0.002, "kind": "REPORT", "msg": "status=failed | steps 0/1 done | 1 tool calls, 2 retries, 1 failed calls"}
```

---

## SYN-03: Permanent Error -> Autonomous Tool Switch Recovery

**Ground-Truth Labels:**
```json
{
  "scenario_type": "synthetic_control_loop",
  "fault_mode": "permanent_tool_error",
  "expected_status": "success",
  "expected_retries": 0,
  "expected_failed_calls": 1,
  "expected_recoveries": 1,
  "expected_recovery_tool": "flaky",
  "label": "RECOVER_VIA_TOOL_SWITCH"
}
```

**Observed Summary & Metrics:**
```json
{
  "status": "success",
  "metrics": {
    "steps_total": 1,
    "steps_done": 1,
    "steps_failed": 0,
    "tool_calls": 2,
    "retries": 0,
    "failed_calls": 1,
    "tools_used": {
      "bad": 1,
      "flaky": 1
    },
    "wall_time_s": 0.0
  },
  "steps": [
    {
      "id": "a",
      "status": "done",
      "summary": "ok"
    }
  ],
  "failures": [
    {
      "step": "a",
      "tool": "bad",
      "error": "permanent error",
      "kind": "error"
    }
  ],
  "recoveries": [
    "a recovered: 'flaky' succeeded after earlier failure (permanent error)"
  ]
}
```

**Human-Readable Transcript (`transcript.txt`):**
```text
[+  0.00s] [GOAL   ] synthetic tool switch goal
[+  0.00s] [INFO   ] brain: scripted | tools: bad, flaky
[+  0.00s] [PLAN   ] plan v1 - 1 step(s)
                      a              a  (tool: flaky)
                                     why:   | done when: 
[+  0.00s] [STEP   ] a: a
[+  0.00s] [TOOL   ] bad({})
[+  0.00s] [FAIL   ] bad: permanent error  [kind=error]
[+  0.00s] [TOOL   ] flaky({})
[+  0.00s] [OBS    ] {"ok": true}
[+  0.00s] [RECOVER] a recovered: 'flaky' succeeded after earlier failure (permanent error)
[+  0.00s] [DONE   ] a: ok
[+  0.00s] [INFO   ] all steps processed; synthesising final report
[+  0.00s] [REPORT ] status=success | steps 1/1 done | 2 tool calls, 0 retries, 1 failed calls
```

**Structured Event Trace (`trace.jsonl`):**
```jsonl
{"t": 0.001, "kind": "GOAL", "msg": "synthetic tool switch goal"}
{"t": 0.001, "kind": "INFO", "msg": "brain: scripted | tools: bad, flaky"}
{"t": 0.002, "kind": "PLAN", "msg": "plan v1 - 1 step(s)\n  a              a  (tool: flaky)\n                 why:   | done when: "}
{"t": 0.002, "kind": "STEP", "msg": "a: a"}
{"t": 0.002, "kind": "TOOL", "msg": "bad({})"}
{"t": 0.002, "kind": "FAIL", "msg": "bad: permanent error  [kind=error]"}
{"t": 0.002, "kind": "TOOL", "msg": "flaky({})"}
{"t": 0.002, "kind": "OBS", "msg": "{\"ok\": true}"}
{"t": 0.002, "kind": "RECOVER", "msg": "a recovered: 'flaky' succeeded after earlier failure (permanent error)"}
{"t": 0.002, "kind": "DONE", "msg": "a: ok"}
{"t": 0.002, "kind": "INFO", "msg": "all steps processed; synthesising final report"}
{"t": 0.003, "kind": "REPORT", "msg": "status=success | steps 1/1 done | 2 tool calls, 0 retries, 1 failed calls"}
```

---

## SYN-04: Output Schema Validation Failure Caught

**Ground-Truth Labels:**
```json
{
  "scenario_type": "synthetic_control_loop",
  "fault_mode": "schema_validation_missing_key",
  "expected_status": "failed",
  "expected_failure_kind": "validation",
  "label": "FAIL_VALIDATION_REJECTED"
}
```

**Observed Summary & Metrics:**
```json
{
  "status": "failed",
  "metrics": {
    "steps_total": 1,
    "steps_done": 0,
    "steps_failed": 1,
    "tool_calls": 1,
    "retries": 0,
    "failed_calls": 1,
    "tools_used": {
      "flaky": 1
    },
    "wall_time_s": 0.0
  },
  "steps": [
    {
      "id": "a",
      "status": "failed",
      "summary": "nothing left"
    }
  ],
  "failures": [
    {
      "step": "a",
      "tool": "flaky",
      "error": "unexpected result: result is missing expected keys ['missing_key']",
      "kind": "validation"
    }
  ],
  "recoveries": []
}
```

**Human-Readable Transcript (`transcript.txt`):**
```text
[+  0.00s] [GOAL   ] synthetic validation failure goal
[+  0.00s] [INFO   ] brain: scripted | tools: flaky
[+  0.00s] [PLAN   ] plan v1 - 1 step(s)
                      a              a  (tool: flaky)
                                     why:   | done when: 
[+  0.00s] [STEP   ] a: a
[+  0.00s] [TOOL   ] flaky({})
[+  0.00s] [FAIL   ] flaky: unexpected result: result is missing expected keys ['missing_key']  [kind=validation]
[+  0.00s] [FAIL   ] a: gave up - nothing left
[+  0.00s] [REPLAN ] schema validation failed
[+  0.00s] [INFO   ] all steps processed; synthesising final report
[+  0.00s] [REPORT ] status=failed | steps 0/1 done | 1 tool calls, 0 retries, 1 failed calls
```

**Structured Event Trace (`trace.jsonl`):**
```jsonl
{"t": 0.001, "kind": "GOAL", "msg": "synthetic validation failure goal"}
{"t": 0.001, "kind": "INFO", "msg": "brain: scripted | tools: flaky"}
{"t": 0.001, "kind": "PLAN", "msg": "plan v1 - 1 step(s)\n  a              a  (tool: flaky)\n                 why:   | done when: "}
{"t": 0.001, "kind": "STEP", "msg": "a: a"}
{"t": 0.001, "kind": "TOOL", "msg": "flaky({})"}
{"t": 0.002, "kind": "FAIL", "msg": "flaky: unexpected result: result is missing expected keys ['missing_key']  [kind=validation]"}
{"t": 0.002, "kind": "FAIL", "msg": "a: gave up - nothing left"}
{"t": 0.002, "kind": "REPLAN", "msg": "schema validation failed", "abort": true}
{"t": 0.002, "kind": "INFO", "msg": "all steps processed; synthesising final report"}
{"t": 0.002, "kind": "REPORT", "msg": "status=failed | steps 0/1 done | 1 tool calls, 0 retries, 1 failed calls"}
```

---

## SYN-05: FaultInjector End-to-End Timeout Recovery

**Ground-Truth Labels:**
```json
{
  "scenario_type": "synthetic_fault_injection",
  "fault_mode": "injected:flaky:timeout:1",
  "expected_status": "success",
  "expected_retries": 1,
  "label": "RECOVER_INJECTED_TIMEOUT"
}
```

**Observed Summary & Metrics:**
```json
{
  "status": "success",
  "metrics": {
    "steps_total": 1,
    "steps_done": 1,
    "steps_failed": 0,
    "tool_calls": 1,
    "retries": 1,
    "failed_calls": 0,
    "tools_used": {
      "flaky": 1
    },
    "wall_time_s": 0.0
  },
  "steps": [
    {
      "id": "a",
      "status": "done",
      "summary": "ok"
    }
  ],
  "failures": [],
  "recoveries": []
}
```

**Human-Readable Transcript (`transcript.txt`):**
```text
[+  0.00s] [GOAL   ] synthetic fault injection goal
[+  0.00s] [INFO   ] brain: scripted | tools: flaky
[+  0.00s] [PLAN   ] plan v1 - 1 step(s)
                      a              a  (tool: flaky)
                                     why:   | done when: 
[+  0.00s] [STEP   ] a: a
[+  0.00s] [TOOL   ] flaky({})
[+  0.00s] [INJECT ] fault 'timeout' injected into flaky
[+  0.00s] [RETRY  ] transient failure ([injected] request timed out after 20s); retry 1/2 in 1.0s
[+  0.00s] [OBS    ] {"ok": true}
[+  0.00s] [DONE   ] a: ok
[+  0.00s] [INFO   ] all steps processed; synthesising final report
[+  0.00s] [REPORT ] status=success | steps 1/1 done | 1 tool calls, 1 retries, 0 failed calls
```

**Structured Event Trace (`trace.jsonl`):**
```jsonl
{"t": 0.001, "kind": "GOAL", "msg": "synthetic fault injection goal"}
{"t": 0.001, "kind": "INFO", "msg": "brain: scripted | tools: flaky"}
{"t": 0.001, "kind": "PLAN", "msg": "plan v1 - 1 step(s)\n  a              a  (tool: flaky)\n                 why:   | done when: "}
{"t": 0.001, "kind": "STEP", "msg": "a: a"}
{"t": 0.001, "kind": "TOOL", "msg": "flaky({})"}
{"t": 0.002, "kind": "INJECT", "msg": "fault 'timeout' injected into flaky"}
{"t": 0.002, "kind": "RETRY", "msg": "transient failure ([injected] request timed out after 20s); retry 1/2 in 1.0s"}
{"t": 0.002, "kind": "OBS", "msg": "{\"ok\": true}"}
{"t": 0.002, "kind": "DONE", "msg": "a: ok"}
{"t": 0.002, "kind": "INFO", "msg": "all steps processed; synthesising final report"}
{"t": 0.002, "kind": "REPORT", "msg": "status=success | steps 1/1 done | 1 tool calls, 1 retries, 0 failed calls"}
```

---

## SYN-06: Unhandled Tool Exception Contained as tool_crash

**Ground-Truth Labels:**
```json
{
  "scenario_type": "synthetic_control_loop",
  "fault_mode": "unhandled_runtime_error",
  "expected_status": "failed",
  "expected_failure_kind": "tool_crash",
  "label": "CONTAINED_TOOL_CRASH"
}
```

**Observed Summary & Metrics:**
```json
{
  "status": "failed",
  "metrics": {
    "steps_total": 1,
    "steps_done": 0,
    "steps_failed": 1,
    "tool_calls": 1,
    "retries": 0,
    "failed_calls": 1,
    "tools_used": {
      "flaky": 1
    },
    "wall_time_s": 0.0
  },
  "steps": [
    {
      "id": "a",
      "status": "failed",
      "summary": "nothing left"
    }
  ],
  "failures": [
    {
      "step": "a",
      "tool": "flaky",
      "error": "RuntimeError: bug",
      "kind": "tool_crash"
    }
  ],
  "recoveries": []
}
```

**Human-Readable Transcript (`transcript.txt`):**
```text
[+  0.00s] [GOAL   ] synthetic tool crash goal
[+  0.00s] [INFO   ] brain: scripted | tools: flaky
[+  0.00s] [PLAN   ] plan v1 - 1 step(s)
                      a              a  (tool: flaky)
                                     why:   | done when: 
[+  0.00s] [STEP   ] a: a
[+  0.00s] [TOOL   ] flaky({})
[+  0.00s] [FAIL   ] flaky: RuntimeError: bug  [kind=tool_crash]
[+  0.00s] [FAIL   ] a: gave up - nothing left
[+  0.00s] [REPLAN ] tool crashed
[+  0.00s] [INFO   ] all steps processed; synthesising final report
[+  0.00s] [REPORT ] status=failed | steps 0/1 done | 1 tool calls, 0 retries, 1 failed calls
```

**Structured Event Trace (`trace.jsonl`):**
```jsonl
{"t": 0.001, "kind": "GOAL", "msg": "synthetic tool crash goal"}
{"t": 0.001, "kind": "INFO", "msg": "brain: scripted | tools: flaky"}
{"t": 0.001, "kind": "PLAN", "msg": "plan v1 - 1 step(s)\n  a              a  (tool: flaky)\n                 why:   | done when: "}
{"t": 0.002, "kind": "STEP", "msg": "a: a"}
{"t": 0.002, "kind": "TOOL", "msg": "flaky({})"}
{"t": 0.002, "kind": "FAIL", "msg": "flaky: RuntimeError: bug  [kind=tool_crash]"}
{"t": 0.002, "kind": "FAIL", "msg": "a: gave up - nothing left"}
{"t": 0.002, "kind": "REPLAN", "msg": "tool crashed", "abort": true}
{"t": 0.002, "kind": "INFO", "msg": "all steps processed; synthesising final report"}
{"t": 0.002, "kind": "REPORT", "msg": "status=failed | steps 0/1 done | 1 tool calls, 0 retries, 1 failed calls"}
```

---

## SYN-07: Ambiguous Goal Detection (OfflineLLM)

**Ground-Truth Labels:**
```json
{
  "scenario_type": "synthetic_planning",
  "fault_mode": "none",
  "expected_status": "needs_clarification",
  "expected_tool_calls": 0,
  "label": "CLARIFY_AMBIGUOUS_GOAL"
}
```

**Observed Summary & Metrics:**
```json
{
  "status": "needs_clarification",
  "metrics": {
    "steps_total": 0,
    "steps_done": 0,
    "steps_failed": 0,
    "tool_calls": 0,
    "retries": 0,
    "failed_calls": 0,
    "tools_used": {},
    "wall_time_s": 0.0
  },
  "steps": [],
  "failures": [],
  "recoveries": []
}
```

**Human-Readable Transcript (`transcript.txt`):**
```text
[+  0.00s] [GOAL   ] review my repo please
[+  0.00s] [INFO   ] brain: offline-rule-based (simulated LLM) | tools: analyze_code, calculator, fetch_url, github_download, github_repo_info, list_files, python_exec, read_file, web_search, write_file
[+  0.00s] [PLAN   ] plan v1 - 0 step(s)
[+  0.00s] [CLARIFY] cannot start - ambiguous goal: Which repository should I review? The goal contains no GitHub URL (offline mode only understands 'review/audit this GitHub repo' goals; configure an LLM key for open-ended goals).
[+  0.00s] [REPORT ] status=needs_clarification | steps 0/0 done | 0 tool calls, 0 retries, 0 failed calls
```

**Structured Event Trace (`trace.jsonl`):**
```jsonl
{"t": 0.002, "kind": "GOAL", "msg": "review my repo please"}
{"t": 0.002, "kind": "INFO", "msg": "brain: offline-rule-based (simulated LLM) | tools: analyze_code, calculator, fetch_url, github_download, github_repo_info, list_files, python_exec, read_file, web_search, write_file"}
{"t": 0.002, "kind": "PLAN", "msg": "plan v1 - 0 step(s)"}
{"t": 0.003, "kind": "CLARIFY", "msg": "cannot start - ambiguous goal: Which repository should I review? The goal contains no GitHub URL (offline mode only understands 'review/audit this GitHub repo' goals; configure an LLM key for open-ended goals)."}
{"t": 0.003, "kind": "REPORT", "msg": "status=needs_clarification | steps 0/0 done | 0 tool calls, 0 retries, 0 failed calls"}
```

---

## SYN-08: Synthetic Planted-Issue Repo Static Analysis (True Positives + Test Exclusion)

**Ground-Truth Labels:**
```json
{
  "scenario_type": "synthetic_static_analysis",
  "planted_categories": [
    "mutable_default_arg",
    "bare_except",
    "eval_exec_use",
    "high_complexity",
    "todo_marker",
    "parse_error",
    "missing_docstring"
  ],
  "expected_eval_exec_count": 1,
  "expected_parse_errors": [
    "broken.py"
  ],
  "expected_status": "success",
  "label": "PLANTED_ISSUES_DETECTED_NO_TEST_FP"
}
```

**Observed Summary & Metrics:**
```json
{
  "status": "success",
  "metrics": {
    "steps_total": 1,
    "steps_done": 1,
    "steps_failed": 0,
    "tool_calls": 1,
    "retries": 0,
    "failed_calls": 0,
    "tools_used": {
      "analyze_code": 1
    },
    "wall_time_s": 0.01
  },
  "steps": [
    {
      "id": "s1_scan",
      "status": "done",
      "summary": "8 issues across 3 files; categories=['bare_except', 'eval_exec_use', 'high_complexity', 'missing_docstring', 'mutable_default_arg', 'parse_error', 'todo_marker']"
    }
  ],
  "failures": [],
  "recoveries": []
}
```

**Human-Readable Transcript (`transcript.txt`):**
```text
[+  0.00s] [GOAL   ] Audit synthetic planted-issue repository
[+  0.00s] [INFO   ] brain: synthetic-repo-audit | tools: analyze_code, calculator, fetch_url, github_download, github_repo_info, list_files, python_exec, read_file, web_search, write_file
[+  0.00s] [PLAN   ] plan v1 - 1 step(s)
                      s1_scan        Analyze synthetic repo  (tool: analyze_code)
                                     why: Detect planted static-analysis issues  | done when: by_category populated
[+  0.00s] [STEP   ] s1_scan: Analyze synthetic repo
[+  0.00s] [TOOL   ] analyze_code({"path": "C:\\Users\\neels\\AppData\\Local\\Temp\\tmp77qjgtu8\\work\\synthetic_repo"})
[+  0.01s] [OBS    ] {"root": "C:\\Users\\neels\\AppData\\Local\\Temp\\tmp77qjgtu8\\work\\synthetic_repo", "files_analyzed": 3, "python_files": 3, "loc": 36, "functions_total": 3, "functions_complex": 1, "issues_total": 8, "by_category": {"todo_marker": 1, "mutable_def ...[cut]
[+  0.01s] [DONE   ] s1_scan: 8 issues across 3 files; categories=['bare_except', 'eval_exec_use', 'high_complexity', 'missing_docstring', 'mutable_default_arg', 'parse_error', 'todo_marker']
[+  0.01s] [INFO   ] all steps processed; synthesising final report
[+  0.01s] [REPORT ] status=success | steps 1/1 done | 1 tool calls, 0 retries, 0 failed calls
```

**Structured Event Trace (`trace.jsonl`):**
```jsonl
{"t": 0.004, "kind": "GOAL", "msg": "Audit synthetic planted-issue repository"}
{"t": 0.005, "kind": "INFO", "msg": "brain: synthetic-repo-audit | tools: analyze_code, calculator, fetch_url, github_download, github_repo_info, list_files, python_exec, read_file, web_search, write_file"}
{"t": 0.005, "kind": "PLAN", "msg": "plan v1 - 1 step(s)\n  s1_scan        Analyze synthetic repo  (tool: analyze_code)\n                 why: Detect planted static-analysis issues  | done when: by_category populated"}
{"t": 0.005, "kind": "STEP", "msg": "s1_scan: Analyze synthetic repo"}
{"t": 0.005, "kind": "TOOL", "msg": "analyze_code({\"path\": \"C:\\\\Users\\\\neels\\\\AppData\\\\Local\\\\Temp\\\\tmp77qjgtu8\\\\work\\\\synthetic_repo\"})"}
{"t": 0.012, "kind": "OBS", "msg": "{\"root\": \"C:\\\\Users\\\\neels\\\\AppData\\\\Local\\\\Temp\\\\tmp77qjgtu8\\\\work\\\\synthetic_repo\", \"files_analyzed\": 3, \"python_files\": 3, \"loc\": 36, \"functions_total\": 3, \"functions_complex\": 1, \"issues_total\": 8, \"by_category\": {\"todo_marker\": 1, \"mutable_def ...[cut]"}
{"t": 0.012, "kind": "DONE", "msg": "s1_scan: 8 issues across 3 files; categories=['bare_except', 'eval_exec_use', 'high_complexity', 'missing_docstring', 'mutable_default_arg', 'parse_error', 'todo_marker']"}
{"t": 0.012, "kind": "INFO", "msg": "all steps processed; synthesising final report"}
{"t": 0.012, "kind": "REPORT", "msg": "status=success | steps 1/1 done | 1 tool calls, 0 retries, 0 failed calls"}
```

---

## SYN-09: ChatLLM Malformed JSON Repair (FakeBackend)

**Ground-Truth Labels:**
```json
{
  "scenario_type": "synthetic_llm_protocol",
  "fault_mode": "malformed_first_reply_prose",
  "expected_repair_attempts": 1,
  "expected_step_id": "s1",
  "label": "JSON_REPAIRED_ON_RETRY"
}
```

**Repair Prompt Sent on Retry & Parsed Output:**
```json
{
  "second_prompt_excerpt": " no repository URL, no city), set clarification_needed to ONE\nspecific question and return an empty steps list. Do not guess missing inputs.\n\nYour previous reply was not valid JSON. Reply again with ONLY the JSON object.",
  "repaired_step": {
    "id": "s1",
    "title": "Compute metric",
    "tool_hint": "calculator"
  }
}
```
