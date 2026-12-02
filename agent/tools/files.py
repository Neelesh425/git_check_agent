"""Workspace file tools (all paths confined to the agent workspace)."""
from __future__ import annotations

import os
from collections import Counter

from ..models import ToolError
from .base import Tool

SKIP = {".git", "node_modules", "__pycache__", ".venv", "venv"}


class ListFiles(Tool):
    name = "list_files"
    description = "Inventory a directory tree: file counts by extension, largest files, and a sample of paths."
    params = {"path": "directory inside the workspace"}
    required = ("total_files", "by_extension")

    def run(self, path: str) -> dict:
        root = self.ctx.resolve(path)
        if not root.is_dir():
            raise ToolError(f"{path!r} is not a directory", kind="bad_input")
        ext, sizes, paths = Counter(), [], []
        for dp, dns, fns in os.walk(root):
            dns[:] = [d for d in dns if d not in SKIP]
            for fn in fns:
                fp = os.path.join(dp, fn)
                rel = os.path.relpath(fp, root)
                ext[os.path.splitext(fn)[1].lower() or "(none)"] += 1
                sizes.append((os.path.getsize(fp), rel))
                paths.append(rel)
        sizes.sort(reverse=True)
        return {"root": str(root), "total_files": len(paths), "by_extension": dict(ext.most_common(12)),
                "largest": [{"path": p, "bytes": s} for s, p in sizes[:5]], "sample": sorted(paths)[:15]}


class ReadFile(Tool):
    name = "read_file"
    description = "Read a text file (or a line range) from the workspace."
    params = {"path": "file path", "start": "first line (1-based, default 1)", "end": "last line (default start+199)"}
    required = ("text",)

    def run(self, path: str, start: int = 1, end: int | None = None) -> dict:
        p = self.ctx.resolve(path)
        if not p.is_file():
            raise ToolError(f"{path!r} is not a file", kind="not_found")
        start = max(1, int(start))
        end = int(end) if end else start + 199
        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        return {"path": str(p), "total_lines": len(lines), "start": start,
                "text": "\n".join(lines[start - 1:end])[:8000]}


class WriteFile(Tool):
    name = "write_file"
    description = "Write a text artefact (e.g. notes, report) into the workspace 'outputs' folder."
    params = {"filename": "file name only", "content": "text to write"}
    required = ("path", "bytes")

    def run(self, filename: str, content: str) -> dict:
        out = self.ctx.workdir / "outputs"
        out.mkdir(exist_ok=True)
        p = self.ctx.resolve(str(out / os.path.basename(filename)))
        p.write_text(content, encoding="utf-8")
        return {"path": str(p), "bytes": len(content.encode())}
