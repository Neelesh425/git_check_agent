# Agent report

**Goal:** Review https://github.com/psf/requests for code quality issues and suggest fixes

**Status:** `partial` &nbsp;|&nbsp; **Brain:** offline-rule-based (simulated LLM) &nbsp;|&nbsp; **Confidence:** medium

## Executive summary

Analysed 37 source files (9,841 LOC) of psf/requests: 101 flagged items (10.26 per KLOC), of which 0 high-severity. Latest commit is 37.0 days old.

## Key metrics

| metric | value |
|---|---|
| issues_per_kloc | 10.26 |
| complex_function_pct | 2.0 |
| days_since_last_commit | 37.0 |

## Findings

| # | severity | finding | evidence | recommendation |
|---|---|---|---|---|
| 1 | medium | Functions with high cyclomatic complexity (>10) | 14 occurrence(s); e.g. src/requests/adapters.py:307 - cert_verify() cyclomatic complexity 14; worst: build_digest_header() in src/requests/auth.py (complexity 23) | Split the worst offenders into smaller helpers and add tests first. |
| 2 | medium | Very long functions (>60 lines) | 12 occurrence(s); e.g. src/requests/adapters.py:634 - send() is 115 lines | Extract cohesive blocks into named helpers. |
| 3 | medium | Very large source files (>1000 lines) | 4 occurrence(s); e.g. src/requests/models.py:1 - 1184 lines in one file | Split by responsibility into modules. |
| 4 | low | Public functions without docstrings | 47 occurrence(s); e.g. src/requests/__init__.py:60 - public function check_compatibility() has no docstring | Document public API first; enforce with a linter (pydocstyle/ruff D rules). |
| 5 | low | Open TODO/FIXME/HACK markers | 12 occurrence(s); e.g. src/requests/_types.py:60 - Buffer,  # TODO: move to collections.abc when Python >= 3.12 | Triage into tracked issues or remove stale ones. |
| 6 | low | Lines longer than 120 characters | 12 occurrence(s); e.g. src/requests/api.py:29 - 139 chars | Adopt a formatter (black/ruff format) to normalise. |

## Prioritised recommendations

1. Functions with high cyclomatic complexity (>10): Split the worst offenders into smaller helpers and add tests first.
2. Very long functions (>60 lines): Extract cohesive blocks into named helpers.
3. Very large source files (>1000 lines): Split by responsibility into modules.

## What the agent did and why

Assumptions: Default branch snapshot is representative; Heuristic checks approximate, not replace, human review; Only the first 600 source files are analysed

### s1_metadata - Fetch repository metadata  [FAILED]
*Why:* Language mix, licence and activity frame how to read the audit.  
*Done when:* Metadata object with full_name and pushed_at  
*Outcome:* metadata unavailable (HTTP 403: rate limit exhausted (resets at epoch 1796209860); set GITHUB_TOKEN for a higher quota); it is optional for a code audit, so continue and take commit recency from the archive instead
- `github_repo_info` -> ERROR (rate_limited): HTTP 403: rate limit exhausted (resets at epoch 1796209860); set GITHUB_TOKEN for a higher quota

### s2_download - Download source snapshot  [OK]
*Why:* Static analysis needs the code locally; the archive endpoint avoids REST quota.  
*Done when:* repo_dir exists with >0 files  
*Outcome:* extracted 130 files to <workspace>/repos/psf__requests/requests-HEAD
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
*Outcome:* issues_per_kloc=10.26; complex_function_pct=2.0; days_since_last_commit=37.0
- `calculator` -> ok
- `calculator` -> ok
- `calculator` -> ok

## Failures and recoveries

- FAIL `github_repo_info` in s1_metadata: HTTP 403: rate limit exhausted (resets at epoch 1796209860); set GITHUB_TOKEN for a higher quota

## Limitations

- Fetch repository metadata: failed - metadata unavailable (HTTP 403: rate limit exhausted (resets at epoch 1796209860); set GITHUB_TOKEN for a higher quota); it is optional for a code audit, so continue and take commit recency from the archive instead
- Heuristic static analysis only; findings need human triage. Tests were not executed.

## Run metrics

```
steps_total: 5
steps_done: 4
steps_failed: 1
tool_calls: 7
retries: 1
failed_calls: 1
tools_used: {'github_repo_info': 1, 'github_download': 1, 'list_files': 1, 'analyze_code': 1, 'calculator': 3}
wall_time_s: 1.7
```
