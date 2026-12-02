"""Static code-quality analyzer (Python via AST; other languages via lightweight text heuristics)."""
from __future__ import annotations

import ast
import os
import re
from collections import Counter

from ..models import ToolError
from .base import Tool

SKIP_DIRS = {".git", "node_modules", "venv", ".venv", "__pycache__", "build", "dist", ".tox", "vendor", ".mypy_cache"}
CODE_EXT = {".py", ".js", ".ts", ".tsx", ".jsx", ".java", ".go", ".rb", ".rs", ".c", ".cc", ".cpp", ".h",
            ".cs", ".php", ".kt", ".swift"}
SEVERITY = {"bare_except": "high", "swallowed_exception": "high", "eval_exec_use": "high",
            "mutable_default_arg": "medium", "high_complexity": "medium", "long_function": "medium",
            "very_large_file": "medium", "parse_error": "medium", "star_import": "low",
            "missing_docstring": "low", "todo_marker": "low", "long_line": "low"}
WEIGHT = {"high": 3, "medium": 2, "low": 1}
TODO = re.compile(r"\b(TODO|FIXME|HACK|XXX)\b")
COMPLEXITY_LIMIT, LONG_FUNC, LONG_LINE, BIG_FILE = 10, 60, 120, 1000


def _complexity(fn) -> int:
    c = 1
    for n in ast.walk(fn):
        if isinstance(n, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler, ast.IfExp, ast.comprehension)):
            c += 1
        elif isinstance(n, ast.BoolOp):
            c += len(n.values) - 1
    return c


class AnalyzeCode(Tool):
    name = "analyze_code"
    description = ("Static code-quality scan of a source tree: bare/swallowed exceptions, eval/exec, mutable default args, "
                   "cyclomatic complexity, long functions/lines/files, missing docstrings, TODO markers. "
                   "Returns counts by category/severity, worst files, most complex functions and sample issues.")
    params = {"path": "directory to scan (inside the workspace)", "max_files": "cap on files (default 600)"}
    required = ("files_analyzed", "loc", "issues_total", "by_category")

    def run(self, path: str, max_files: int = 600) -> dict:
        root = self.ctx.resolve(path)
        if not root.is_dir():
            raise ToolError(f"{path!r} is not a directory", kind="bad_input")
        issues, funcs, per_file, parse_errors = [], [], Counter(), []
        loc = nfiles = npy = ft = fc = 0

        def add(cat, rel, line, msg):
            issues.append({"file": rel, "line": line, "category": cat, "severity": SEVERITY[cat], "message": msg})
            per_file[rel] += WEIGHT[SEVERITY[cat]]

        for dp, dns, fns in os.walk(root):
            dns[:] = sorted(d for d in dns if d not in SKIP_DIRS)
            for fn in sorted(fns):
                if os.path.splitext(fn)[1].lower() not in CODE_EXT or nfiles >= int(max_files):
                    continue
                fp = os.path.join(dp, fn)
                rel = os.path.relpath(fp, root)
                try:
                    with open(fp, encoding="utf-8", errors="replace") as fh:
                        src = fh.read()
                except OSError:
                    continue
                nfiles += 1
                lines = src.splitlines()
                loc += sum(1 for l in lines if l.strip())
                is_test = "test" in rel.lower().replace("\\", "/").split("/")[-1] or "/tests/" in "/" + rel.replace("\\", "/")
                if len(lines) > BIG_FILE:
                    add("very_large_file", rel, 1, f"{len(lines)} lines in one file")
                for i, l in enumerate(lines, 1):
                    if TODO.search(l):
                        add("todo_marker", rel, i, l.strip()[:80])
                    if len(l) > LONG_LINE and not is_test:
                        add("long_line", rel, i, f"{len(l)} chars")
                if fn.endswith(".py"):
                    npy += 1
                    try:
                        tree = ast.parse(src)
                    except (SyntaxError, ValueError) as e:
                        parse_errors.append(rel)
                        add("parse_error", rel, getattr(e, "lineno", 1) or 1, f"cannot parse: {e}")
                        continue
                    for n in ast.walk(tree):
                        if isinstance(n, ast.ExceptHandler):
                            if n.type is None:
                                add("bare_except", rel, n.lineno, "bare 'except:' catches everything incl. KeyboardInterrupt")
                            elif (isinstance(n.type, ast.Name) and n.type.id in ("Exception", "BaseException")
                                  and len(n.body) == 1 and isinstance(n.body[0], ast.Pass)):
                                add("swallowed_exception", rel, n.lineno, f"'except {n.type.id}: pass' hides failures")
                        elif (isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("eval", "exec")
                              and not is_test):  # eval() in a test file is not a production risk
                            add("eval_exec_use", rel, n.lineno, f"call to {n.func.id}()")
                        elif isinstance(n, ast.ImportFrom) and any(a.name == "*" for a in n.names):
                            add("star_import", rel, n.lineno, f"from {n.module} import *")
                        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                            ft += 1
                            cx = _complexity(n)
                            length = (n.end_lineno or n.lineno) - n.lineno + 1
                            funcs.append({"file": rel, "name": n.name, "line": n.lineno, "complexity": cx, "length": length})
                            if cx > COMPLEXITY_LIMIT:
                                fc += 1
                                add("high_complexity", rel, n.lineno, f"{n.name}() cyclomatic complexity {cx}")
                            if length > LONG_FUNC and not is_test:
                                add("long_function", rel, n.lineno, f"{n.name}() is {length} lines")
                            for d in n.args.defaults + [k for k in n.args.kw_defaults if k is not None]:
                                if isinstance(d, (ast.List, ast.Dict, ast.Set)):
                                    add("mutable_default_arg", rel, n.lineno, f"{n.name}() has a mutable default argument")
                            if not is_test and not n.name.startswith("_") and ast.get_docstring(n) is None:
                                add("missing_docstring", rel, n.lineno, f"public function {n.name}() has no docstring")

        by_cat = Counter(i["category"] for i in issues)
        by_sev = Counter(i["severity"] for i in issues)
        rank = {"high": 0, "medium": 1, "low": 2}
        sample = sorted(issues, key=lambda i: (rank[i["severity"]], i["file"], i["line"]))
        # keep a diverse sample: at most 4 per category
        seen, diverse = Counter(), []
        for i in sample:
            if seen[i["category"]] < 4:
                diverse.append(i); seen[i["category"]] += 1
        return {"root": str(root), "files_analyzed": nfiles, "python_files": npy, "loc": loc,
                "functions_total": ft, "functions_complex": fc, "issues_total": len(issues),
                "by_category": dict(by_cat), "by_severity": dict(by_sev),
                "top_complex_functions": sorted(funcs, key=lambda f: -f["complexity"])[:5],
                "worst_files": [{"file": f, "weighted_score": s} for f, s in per_file.most_common(5)],
                "sample_issues": diverse[:24], "parse_errors": parse_errors[:5]}

    def validate(self, result):
        p = super().validate(result)
        if p:
            return p
        if result["files_analyzed"] == 0:
            return "no source files were analysed (wrong path or unsupported language?)"
        return None if isinstance(result["by_category"], dict) else "by_category is not an object"
