# Agent report

**Goal:** Audit https://github.com/jazzband/tablib and tell me the main code quality risks

**Status:** `partial` &nbsp;|&nbsp; **Brain:** offline-rule-based (simulated LLM) &nbsp;|&nbsp; **Confidence:** low

## Executive summary

Analysed 34 source files (5,643 LOC) of jazzband/tablib: 22 flagged items (3.9 per KLOC), of which 0 high-severity. Latest commit is 30.2 days old.

## Key metrics

| metric | value |
|---|---|
| issues_per_kloc | 3.9 |
| days_since_last_commit | 30.2 |

## Findings

| # | severity | finding | evidence | recommendation |
|---|---|---|---|---|
| 1 | low | Open TODO/FIXME/HACK markers | 22 occurrence(s) | Triage into tracked issues or remove stale ones. |

## Prioritised recommendations

1. No high/medium findings; adopt a formatter + linter to keep it that way.

## What the agent did and why

Assumptions: Default branch snapshot is representative; Heuristic checks approximate, not replace, human review; Only the first 600 source files are analysed

### s1_metadata - Fetch repository metadata  [FAILED]
*Why:* Language mix, licence and activity frame how to read the audit.  
*Done when:* Metadata object with full_name and pushed_at  
*Outcome:* metadata unavailable (HTTP 403: rate limit exhausted (resets at epoch 1796211029); set GITHUB_TOKEN for a higher quota); it is optional for a code audit, so continue and take commit recency from the archive instead
- `github_repo_info` -> ERROR (rate_limited): HTTP 403: rate limit exhausted (resets at epoch 1796211029); set GITHUB_TOKEN for a higher quota

### s2_download - Download source snapshot  [OK]
*Why:* Static analysis needs the code locally; the archive endpoint avoids REST quota.  
*Done when:* repo_dir exists with >0 files  
*Outcome:* extracted 78 files to <workspace>/repos/jazzband__tablib/tablib-HEAD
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
*Outcome:* issues_per_kloc=3.9; days_since_last_commit=30.2
- `calculator` -> ok
- `calculator` -> ok

## Failures and recoveries

- FAIL `github_repo_info` in s1_metadata: HTTP 403: rate limit exhausted (resets at epoch 1796211029); set GITHUB_TOKEN for a higher quota
- FAIL `analyze_code` in s4_analysis: unexpected result: result is missing expected keys ['files_analyzed', 'loc', 'issues_total', 'by_category']
- FAIL `analyze_code` in s4_analysis: unexpected result: result is missing expected keys ['files_analyzed', 'loc', 'issues_total', 'by_category']
- RECOVERED: s4_analysis recovered: 'python_exec' succeeded after earlier failure (unexpected result: result is missing expected keys ['files_analyzed', 'loc', 'issues_total)

## Limitations

- Fetch repository metadata: failed - metadata unavailable (HTTP 403: rate limit exhausted (resets at epoch 1796211029); set GITHUB_TOKEN for a higher quota); it is optional for a code audit, so continue and take commit recency from the archive instead
- Analysis used a regex-based fallback script: no AST checks (complexity, mutable defaults, docstrings, long functions).
- Heuristic static analysis only; findings need human triage. Tests were not executed.

## Run metrics

```
steps_total: 5
steps_done: 4
steps_failed: 1
tool_calls: 8
retries: 0
failed_calls: 3
tools_used: {'github_repo_info': 1, 'github_download': 1, 'list_files': 1, 'analyze_code': 2, 'python_exec': 1, 'calculator': 2}
wall_time_s: 0.34
```
