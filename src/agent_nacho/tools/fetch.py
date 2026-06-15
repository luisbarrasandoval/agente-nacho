# src/agent_nacho/tools/fetch.py
import ipaddress
import re
import socket
from typing import Annotated
from urllib.parse import urlparse

import httpx
from langchain_core.tools import tool

# SSRF protection: blocked hosts and networks
_BLOCKED_HOSTS = frozenset({"169.254.169.254", "metadata.google.internal", "localhost"})
_BLOCKED_NETWORKS: list[ipaddress._IPAddressBase] = [
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("0.0.0.0/8"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("fe80::/10"),
]


def _is_url_safe(raw_url: str) -> bool:
    """Check that a URL uses http(s) and does not point to internal/private hosts."""
    parsed = urlparse(raw_url)
    if parsed.scheme not in ("http", "https"):
        return False
    hostname = (parsed.hostname or "").rstrip(".").lower()
    if not hostname:
        return False
    if hostname in _BLOCKED_HOSTS:
        return False
    try:
        for info in socket.getaddrinfo(hostname, None):
            ip = ipaddress.ip_address(info[4][0])
            if any(ip in net for net in _BLOCKED_NETWORKS):
                return False
    except socket.gaierror:
        return False
    return True


def _validate_request(request: httpx.Request) -> None:
    """Raise ValueError if the request URL targets an unsafe host (used as redirect guard)."""
    if not _is_url_safe(str(request.url)):
        raise ValueError(f"Redirect to unsafe URL blocked: {request.url}")


@tool
def fetch_url(
    url: Annotated[str, "The URL to fetch and extract text from"],
) -> str:
    """Fetch a web page and return its text content."""
    if not _is_url_safe(url):
        return f"Error fetching {url}: URL is not allowed (internal/private hosts are blocked)"
    try:
        with httpx.Client(
            timeout=15.0,
            follow_redirects=True,
            event_hooks={"request": [_validate_request]},
        ) as client:
            response = client.get(
                url,
                headers={
                    "User-Agent": "Mozilla/5.0 (compatible; AgentNacho/1.0)"
                },
            )
            response.raise_for_status()
            text = response.text
            # Basic cleanup: strip tags and excessive whitespace
            text = re.sub(r"<script[^>]*>.*?</script>", " ", text, flags=re.DOTALL | re.IGNORECASE)
            text = re.sub(r"<style[^>]*>.*?</style>", " ", text, flags=re.DOTALL | re.IGNORECASE)
            text = re.sub(r"<[^>]+>", " ", text)
            text = re.sub(r"\s+", " ", text)
            text = text.strip()
            max_chars = 8000
            if len(text) > max_chars:
                text = text[:max_chars] + "..."
            return text
    except Exception as e:
        return f"Error fetching {url}: {str(e)}"
