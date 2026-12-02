"""Safe arithmetic evaluator (AST whitelist; no eval())."""
from __future__ import annotations

import ast
import math
import operator as op
from datetime import datetime, timezone

from ..models import ToolError
from .base import Tool

_BIN = {ast.Add: op.add, ast.Sub: op.sub, ast.Mult: op.mul, ast.Div: op.truediv,
        ast.FloorDiv: op.floordiv, ast.Mod: op.mod, ast.Pow: op.pow}
_UN = {ast.USub: op.neg, ast.UAdd: op.pos}


def _days_since(iso: str) -> float:
    ts = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    return round((datetime.now(timezone.utc) - ts).total_seconds() / 86400, 1)


_FUNCS = {"round": round, "min": min, "max": max, "abs": abs, "sqrt": math.sqrt, "days_since": _days_since}


def _ev(n, in_call=False):
    if isinstance(n, ast.Expression):
        return _ev(n.body)
    if isinstance(n, ast.Constant):
        if isinstance(n.value, (int, float)) or (in_call and isinstance(n.value, str)):
            return n.value
        raise ToolError("only numbers (and string args to functions) are allowed", kind="bad_input")
    if isinstance(n, ast.BinOp) and type(n.op) in _BIN:
        a, b = _ev(n.left), _ev(n.right)
        if isinstance(n.op, ast.Pow) and abs(b) > 100:
            raise ToolError("exponent too large", kind="bad_input")
        return _BIN[type(n.op)](a, b)
    if isinstance(n, ast.UnaryOp) and type(n.op) in _UN:
        return _UN[type(n.op)](_ev(n.operand))
    if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in _FUNCS and not n.keywords:
        return _FUNCS[n.func.id](*[_ev(a, True) for a in n.args])
    raise ToolError(f"unsupported expression element: {type(n).__name__}", kind="bad_input")


class Calculator(Tool):
    name = "calculator"
    description = ("Evaluate an arithmetic expression. Supports + - * / // % **, parentheses, and round/min/max/abs/sqrt "
                   "plus days_since('ISO-8601 timestamp').")
    params = {"expression": "e.g. round(120/(34.5/1000), 2)", "label": "optional name for the metric"}
    required = ("value",)

    def run(self, expression: str, label: str = "") -> dict:
        try:
            value = _ev(ast.parse(str(expression).strip(), mode="eval"))
        except ZeroDivisionError:
            raise ToolError("division by zero", kind="math")
        except (SyntaxError, ValueError) as e:
            raise ToolError(f"cannot parse expression: {e}", kind="bad_input")
        return {"label": label, "expression": expression, "value": value}
