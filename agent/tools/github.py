"""GitHub tools: REST metadata + source archive download (codeload is not subject to the REST quota)."""
from __future__ import annotations

import json
import os
import re
import shutil
import zipfile
from datetime import datetime, timezone

from ..models import ToolError
from .base import Tool
from .http import http_get

_GH = re.compile(r"github\.com[/:]([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?(?:[/#?]|$)")


def parse_repo(url: str):
    m = _GH.search(url or "")
    if not m:
        raise ToolError(f"could not parse a GitHub owner/repo from {url!r}", kind="bad_input")
    return m.group(1), m.group(2)


class GithubRepoInfo(Tool):
    name = "github_repo_info"
    description = "Fetch repository metadata (stars, license, languages, last push, open issues) via the GitHub REST API."
    params = {"url": "GitHub repository URL, e.g. https://github.com/owner/repo"}
    required = ("full_name",)

    def run(self, url: str) -> dict:
        owner, repo = parse_repo(url)
        headers = {"Accept": "application/vnd.github+json"}
        if os.environ.get("GITHUB_TOKEN"):
            headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
        _, _, body = http_get(f"https://api.github.com/repos/{owner}/{repo}", headers)
        d = json.loads(body)
        langs = {}
        try:
            _, _, lb = http_get(f"https://api.github.com/repos/{owner}/{repo}/languages", headers)
            langs = json.loads(lb)
        except ToolError:
            pass  # languages are a nice-to-have
        return {
            "full_name": d.get("full_name"), "description": d.get("description"),
            "stars": d.get("stargazers_count"), "forks": d.get("forks_count"),
            "open_issues": d.get("open_issues_count"), "default_branch": d.get("default_branch"),
            "license": (d.get("license") or {}).get("spdx_id"), "pushed_at": d.get("pushed_at"),
            "archived": d.get("archived"), "languages": langs,
        }


class GithubDownload(Tool):
    name = "github_download"
    description = ("Download and extract the default-branch source snapshot of a GitHub repo into the workspace. "
                   "Returns repo_dir plus the commit time/SHA recovered from the archive.")
    params = {"url": "GitHub repository URL", "ref": "optional branch name (default: repo default branch)"}
    required = ("repo_dir", "files_count")

    MAX_ZIP = 60_000_000
    MAX_FILES = 25_000

    def run(self, url: str, ref: str = "HEAD") -> dict:
        owner, repo = parse_repo(url)
        ref_path = "HEAD" if ref in (None, "", "HEAD") else f"refs/heads/{ref}"
        _, _, blob = http_get(f"https://codeload.github.com/{owner}/{repo}/zip/{ref_path}",
                              timeout=60, max_bytes=self.MAX_ZIP)
        dl = self.ctx.workdir / "downloads"
        dl.mkdir(exist_ok=True)
        zpath = dl / f"{owner}__{repo}.zip"
        zpath.write_bytes(blob)
        dest = self.ctx.workdir / "repos" / f"{owner}__{repo}"
        if dest.exists():
            shutil.rmtree(dest)
        dest.mkdir(parents=True)
        try:
            zf = zipfile.ZipFile(zpath)
        except zipfile.BadZipFile:
            raise ToolError("downloaded file is not a valid zip archive", transient=True, kind="corrupt")
        with zf:
            infos = zf.infolist()
            if len(infos) > self.MAX_FILES:
                raise ToolError(f"archive has {len(infos)} entries (cap {self.MAX_FILES})", kind="too_large")
            n, latest = 0, None
            for zi in infos:
                target = (dest / zi.filename).resolve()
                if dest.resolve() not in target.parents and target != dest.resolve():
                    continue  # zip-slip guard
                if zi.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                    continue
                if zi.file_size > 5_000_000:
                    continue  # skip huge blobs
                target.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(zi) as src, open(target, "wb") as out:
                    shutil.copyfileobj(src, out)
                n += 1
                try:
                    ts = datetime(*zi.date_time, tzinfo=timezone.utc)
                    latest = ts if latest is None or ts > latest else latest
                except ValueError:
                    pass
            sha = zf.comment.decode("ascii", "ignore").strip() or None
        tops = [p for p in dest.iterdir() if p.is_dir()]
        repo_dir = tops[0] if len(tops) == 1 else dest
        return {"repo_dir": str(repo_dir), "files_count": n, "zip_bytes": len(blob),
                "commit_sha": sha, "last_commit_utc": latest.isoformat() if latest else None}

    def validate(self, result):
        p = super().validate(result)
        if p:
            return p
        return None if result["files_count"] > 0 else "archive extracted zero files"
