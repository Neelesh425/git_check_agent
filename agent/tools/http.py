"""Tiny urllib wrapper that maps network failures onto ToolError (transient vs permanent)."""
from __future__ import annotations

import socket
import urllib.error
import urllib.request

from ..models import ToolError

UA = "agentic-agent/1.0 (+assignment demo)"


def http_get(url: str, headers: dict | None = None, timeout: float = 20, max_bytes: int | None = None,
             data: bytes | None = None):
    """Return (status, headers, body_bytes). Raises ToolError with a useful `transient` flag."""
    req = urllib.request.Request(url, data=data, headers={"User-Agent": UA, **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = bytearray()
            while True:
                chunk = r.read(64 * 1024)
                if not chunk:
                    break
                body += chunk
                if max_bytes and len(body) > max_bytes:
                    raise ToolError(f"response exceeds {max_bytes // 1_000_000} MB cap", kind="too_large")
            return r.status, dict(r.headers), bytes(body)
    except urllib.error.HTTPError as e:
        h = {k.lower(): v for k, v in (e.headers or {}).items()}
        if e.code == 404:
            raise ToolError(f"HTTP 404 not found: {url}", kind="not_found")
        if e.code in (403, 429) and h.get("x-ratelimit-remaining") == "0":
            raise ToolError(f"HTTP {e.code}: rate limit exhausted (resets at epoch {h.get('x-ratelimit-reset')}); "
                            "set GITHUB_TOKEN for a higher quota", kind="rate_limited")
        if e.code == 429 or e.code >= 500:
            raise ToolError(f"HTTP {e.code} from {url}", transient=True, kind="http_5xx")
        raise ToolError(f"HTTP {e.code} from {url}", kind="http_error")
    except (socket.timeout, TimeoutError):
        raise ToolError(f"timed out after {timeout}s: {url}", transient=True, kind="timeout")
    except urllib.error.URLError as e:
        if isinstance(e.reason, (socket.timeout, TimeoutError)):
            raise ToolError(f"timed out after {timeout}s: {url}", transient=True, kind="timeout")
        raise ToolError(f"network error for {url}: {e.reason}", transient=True, kind="network")
