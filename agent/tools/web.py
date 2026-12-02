"""Web tools. web_search scrapes DuckDuckGo's HTML endpoint (no API key); fetch_url returns readable text."""
from __future__ import annotations

import html
import ipaddress
import re
import socket
import urllib.parse
from html.parser import HTMLParser

from ..models import ToolError
from .base import Tool
from .http import http_get


class _Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts, self._skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript"):
            self._skip += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript") and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if not self._skip and data.strip():
            self.parts.append(data.strip())


def parse_ddg(page: str, n: int) -> list:
    links = re.findall(r'<a[^>]*class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', page, re.S)
    snips = re.findall(r'<a[^>]*class="result__snippet"[^>]*>(.*?)</a>', page, re.S)
    strip = lambda s: html.unescape(re.sub(r"<[^>]+>", "", s)).strip()
    out = []
    for i, (href, title) in enumerate(links[:n]):
        href = html.unescape(href)
        q = urllib.parse.parse_qs(urllib.parse.urlparse(href).query)
        url = q["uddg"][0] if "uddg" in q else ("https:" + href if href.startswith("//") else href)
        out.append({"title": strip(title), "url": url, "snippet": strip(snips[i]) if i < len(snips) else ""})
    return out


class WebSearch(Tool):
    name = "web_search"
    description = "Search the public web (DuckDuckGo). Returns title, url, snippet for the top results."
    params = {"query": "search query", "max_results": "default 5"}
    required = ("results",)

    def run(self, query: str, max_results: int = 5) -> dict:
        _, _, body = http_get("https://html.duckduckgo.com/html/", timeout=15,
                              data=urllib.parse.urlencode({"q": query}).encode(),
                              headers={"Content-Type": "application/x-www-form-urlencoded"})
        res = parse_ddg(body.decode("utf-8", "replace"), int(max_results))
        return {"query": query, "results": res}

    def validate(self, result):
        p = super().validate(result)
        return p or (None if result["results"] else "search returned zero results (blocked or no matches)")


class FetchUrl(Tool):
    name = "fetch_url"
    description = "Fetch a public web page / text file and return readable text (HTML tags stripped)."
    params = {"url": "http(s) URL", "max_chars": "default 6000"}
    required = ("text",)

    def run(self, url: str, max_chars: int = 6000) -> dict:
        u = urllib.parse.urlparse(url)
        if u.scheme not in ("http", "https") or not u.hostname:
            raise ToolError("only http(s) URLs are allowed", kind="bad_input")
        try:
            for info in socket.getaddrinfo(u.hostname, None):
                ip = ipaddress.ip_address(info[4][0])
                if ip.is_private or ip.is_loopback or ip.is_link_local:
                    raise ToolError("refusing to fetch private/loopback addresses", kind="forbidden")
        except socket.gaierror:
            raise ToolError(f"cannot resolve host {u.hostname}", transient=True, kind="network")
        status, headers, body = http_get(url, timeout=20, max_bytes=3_000_000)
        ctype = headers.get("Content-Type", "")
        text = body.decode("utf-8", "replace")
        if "html" in ctype:
            p = _Text()
            p.feed(text)
            text = " ".join(p.parts)
        return {"url": url, "status": status, "content_type": ctype, "text": text[: int(max_chars)],
                "truncated": len(text) > int(max_chars)}
