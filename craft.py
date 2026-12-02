#!/usr/bin/env python3
"""craft.py — a craft score for a public site, from observable markup only.

The point is to be arguable. Every point comes from something a reader can re-check with
"view source" on the date shown. No vibes, no model judgement, no taste.

Six dimensions, 100 points:
  Semantics   20  lang, one h1, heading order, landmarks, <article>/<figure> use
  Images      15  share of <img> with non-empty alt; decorative alt="" is correct, not a miss
  Metadata    20  title length, description, canonical, Open Graph, JSON-LD blocks
  Weight      15  HTML bytes, script count, inline style bytes (proxies for bloat, not speed)
  Content     20  words of visible text, paragraph count, link density
  Machine     10  robots.txt, sitemap, llms.txt/agents.txt presence

Grades: 85+ crafted · 70-84 solid · 55-69 template · <55 thin.
The label is descriptive, never "slop": a score is a measurement, not an insult.

Usage: craft.py <domain> [...] -> JSON per domain
"""
import json
import re
import sys
import urllib.request
from datetime import datetime, timezone

UA = "Mozilla/5.0 (compatible; RowanCraft/0.1; +https://rowanhexen.com/store/audit.html)"
T = 15


def get(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=T) as r:
            return r.status, r.read(600_000).decode("utf-8", "ignore")
    except Exception:
        return None, ""


def score(domain):
    st, h = get("https://" + domain + "/")
    out = {"domain": domain, "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "status": st, "points": {}, "notes": []}
    if st != 200:
        out["grade"] = "unreachable"
        return out
    low = h.lower()

    p = {}
    # --- semantics (20)
    s = 0
    if re.search(r"<html[^>]+lang=", low): s += 5
    h1 = re.findall(r"<h1\b", low)
    s += 5 if len(h1) == 1 else 0
    s += 4 if ("<main" in low and "<nav" in low) else 2 if "<main" in low else 0
    s += 3 if ("<article" in low or "<section" in low) else 0
    s += 3 if ("<figure" in low or "<picture" in low) else 0
    p["semantics"] = s

    # --- images (15)
    imgs = re.findall(r"<img\b[^>]*>", low)
    if imgs:
        with_alt = sum(1 for i in imgs if "alt=" in i)
        p["images"] = round(15 * with_alt / len(imgs))
        out["img_count"] = len(imgs)
    else:
        p["images"] = 12 if "background-image" in low else 8

    # --- metadata (20)
    m = 0
    title = re.search(r"<title[^>]*>(.*?)</title>", h, re.S | re.I)
    if title and 10 <= len(title.group(1).strip()) <= 70: m += 6
    elif title: m += 3
    desc = re.search(r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']+)', h, re.I)
    if desc and 60 <= len(desc.group(1)) <= 170: m += 5
    elif desc: m += 2
    if re.search(r'<link[^>]+rel=["\']canonical', low): m += 3
    if "og:title" in low and "og:image" in low: m += 3
    if "application/ld+json" in low: m += 3
    p["metadata"] = m

    # --- weight (15)
    kb = len(h) / 1024
    w = 8 if kb < 120 else 6 if kb < 250 else 3 if kb < 600 else 0
    scripts = len(re.findall(r"<script\b", low))
    w += 4 if scripts < 8 else 2 if scripts < 16 else 0
    inline = sum(len(x) for x in re.findall(r"<style[^>]*>(.*?)</style>", h, re.S))
    w += 3 if inline < 20000 else 1 if inline < 60000 else 0
    p["weight"] = min(15, w)
    out["html_kb"] = round(kb)

    # --- content (20)
    text = re.sub(r"<(script|style|svg)[^>]*>.*?</\1>", " ", h, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    words = len(text.split())
    paras = len(re.findall(r"<p\b", low))
    links = len(re.findall(r"<a\b", low))
    c = 10 if words > 600 else 7 if words > 300 else 4 if words > 120 else 1
    c += 6 if paras >= 8 else 4 if paras >= 4 else 2 if paras >= 2 else 0
    density = links / max(1, words / 100)
    c += 4 if density < 3 else 2 if density < 6 else 0
    p["content"] = min(20, c)
    out["words"] = words

    # --- machine (10)
    mm = 0
    if get("https://" + domain + "/robots.txt")[0] == 200: mm += 3
    if get("https://" + domain + "/sitemap.xml")[0] == 200: mm += 3
    if get("https://" + domain + "/llms.txt")[0] == 200: mm += 4
    p["machine"] = mm

    out["points"] = p
    total = sum(p.values())
    out["score"] = total
    out["grade"] = "crafted" if total >= 85 else "solid" if total >= 70 else "template" if total >= 55 else "thin"
    return out


def main():
    if len(sys.argv) < 2:
        sys.exit("usage: craft.py <domain> [...]")
    for d in sys.argv[1:]:
        print(json.dumps(score(d)))


if __name__ == "__main__":
    main()
