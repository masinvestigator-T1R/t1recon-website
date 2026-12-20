#!/usr/bin/env python3
"""Check the public Maxam and Tier 1 Recon homepages.

Fails when a site does not serve its real homepage over HTTPS, when the
page is a Squarespace Coming Soon, private, or other error page, or when
a certificate expires within 30 days. Uses the Python standard library only.
"""

from __future__ import annotations

import http.client
import re
import socket
import ssl
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from urllib.parse import urlparse

USER_AGENT = "t1recon-site-health/1.0"
TIMEOUT_SECONDS = 25
MAX_BODY_BYTES = 3_000_000
CERT_MIN_DAYS = 30

# High-signal page markers. These are the Squarespace parking and private
# templates, GitHub Pages' missing-site page, and common registrar parking
# copy. A real page that merely mentions a launch is not matched.
PLACEHOLDER_MARKERS = (
    "parking-page",
    "we're under construction",
    "we’re under construction",
    "we&apos;re under construction",
    "this site is currently private",
    "this website is password protected",
    "this site is password protected",
    "there isn't a github pages site here",
    "there isn’t a github pages site here",
    "this domain is for sale",
    "domain for sale",
    "buy this domain",
    "website expired",
    "account suspended",
)

BAD_TITLES = {
    "coming soon",
    "private site",
    "password protected",
    "404",
    "404 not found",
    "page not found",
    "site not found",
    "no such website",
    "error",
    "502 bad gateway",
    "503 service unavailable",
    "504 gateway time-out",
    "504 gateway timeout",
    "account suspended",
    "domain for sale",
}

SITES = (
    {
        "name": "maxamscott.com",
        "hosts": ("maxamscott.com", "www.maxamscott.com"),
        "must_contain": "maxam scott",
    },
    {
        "name": "maxamenterprise.com",
        "hosts": ("maxamenterprise.com", "www.maxamenterprise.com"),
        "must_contain": "maxam enterprise",
    },
    {
        "name": "maxamtv.com",
        "hosts": ("maxamtv.com", "www.maxamtv.com"),
        # The public homepage is not published yet, so there is no stable
        # title to require. It passes only when the response is a normal
        # public page on this domain rather than a placeholder.
        "must_contain": None,
    },
    {
        "name": "t1recon.com",
        "hosts": ("t1recon.com", "www.t1recon.com"),
        "must_contain": "tier 1 recon",
    },
)


class _TitleParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._in_title = False
        self.parts: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "title":
            self._in_title = True

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.parts.append(data)


class _SameSiteRedirect(urllib.request.HTTPRedirectHandler):
    def __init__(self, allowed_hosts: set[str]) -> None:
        super().__init__()
        self.allowed_hosts = allowed_hosts

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        host = (urlparse(newurl).hostname or "").lower().rstrip(".")
        if host not in self.allowed_hosts:
            raise urllib.error.URLError(
                f"redirect left the site for {newurl}"
            )
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _title(html: str) -> str:
    parser = _TitleParser()
    try:
        parser.feed(html)
    except Exception:
        match = re.search(r"<title[^>]*>(.*?)</title>", html, re.I | re.S)
        return re.sub(r"\s+", " ", match.group(1)).strip() if match else ""
    return re.sub(r"\s+", " ", "".join(parser.parts)).strip()


def _connect(host: str, port: int) -> socket.socket:
    """Connect over whichever address family answers.

    DNS for www.t1recon.com includes GitHub Pages IPv6 addresses. A checker
    with no IPv6 route must still pass when IPv4 serves the site, and a
    broken IPv6 answer must not hide a working IPv4 one.
    """
    infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    infos.sort(key=lambda item: 0 if item[0] == socket.AF_INET else 1)
    errors: list[str] = []
    tried: set[str] = set()
    for family, socktype, proto, _, sockaddr in infos:
        ip = sockaddr[0]
        if ip in tried:
            continue
        tried.add(ip)
        sock = socket.socket(family, socktype, proto)
        sock.settimeout(TIMEOUT_SECONDS)
        try:
            sock.connect(sockaddr)
            return sock
        except OSError as error:
            errors.append(f"{ip}: {error}")
            sock.close()
    detail = "; ".join(errors) if errors else "no addresses"
    raise OSError(f"could not connect to {host}: {detail}")


class _HTTPConnection(http.client.HTTPConnection):
    def connect(self):
        self.sock = _connect(self.host, self.port)
        self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)


class _HTTPSConnection(http.client.HTTPSConnection):
    def connect(self):
        sock = _connect(self.host, self.port)
        context = self._context or ssl.create_default_context()
        self.sock = context.wrap_socket(sock, server_hostname=self.host)
        self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)


class _HTTPHandler(urllib.request.HTTPHandler):
    def http_open(self, req):
        return self.do_open(_HTTPConnection, req)


class _HTTPSHandler(urllib.request.HTTPSHandler):
    def https_open(self, req):
        return self.do_open(_HTTPSConnection, req, context=self._context)


def _cert_expiry(host: str) -> datetime:
    context = ssl.create_default_context()
    sock = _connect(host, 443)
    try:
        with context.wrap_socket(sock, server_hostname=host) as tls:
            cert = tls.getpeercert()
    except Exception:
        sock.close()
        raise
    not_after = cert.get("notAfter")
    if not not_after:
        raise RuntimeError("certificate has no expiry")
    text = not_after[:-4] if not_after.endswith(" GMT") else not_after
    return datetime.strptime(text, "%b %d %H:%M:%S %Y").replace(tzinfo=timezone.utc)


def _fetch(url: str, allowed_hosts: set[str]) -> tuple[int, str, str]:
    opener = urllib.request.build_opener(
        _HTTPHandler(),
        _HTTPSHandler(),
        _SameSiteRedirect(allowed_hosts),
    )
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml",
        },
    )
    try:
        with opener.open(request, timeout=TIMEOUT_SECONDS) as response:
            body = response.read(MAX_BODY_BYTES).decode("utf-8", "replace")
            return response.status, response.geturl(), body
    except urllib.error.HTTPError as error:
        body = error.read(MAX_BODY_BYTES).decode("utf-8", "replace") if error.fp else ""
        return error.code, error.geturl() or url, body


def _placeholder_reason(title: str, body: str) -> str | None:
    if title.lower() in BAD_TITLES:
        return f"title is {title!r}"
    lowered = body.lower()
    for marker in PLACEHOLDER_MARKERS:
        if marker in lowered:
            return f"body contains {marker!r}"
    return None


def _call_once_more(action):
    try:
        return action()
    except (OSError, urllib.error.URLError, TimeoutError):
        return action()


def check_certificate(host: str) -> str | None:
    try:
        expires = _call_once_more(lambda: _cert_expiry(host))
    except Exception as error:
        return f"certificate check failed for {host}: {error}"
    remaining = expires - datetime.now(timezone.utc)
    days = remaining.total_seconds() / 86400
    if days <= CERT_MIN_DAYS:
        return (
            f"certificate for {host} expires {expires:%Y-%m-%d %H:%M} UTC "
            f"({days:.1f} days), within {CERT_MIN_DAYS} days"
        )
    print(f"OK   cert {host} expires in {days:.1f} days")
    return None


def check_url(url: str, site: dict) -> str | None:
    allowed = {host.lower() for host in site["hosts"]}
    try:
        status, final_url, body = _call_once_more(lambda: _fetch(url, allowed))
    except Exception as error:
        return f"{url} request failed: {error}"

    final = urlparse(final_url)
    final_host = (final.hostname or "").lower().rstrip(".")
    if final.scheme != "https":
        return f"{url} ended at {final_url}, which is not HTTPS"
    if final_host not in allowed:
        return f"{url} ended at {final_url}, outside {sorted(allowed)}"
    if status != 200:
        return f"{url} ended at {final_url} with HTTP {status}"

    title = _title(body)
    reason = _placeholder_reason(title, body)
    if reason:
        return f"{url} ended at {final_url} but is not the real homepage ({reason})"

    needle = site["must_contain"]
    if needle and needle not in body.lower():
        return (
            f"{url} ended at {final_url} but the homepage does not contain "
            f"{needle!r} (title: {title or 'none'})"
        )

    print(f"OK   {url} -> {final_url} ({status}, title {title or 'none'!r})")
    return None


def main() -> int:
    failures: list[str] = []
    for site in SITES:
        print(f"\n== {site['name']} ==")
        for host in site["hosts"]:
            failure = check_certificate(host)
            if failure:
                failures.append(failure)
                print(f"FAIL {failure}")
        for host in site["hosts"]:
            for scheme in ("https", "http"):
                failure = check_url(f"{scheme}://{host}/", site)
                if failure:
                    failures.append(failure)
                    print(f"FAIL {failure}")

    print()
    if failures:
        print(f"{len(failures)} check(s) failed.")
        return 1
    print("All site checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
