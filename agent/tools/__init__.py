from pathlib import Path

from .analysis import AnalyzeCode
from .base import Registry, Tool, ToolContext
from .calculator import Calculator
from .files import ListFiles, ReadFile, WriteFile
from .github import GithubDownload, GithubRepoInfo
from .pyexec import PythonExec
from .web import FetchUrl, WebSearch

ALL_TOOLS = [GithubRepoInfo, GithubDownload, ListFiles, ReadFile, WriteFile, AnalyzeCode,
             Calculator, PythonExec, WebSearch, FetchUrl]


def build_registry(workdir) -> Registry:
    ctx = ToolContext(Path(workdir))
    return Registry([cls(ctx) for cls in ALL_TOOLS])


__all__ = ["build_registry", "Registry", "Tool", "ToolContext"]
