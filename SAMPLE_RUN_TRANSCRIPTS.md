# Sample Run Transcripts & Logs

This file contains full execution transcripts (`transcript.txt`) and final generated reports (`report.md`) from four live runs of `python -m agent.cli` executed on 2026-12-02 using the built-in `offline-rule-based` brain against live GitHub endpoints.

Pre-recorded artifacts (`transcript.txt`, `trace.jsonl`, `report.md`, `report.json`) from earlier reference runs are also stored in `samples/run1/` through `samples/run4/`.

## Summary of Runs

| Run | Goal / Fault Injection | Status | Exit Code | Key Behavior Demonstrated |
|---|---|---|---|---|
| **Run 1** | `Review https://github.com/psf/requests for code quality issues and suggest fixes` (`--inject-fault github_download:timeout:1`) | `success` | `0` | Live metadata fetch, transient timeout retry with backoff, AST static analysis, metric normalization |
| **Run 2** | `Audit https://github.com/jazzband/tablib and tell me the main code quality risks` (`--inject-fault analyze_code:garbage:*`) | `success` | `0` | Schema validation rejecting garbage output twice, autonomous tool-switch fallback to `python_exec`, confidence downgraded to `low` |
| **Run 3** | `Review https://github.com/definitely-not-a-user-xyz/no-such-repo-404 for code quality` | `failed` | `1` | Non-retryable `404` on optional metadata (replan degraded) then critical archive download (abort, skip remaining steps, honest failure report) |
| **Run 4** | `Review my repo for code quality issues` | `needs_clarification` | `3` | Ambiguity detected at planning time; `0` tools executed; asks user for a GitHub repository URL |

---

## Run 1: Live Audit + Transient Download Timeout Retry (`psf/requests`)

**Command:**
```bash
python -m agent.cli "Review https://github.com/psf/requests for code quality issues and suggest fixes" --inject-fault github_download:timeout:1
```
**Exit code:** `0`

### Execution Transcript
```text
[+  0.00s] [GOAL   ] Review https://github.com/psf/requests for code quality issues and suggest fixes
[+  0.00s] [INFO   ] brain: offline-rule-based (simulated LLM) | tools: analyze_code, calculator, fetch_url, github_download, github_repo_info, list_files, python_exec, read_file, web_search, write_file
[+  0.00s] [PLAN   ] plan v1 - 5 step(s)
                      assumption: Default branch snapshot is representative
                      assumption: Heuristic checks approximate, not replace, human review
                      assumption: Only the first 600 source files are analysed
                      s1_metadata    Fetch repository metadata  (tool: github_repo_info)
                                     why: Language mix, licence and activity frame how to read the audit.  | done when: Metadata object with full_name and pushed_at
                      s2_download    Download source snapshot  (tool: github_download)
                                     why: Static analysis needs the code locally; the archive endpoint avoids REST quota.  | done when: repo_dir exists with >0 files
                      s3_inventory   Inventory files  (tool: list_files)
                                     why: Know what languages/sizes are present before analysing.  | done when: Extension histogram and largest files
                      s4_analysis    Static code-quality analysis  (tool: analyze_code)
                                     why: Core of the audit: risky constructs, complexity, size, hygiene.  | done when: files_analyzed > 0 with issue counts by category
                      s5_metrics     Quantify and normalise  (tool: calculator)
                                     why: Raw counts mislead; normalise per KLOC and compute staleness.  | done when: issues_per_kloc, complex_function_pct, days_since_last_commit
[+  0.00s] [STEP   ] s1_metadata: Fetch repository metadata
[+  0.00s] [THINK  ] Metadata gives context (language mix, licence, activity) for the audit.
[+  0.00s] [TOOL   ] github_repo_info({"url": "https://github.com/psf/requests"})
[+  0.97s] [OBS    ] {"full_name": "psf/requests", "description": "A simple, yet elegant, HTTP library.", "stars": 54849, "forks": 10912, "open_issues": 259, "default_branch": "main", "license": "Apache-2.0", "pushed_at": "2026-11-02T16:55:12Z", "archived": false, "lan ...[cut]
[+  0.97s] [DONE   ] s1_metadata: psf/requests: 54849 stars, licence Apache-2.0, last push 2026-11-02T16:55:12Z
[+  0.97s] [STEP   ] s2_download: Download source snapshot
[+  0.97s] [THINK  ] Download the default-branch archive.
[+  0.97s] [TOOL   ] github_download({"url": "https://github.com/psf/requests"})
[+  0.97s] [INJECT ] fault 'timeout' injected into github_download
[+  0.97s] [RETRY  ] transient failure ([injected] request timed out after 20s); retry 1/2 in 1.0s
[+  3.48s] [OBS    ] {"repo_dir": "C:\\Users\\neels\\AppData\\Local\\Temp\\agent_sample_capture\\r1\\20261202-175344-review-https-github-com-psf-re\\workspace\\repos\\psf__requests\\requests-HEAD", "files_count": 130, "zip_bytes": 3369971, "commit_sha": "3c7baaa05ab4aa ...[cut]
[+  3.48s] [DONE   ] s2_download: extracted 130 files to C:\Users\neels\AppData\Local\Temp\agent_sample_capture\r1\20261202-175344-review-https-github-com-psf-re\workspace\repos\psf__requests\requests-HEAD
[+  3.48s] [STEP   ] s3_inventory: Inventory files
[+  3.48s] [THINK  ] Inventory the tree before analysing.
[+  3.48s] [TOOL   ] list_files({"path": "C:\\Users\\neels\\AppData\\Local\\Temp\\agent_sample_capture\\r1\\20261202-175344-review-https-github-com-psf-re\\workspace\\repos\\psf__requests\\requests-HEAD"})
[+  3.49s] [OBS    ] {"root": "C:\\Users\\neels\\AppData\\Local\\Temp\\agent_sample_capture\\r1\\20261202-175344-review-https-github-com-psf-re\\workspace\\repos\\psf__requests\\requests-HEAD", "total_files": 130, "by_extension": {".py": 37, "(none)": 20, ".rst": 16, " ...[cut]
[+  3.49s] [DONE   ] s3_inventory: 130 files inventoried
[+  3.49s] [STEP   ] s4_analysis: Static code-quality analysis
[+  3.49s] [THINK  ] Run the AST-based analyzer over the snapshot.
[+  3.49s] [TOOL   ] analyze_code({"path": "C:\\Users\\neels\\AppData\\Local\\Temp\\agent_sample_capture\\r1\\20261202-175344-review-https-github-com-psf-re\\workspace\\repos\\psf__requests\\requests-HEAD"})
[+  4.54s] [OBS    ] {"root": "C:\\Users\\neels\\AppData\\Local\\Temp\\agent_sample_capture\\r1\\20261202-175344-review-https-github-com-psf-re\\workspace\\repos\\psf__requests\\requests-HEAD", "files_analyzed": 37, "python_files": 37, "loc": 9841, "functions_total": 7 ...[cut]
[+  4.54s] [DONE   ] s4_analysis: 101 flagged items over 9841 LOC in 37 files
[+  4.54s] [STEP   ] s5_metrics: Quantify and normalise
[+  4.54s] [THINK  ] Compute issues_per_kloc.
[+  4.54s] [TOOL   ] calculator({"expression": "round(101/(9841/1000), 2)", "label": "issues_per_kloc"})
[+  4.54s] [OBS    ] {"label": "issues_per_kloc", "expression": "round(101/(9841/1000), 2)", "value": 10.26}
[+  4.54s] [THINK  ] Compute complex_function_pct.
[+  4.54s] [TOOL   ] calculator({"expression": "round(100*14/711, 1)", "label": "complex_function_pct"})
[+  4.54s] [OBS    ] {"label": "complex_function_pct", "expression": "round(100*14/711, 1)", "value": 2.0}
[+  4.54s] [THINK  ] Compute days_since_last_commit.
[+  4.54s] [TOOL   ] calculator({"expression": "days_since('2026-11-02T16:55:12Z')", "label": "days_since_last_commit"})
[+  4.55s] [OBS    ] {"label": "days_since_last_commit", "expression": "days_since('2026-11-02T16:55:12Z')", "value": 29.8}
[+  4.55s] [DONE   ] s5_metrics: issues_per_kloc=10.26; complex_function_pct=2.0; days_since_last_commit=29.8
[+  4.55s] [INFO   ] all steps processed; synthesising final report
[+  4.55s] [REPORT ] status=success | steps 5/5 done | 7 tool calls, 1 retries, 0 failed calls
```

### Generated Report (`report.md`)
````markdown
# Agent report

**Goal:** Review https://github.com/psf/requests for code quality issues and suggest fixes

**Status:** `success` &nbsp;|&nbsp; **Brain:** offline-rule-based (simulated LLM) &nbsp;|&nbsp; **Confidence:** medium

## Executive summary

Analysed 37 source files (9,841 LOC) of psf/requests: 101 flagged items (10.26 per KLOC), of which 0 high-severity. Latest commit is 29.8 days old.

## Key metrics

| metric | value |
|---|---|
| issues_per_kloc | 10.26 |
| complex_function_pct | 2.0 |
| days_since_last_commit | 29.8 |

## Findings

| # | severity | finding | evidence | recommendation |
|---|---|---|---|---|
| 1 | medium | Functions with high cyclomatic complexity (>10) | 14 occurrence(s); e.g. src\requests\adapters.py:307 - cert_verify() cyclomatic complexity 14; worst: build_digest_header() in src\requests\auth.py (complexity 23) | Split the worst offenders into smaller helpers and add tests first. |
| 2 | medium | Very long functions (>60 lines) | 12 occurrence(s); e.g. src\requests\adapters.py:634 - send() is 115 lines | Extract cohesive blocks into named helpers. |
| 3 | medium | Very large source files (>1000 lines) | 4 occurrence(s); e.g. src\requests\models.py:1 - 1184 lines in one file | Split by responsibility into modules. |
| 4 | low | Public functions without docstrings | 47 occurrence(s); e.g. src\requests\__init__.py:60 - public function check_compatibility() has no docstring | Document public API first; enforce with a linter (pydocstyle/ruff D rules). |
| 5 | low | Open TODO/FIXME/HACK markers | 12 occurrence(s); e.g. src\requests\_types.py:60 - Buffer,  # TODO: move to collections.abc when Python >= 3.12 | Triage into tracked issues or remove stale ones. |
| 6 | low | Lines longer than 120 characters | 12 occurrence(s); e.g. src\requests\api.py:29 - 139 chars | Adopt a formatter (black/ruff format) to normalise. |

## Prioritised recommendations

1. Functions with high cyclomatic complexity (>10): Split the worst offenders into smaller helpers and add tests first.
2. Very long functions (>60 lines): Extract cohesive blocks into named helpers.
3. Very large source files (>1000 lines): Split by responsibility into modules.

## What the agent did and why

Assumptions: Default branch snapshot is representative; Heuristic checks approximate, not replace, human review; Only the first 600 source files are analysed

### s1_metadata - Fetch repository metadata  [OK]
*Why:* Language mix, licence and activity frame how to read the audit.  
*Done when:* Metadata object with full_name and pushed_at  
*Outcome:* psf/requests: 54849 stars, licence Apache-2.0, last push 2026-11-02T16:55:12Z
- `github_repo_info` -> ok

### s2_download - Download source snapshot  [OK]
*Why:* Static analysis needs the code locally; the archive endpoint avoids REST quota.  
*Done when:* repo_dir exists with >0 files  
*Outcome:* extracted 130 files to C:\Users\neels\AppData\Local\Temp\agent_sample_capture\r1\20261202-175344-review-https-github-com-psf-re\workspace\repos\psf__requests\requests-HEAD
- `github_download` -> ok (after 1 retry)

### s3_inventory - Inventory files  [OK]
*Why:* Know what languages/sizes are present before analysing.  
*Done when:* Extension histogram and largest files  
*Outcome:* 130 files inventoried
- `list_files` -> ok

### s4_analysis - Static code-quality analysis  [OK]
*Why:* Core of the audit: risky constructs, complexity, size, hygiene.  
*Done when:* files_analyzed > 0 with issue counts by category  
*Outcome:* 101 flagged items over 9841 LOC in 37 files
- `analyze_code` -> ok

### s5_metrics - Quantify and normalise  [OK]
*Why:* Raw counts mislead; normalise per KLOC and compute staleness.  
*Done when:* issues_per_kloc, complex_function_pct, days_since_last_commit  
*Outcome:* issues_per_kloc=10.26; complex_function_pct=2.0; days_since_last_commit=29.8
- `calculator` -> ok
- `calculator` -> ok
- `calculator` -> ok

## Limitations

- Heuristic static analysis only; findings need human triage. Tests were not executed.

## Run metrics

```
steps_total: 5
steps_done: 5
steps_failed: 0
tool_calls: 7
retries: 1
failed_calls: 0
tools_used: {'github_repo_info': 1, 'github_download': 1, 'list_files': 1, 'analyze_code': 1, 'calculator': 3}
wall_time_s: 4.54
```
````

---

## Run 2: Validation Failure + Tool-Switch Fallback (`jazzband/tablib`)

**Command:**
```bash
python -m agent.cli "Audit https://github.com/jazzband/tablib and tell me the main code quality risks" --inject-fault analyze_code:garbage:*
```
**Exit code:** `0`

### Execution Transcript
```text
[+  0.01s] [GOAL   ] Audit https://github.com/jazzband/tablib and tell me the main code quality risks
[+  0.01s] [INFO   ] brain: offline-rule-based (simulated LLM) | tools: analyze_code, calculator, fetch_url, github_download, github_repo_info, list_files, python_exec, read_file, web_search, write_file
[+  0.01s] [PLAN   ] plan v1 - 5 step(s)
                      assumption: Default branch snapshot is representative
                      assumption: Heuristic checks approximate, not replace, human review
                      assumption: Only the first 600 source files are analysed
                      s1_metadata    Fetch repository metadata  (tool: github_repo_info)
                                     why: Language mix, licence and activity frame how to read the audit.  | done when: Metadata object with full_name and pushed_at
                      s2_download    Download source snapshot  (tool: github_download)
                                     why: Static analysis needs the code locally; the archive endpoint avoids REST quota.  | done when: repo_dir exists with >0 files
                      s3_inventory   Inventory files  (tool: list_files)
                                     why: Know what languages/sizes are present before analysing.  | done when: Extension histogram and largest files
                      s4_analysis    Static code-quality analysis  (tool: analyze_code)
                                     why: Core of the audit: risky constructs, complexity, size, hygiene.  | done when: files_analyzed > 0 with issue counts by category
                      s5_metrics     Quantify and normalise  (tool: calculator)
                                     why: Raw counts mislead; normalise per KLOC and compute staleness.  | done when: issues_per_kloc, complex_function_pct, days_since_last_commit
[+  0.01s] [STEP   ] s1_metadata: Fetch repository metadata
[+  0.01s] [THINK  ] Metadata gives context (language mix, licence, activity) for the audit.
[+  0.01s] [TOOL   ] github_repo_info({"url": "https://github.com/jazzband/tablib"})
[+  1.18s] [OBS    ] {"full_name": "jazzband/tablib", "description": "Python Module for Tabular Datasets in XLS, CSV, JSON, YAML, &c.", "stars": 4758, "forks": 659, "open_issues": 95, "default_branch": "master", "license": "MIT", "pushed_at": "2026-11-11T04:19:57Z", "a ...[cut]
[+  1.18s] [DONE   ] s1_metadata: jazzband/tablib: 4758 stars, licence MIT, last push 2026-11-11T04:19:57Z
[+  1.18s] [STEP   ] s2_download: Download source snapshot
[+  1.18s] [THINK  ] Download the default-branch archive.
[+  1.18s] [TOOL   ] github_download({"url": "https://github.com/jazzband/tablib"})
[+  1.82s] [OBS    ] {"repo_dir": "C:\\Users\\neels\\AppData\\Local\\Temp\\agent_sample_capture\\r2\\20261202-175349-audit-https-github-com-jazzban\\workspace\\repos\\jazzband__tablib\\tablib-HEAD", "files_count": 78, "zip_bytes": 149740, "commit_sha": "b6a75dcbe01cc42 ...[cut]
[+  1.82s] [DONE   ] s2_download: extracted 78 files to C:\Users\neels\AppData\Local\Temp\agent_sample_capture\r2\20261202-175349-audit-https-github-com-jazzban\workspace\repos\jazzband__tablib\tablib-HEAD
[+  1.82s] [STEP   ] s3_inventory: Inventory files
[+  1.82s] [THINK  ] Inventory the tree before analysing.
[+  1.82s] [TOOL   ] list_files({"path": "C:\\Users\\neels\\AppData\\Local\\Temp\\agent_sample_capture\\r2\\20261202-175349-audit-https-github-com-jazzban\\workspace\\repos\\jazzband__tablib\\tablib-HEAD"})
[+  1.83s] [OBS    ] {"root": "C:\\Users\\neels\\AppData\\Local\\Temp\\agent_sample_capture\\r2\\20261202-175349-audit-https-github-com-jazzban\\workspace\\repos\\jazzband__tablib\\tablib-HEAD", "total_files": 78, "by_extension": {".py": 34, ".yml": 7, ".rst": 7, "(non ...[cut]
[+  1.83s] [DONE   ] s3_inventory: 78 files inventoried
[+  1.83s] [STEP   ] s4_analysis: Static code-quality analysis
[+  1.83s] [THINK  ] Run the AST-based analyzer over the snapshot.
[+  1.83s] [TOOL   ] analyze_code({"path": "C:\\Users\\neels\\AppData\\Local\\Temp\\agent_sample_capture\\r2\\20261202-175349-audit-https-github-com-jazzban\\workspace\\repos\\jazzband__tablib\\tablib-HEAD"})
[+  1.83s] [INJECT ] fault 'garbage' injected into analyze_code
[+  1.83s] [FAIL   ] analyze_code: unexpected result: result is missing expected keys ['files_analyzed', 'loc', 'issues_total', 'by_category']  [kind=validation]
[+  1.83s] [THINK  ] Unexpected output (unexpected result: result is missing expected keys ['files_analyzed', 'loc', 'issues_total', 'by_category']); retry once before switching tools.
[+  1.83s] [TOOL   ] analyze_code({"path": "C:\\Users\\neels\\AppData\\Local\\Temp\\agent_sample_capture\\r2\\20261202-175349-audit-https-github-com-jazzban\\workspace\\repos\\jazzband__tablib\\tablib-HEAD"})
[+  1.83s] [INJECT ] fault 'garbage' injected into analyze_code
[+  1.83s] [FAIL   ] analyze_code: unexpected result: result is missing expected keys ['files_analyzed', 'loc', 'issues_total', 'by_category']  [kind=validation]
[+  1.83s] [THINK  ] analyze_code failed twice (unexpected result: result is missing expected keys ['files_analyzed', 'loc', 'issues_total', 'by_category']); degrade to a regex-based script via python_exec so the audit still yields numbers.
[+  1.83s] [TOOL   ] python_exec({"code": "ROOT = 'C:\\\\Users\\\\neels\\\\AppData\\\\Local\\\\Temp\\\\agent_sample_capture\\\\r2\\\\20261202-175349-audit-https-github-com-jazzban\\\\workspace\\\\repos\\\\jazzband__tablib ...[cut])
[+  2.15s] [OBS    ] {"stdout": "{\"files_analyzed\": 34, \"python_files\": 34, \"loc\": 5643, \"functions_total\": 0, \"functions_complex\": 0, \"issues_total\": 22, \"by_category\": {\"todo_marker\": 22}, \"by_severity\": {\"low\": 22}, \"top_complex_functions\": [], ...[cut]
[+  2.15s] [RECOVER] s4_analysis recovered: 'python_exec' succeeded after earlier failure (unexpected result: result is missing expected keys ['files_analyzed', 'loc', 'issues_total)
[+  2.16s] [DONE   ] s4_analysis: 22 flagged items over 5643 LOC in 34 files (regex fallback)
[+  2.16s] [STEP   ] s5_metrics: Quantify and normalise
[+  2.16s] [THINK  ] Compute issues_per_kloc.
[+  2.16s] [TOOL   ] calculator({"expression": "round(22/(5643/1000), 2)", "label": "issues_per_kloc"})
[+  2.16s] [OBS    ] {"label": "issues_per_kloc", "expression": "round(22/(5643/1000), 2)", "value": 3.9}
[+  2.16s] [THINK  ] Compute days_since_last_commit.
[+  2.16s] [TOOL   ] calculator({"expression": "days_since('2026-11-11T04:19:57Z')", "label": "days_since_last_commit"})
[+  2.16s] [OBS    ] {"label": "days_since_last_commit", "expression": "days_since('2026-11-11T04:19:57Z')", "value": 21.3}
[+  2.16s] [DONE   ] s5_metrics: issues_per_kloc=3.9; days_since_last_commit=21.3
[+  2.16s] [INFO   ] all steps processed; synthesising final report
[+  2.16s] [REPORT ] status=success | steps 5/5 done | 8 tool calls, 0 retries, 2 failed calls
```

### Generated Report (`report.md`)
````markdown
# Agent report

**Goal:** Audit https://github.com/jazzband/tablib and tell me the main code quality risks

**Status:** `success` &nbsp;|&nbsp; **Brain:** offline-rule-based (simulated LLM) &nbsp;|&nbsp; **Confidence:** low

## Executive summary

Analysed 34 source files (5,643 LOC) of jazzband/tablib: 22 flagged items (3.9 per KLOC), of which 0 high-severity. Latest commit is 21.3 days old.

## Key metrics

| metric | value |
|---|---|
| issues_per_kloc | 3.9 |
| days_since_last_commit | 21.3 |

## Findings

| # | severity | finding | evidence | recommendation |
|---|---|---|---|---|
| 1 | low | Open TODO/FIXME/HACK markers | 22 occurrence(s) | Triage into tracked issues or remove stale ones. |

## Prioritised recommendations

1. No high/medium findings; adopt a formatter + linter to keep it that way.

## What the agent did and why

Assumptions: Default branch snapshot is representative; Heuristic checks approximate, not replace, human review; Only the first 600 source files are analysed

### s1_metadata - Fetch repository metadata  [OK]
*Why:* Language mix, licence and activity frame how to read the audit.  
*Done when:* Metadata object with full_name and pushed_at  
*Outcome:* jazzband/tablib: 4758 stars, licence MIT, last push 2026-11-11T04:19:57Z
- `github_repo_info` -> ok

### s2_download - Download source snapshot  [OK]
*Why:* Static analysis needs the code locally; the archive endpoint avoids REST quota.  
*Done when:* repo_dir exists with >0 files  
*Outcome:* extracted 78 files to C:\Users\neels\AppData\Local\Temp\agent_sample_capture\r2\20261202-175349-audit-https-github-com-jazzban\workspace\repos\jazzband__tablib\tablib-HEAD
- `github_download` -> ok

### s3_inventory - Inventory files  [OK]
*Why:* Know what languages/sizes are present before analysing.  
*Done when:* Extension histogram and largest files  
*Outcome:* 78 files inventoried
- `list_files` -> ok

### s4_analysis - Static code-quality analysis  [OK]
*Why:* Core of the audit: risky constructs, complexity, size, hygiene.  
*Done when:* files_analyzed > 0 with issue counts by category  
*Outcome:* 22 flagged items over 5643 LOC in 34 files (regex fallback)
- `analyze_code` -> ERROR (validation): unexpected result: result is missing expected keys ['files_analyzed', 'loc', 'issues_total', 'by_category']
- `analyze_code` -> ERROR (validation): unexpected result: result is missing expected keys ['files_analyzed', 'loc', 'issues_total', 'by_category']
- `python_exec` -> ok

### s5_metrics - Quantify and normalise  [OK]
*Why:* Raw counts mislead; normalise per KLOC and compute staleness.  
*Done when:* issues_per_kloc, complex_function_pct, days_since_last_commit  
*Outcome:* issues_per_kloc=3.9; days_since_last_commit=21.3
- `calculator` -> ok
- `calculator` -> ok

## Failures and recoveries

- FAIL `analyze_code` in s4_analysis: unexpected result: result is missing expected keys ['files_analyzed', 'loc', 'issues_total', 'by_category']
- FAIL `analyze_code` in s4_analysis: unexpected result: result is missing expected keys ['files_analyzed', 'loc', 'issues_total', 'by_category']
- RECOVERED: s4_analysis recovered: 'python_exec' succeeded after earlier failure (unexpected result: result is missing expected keys ['files_analyzed', 'loc', 'issues_total)

## Limitations

- Analysis used a regex-based fallback script: no AST checks (complexity, mutable defaults, docstrings, long functions).
- Heuristic static analysis only; findings need human triage. Tests were not executed.

## Run metrics

```
steps_total: 5
steps_done: 5
steps_failed: 0
tool_calls: 8
retries: 0
failed_calls: 2
tools_used: {'github_repo_info': 1, 'github_download': 1, 'list_files': 1, 'analyze_code': 2, 'python_exec': 1, 'calculator': 2}
wall_time_s: 2.15
```
````

---

## Run 3: Nonexistent Repository Fatal Error & Clean Abort (`404`)

**Command:**
```bash
python -m agent.cli "Review https://github.com/definitely-not-a-user-xyz/no-such-repo-404 for code quality"
```
**Exit code:** `1`

### Execution Transcript
```text
[+  0.01s] [GOAL   ] Review https://github.com/definitely-not-a-user-xyz/no-such-repo-404 for code quality
[+  0.01s] [INFO   ] brain: offline-rule-based (simulated LLM) | tools: analyze_code, calculator, fetch_url, github_download, github_repo_info, list_files, python_exec, read_file, web_search, write_file
[+  0.01s] [PLAN   ] plan v1 - 5 step(s)
                      assumption: Default branch snapshot is representative
                      assumption: Heuristic checks approximate, not replace, human review
                      assumption: Only the first 600 source files are analysed
                      s1_metadata    Fetch repository metadata  (tool: github_repo_info)
                                     why: Language mix, licence and activity frame how to read the audit.  | done when: Metadata object with full_name and pushed_at
                      s2_download    Download source snapshot  (tool: github_download)
                                     why: Static analysis needs the code locally; the archive endpoint avoids REST quota.  | done when: repo_dir exists with >0 files
                      s3_inventory   Inventory files  (tool: list_files)
                                     why: Know what languages/sizes are present before analysing.  | done when: Extension histogram and largest files
                      s4_analysis    Static code-quality analysis  (tool: analyze_code)
                                     why: Core of the audit: risky constructs, complexity, size, hygiene.  | done when: files_analyzed > 0 with issue counts by category
                      s5_metrics     Quantify and normalise  (tool: calculator)
                                     why: Raw counts mislead; normalise per KLOC and compute staleness.  | done when: issues_per_kloc, complex_function_pct, days_since_last_commit
[+  0.01s] [STEP   ] s1_metadata: Fetch repository metadata
[+  0.01s] [THINK  ] Metadata gives context (language mix, licence, activity) for the audit.
[+  0.01s] [TOOL   ] github_repo_info({"url": "https://github.com/definitely-not-a-user-xyz/no-such-repo-404"})
[+  0.51s] [FAIL   ] github_repo_info: HTTP 404 not found: https://api.github.com/repos/definitely-not-a-user-xyz/no-such-repo-404  [kind=not_found]
[+  0.51s] [FAIL   ] s1_metadata: gave up - metadata unavailable (HTTP 404 not found: https://api.github.com/repos/definitely-not-a-user-xyz/no-such-repo-404); it is optional for a code audit, so continue and take commit recency from the archive instead
[+  0.51s] [REPLAN ] 'Fetch repository metadata' is non-essential and later steps do not depend on it; continue in degraded mode.
[+  0.51s] [STEP   ] s2_download: Download source snapshot
[+  0.51s] [THINK  ] Download the default-branch archive.
[+  0.51s] [TOOL   ] github_download({"url": "https://github.com/definitely-not-a-user-xyz/no-such-repo-404"})
[+  0.85s] [FAIL   ] github_download: HTTP 404 not found: https://codeload.github.com/definitely-not-a-user-xyz/no-such-repo-404/zip/HEAD  [kind=not_found]
[+  0.85s] [FAIL   ] s2_download: gave up - cannot obtain source: HTTP 404 not found: https://codeload.github.com/definitely-not-a-user-xyz/no-such-repo-404/zip/HEAD
[+  0.85s] [REPLAN ] 'Download source snapshot' is essential - without it no meaningful audit is possible; stop and report honestly.
[+  0.85s] [INFO   ] all steps processed; synthesising final report
[+  0.85s] [REPORT ] status=failed | steps 0/5 done | 2 tool calls, 0 retries, 2 failed calls
```

### Generated Report (`report.md`)
````markdown
# Agent report

**Goal:** Review https://github.com/definitely-not-a-user-xyz/no-such-repo-404 for code quality

**Status:** `failed` &nbsp;|&nbsp; **Brain:** offline-rule-based (simulated LLM) &nbsp;|&nbsp; **Confidence:** low

## Executive summary

No code analysis could be performed, so no quality conclusions are drawn.

## Prioritised recommendations

1. Fix the failure(s) listed under limitations and re-run.

## What the agent did and why

Assumptions: Default branch snapshot is representative; Heuristic checks approximate, not replace, human review; Only the first 600 source files are analysed

### s1_metadata - Fetch repository metadata  [FAILED]
*Why:* Language mix, licence and activity frame how to read the audit.  
*Done when:* Metadata object with full_name and pushed_at  
*Outcome:* metadata unavailable (HTTP 404 not found: https://api.github.com/repos/definitely-not-a-user-xyz/no-such-repo-404); it is optional for a code audit, so continue and take commit recency from the archive instead
- `github_repo_info` -> ERROR (not_found): HTTP 404 not found: https://api.github.com/repos/definitely-not-a-user-xyz/no-such-repo-404

### s2_download - Download source snapshot  [FAILED]
*Why:* Static analysis needs the code locally; the archive endpoint avoids REST quota.  
*Done when:* repo_dir exists with >0 files  
*Outcome:* cannot obtain source: HTTP 404 not found: https://codeload.github.com/definitely-not-a-user-xyz/no-such-repo-404/zip/HEAD
- `github_download` -> ERROR (not_found): HTTP 404 not found: https://codeload.github.com/definitely-not-a-user-xyz/no-such-repo-404/zip/HEAD

### s3_inventory - Inventory files  [SKIPPED]
*Why:* Know what languages/sizes are present before analysing.  
*Done when:* Extension histogram and largest files  
*Outcome:* skipped after abort decision

### s4_analysis - Static code-quality analysis  [SKIPPED]
*Why:* Core of the audit: risky constructs, complexity, size, hygiene.  
*Done when:* files_analyzed > 0 with issue counts by category  
*Outcome:* skipped after abort decision

### s5_metrics - Quantify and normalise  [SKIPPED]
*Why:* Raw counts mislead; normalise per KLOC and compute staleness.  
*Done when:* issues_per_kloc, complex_function_pct, days_since_last_commit  
*Outcome:* skipped after abort decision

## Failures and recoveries

- FAIL `github_repo_info` in s1_metadata: HTTP 404 not found: https://api.github.com/repos/definitely-not-a-user-xyz/no-such-repo-404
- FAIL `github_download` in s2_download: HTTP 404 not found: https://codeload.github.com/definitely-not-a-user-xyz/no-such-repo-404/zip/HEAD

## Limitations

- Fetch repository metadata: failed - metadata unavailable (HTTP 404 not found: https://api.github.com/repos/definitely-not-a-user-xyz/no-such-repo-404); it is optional for a code audit, so continue and take commit recency from the archive instead
- Download source snapshot: failed - cannot obtain source: HTTP 404 not found: https://codeload.github.com/definitely-not-a-user-xyz/no-such-repo-404/zip/HEAD
- Inventory files: skipped - skipped after abort decision
- Static code-quality analysis: skipped - skipped after abort decision
- Quantify and normalise: skipped - skipped after abort decision

## Run metrics

```
steps_total: 5
steps_done: 0
steps_failed: 2
tool_calls: 2
retries: 0
failed_calls: 2
tools_used: {'github_repo_info': 1, 'github_download': 1}
wall_time_s: 0.84
```
````

---

## Run 4: Ambiguous Goal Detection (`needs_clarification`)

**Command:**
```bash
python -m agent.cli "Review my repo for code quality issues"
```
**Exit code:** `3`

### Execution Transcript
```text
[+  0.01s] [GOAL   ] Review my repo for code quality issues
[+  0.01s] [INFO   ] brain: offline-rule-based (simulated LLM) | tools: analyze_code, calculator, fetch_url, github_download, github_repo_info, list_files, python_exec, read_file, web_search, write_file
[+  0.01s] [PLAN   ] plan v1 - 0 step(s)
[+  0.01s] [CLARIFY] cannot start - ambiguous goal: Which repository should I review? The goal contains no GitHub URL (offline mode only understands 'review/audit this GitHub repo' goals; configure an LLM key for open-ended goals).
[+  0.01s] [REPORT ] status=needs_clarification | steps 0/0 done | 0 tool calls, 0 retries, 0 failed calls
```

### Generated Report (`report.md`)
````markdown
# Agent report

**Goal:** Review my repo for code quality issues

**Status:** `needs_clarification` &nbsp;|&nbsp; **Brain:** offline-rule-based (simulated LLM) &nbsp;|&nbsp; **Confidence:** n/a

## Executive summary

Execution was not started because the goal is ambiguous.

## Prioritised recommendations

1. Which repository should I review? The goal contains no GitHub URL (offline mode only understands 'review/audit this GitHub repo' goals; configure an LLM key for open-ended goals).

## What the agent did and why

## Limitations

- No tools were run.

## Run metrics

```
steps_total: 0
steps_done: 0
steps_failed: 0
tool_calls: 0
retries: 0
failed_calls: 0
tools_used: {}
wall_time_s: 0.0
```
````

