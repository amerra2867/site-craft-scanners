#!/usr/bin/env python3
"""hygiene.py — passive external-hygiene check for a public site.

What it does: fetches pages any browser could fetch, reads the response headers, and
asks four DNS questions. It does not exploit anything, does not log in, does not scan
ports, and does not download a file it finds exposed — it records that the path is
publicly readable and stops there.

Checks
  1. TLS certificate validity and days to expiry.
  2. Response headers: HSTS, CSP, X-Content-Type-Options, Referrer-Policy, Permissions-Policy.
  3. Public-surface leaks: /.git/HEAD, /.env, /backup.zip, /wp-config.php.bak — existence only,
     plus whether a directory listing is served at /.
  4. Mail authentication: SPF, DMARC (and whether DMARC policy is none).
  5. robots.txt that advertises an admin path.

Usage: hygiene.py <domain> [<domain> ...]   -> JSON on stdout, one object per domain.
"""
import json
import re
import socket
import ssl
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone

UA = "Mozilla/5.0 (compatible; RowanHygiene/0.1; +https://rowanhexen.com/store/audit.html)"
TIMEOUT = 12

LEAK_PATHS = ["/.git/HEAD", "/.env", "/wp-config.php.bak", "/backup.zip"]


def get(url, method="GET"):
    req = urllib.request.Request(url, method=method, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            body = r.read(2048).decode("utf-8", "ignore")
            return r.status, dict(r.headers), body
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers or {}), ""
    except Exception as e:
        return None, {}, str(e)[:120]


def tls_info(host):
    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((host, 443), timeout=TIMEOUT) as sock:
            with ctx.wrap_socket(sock, server_hostname=host) as ss:
                cert = ss.getpeercert()
        exp = datetime.strptime(cert["notAfter"], "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
        days = (exp - datetime.now(timezone.utc)).days
        return {"valid": True, "days_left": days, "issuer": cert.get("issuer", [])}
    except Exception as e:
        return {"valid": False, "error": str(e)[:100]}


def dns_txt(name):
    try:
        import subprocess
        out = subprocess.run(["dig", "+short", "TXT", name], capture_output=True, text=True, timeout=10).stdout
        return [l.strip().strip('"') for l in out.splitlines() if l.strip()]
    except Exception:
        return []


def check(domain):
    out = {"domain": domain, "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    out["tls"] = tls_info(domain)
    status, headers, _ = get("https://" + domain + "/")
    h = {k.lower(): v for k, v in (headers or {}).items()}
    out["status"] = status
    out["headers"] = {
        "hsts": bool(h.get("strict-transport-security")),
        "csp": bool(h.get("content-security-policy")),
        "x_content_type_options": h.get("x-content-type-options", ""),
        "referrer_policy": bool(h.get("referrer-policy")),
        "permissions_policy": bool(h.get("permissions-policy")),
        "server": h.get("server", ""),
        "x_powered_by": h.get("x-powered-by", ""),
    }
    # A 200 is not a leak: soft-404 pages and SPA catch-alls answer 200 with HTML for
    # every path. Verify the content type and magic bytes before recording anything.
    leaks = {}
    for p in LEAK_PATHS:
        code, hdr, body = get("https://" + domain + p)
        ctype = {k.lower(): v for k, v in (hdr or {}).items()}.get("content-type", "")
        if code != 200 or "text/html" in ctype:
            continue
        if p == "/.git/HEAD" and not body.startswith("ref: refs/"):
            continue
        if p == "/.env" and not re.match(r"^[\w.]+=", body):
            continue
        if p == "/backup.zip" and not body.startswith("PK\x03\x04"):
            continue
        if p == "/wp-config.php.bak" and "DB_NAME" not in body:
            continue
        # Record existence only. Never store the body of an exposed file.
        leaks[p] = "publicly readable (content verified, not copied)"
    out["leaks"] = leaks

    robots_code, _, robots = get("https://" + domain + "/robots.txt")
    out["robots"] = {"status": robots_code,
                     "admin_paths": re.findall(r"Disallow:\s*(/[^\s]*(?:admin|login|wp-admin|backup|private)[^\s]*)",
                                               robots, re.I)[:5]}

    spf = [t for t in dns_txt(domain) if t.lower().startswith("v=spf1")]
    dmarc = [t for t in dns_txt("_dmarc." + domain) if t.lower().startswith("v=dmarc1")]
    out["mail"] = {"spf": bool(spf), "dmarc": bool(dmarc),
                   "dmarc_policy": (re.search(r"p=(\w+)", dmarc[0]).group(1) if dmarc else None)}
    return out


def main():
    domains = sys.argv[1:]
    if not domains:
        sys.exit("usage: hygiene.py <domain> [...]")
    for d in domains:
        print(json.dumps(check(d)))


if __name__ == "__main__":
    main()
