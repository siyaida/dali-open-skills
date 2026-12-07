#!/usr/bin/env python3
"""seo-geo-audit: classic SEO + GEO (AI-search readiness) checks for any website.

Modes
  audit    Run the checklist. The first audit of a site becomes its baseline.
  recheck  Run again on the baseline's URLs, diff against the baseline, map every
           failure to a backlog ticket (if a backlog CSV is configured), append a
           dated row to history.csv and write a Markdown report.
  checks   List every check: id, category, what it tests.
  init     Write a site config for a URL without fetching anything.

Examples
  python seo_geo_audit.py audit https://example.com
  python seo_geo_audit.py audit --site example-com --dry-run
  python seo_geo_audit.py recheck --site example-com
  python seo_geo_audit.py audit --site lumora --base http://127.0.0.1:8765   # preview build
  python seo_geo_audit.py checks --markdown

Outputs (default workspace ./seo-geo-audits, or $SEO_GEO_AUDIT_HOME, or --workspace)
  sites/<slug>.json            site config (URLs, languages, price, backlog CSV)
  <slug>/baseline.json         the first run (or --rebaseline)
  <slug>/runs/<stamp>-<mode>.json
  <slug>/reports/<stamp>-<mode>.md
  <slug>/history.csv           one row per run

Standard library only, Python 3.10+. Requests are sequential, with a delay between
them, a timeout and a size cap. Free: no API keys, no paid calls.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import fnmatch
import gzip
import http.client
import json
import os
import random
import re
import socket
import ssl
import string
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path

VERSION = "2.0.0"
SKILL_DIR = Path(__file__).resolve().parent.parent
DEFAULT_UA = f"seo-geo-audit/{VERSION} (website audit; low request rate)"
BAD = ("fail", "warn")

# ---------------------------------------------------------------------------
# AI crawlers. Verified 2026-12-07 against each vendor's own page; re-verify with
# the URLs in references/ai-crawlers.md. role: search | user | training | control
# (control = a robots.txt token that never crawls; it only governs use of content).
# ---------------------------------------------------------------------------
AI_BOTS = [
    ("GPTBot", "OpenAI", "training", "https://developers.openai.com/api/docs/bots"),
    ("OAI-SearchBot", "OpenAI", "search", "https://developers.openai.com/api/docs/bots"),
    ("ChatGPT-User", "OpenAI", "user", "https://developers.openai.com/api/docs/bots"),
    ("ClaudeBot", "Anthropic", "training", "https://support.claude.com/en/articles/8896518"),
    ("Claude-SearchBot", "Anthropic", "search", "https://support.claude.com/en/articles/8896518"),
    ("Claude-User", "Anthropic", "user", "https://support.claude.com/en/articles/8896518"),
    ("PerplexityBot", "Perplexity", "search", "https://docs.perplexity.ai/guides/bots"),
    ("Perplexity-User", "Perplexity", "user", "https://docs.perplexity.ai/guides/bots"),
    ("Googlebot", "Google", "search", "https://developers.google.com/search/docs/crawling-indexing/google-common-crawlers"),
    ("Google-Extended", "Google", "control", "https://developers.google.com/crawling/docs/google-extended"),
    ("bingbot", "Microsoft", "search", "https://www.bing.com/bingbot.htm"),
    ("Applebot", "Apple", "search", "https://support.apple.com/en-us/119829"),
    ("Applebot-Extended", "Apple", "control", "https://support.apple.com/en-us/119829"),
    ("CCBot", "Common Crawl", "training", "https://commoncrawl.org/ccbot"),
    ("meta-externalagent", "Meta", "training", "https://developers.facebook.com/docs/sharing/webmasters/web-crawlers"),
    ("meta-webindexer", "Meta", "search", "https://developers.facebook.com/docs/sharing/webmasters/web-crawlers"),
    ("meta-externalfetcher", "Meta", "user", "https://developers.facebook.com/docs/sharing/webmasters/web-crawlers"),
]
ROLE_POLICY_KEY = {"search": "search", "user": "user", "training": "training", "control": "training"}
ROLE_NOTE = {
    "search": "indexes pages for AI search answers",
    "user": "fetches a page when a person asks the assistant; may ignore robots.txt",
    "training": "collects content that may train models",
    "control": "robots.txt token only (no crawler); governs training/grounding use",
}

# ---------------------------------------------------------------------------
# Check registry: id -> (category, worst status, what it tests). '*' ids are per bot.
# ---------------------------------------------------------------------------
CHECKS = {
    "robots.served": ("robots", "fail", "robots.txt answers 200 as text/plain, not an HTML fallback page"),
    "robots.sitemap-line": ("robots", "warn", "robots.txt has a Sitemap: line with an absolute URL"),
    "robots.not-blocking-all": ("robots", "fail", "the * group does not Disallow: / (the whole site)"),
    "robots.one-star-group": ("robots", "warn", "exactly one User-agent: * group"),
    "sitemap.valid": ("sitemap", "fail", "sitemap.xml (or the robots.txt Sitemap URL) parses and lists URLs"),
    "sitemap.same-host": ("sitemap", "fail", "every sitemap URL is on the canonical host"),
    "sitemap.lastmod": ("sitemap", "warn", "every sitemap URL has a lastmod date"),
    "sitemap.urls-resolve": ("sitemap", "fail", "sampled sitemap URLs answer 200 without a redirect"),
    "status.real-404": ("status", "fail", "an unknown URL returns 404 or 410, not 200 (soft 404)"),
    "https.redirect": ("https", "fail", "http:// answers one 301/308 to the same path on https://"),
    "https.certificate": ("https", "fail", "the TLS certificate chain verifies (checked once before the run)"),
    "https.hsts": ("https", "warn", "Strict-Transport-Security header on the https homepage"),
    "redirects.alt-hosts": ("redirects", "fail", "each alternate host (www or apex) answers one 301/308 to the canonical host, same path and query"),
    "redirects.home-direct": ("redirects", "warn", "the canonical homepage answers 200 directly, no redirect chain"),
    "leak.forbidden-hosts": ("leak", "fail", "no staging, dev or dead host from the config appears in HTML, robots.txt, sitemap or llms.txt"),
    "ai.robots.*": ("ai-crawlers", "fail", "robots.txt policy for this AI crawler matches the site's ai_policy"),
    "ai.fetch.*": ("ai-crawlers", "warn", "a request carrying this crawler's token gets 200 (indicative: real bots are verified by IP)"),
    "ai.usage-signals": ("ai-crawlers", "info", "AI-usage signals in robots.txt (Content-Signal lines, __usage_ai-training group)"),
    "llms.present": ("llms", "warn", "/llms.txt answers 200 as text/markdown or text/plain, not the HTML app shell"),
    "llms.h1": ("llms", "warn", "llms.txt starts with an H1 (# Name), the only required section"),
    "llms.summary": ("llms", "warn", "llms.txt has a > blockquote summary"),
    "llms.links": ("llms", "warn", "llms.txt lists markdown links under H2 sections and sampled links resolve"),
    "llms.brand": ("llms", "warn", "llms.txt names the brand (every entry in brand_names)"),
    "entity.organization": ("entity", "fail", "homepage JSON-LD has an Organization (or subtype) with name, url and logo"),
    "entity.sameas": ("entity", "warn", "the Organization lists 2+ sameAs profile URLs"),
    "entity.product": ("entity", "warn", "a Product, SoftwareApplication or Service entity appears on a sampled page"),
    "entity.about": ("entity", "warn", "the homepage links to an about page"),
    "entity.faq": ("entity", "warn", "FAQ content exists (FAQPage JSON-LD, a FAQ link or a visible FAQ section)"),
    "entity.contact": ("entity", "warn", "contact details are machine-readable or a contact page is linked"),
    "citations.facts": ("citations", "warn", "homepage text has specific, quotable facts (sentences with numbers); heuristic"),
    "citations.freshness": ("citations", "warn", "sampled pages expose a date (dateModified, datePublished, <time> or 'updated' text)"),
    "hreflang.reciprocal": ("hreflang", "warn", "hreflang links between sampled pages point back to each other"),
    "links.internal": ("links", "fail", "sampled internal links do not return 4xx/5xx"),
    "page.status": ("status", "fail", "the page answers 200 directly"),
    "page.indexable": ("head", "fail", "no noindex in meta robots or X-Robots-Tag"),
    "page.snippets": ("head", "fail", "no nosnippet or max-snippet:0 (both keep the page out of AI answers and AI Overviews)"),
    "page.title": ("head", "fail", "one <title>, 10 to 65 characters"),
    "page.description": ("head", "fail", "meta description, 50 to 170 characters"),
    "page.h1": ("headings", "fail", "exactly one <h1>"),
    "page.heading-order": ("headings", "warn", "no skipped heading levels (h2 straight to h4)"),
    "page.canonical": ("canonical", "fail", "one absolute canonical on the canonical host, pointing at this page"),
    "page.lang": ("locale", "fail", "<html lang> is set"),
    "page.og": ("og", "warn", "og:title, og:description, absolute https og:image, og:url equal to the canonical"),
    "page.jsonld": ("jsonld", "fail", "JSON-LD present; every block parses and has @context and @type"),
    "page.hreflang": ("hreflang", "fail", "hreflang set is complete: every configured language, x-default, this URL, absolute URLs"),
    "page.ssr-text": ("rendering", "fail", "enough visible text in the server HTML, without JavaScript (min_text)"),
    "page.img-alt": ("a11y", "warn", "every <img> has an alt attribute"),
    "page.mixed-content": ("https", "warn", "no http:// scripts, styles, images or frames on an https page"),
    "page.weight": ("performance", "warn", "HTML under 500 KB uncompressed; script count reported"),
    "page.ttfb": ("performance", "warn", "time to first byte under 800 ms from this machine (one rough sample)"),
    "locale.primary-at-root": ("locale", "fail", "the primary language is served at /"),
    "locale.lang-matches": ("locale", "fail", "<html lang> matches the language configured for this path"),
    "locale.dir": ("locale", "fail", "right-to-left languages have dir=\"rtl\""),
    "locale.script": ("locale", "fail", "the text and meta description are mostly in the script of the page's language"),
    "locale.twins": ("locale", "fail", "each secondary language has its own real page at its prefix"),
    "locale.accept-language": ("locale", "warn", "/ serves the same language whatever the Accept-Language header"),
    "price.consistency": ("price", "fail", "prices in JSON-LD, pricing pages and llms.txt match the expected price list"),
}

SCRIPT_RANGES = {
    "arabic": r"[؀-ۿݐ-ݿࢠ-ࣿﭐ-﷿ﹰ-﻿]",
    "hebrew": r"[֐-׿]",
    "cyrillic": r"[Ѐ-ӿ]",
    "latin": r"[A-Za-zÀ-ɏ]",
}
LANG_SCRIPT = {**{k: "arabic" for k in ("ar", "fa", "ur", "ps", "ckb", "ug")},
               **{k: "hebrew" for k in ("he", "yi")},
               **{k: "cyrillic" for k in ("ru", "uk", "bg", "sr", "mk", "be", "kk")},
               **{k: "latin" for k in ("en", "fr", "de", "es", "it", "pt", "nl", "tr", "id", "ms", "pl", "sv",
                                         "da", "no", "nb", "fi", "cs", "ro", "hu", "vi", "sw", "tl")}}
RTL_LANGS = {"ar", "fa", "ur", "ps", "ckb", "ug", "he", "yi", "dv", "sd"}
CURRENCY_TOKENS = {"USD": ["$", "USD", "US$"], "EUR": ["€", "EUR"], "GBP": ["£", "GBP"],
                   "SAR": ["SAR", "ر.س", "ريال"], "AED": ["AED", "د.إ", "درهم"], "QAR": ["QAR", "ر.ق"],
                   "KWD": ["KWD", "د.ك"], "EGP": ["EGP", "ج.م"], "MAD": ["MAD", "د.م."], "INR": ["₹", "INR"]}


def check_meta(cid: str):
    if cid in CHECKS:
        return CHECKS[cid]
    for pat, meta in CHECKS.items():
        if "*" in pat and fnmatch.fnmatch(cid, pat):
            return meta
    return ("other", "fail", "")


# ---------------------------------------------------------------------------
# HTTP
# ---------------------------------------------------------------------------
@dataclass
class Resp:
    url: str
    status: int                 # 0 = no answer (DNS, TLS, timeout)
    headers: dict
    body: bytes
    ttfb_ms: float = 0.0
    total_ms: float = 0.0
    error: str = ""

    def header(self, name: str) -> str:
        return str(self.headers.get(name.lower(), ""))

    @property
    def ctype(self) -> str:
        return self.header("content-type").lower()

    @property
    def location(self) -> str:
        return self.header("location")

    def text(self) -> str:
        m = re.search(r"charset=([\w-]+)", self.ctype)
        try:
            return self.body.decode(m.group(1) if m else "utf-8", "replace")
        except LookupError:
            return self.body.decode("utf-8", "replace")

    def looks_html(self) -> bool:
        head = self.body[:600].lstrip().lower()
        return "text/html" in self.ctype or head.startswith(b"<!doctype html") or head.startswith(b"<html")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: D102
        return None


class Fetcher:
    """Sequential, polite HTTP client. Never follows redirects on its own."""

    def __init__(self, ua: str, timeout: float = 20.0, delay: float = 0.5, max_bytes: int = 3_000_000,
                 context: ssl.SSLContext | None = None):
        self.ua, self.timeout, self.delay, self.max_bytes = ua, timeout, delay, max_bytes
        self.opener = urllib.request.build_opener(_NoRedirect, urllib.request.HTTPSHandler(context=context))
        self.count = 0
        self._last = 0.0
        self._cache: dict = {}

    def get(self, url: str, *, ua: str | None = None, method: str = "GET", headers: dict | None = None,
            cache: bool = True, max_bytes: int | None = None) -> Resp:
        cap = max_bytes or self.max_bytes
        key = (method, url, ua or "", tuple(sorted((headers or {}).items())))
        if cache and key in self._cache:
            return self._cache[key]
        wait = self.delay - (time.monotonic() - self._last)
        if wait > 0:
            time.sleep(wait)
        h = {"User-Agent": ua or self.ua,
             "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,text/plain;q=0.8,*/*;q=0.5"}
        h.update(headers or {})
        t0 = time.monotonic()
        try:
            req = urllib.request.Request(url, headers=h, method=method)
            r = self.opener.open(req, timeout=self.timeout)
            ttfb = (time.monotonic() - t0) * 1000
            body = r.read(cap) if method != "HEAD" else b""
            resp = Resp(url, r.status, {k.lower(): v for k, v in r.headers.items()}, body, ttfb)
        except urllib.error.HTTPError as e:
            ttfb = (time.monotonic() - t0) * 1000
            try:
                body = e.read(cap) if method != "HEAD" else b""
            except Exception:  # noqa: BLE001
                body = b""
            hdrs = {k.lower(): v for k, v in (e.headers.items() if e.headers else [])}
            resp = Resp(url, e.code, hdrs, body, ttfb)
        except (urllib.error.URLError, socket.timeout, TimeoutError, ssl.SSLError, ConnectionError,
                http.client.HTTPException, ValueError, OSError) as e:
            reason = getattr(e, "reason", e)
            resp = Resp(url, 0, {}, b"", error=f"{type(reason).__name__}: {reason}"[:200])
        resp.total_ms = (time.monotonic() - t0) * 1000
        if resp.body[:2] == b"\x1f\x8b":            # gzip body (e.g. sitemap.xml.gz)
            try:
                resp.body = gzip.decompress(resp.body)
            except OSError:
                pass
        self._last = time.monotonic()
        self.count += 1
        self._cache[key] = resp
        return resp

    def follow(self, url: str, max_hops: int = 5, **kw) -> list[Resp]:
        chain = [self.get(url, **kw)]
        while 300 <= chain[-1].status < 400 and chain[-1].location and len(chain) <= max_hops:
            chain.append(self.get(urllib.parse.urljoin(chain[-1].url, chain[-1].location), **kw))
        return chain


def answer(r: Resp) -> str:
    """'HTTP 404', or 'no answer (dns: ...)' when the request never got a status."""
    return f"HTTP {r.status}" if r.status else f"no answer ({error_kind(r)}: {r.error[:120]})"


def error_kind(r: Resp) -> str:
    e = r.error.lower()
    if "getaddrinfo" in e or "name or service" in e or "nodename" in e or "no address" in e:
        return "dns"
    if "ssl" in e or "certificate" in e:
        return "tls"
    if "timed out" in e or "timeout" in e:
        return "timeout"
    return "other"


# ---------------------------------------------------------------------------
# HTML
# ---------------------------------------------------------------------------
class PageParser(HTMLParser):
    SKIP = {"script", "style", "noscript", "template", "svg"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lang = self.dir = self.robots = ""
        self.title, self.titles, self.desc = "", 0, None
        self.og: dict = {}
        self.h1, self.h1_text = 0, ""
        self.headings: list[tuple[int, str]] = []
        self.canonical: list[str] = []
        self.hreflang: dict = {}
        self.jsonld: list[str] = []
        self.text: list[str] = []
        self.links: list[tuple[str, str]] = []
        self.imgs_no_alt = self.imgs = 0
        self.scripts = self.ext_scripts = 0
        self.resources: list[str] = []
        self.details = self.times = 0
        self.app_root = ""
        self._mode, self._skip, self._buf = None, 0, ""
        self._a, self._a_text, self._h = None, "", None

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        rel, name, prop = a.get("rel", "").lower(), a.get("name", "").lower(), a.get("property", "").lower()
        if tag == "html":
            self.lang, self.dir = a.get("lang", "").strip(), a.get("dir", "").strip().lower()
        elif tag == "title" and self._mode is None:
            self._mode, self.titles = "title", self.titles + 1
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self._h = [int(tag[1]), ""]
            if tag == "h1":
                self.h1 += 1
        elif tag == "link" and "canonical" in rel.split():
            self.canonical.append(a.get("href", "").strip())
        elif tag == "link" and "alternate" in rel.split() and a.get("hreflang"):
            self.hreflang[a["hreflang"].strip().lower()] = a.get("href", "").strip()
        elif tag == "link" and "stylesheet" in rel.split():
            self.resources.append(a.get("href", ""))
        elif tag == "meta" and name == "robots":
            self.robots += " " + a.get("content", "").lower()
        elif tag == "meta" and name == "description" and self.desc is None:
            self.desc = a.get("content", "")
        elif tag == "meta" and (prop.startswith("og:") or name.startswith("og:")):
            self.og[prop or name] = a.get("content", "")
        elif tag == "script":
            self.scripts += 1
            if a.get("src"):
                self.ext_scripts += 1
                self.resources.append(a["src"])
            if a.get("type", "").lower() == "application/ld+json":
                self._mode, self._buf = "ld", ""
                return
        elif tag in ("img", "iframe", "source", "video", "audio"):
            if tag == "img":
                self.imgs += 1
                if "alt" not in a:
                    self.imgs_no_alt += 1
            if a.get("src"):
                self.resources.append(a["src"])
        elif tag == "a" and a.get("href") is not None:
            self._a, self._a_text = a.get("href", ""), ""
        elif tag == "details":
            self.details += 1
        elif tag == "time" and a.get("datetime"):
            self.times += 1
        elif tag == "div" and a.get("id") in ("root", "app", "__next", "__nuxt", "svelte") and not self.app_root:
            self.app_root = a["id"]
        if tag in self.SKIP:
            self._skip += 1

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag in self.SKIP and self._skip:
            self._skip -= 1

    def handle_endtag(self, tag):
        if tag == "title" and self._mode == "title":
            self._mode = None
        elif tag == "script" and self._mode == "ld":
            self.jsonld.append(self._buf)
            self._mode = None
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6") and self._h:
            self.headings.append((self._h[0], self._h[1].strip()))
            if self._h[0] == 1 and not self.h1_text:
                self.h1_text = self._h[1].strip()
            self._h = None
        elif tag == "a" and self._a is not None:
            self.links.append((self._a, re.sub(r"\s+", " ", self._a_text).strip()))
            self._a = None
        if tag in self.SKIP and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if self._mode == "title":
            self.title += data
        elif self._mode == "ld":
            self._buf += data
        elif not self._skip:
            self.text.append(data)
            if self._h is not None:
                self._h[1] += data
            if self._a is not None:
                self._a_text += data

    @property
    def visible(self) -> str:
        return re.sub(r"\s+", " ", " ".join(self.text)).strip()


def parse_html(body: str) -> PageParser:
    p = PageParser()
    try:
        p.feed(body)
        p.close()
    except Exception:  # noqa: BLE001  (malformed HTML: keep what was parsed)
        pass
    return p


def jsonld_items(blocks: list[str]) -> tuple[list[dict], list[str], int]:
    """Return (typed objects found anywhere in the blocks, parse errors, blocks missing @context)."""
    items, errors, no_ctx = [], [], 0
    for raw in blocks:
        s = re.sub(r"^\s*(<!--|//\s*<!\[CDATA\[)|(-->|//\s*\]\]>)\s*$", "", raw.strip()).strip()
        if not s:
            errors.append("empty block")
            continue
        try:
            data = json.loads(s)
        except ValueError as e:
            errors.append(str(e)[:80])
            continue
        tops = data if isinstance(data, list) else [data]
        if not all(isinstance(t, dict) and "@context" in t for t in tops):
            no_ctx += 1
        stack = [data]
        while stack:
            x = stack.pop()
            if isinstance(x, list):
                stack.extend(x)
            elif isinstance(x, dict):
                if "@type" in x:
                    items.append(x)
                stack.extend(v for v in x.values() if isinstance(v, (list, dict)))
    return items, errors, no_ctx


def types_of(item: dict) -> list[str]:
    t = item.get("@type", [])
    return [t] if isinstance(t, str) else [x for x in t if isinstance(x, str)]


ORG_TYPES = {"Organization", "Corporation", "LocalBusiness", "OnlineBusiness", "OnlineStore", "NGO",
             "ProfessionalService", "LegalService", "EducationalOrganization", "MedicalOrganization",
             "NewsMediaOrganization", "GovernmentOrganization", "Store", "Restaurant", "FinancialService",
             "SportsOrganization", "Brand"}
PRODUCT_TYPES = {"Product", "SoftwareApplication", "WebApplication", "MobileApplication", "Service",
                 "ProductModel", "Course", "Offer", "FinancialProduct"}


def script_share(text: str, script: str) -> float:
    counts = {k: len(re.findall(rx, text)) for k, rx in SCRIPT_RANGES.items()}
    total = sum(counts.values())
    return counts.get(script, 0) / total if total else 0.0


# ---------------------------------------------------------------------------
# robots.txt (RFC 9309: most specific match wins, Allow wins a tie, * and $ wildcards)
# ---------------------------------------------------------------------------
def parse_robots(text: str) -> dict:
    groups, sitemaps, signals = [], [], []
    cur, agent_run = None, False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        k, v = (x.strip() for x in line.split(":", 1))
        k = k.lower()
        if k == "user-agent":
            if cur is None or not agent_run:
                cur = {"agents": [], "rules": []}
                groups.append(cur)
            cur["agents"].append(v.split("/")[0].strip().lower())
            agent_run = True
        elif k in ("allow", "disallow"):
            agent_run = False
            if cur is not None and not (k == "disallow" and v == ""):
                cur["rules"].append((k == "allow", v))
        elif k == "sitemap":
            sitemaps.append(v)
        elif k == "content-signal":
            signals.append(v)
    return {"groups": groups, "sitemaps": sitemaps, "signals": signals}


def robots_rules(robots: dict, token: str) -> tuple[list, bool]:
    t = token.lower()
    own = [g for g in robots["groups"] if t in g["agents"]]
    use = own or [g for g in robots["groups"] if "*" in g["agents"]]
    return [r for g in use for r in g["rules"]], bool(own)


def robots_allows(rules: list, path: str) -> bool:
    best = None
    for allow, rp in rules:
        end = rp.endswith("$")
        rx = "".join(".*" if c == "*" else re.escape(c) for c in (rp[:-1] if end else rp))
        if re.match("^" + rx + ("$" if end else ""), path):
            if best is None or len(rp) > best[0] or (len(rp) == best[0] and allow):
                best = (len(rp), allow)
    return True if best is None else best[1]


class SiteMixin:
    """Checks that look across all sampled pages. Mixed into Audit."""

    def home(self):
        return self.pages.get("/") or (next(iter(self.pages.values())) if self.pages else None)

    def sitemap_resolve(self):
        cands = [x for x in self.sitemap_urls if self.on_canon(x) and norm_path(x) not in self.sampled]
        if not self.sitemap_urls:
            return
        step = max(1, len(cands) // 3) if cands else 1
        bad, checked = [], 0
        for x in cands[::step][:3]:
            r = self.f.get(self.u(x), max_bytes=65_536)
            checked += 1
            if r.status != 200:
                bad.append(f"{path_of(x)} ({r.status or error_kind(r)}{' → ' + r.location if r.location else ''})")
        bad += [f"{p} (sampled page)" for p in self.sampled
                if any(r["id"] == "page.status" and r["scope"] == p and r["status"] == "fail" for r in self.results)
                and any(norm_path(x) == p for x in self.sitemap_urls)]
        self.add("sitemap.urls-resolve", "site", "fail" if bad else "pass",
                 f"not 200: {', '.join(bad[:4])}" if bad else f"{checked} extra sitemap URLs answer 200")

    def site_checks(self):
        home = self.home()
        items_all = [(path, it) for path, pg in self.pages.items() for it in pg["items"]]
        if not home:
            for cid in ("entity.organization", "entity.sameas", "entity.product", "entity.about", "entity.faq",
                        "entity.contact", "citations.facts", "citations.freshness"):
                self.add(cid, "site", "skip", "no page could be read")
            return
        orgs = [i for i in home["items"] if set(types_of(i)) & ORG_TYPES]
        org = max(orgs, key=len) if orgs else {}
        if not org:
            self.add("entity.organization", "site", "fail", "no Organization (or subtype) in the homepage JSON-LD")
        else:
            miss = [k for k in ("name", "url", "logo") if not org.get(k)]
            self.add("entity.organization", "site", "warn" if miss else "pass",
                     f"{'/'.join(types_of(org))} {org.get('name', '')!r}" + (f"; missing {', '.join(miss)}" if miss else ""))
        same = org.get("sameAs") or []
        same = [same] if isinstance(same, str) else same
        self.add("entity.sameas", "site", "pass" if len(same) >= 2 else "warn",
                 f"{len(same)} sameAs URLs" + (f": {', '.join(same[:3])}" if same else ""))
        prods = sorted({t for _, i in items_all for t in types_of(i) if t in PRODUCT_TYPES})
        self.add("entity.product", "site", "pass" if prods else "warn",
                 ", ".join(prods) if prods else "no Product, SoftwareApplication or Service entity on sampled pages")
        hp = home["p"]
        about = [h for h, t in hp.links if ABOUT_RX.search(urllib.parse.unquote(h)) or ABOUT_RX.search(t)]
        about_ld = any("AboutPage" in types_of(i) for _, i in items_all)
        self.add("entity.about", "site", "pass" if about or about_ld else "warn",
                 f"link: {about[0]}" if about else ("AboutPage JSON-LD" if about_ld else "no about link on the homepage"))
        faq_ld = any("FAQPage" in types_of(i) for _, i in items_all)
        faq_link = [h for h, t in hp.links if FAQ_RX.search(h) or FAQ_RX.search(t)]
        faq_head = [pth for pth, pg in self.pages.items()
                    if pg["p"].details >= 3 or any(FAQ_RX.search(t) for _, t in pg["p"].headings)]
        self.add("entity.faq", "site", "pass" if faq_ld or faq_link or faq_head else "warn",
                 "FAQPage JSON-LD" if faq_ld else (f"link: {faq_link[0]}" if faq_link else
                                                   (f"FAQ section on {faq_head[0]}" if faq_head else "no FAQ content found")))
        contact_ld = any(org.get(k) for k in ("contactPoint", "email", "telephone", "address"))
        contact_link = [h for h, t in hp.links if h.startswith(("mailto:", "tel:")) or CONTACT_RX.search(h) or CONTACT_RX.search(t)]
        self.add("entity.contact", "site", "pass" if contact_ld or contact_link else "warn",
                 "in Organization JSON-LD" if contact_ld else (f"link: {contact_link[0]}" if contact_link else "no contact details or link"))
        sentences = re.split(r"(?<=[.!?؟])\s+|\n", hp.visible)
        facts = [s for s in sentences if 30 <= len(s) <= 300 and re.search(r"[0-9٠-٩]", s)]
        self.add("citations.facts", "site", "pass" if len(facts) >= 3 else "warn",
                 f"{len(facts)} sentences with specific numbers" + (f", e.g. {facts[0][:80]!r}" if facts else ""))
        dated = [pth for pth, pg in self.pages.items()
                 if any(i.get("dateModified") or i.get("datePublished") for i in pg["items"])
                 or pg["p"].times or UPDATED_RX.search(pg["p"].visible)]
        self.add("citations.freshness", "site", "pass" if dated else "warn",
                 f"dates on {len(dated)}/{len(self.pages)} pages" if dated else "no page shows a date")
        self.reciprocal_hreflang()
        self.internal_links()
        self.leak_check()

    def reciprocal_hreflang(self):
        by_url = {self.canon_url(pg["final"]): (pth, pg) for pth, pg in self.pages.items()}
        probs, pairs = [], 0
        for url, (pth, pg) in by_url.items():
            for code, href in pg["p"].hreflang.items():
                target = nurl(href) if href.startswith("http") else ""
                if target in by_url and target != url:
                    pairs += 1
                    back = {nurl(v) for v in by_url[target][1]["p"].hreflang.values() if v.startswith("http")}
                    if url not in back:
                        probs.append(f"{pth} → {by_url[target][0]} ({code}) has no return link")
        if pairs:
            self.add("hreflang.reciprocal", "site", "warn" if probs else "pass",
                     "; ".join(probs[:3]) if probs else f"{pairs} links, all reciprocal")

    def internal_links(self):
        found: dict[str, str] = {}
        hosts = {urllib.parse.urlsplit(self.base).netloc.lower(), urllib.parse.urlsplit(self.canon).netloc.lower()}
        for pth, pg in self.pages.items():
            for href, _ in pg["p"].links:
                href = href.strip()
                if not href or href.startswith(("#", "mailto:", "tel:", "javascript:", "data:")):
                    continue
                full = urllib.parse.urljoin(pg["resp"].url, href).split("#")[0]
                if urllib.parse.urlsplit(full).netloc.lower() in hosts:
                    fetch = self.u(full)
                    if norm_path(path_of(fetch)) not in self.sampled:
                        found.setdefault(fetch, pth)
        limit = int(self.opts.max_link_checks)
        bad = []
        for url, src in list(found.items())[:limit]:
            r = self.f.get(url, method="HEAD")
            if r.status in (403, 405, 501) or r.status == 0:
                r = self.f.get(url, max_bytes=65_536)
            if r.status >= 400 or r.status == 0:
                bad.append(f"{path_of(url)} ({r.status or error_kind(r)}) on {src}")
        n = min(limit, len(found))
        self.add("links.internal", "site", "fail" if bad else "pass",
                 f"{len(bad)}/{n} broken: {'; '.join(bad[:4])}" if bad else f"{n} of {len(found)} unique internal links checked, none broken")

    def leak_check(self):
        hosts = [h.lower() for h in (self.cfg.get("forbidden_hosts") or [])]
        if not hosts:
            self.add("leak.forbidden-hosts", "site", "skip", "no forbidden_hosts in the config")
            return
        hay = {"robots.txt": self.robots_text, "sitemap": self.sitemap_text, "llms.txt": self.llms_text}
        hay.update({pth: pg["body"] for pth, pg in self.pages.items()})
        hits = [f"{h} in {where}" for where, text in hay.items() for h in hosts if h in text.lower()]
        self.add("leak.forbidden-hosts", "site", "fail" if hits else "pass",
                 "; ".join(hits[:5]) if hits else f"none of {len(hosts)} hosts found")

    # -- locale --------------------------------------------------------------
    def locale_checks(self):
        loc = self.cfg.get("locale") or {}
        langs = loc.get("languages") or []
        if not langs:
            return
        primary = (loc.get("primary_language") or langs[0]["code"]).lower()

        def entry_for(path: str) -> dict:
            best, size = langs[0], -1
            for e in langs:
                pre = norm_path(e.get("prefix", "/"))
                if (pre == "/" or path == pre or path.startswith(pre.rstrip("/") + "/")) and len(pre) > size:
                    best, size = e, len(pre)
            return best

        for pth, pg in self.pages.items():
            e = entry_for(pg["final"])
            code, p = e["code"].lower(), pg["p"]
            lang = p.lang.lower()
            self.add("locale.lang-matches", pth, "pass" if lang == code or lang.startswith(code + "-") else "fail",
                     f"lang={p.lang or 'none'!r}, expected {code}")
            want_dir = (e.get("dir") or ("rtl" if code.split("-")[0] in RTL_LANGS else "ltr")).lower()
            got_dir = p.dir or "ltr"
            self.add("locale.dir", pth, "pass" if got_dir == want_dir else "fail", f"dir={got_dir}, expected {want_dir}")
            script = LANG_SCRIPT.get(code.split("-")[0])
            if script:
                share = script_share(p.visible, script)
                dshare = script_share(p.desc or "", script) if p.desc else None
                ok = share >= 0.6 and (dshare is None or dshare >= 0.6)
                self.add("locale.script", pth, "pass" if ok else "fail",
                         f"{share:.0%} {script} letters in the text" +
                         (f", {dshare:.0%} in the meta description" if dshare is not None else ""))
        root = self.pages.get("/") or {}
        if not root:
            r = self.f.get(self.u("/"))
            root = {"p": parse_html(r.text()), "resp": r} if r.status == 200 else {}
        rlang = root["p"].lang.lower() if root else ""
        self.add("locale.primary-at-root", "/", "pass" if rlang.startswith(primary) else "fail",
                 f"/ serves lang={rlang or 'none'!r}, primary is {primary}")
        for e in langs:
            pre = norm_path(e.get("prefix", "/"))
            if pre == "/":
                continue
            pg = self.pages.get(pre)
            if pg:
                tp, ok_status = pg["p"], True
            else:
                r = self.f.get(self.u(pre))
                ok_status, tp = r.status == 200, parse_html(r.text()) if r.status == 200 else None
            if not ok_status or tp is None:
                self.add("locale.twins", pre, "fail", f"{pre} does not answer 200 (English or other twins must be real URLs)")
                continue
            same_text = root and tp.visible == root["p"].visible
            ok = tp.lang.lower().startswith(e["code"].lower()) and not same_text
            self.add("locale.twins", pre, "pass" if ok else "fail",
                     f"lang={tp.lang!r}" + ("; same text as / (a client-side switch?)" if same_text else ""))
        if loc.get("check_accept_language", True) and root:
            diffs = []
            for e in langs:
                code = e["code"].lower()
                if code == primary:
                    continue
                r = self.f.get(self.u("/"), headers={"Accept-Language": code})
                if 300 <= r.status < 400:
                    diffs.append(f"Accept-Language {code} → {r.status} {r.location}")
                elif r.status == 200:
                    lang = parse_html(r.text()).lang.lower()
                    if lang != rlang:
                        diffs.append(f"Accept-Language {code} → lang={lang!r}")
            self.add("locale.accept-language", "/", "warn" if diffs else "pass",
                     "; ".join(diffs) + "; crawlers send no preference, so they only ever see one version"
                     if diffs else "same page for every Accept-Language")

    # -- one price -------------------------------------------------------------
    def price_check(self):
        pr = self.cfg.get("pricing") or {}
        if not pr:
            return
        cur = str(pr.get("currency", "USD")).upper()
        tokens = pr.get("tokens") or CURRENCY_TOKENS.get(cur, [cur])
        tok = "|".join(re.escape(t) for t in sorted(tokens, key=len, reverse=True))
        num = r"[0-9٠-٩۰-۹]{1,3}(?:[,٬][0-9٠-٩۰-۹]{3})+(?:[.٫][0-9٠-٩۰-۹]+)?|[0-9٠-٩۰-۹]+(?:[.٫][0-9٠-٩۰-۹]+)?"
        rx = re.compile(rf"(?:{tok})\s?({num})|({num})\s?(?:{tok})")

        def amounts(text: str) -> set[str]:
            return {norm_amount(a or b) for a, b in rx.findall(text)}

        sources: dict[str, set[str]] = {}
        for pth, pg in self.pages.items():
            vals = set()
            for it in pg["items"]:
                if str(it.get("priceCurrency", cur)).upper() != cur:
                    continue
                for k in ("price", "lowPrice", "highPrice"):
                    if it.get(k) not in (None, ""):
                        vals.add(norm_amount(it[k]))
            if vals:
                sources[f"JSON-LD {pth}"] = vals
        for pth in pr.get("pages") or []:
            pth = norm_path(pth)
            pg = self.pages.get(pth)
            text = pg["p"].visible if pg else ""
            if not pg:
                r = self.f.get(self.u(pth))
                text = parse_html(r.text()).visible if r.status == 200 else ""
            if amounts(text):
                sources[f"text {pth}"] = amounts(text)
        if self.llms_text and amounts(self.llms_text):
            sources["llms.txt"] = amounts(self.llms_text)
        expected = {norm_amount(x) for x in pr.get("expected") or []}
        shown = "; ".join(f"{k}: {', '.join(sorted(v, key=float))}" for k, v in sources.items())
        if not sources:
            self.add("price.consistency", "site", "skip", f"no {cur} prices found in JSON-LD, pricing pages or llms.txt")
        elif expected:
            odd = {k: v - expected for k, v in sources.items() if v - expected}
            self.add("price.consistency", "site", "fail" if odd else "pass",
                     ("unexpected " + "; ".join(f"{k}: {', '.join(sorted(v, key=float))}" for k, v in odd.items())
                      + f" (expected {', '.join(sorted(expected, key=float))} {cur})") if odd else shown)
        elif len(sources) < 2:
            self.add("price.consistency", "site", "skip", f"only one source publishes prices ({shown})")
        else:
            common = set.intersection(*sources.values())
            self.add("price.consistency", "site", "pass" if common else "fail",
                     shown if common else f"no price in common, so two price lists are live: {shown}")


# ---------------------------------------------------------------------------
# URL helpers
# ---------------------------------------------------------------------------
def path_of(url: str) -> str:
    s = urllib.parse.urlsplit(url)
    return (s.path or "/") + (f"?{s.query}" if s.query else "")


def nurl(url: str) -> str:
    """Normalise for comparison: lower-case host, no trailing slash (except root), keep query."""
    s = urllib.parse.urlsplit(url.strip())
    path = s.path or "/"
    if path != "/":
        path = path.rstrip("/")
    return f"{s.scheme.lower()}://{s.netloc.lower()}{path}" + (f"?{s.query}" if s.query else "")


def norm_path(p: str) -> str:
    if p.startswith(("http://", "https://")):
        p = path_of(p)
    return "/" + p.lstrip("/") if p != "/" else "/"


ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹٫٬", "01234567890123456789.,")


def norm_amount(x) -> str:
    try:
        v = float(str(x).translate(ARABIC_DIGITS).replace(",", ""))
    except ValueError:
        return str(x)
    return f"{v:.2f}".rstrip("0").rstrip(".")


DEFAULT_POLICY = {"search": "allow", "user": "allow", "training": "any"}
ABOUT_RX = re.compile(r"about|a-propos|%C3%A0-propos|à-propos|qui-sommes|who-we-are|our-story|company|ueber-uns|"
                      r"über-uns|nosotros|chi-siamo|sobre|من نحن|من-نحن|%D9%85%D9%86-%D9%86%D8%AD%D9%86|عن ", re.I)
FAQ_RX = re.compile(r"\bfaqs?\b|frequently asked|questions fréquentes|preguntas frecuentes|الأسئلة الشائعة|"
                    r"أسئلة شائعة|häufige fragen", re.I)
CONTACT_RX = re.compile(r"contact|kontakt|contacto|اتصل|تواصل", re.I)
UPDATED_RX = re.compile(r"last updated|updated on|\bupdated\b|mis à jour|آخر تحديث|تم التحديث|aktualisiert|actualizado",
                        re.I)


# ---------------------------------------------------------------------------
# The audit
# ---------------------------------------------------------------------------
class Audit(SiteMixin):
    def __init__(self, cfg: dict, fetcher: Fetcher, base: str | None, opts: argparse.Namespace):
        self.cfg, self.f, self.opts = cfg, fetcher, opts
        self.canon = cfg["canonical_host"].rstrip("/")
        self.base = (base or self.canon).rstrip("/")
        self.preview = nurl(self.base) != nurl(self.canon)
        self.skip_patterns = cfg.get("skip_checks") or []
        self.results: list[dict] = []
        self.pages: dict = {}
        self.bots: list[dict] = []
        self.robots = {"groups": [], "sitemaps": [], "signals": []}
        self.robots_text = self.sitemap_text = self.llms_text = ""
        self.robots_5xx = False
        self.sitemap_urls: list[str] = []
        self.sampled: list[str] = []

    # -- plumbing ----------------------------------------------------------
    def add(self, cid: str, scope: str, status: str, detail: str):
        if any(fnmatch.fnmatch(cid, p) for p in self.skip_patterns):
            status, detail = "skip", "skipped by config (skip_checks)"
        self.results.append({"id": cid, "scope": scope, "category": check_meta(cid)[0],
                             "status": status, "detail": detail})

    def u(self, path_or_url: str) -> str:
        """The URL to fetch. In preview mode canonical-host URLs are mapped onto the preview base."""
        if path_or_url.startswith(("http://", "https://")):
            if self.preview and self.on_canon(path_or_url):
                return self.base + path_of(path_or_url)
            return path_or_url
        return self.base + norm_path(path_or_url)

    def on_canon(self, url: str) -> bool:
        s = urllib.parse.urlsplit(url.strip())
        return f"{s.scheme.lower()}://{s.netloc.lower()}" == origin(self.canon)

    def canon_url(self, path: str) -> str:
        return nurl(self.canon + norm_path(path))

    # -- run ---------------------------------------------------------------
    def run(self, paths: list[str] | None = None) -> None:
        self.site_files()
        self.domain_checks()
        self.ai_checks()
        self.llms_checks()
        self.sampled = paths if paths is not None else self.sample_paths()
        for p in self.sampled:
            self.page_checks(p)
        self.sitemap_resolve()
        self.site_checks()
        self.locale_checks()
        self.price_check()

    # -- robots.txt, sitemap, 404 ------------------------------------------
    def site_files(self):
        r = self.f.get(self.u("/robots.txt"))
        if r.status == 200 and not r.looks_html():
            self.robots_text = r.text()
            self.robots = parse_robots(self.robots_text)
            st = "pass" if "text/plain" in r.ctype else "warn"
            self.add("robots.served", "site", st, f"HTTP 200, {r.ctype or 'no content-type'}")
        elif r.status == 200:
            self.add("robots.served", "site", "fail", "HTTP 200 but the body is HTML (an app shell or "
                     "catch-all page), so crawlers find no rules and no Sitemap line")
        elif r.status in (404, 410):
            self.add("robots.served", "site", "fail", f"HTTP {r.status}: crawlers treat everything as allowed, "
                     "but there is no Sitemap line and no stated AI-crawler policy")
        elif r.status >= 500:
            self.robots_5xx = True
            self.add("robots.served", "site", "fail", f"HTTP {r.status}: Google treats a 5xx robots.txt "
                     "as 'disallow everything' until it recovers")
        elif r.status == 0:
            self.add("robots.served", "site", "fail", answer(r))
        else:
            self.add("robots.served", "site", "fail", f"HTTP {r.status}")

        sm = self.robots["sitemaps"]
        if sm and all(s.startswith(("http://", "https://")) for s in sm):
            self.add("robots.sitemap-line", "site", "pass", ", ".join(sm[:3]))
        else:
            self.add("robots.sitemap-line", "site", "warn",
                     "no Sitemap: line" if not sm else f"relative Sitemap URL ({sm[0]}); it must be absolute")
        if self.robots_text:
            star_rules, _ = robots_rules(self.robots, "*")
            blocked = not robots_allows(star_rules, "/")
            self.add("robots.not-blocking-all", "site", "fail" if blocked else "pass",
                     "User-agent: * is disallowed from / (the whole site)" if blocked else "/ is allowed for *")
            n = sum("*" in g["agents"] for g in self.robots["groups"])
            self.add("robots.one-star-group", "site", "pass" if n == 1 else "warn",
                     f"{n} User-agent: * groups" + ("; crawlers merge or pick them differently" if n > 1 else ""))

        cands = [s for s in sm if s.startswith(("http://", "https://"))] or [self.canon + "/sitemap.xml"]
        r = self.f.get(self.u(cands[0]), max_bytes=15_000_000)
        kind, locs, lastmods, err = parse_sitemap(r.body) if r.status == 200 else (None, [], 0, answer(r))
        note = ""
        if kind == "sitemapindex":
            children, locs, lastmods = locs, [], 0
            for child in children[:2]:
                cr = self.f.get(self.u(child), max_bytes=15_000_000)
                ck, cl, cm, _ = parse_sitemap(cr.body) if cr.status == 200 else (None, [], 0, "")
                locs += cl
                lastmods += cm
            note = f" (index of {len(children)} sitemaps; read the first {min(2, len(children))})"
        self.sitemap_text = r.text()[:2_000_000] if r.status == 200 else ""
        self.sitemap_urls = locs
        if kind in ("urlset", "sitemapindex") and locs:
            self.add("sitemap.valid", "site", "pass", f"{len(locs)} URLs{note}")
            off = [x for x in locs if not self.on_canon(x)]
            self.add("sitemap.same-host", "site", "fail" if off else "pass",
                     f"{len(off)} URLs off {self.canon}: {', '.join(off[:3])}" if off else f"all on {self.canon}")
            self.add("sitemap.lastmod", "site", "pass" if lastmods >= len(locs) else "warn",
                     f"{lastmods}/{len(locs)} URLs have lastmod")
        else:
            why = err or ("HTML instead of XML" if r.looks_html() else "no <loc> entries")
            self.add("sitemap.valid", "site", "fail", f"{cands[0]}: {why}")

        junk = "/seo-geo-audit-404-" + "".join(random.choices(string.ascii_lowercase, k=8))
        r = self.f.get(self.u(junk), max_bytes=200_000)
        if r.status in (404, 410):
            st, d = "pass", f"HTTP {r.status}"
        elif r.status == 200:
            st, d = "fail", "HTTP 200 for a URL that does not exist (soft 404): every typo becomes an indexable page"
        elif 300 <= r.status < 400:
            st, d = "warn", f"HTTP {r.status} to {r.location}: redirecting unknown URLs is treated as a soft 404"
        else:
            st, d = "warn", answer(r)
        self.add("status.real-404", "site", st, d)

    # -- domains -------------------------------------------------------------
    def domain_checks(self):
        if self.preview or self.opts.skip_domains:
            why = "preview base" if self.preview else "--skip-domains"
            for cid in ("https.redirect", "https.hsts", "redirects.alt-hosts", "redirects.home-direct"):
                self.add(cid, "site", "skip", f"skipped ({why})")
            return
        host = urllib.parse.urlsplit(self.canon).netloc
        probe = "/robots.txt?probe=1"
        want = self.canon + probe
        r = self.f.get(f"http://{host}{probe}")
        if r.status in (301, 308) and r.location == want:
            self.add("https.redirect", "site", "pass", f"http → {r.status} {want}")
        elif r.status in (302, 307) and r.location == want:
            self.add("https.redirect", "site", "warn", f"temporary {r.status}; use 301 or 308")
        elif r.status == 0:
            self.add("https.redirect", "site", "warn", f"http:// does not answer ({error_kind(r)})")
        else:
            self.add("https.redirect", "site", "fail", f"http:// answered {r.status} {r.location or ''}".strip())
        home = self.f.follow(self.canon + "/")
        hsts = home[0].header("strict-transport-security")
        self.add("https.hsts", "site", "pass" if "max-age" in hsts.lower() else "warn", hsts or "no HSTS header")
        if home[0].status == 0:
            self.add("redirects.home-direct", "site", "warn", answer(home[0]))
        elif len(home) == 1 and home[0].status == 200:
            self.add("redirects.home-direct", "site", "pass", f"200 in {home[0].ttfb_ms:.0f} ms")
        else:
            hops = " → ".join(f"{x.status}" + (f" {x.location}" if x.location else "") for x in home)
            self.add("redirects.home-direct", "site", "warn", f"chain: {hops}")
        alts = self.cfg.get("alt_hosts")
        if alts is None:
            swap = host[4:] if host.startswith("www.") else "www." + host
            alts = [f"https://{swap}", f"http://{swap}"]
        for alt in alts:
            r = self.f.get(alt.rstrip("/") + probe)
            if r.status in (301, 308) and r.location == want:
                st, d = "pass", f"{r.status} → {want}"
            elif r.status == 0 and error_kind(r) == "dns":
                st, d = "skip", "host does not resolve (fine if you never published it)"
            elif r.status == 0 and error_kind(r) == "tls":
                st, d = "fail", f"bad TLS certificate: {r.error}"
            elif r.status in (302, 307):
                st, d = "warn", f"temporary {r.status} → {r.location}; use 301 or 308"
            elif 300 <= r.status < 400:
                st, d = "fail", f"{r.status} → {r.location} (expected {want}: same path and query)"
            else:
                st, d = "fail", f"{answer(r)} instead of a redirect (a duplicate site)"
            self.add("redirects.alt-hosts", alt, st, d)

    # -- AI crawlers -------------------------------------------------------
    def ai_checks(self):
        policy = {**DEFAULT_POLICY, **(self.cfg.get("ai_policy") or {})}
        for token, vendor, role, doc in AI_BOTS:
            rules, own = robots_rules(self.robots, token)
            root = robots_allows(rules, "/") and not self.robots_5xx
            disallows = [p for a, p in rules if not a and p]
            verdict = "blocked" if not root else ("partial" if disallows else "allowed")
            want = policy.get(ROLE_POLICY_KEY[role], "any")
            if want == "allow":
                st = "pass" if verdict != "blocked" else "fail"
            elif want == "block":
                st = "pass" if verdict == "blocked" else "fail"
            else:
                st = "info"
            src = "own group" if own else ("* group" if self.robots_text else "no robots.txt")
            self.add(f"ai.robots.{token}", "site", st, f"{verdict} ({src}); policy {want}; {ROLE_NOTE[role]}")
            fetch = "n/a"
            if role != "control" and not self.opts.no_bot_probes:
                r = self.f.get(self.u("/"), ua=f"Mozilla/5.0 (compatible; {token}/1.0; seo-geo-audit probe)",
                               max_bytes=200_000)
                fetch = str(r.status or error_kind(r))
                if want == "block" or verdict == "blocked":
                    fst = "info"
                else:
                    fst = "pass" if r.status == 200 else "warn"
                d = answer(r)
                if fst == "warn" and r.status in (401, 403, 406, 429, 503):
                    d += "; a CDN or WAF may be blocking this token. Real crawlers come from verified IPs: " \
                         "confirm in your bot settings and server logs"
                self.add(f"ai.fetch.{token}", "site", fst, d)
            self.bots.append({"token": token, "vendor": vendor, "role": role, "robots": verdict,
                              "policy": want, "fetch": fetch, "doc": doc})
        usage = [g for g in self.robots["groups"] if "__usage_ai-training" in g["agents"]]
        bits = [f"Content-Signal: {s}" for s in self.robots["signals"]]
        if usage:
            bits.append("__usage_ai-training group: " + ("disallow /" if not robots_allows(usage[0]["rules"], "/")
                                                         else "allow /"))
        self.add("ai.usage-signals", "site", "info", "; ".join(bits) or "none found")

    # -- llms.txt ------------------------------------------------------------
    def llms_checks(self):
        r = self.f.get(self.u("/llms.txt"), max_bytes=1_000_000)
        if r.status != 200 or r.looks_html():
            why = "HTML fallback (the app serves its shell for every path)" if r.status == 200 else \
                answer(r)
            self.add("llms.present", "site", "warn", f"no llms.txt: {why}")
            for cid in ("llms.h1", "llms.summary", "llms.links", "llms.brand"):
                self.add(cid, "site", "skip", "no llms.txt")
            return
        txt = self.llms_text = r.text().lstrip("﻿")
        ok_type = any(t in r.ctype for t in ("text/plain", "text/markdown", "text/x-markdown"))
        self.add("llms.present", "site", "pass" if ok_type else "warn", f"HTTP 200, {r.ctype or 'no content-type'}")
        lines = [x for x in txt.splitlines() if x.strip()]
        self.add("llms.h1", "site", "pass" if lines and lines[0].startswith("# ") else "warn",
                 f"first line: {lines[0][:60]!r}" if lines else "empty file")
        head = txt.split("\n## ", 1)[0]
        self.add("llms.summary", "site", "pass" if re.search(r"(?m)^>\s*\S", head) else "warn",
                 "blockquote summary found" if re.search(r"(?m)^>\s*\S", head) else "no > summary under the H1")
        links = re.findall(r"(?m)^\s*[-*]\s*\[[^\]]+\]\(([^)\s]+)\)", txt)
        h2 = re.search(r"(?m)^## ", txt)
        if not links or not h2:
            self.add("llms.links", "site", "warn", f"{len(links)} list links, {'an' if h2 else 'no'} H2 section")
        else:
            bm = re.search(r"(?m)^Base URL:\s*(\S+)", txt)
            root = bm.group(1).rstrip("/") + "/" if bm else self.canon + "/llms.txt"
            bad = []
            for link in links[:3]:
                lr = self.f.get(self.u(urllib.parse.urljoin(root, link)), method="HEAD")
                if lr.status in (403, 405, 501) or lr.status == 0:
                    lr = self.f.get(self.u(urllib.parse.urljoin(root, link)), max_bytes=65_536)
                if lr.status >= 400 or lr.status == 0:
                    bad.append(f"{link} ({lr.status or error_kind(lr)})")
            self.add("llms.links", "site", "warn" if bad else "pass",
                     f"{len(links)} links; broken: {', '.join(bad)}" if bad else f"{len(links)} links; first 3 resolve")
        names = self.cfg.get("brand_names") or []
        if names:
            missing = [n for n in names if n.lower() not in txt.lower()]
            self.add("llms.brand", "site", "warn" if missing else "pass",
                     f"missing: {', '.join(missing)}" if missing else "names the brand")
        else:
            self.add("llms.brand", "site", "skip", "no brand_names in the config")

    # -- sampling ------------------------------------------------------------
    def sample_paths(self) -> list[str]:
        paths = list(dict.fromkeys(norm_path(p) for p in (self.cfg.get("urls") or ["/"])))
        n = int(self.cfg.get("sitemap_sample", 3))
        same = [x for x in self.sitemap_urls if self.on_canon(x)]
        if n > 0 and same:
            step = max(1, len(same) // n)
            for x in same[::step][:n]:
                if norm_path(x) not in paths:
                    paths.append(norm_path(x))
        paths = paths[: int(self.opts.max_pages or self.cfg.get("max_pages", 8))]
        if not self.opts.ignore_robots and self.robots_text:
            star, _ = robots_rules(self.robots, "*")
            kept = []
            for p in paths:
                if robots_allows(star, p):
                    kept.append(p)
                else:
                    self.add("page.status", p, "skip", "disallowed for * in robots.txt (use --ignore-robots on your own site)")
            paths = kept
        return paths

    # -- one page ------------------------------------------------------------
    def page_checks(self, path: str):
        chain = self.f.follow(self.u(path))
        first, last = chain[0], chain[-1]
        if first.status == 200:
            self.add("page.status", path, "pass", f"200 in {first.ttfb_ms:.0f} ms")
        elif 300 <= first.status < 400 and last.status == 200:
            self.add("page.status", path, "warn", f"{first.status} → {path_of(last.url)}; link to the final URL")
        else:
            self.add("page.status", path, "fail", answer(last) +
                     (f" after {len(chain) - 1} redirects" if len(chain) > 1 else ""))
        if last.status != 200 or not last.looks_html():
            return
        body = last.text()
        p = parse_html(body)
        items, errs, no_ctx = jsonld_items(p.jsonld)
        final = path_of(last.url)
        self.pages[path] = {"resp": last, "p": p, "items": items, "final": final, "body": body}
        me = self.canon_url(final)
        robots_meta, xrt = p.robots, last.header("x-robots-tag").lower()
        noindex = re.search(r"\b(noindex|none)\b", robots_meta) or "noindex" in xrt
        self.add("page.indexable", path, "fail" if noindex else "pass",
                 f"noindex ({'X-Robots-Tag' if 'noindex' in xrt else 'meta robots'})" if noindex else "indexable")
        both = (robots_meta + " " + xrt).replace(" ", "")
        nosnip = "nosnippet" in both or "max-snippet:0" in both
        self.add("page.snippets", path, "fail" if nosnip else "pass",
                 "nosnippet or max-snippet:0 set" if nosnip else "snippets allowed")
        t = re.sub(r"\s+", " ", p.title).strip()
        if not t:
            self.add("page.title", path, "fail", "missing")
        elif p.titles > 1:
            self.add("page.title", path, "warn", f"{p.titles} <title> tags")
        else:
            self.add("page.title", path, "pass" if 10 <= len(t) <= 65 else "warn", f"{len(t)} chars: {t[:70]!r}")
        d = re.sub(r"\s+", " ", p.desc or "").strip()
        if not d:
            self.add("page.description", path, "fail", "missing")
        else:
            self.add("page.description", path, "pass" if 50 <= len(d) <= 170 else "warn", f"{len(d)} chars")
        self.add("page.h1", path, "pass" if p.h1 == 1 else ("fail" if p.h1 == 0 else "warn"),
                 f"{p.h1} h1" + (f": {p.h1_text[:60]!r}" if p.h1_text else ""))
        levels = [lv for lv, _ in p.headings]
        jumps = [f"h{a}→h{b}" for a, b in zip(levels, levels[1:]) if b - a > 1]
        self.add("page.heading-order", path, "warn" if jumps or not levels else "pass",
                 "no headings" if not levels else (f"skips: {', '.join(jumps[:3])}" if jumps else f"{len(levels)} headings in order"))
        c = p.canonical
        if not c:
            self.add("page.canonical", path, "fail", "missing")
        elif len(c) > 1:
            self.add("page.canonical", path, "fail", f"{len(c)} canonical tags")
        elif not c[0].startswith(("http://", "https://")):
            self.add("page.canonical", path, "fail", f"relative: {c[0]}")
        elif not self.on_canon(c[0]):
            self.add("page.canonical", path, "fail", f"points off the canonical host: {c[0]}")
        elif nurl(c[0]) != me:
            self.add("page.canonical", path, "warn", f"points at another page: {c[0]} (right for duplicates only)")
        else:
            self.add("page.canonical", path, "pass", c[0])
        self.add("page.lang", path, "pass" if p.lang else "fail", f"lang={p.lang!r}" if p.lang else "no lang attribute")
        og, miss = p.og, []
        for k in ("og:title", "og:description"):
            if not og.get(k):
                miss.append(k)
        if not og.get("og:image", "").startswith("https://"):
            miss.append("og:image (absolute https)")
        if og.get("og:url") and nurl(og["og:url"]) != nurl(c[0] if c else me):
            miss.append(f"og:url ≠ canonical ({og['og:url']})")
        self.add("page.og", path, "warn" if miss else "pass", ("missing or wrong: " + ", ".join(miss)) if miss else "complete")
        if not p.jsonld:
            self.add("page.jsonld", path, "warn", "no JSON-LD")
        elif errs:
            self.add("page.jsonld", path, "fail", f"{len(errs)}/{len(p.jsonld)} blocks do not parse: {errs[0]}")
        elif no_ctx:
            self.add("page.jsonld", path, "warn", f"{no_ctx} block(s) without @context")
        else:
            tps = sorted({t for i in items for t in types_of(i)})
            self.add("page.jsonld", path, "pass", f"{len(p.jsonld)} blocks: {', '.join(tps[:8])}")
        self.hreflang_check(path, p, me)
        n, mn = len(p.visible), int(self.cfg.get("min_text", 500))
        hint = f"; looks like a client-rendered shell (div#{p.app_root})" if p.app_root and n < mn else ""
        self.add("page.ssr-text", path, "pass" if n >= mn else "fail", f"{n} visible characters without JavaScript (min {mn}){hint}")
        if p.imgs:
            self.add("page.img-alt", path, "warn" if p.imgs_no_alt else "pass", f"{p.imgs_no_alt}/{p.imgs} images without alt")
        if last.url.startswith("https://"):
            mixed = [x for x in p.resources if x.startswith("http://")]
            self.add("page.mixed-content", path, "warn" if mixed else "pass",
                     f"{len(mixed)} http:// resources: {', '.join(mixed[:2])}" if mixed else "none")
        kb = len(last.body) / 1024
        self.add("page.weight", path, "warn" if kb > 500 else "pass",
                 f"{kb:.0f} KB HTML (uncompressed), {p.scripts} script tags ({p.ext_scripts} external)")
        self.add("page.ttfb", path, "warn" if last.ttfb_ms > 800 else "pass", f"{last.ttfb_ms:.0f} ms (one sample from this machine)")

    def hreflang_check(self, path: str, p: PageParser, me: str):
        langs = [x["code"].lower() for x in ((self.cfg.get("locale") or {}).get("languages") or [])]
        hl = p.hreflang
        if not hl:
            if len(langs) > 1:
                self.add("page.hreflang", path, "warn", f"no hreflang; the config lists {len(langs)} languages "
                         "(fine only if this page has no translation)")
            return
        errors, notes = [], []
        missing = [c for c in langs if not any(k == c or k.startswith(c + "-") for k in hl)]
        if missing:
            notes.append("no " + ", ".join(missing) + " (fine only if no such twin exists)")
        if "x-default" not in hl:
            notes.append("no x-default")
        rel = [k for k, v in hl.items() if not v.startswith(("http://", "https://"))]
        if rel:
            errors.append("relative URLs for " + ", ".join(rel))
        if me not in {nurl(v) for v in hl.values() if v.startswith("http")}:
            errors.append("does not list this URL (hreflang must include the page itself)")
        probs = errors + notes
        st = "fail" if errors else ("warn" if notes else "pass")
        self.add("page.hreflang", path, st, "; ".join(probs) if probs else ", ".join(sorted(hl)))


def parse_sitemap(body: bytes) -> tuple[str | None, list[str], int, str]:
    try:
        root = ET.fromstring(body)
    except ET.ParseError as e:
        return None, [], 0, f"XML error: {e}"
    kind, locs, lastmods = root.tag.split("}")[-1], [], 0
    for child in root:
        names = {c.tag.split("}")[-1]: (c.text or "").strip() for c in child}
        if names.get("loc"):
            locs.append(names["loc"])
        if names.get("lastmod"):
            lastmods += 1
    return kind, locs, lastmods, ""


# ---------------------------------------------------------------------------
# Backlog CSV -> tickets
# ---------------------------------------------------------------------------
DONE = {"done", "closed", "shipped", "fixed", "resolved", "complete", "completed", "merged"}


def _split(s: str) -> list[str]:
    return [x for x in re.split(r"[;,\s]+", s or "") if x]


def load_backlog(path: Path) -> list[dict]:
    rows = []
    with open(path, encoding="utf-8-sig", newline="") as fh:
        for raw in csv.DictReader(fh):
            r = {(k or "").strip().lower(): (v or "").strip() for k, v in raw.items()}
            if r.get("id"):
                rows.append({"id": r["id"], "title": r.get("title", ""), "priority": r.get("priority", ""),
                             "phase": r.get("phase", ""), "depends_on": _split(r.get("depends_on", "")),
                             "status": r.get("status", ""), "checks": _split(r.get("checks", "")),
                             "target_url": norm_path(r["target_url"]) if r.get("target_url") else ""})
    return rows


def _match(pattern: str, r: dict) -> float:
    if pattern.startswith("cat:"):
        return 1.0 if r["category"] == pattern[4:] else 0.0
    if pattern == r["id"]:
        return 3.0
    return 2.0 + len(pattern) / 1000 if fnmatch.fnmatchcase(r["id"], pattern) else 0.0


class TicketMap:
    """Failing check -> ticket id. Page-bound rows (target_url) win; then exact id, glob, cat:<category>."""

    def __init__(self, rows: list[dict], cfg_map: dict):
        self.rows, self.cfg_map = rows, cfg_map or {}
        self.by_id = {r["id"]: r for r in rows}

    def ticket_for(self, r: dict) -> str:
        best, tid = 0.0, ""
        for row in self.rows:
            if row["target_url"]:
                if r["scope"] != row["target_url"]:
                    continue
                score = 10.0 if (not row["checks"] and r["id"] == "page.status") else \
                    max([10 + _match(p, r) for p in row["checks"] if _match(p, r)] or [0])
            else:
                score = max([_match(p, r) for p in row["checks"]] or [0])
            if score > best:
                best, tid = score, row["id"]
        if tid:
            return tid
        for pat, t in sorted(self.cfg_map.items(), key=lambda kv: -len(kv[0])):
            if _match(pat, r):
                return t
        return ""


def ticket_view(now: list[dict], base: list[dict] | None, tm: TicketMap) -> dict:
    fail_now: dict[str, list] = {}
    for r in now:
        if r["status"] in BAD and (t := tm.ticket_for(r)):
            fail_now.setdefault(t, []).append(r)
    fail_base = {tm.ticket_for(r) for r in (base or []) if r["status"] in BAD} - {""}
    phase_order: dict[str, int] = {}
    for row in tm.rows:
        phase_order.setdefault(row["phase"], len(phase_order))

    def state(tid: str) -> str:
        row = tm.by_id.get(tid)
        if row and row["status"].lower() in DONE:
            return "done"
        if tid in fail_now:
            return "open"
        if tid in fail_base:
            return "fixed by checks"
        return "no status"

    open_rows = []
    for tid, rs in fail_now.items():
        row = tm.by_id.get(tid) or {"id": tid, "title": "(ticket_map)", "priority": "", "phase": "", "depends_on": []}
        blockers = [d for d in row["depends_on"] if state(d) not in ("done", "fixed by checks")]
        open_rows.append({**row, "n": len(rs), "fails": sum(x["status"] == "fail" for x in rs),
                          "ids": sorted({x["id"] for x in rs}), "blockers": blockers})

    def prio(p: str) -> int:
        m = re.search(r"\d+", p or "")
        return int(m.group()) if m else 9

    open_rows.sort(key=lambda x: (phase_order.get(x["phase"], 99), prio(x["priority"]), x["id"]))
    fixed = sorted(t for t in fail_base if t not in fail_now)
    return {"open": open_rows, "fixed": fixed, "state": state}


# ---------------------------------------------------------------------------
# Diff, summary, report
# ---------------------------------------------------------------------------
def rkey(r: dict) -> str:
    return f"{r['id']}@{r['scope']}"


def summarize(results: list[dict]) -> dict:
    c = {k: 0 for k in ("pass", "warn", "fail", "info", "skip")}
    for r in results:
        c[r["status"]] = c.get(r["status"], 0) + 1
    scored = c["pass"] + c["warn"] + c["fail"]
    c["total"] = len(results)
    c["pass_rate"] = round(100 * c["pass"] / scored, 1) if scored else 0.0
    return c


def diff(base: list[dict], now: list[dict]) -> dict:
    b, n = {rkey(r): r for r in base}, {rkey(r): r for r in now}
    out = {"fixed": [], "regressed": [], "worse": [], "improved": [], "new": [], "gone": []}
    for k, r in n.items():
        if k not in b:
            out["new"].append(r)
            continue
        bs, ns = b[k]["status"], r["status"]
        if bs in BAD and ns == "pass":
            out["fixed"].append(r)
        elif bs == "pass" and ns in BAD:
            out["regressed"].append(r)
        elif bs == "warn" and ns == "fail":
            out["worse"].append(r)
        elif bs == "fail" and ns == "warn":
            out["improved"].append(r)
    out["gone"] = [r for k, r in b.items() if k not in n]
    return out


def esc(s) -> str:
    return str(s).replace("|", "\\|").replace("\n", " ")


ORDER = {"fail": 0, "warn": 1, "info": 2, "skip": 3, "pass": 4}


def line(r: dict, tm: TicketMap | None) -> str:
    t = tm.ticket_for(r) if tm else ""
    title = tm.by_id.get(t, {}).get("title", "") if (tm and t) else ""
    scope = "" if r["scope"] == "site" else f" `{r['scope']}`"
    return f"- **{r['status'].upper()}** `{r['id']}`{scope}: {esc(r['detail'])}" + (f" → **{t}** {title}" if t else "")


def render_report(run: dict, base_run: dict | None, d: dict | None, tm: TicketMap | None) -> str:
    s = run["summary"]
    mode = "recheck" if base_run else "audit"
    L = [f"# SEO & GEO {mode}: {run['name']} ({run['canonical_host']})", ""]
    meta = f"{run['timestamp'][:16].replace('T', ' ')} · {len(run['sampled_paths'])} pages · {run['requests']} requests"
    if run["preview"]:
        meta += f" · fetched from preview base {run['base']} (domain checks skipped)"
    L += [meta, ""]
    if base_run:
        bs = base_run["summary"]
        L += [f"Compared with the baseline of {base_run['timestamp'][:10]}, on the same URLs.", "",
              "| | Baseline | Now |", "|---|---|---|",
              f"| Pass rate | {bs['pass_rate']}% | {s['pass_rate']}% |",
              f"| Pass / warn / fail | {bs['pass']} / {bs['warn']} / {bs['fail']} | {s['pass']} / {s['warn']} / {s['fail']} |",
              f"| Fixed since baseline | | {len(d['fixed'])} |",
              f"| Regressed | | {len(d['regressed']) + len(d['worse'])} |", ""]
    else:
        L += ["| Pass rate | Pass | Warn | Fail | Info | Skip |", "|---|---|---|---|---|---|",
              f"| {s['pass_rate']}% | {s['pass']} | {s['warn']} | {s['fail']} | {s['info']} | {s['skip']} |", ""]
        if run.get("baseline_written"):
            L += ["This run is now the **baseline**. Run `recheck` after changes ship to see what moved.", ""]
    if d:
        if d["regressed"] or d["worse"]:
            L += ["## Regressions: fix these first", ""] + [line(r, tm) for r in d["regressed"] + d["worse"]] + [""]
        L += ["## Fixed since the baseline", ""] + ([line(r, tm) for r in d["fixed"]] or ["- nothing yet"]) + [""]
        if d["improved"]:
            L += ["Improved from fail to warn: " + ", ".join(f"`{rkey(r)}`" for r in d["improved"]), ""]
        if d["new"]:
            L += [f"{len(d['new'])} checks are new since the baseline (not compared).", ""]
    now = run["results"]
    if tm and tm.rows:
        tv = ticket_view(now, base_run["results"] if base_run else None, tm)
        L += ["## Open tickets with failing checks (backlog order)", "",
              "| Ticket | Priority | Phase | Title | Failing | Checks | Blocked by |", "|---|---|---|---|---|---|---|"]
        for t in tv["open"]:
            blocked = ", ".join(b + " (" + tv["state"](b) + ")" for b in t["blockers"]) or "—"
            L.append(f"| {t['id']} | {t['priority']} | {esc(t['phase'])} | {esc(t['title'])} | {t['n']} ({t['fails']} fail) | "
                     f"{esc(', '.join(t['ids'][:4]))} | {blocked} |")
        nxt = [t for t in tv["open"] if not t["blockers"]][:3]
        L += ["", "**Next up** (open, nothing blocking): " +
              (", ".join(f"{t['id']} {t['title']}" for t in nxt) if nxt else "none; clear the blockers first"), ""]
        if tv["fixed"]:
            L += ["**Tickets whose checks all pass now:** " + ", ".join(tv["fixed"]) + " (close them if the work is done)", ""]
        unmapped = [r for r in now if r["status"] in BAD and not tm.ticket_for(r)]
        if unmapped:
            L += [f"## Failing checks with no ticket ({len(unmapped)})", ""] + [line(r, None) for r in unmapped[:25]] + [""]
    else:
        fails = sorted((r for r in now if r["status"] == "fail"), key=lambda r: (r["category"], r["id"]))
        warns = [r for r in now if r["status"] == "warn"]
        L += [f"## Failures ({len(fails)})", ""] + ([line(r, None) for r in fails] or ["- none"]) + [""]
        L += [f"## Warnings ({len(warns)})", ""] + ([line(r, None) for r in warns[:40]] or ["- none"]) + [""]
    L += ["## AI search readiness", "", "| Crawler | Vendor | Role | robots.txt | Policy | Probe |", "|---|---|---|---|---|---|"]
    for b in run["bots"]:
        L.append(f"| [{b['token']}]({b['doc']}) | {b['vendor']} | {b['role']} | {b['robots']} | {b['policy']} | {b['fetch']} |")
    L.append("")
    for cid in ("ai.usage-signals", "llms.present", "entity.organization", "entity.sameas", "citations.facts"):
        r = next((x for x in now if x["id"] == cid), None)
        if r:
            L.append(f"- `{cid}`: {r['status']}: {esc(r['detail'])}")
    L += ["", "## All results", "", "| Status | Check | Scope | Detail |", "|---|---|---|---|"]
    for r in sorted(now, key=lambda r: (ORDER.get(r["status"], 5), r["category"], r["id"], r["scope"])):
        L.append(f"| {r['status']} | `{r['id']}` | {esc(r['scope'])} | {esc(r['detail'])} |")
    L += ["", "## How to read this", "",
          "- Crawler probes send each bot's token from this machine. They are indicative: real crawlers are verified "
          "by IP, so a CDN may treat them differently. Confirm in your CDN bot settings and server logs.",
          "- Timings are one sample from this machine. Use a lab tool (Lighthouse) or field data for real performance.",
          "- llms.txt is a proposal, not a search-engine standard; it is a cheap, low-risk signal for AI tools.",
          "- `citations.facts`, `entity.about` and `entity.faq` are heuristics. Read their details before filing work.",
          f"- Generated by seo-geo-audit {VERSION}. Statuses: pass, warn, fail, info (policy choice), skip (not applicable)."]
    return "\n".join(L) + "\n"


def append_history(path: Path, run: dict, d: dict | None):
    new = not path.exists()
    with open(path, "a", encoding="utf-8-sig" if new else "utf-8", newline="") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["timestamp", "mode", "site", "canonical_host", "base", "pages", "pass", "warn", "fail",
                        "info", "skip", "pass_rate", "fixed", "regressed"])
        s = run["summary"]
        w.writerow([run["timestamp"], run["mode"], run["site"], run["canonical_host"], run["base"],
                    len(run["sampled_paths"]), s["pass"], s["warn"], s["fail"], s["info"], s["skip"], s["pass_rate"],
                    len(d["fixed"]) if d else "", len(d["regressed"]) + len(d["worse"]) if d else ""])


# ---------------------------------------------------------------------------
# Config and CLI
# ---------------------------------------------------------------------------
TEMPLATE = {
    "name": "", "canonical_host": "", "urls": ["/"], "sitemap_sample": 3, "max_pages": 8, "min_text": 500,
    "brand_names": [], "forbidden_hosts": [], "alt_hosts": None,
    "ai_policy": dict(DEFAULT_POLICY), "locale": None, "pricing": None,
    "backlog_csv": None, "ticket_map": {}, "skip_checks": [],
}


def origin(url: str) -> str:
    s = urllib.parse.urlsplit(url if "://" in url else "https://" + url)
    return f"{s.scheme}://{s.netloc}".lower()


def slugify(url: str) -> str:
    host = urllib.parse.urlsplit(origin(url)).netloc
    host = host[4:] if host.startswith("www.") else host
    return re.sub(r"[^a-z0-9]+", "-", host).strip("-")


def die(msg: str, code: int = 2):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(code)


def new_config(url: str) -> dict:
    cfg = json.loads(json.dumps(TEMPLATE))
    cfg["canonical_host"] = origin(url)
    cfg["name"] = urllib.parse.urlsplit(cfg["canonical_host"]).netloc
    p = path_of(url if "://" in url else "https://" + url)
    if p not in ("/", ""):
        cfg["urls"].append(p)
    return cfg


def resolve_config(args) -> tuple[dict, Path, str]:
    ws, url = Path(args.workspace), getattr(args, "url", None)
    if args.config:
        path = Path(args.config)
        if not path.exists():
            die(f"config not found: {path}")
    else:
        slug = args.site or (slugify(url) if url else None)
        if not slug:
            die("give a URL, --site <slug> or --config <file>")
        path = ws / "sites" / f"{slug}.json"
        if not path.exists():
            shipped = SKILL_DIR / "sites" / f"{slug}.json"
            if shipped.exists():
                path = shipped
            elif url:
                if getattr(args, "dry_run", False):
                    return {**TEMPLATE, **new_config(url)}, path, slug
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(new_config(url), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                print(f"Created site config {path} (edit it to add URLs, languages, a price, a backlog CSV)")
            else:
                die(f"no config at {path}. Run `audit <URL>` once, or `init <URL>`.")
    try:
        cfg = {**TEMPLATE, **json.loads(path.read_text(encoding="utf-8"))}
    except ValueError as e:
        die(f"{path} is not valid JSON: {e}")
    if not str(cfg.get("canonical_host", "")).startswith(("http://", "https://")):
        die(f"{path}: canonical_host must be an absolute origin such as https://example.com")
    return cfg, path, (args.site or path.stem)


def plan(cfg: dict, args, slug: str, paths: list[str] | None) -> str:
    canon = cfg["canonical_host"]
    base = (args.base or canon).rstrip("/")
    pages = paths if paths is not None else [norm_path(p) for p in cfg.get("urls") or ["/"]]
    probes = 0 if args.no_bot_probes else sum(1 for b in AI_BOTS if b[2] != "control")
    locale_n = len((cfg.get("locale") or {}).get("languages") or []) * 2
    n = 3 + 1 + (0 if base != canon or args.skip_domains else 4) + probes + 4 + len(pages) + \
        int(cfg.get("sitemap_sample", 3)) * 2 + int(args.max_link_checks) + locale_n
    return "\n".join([
        f"Site       {cfg.get('name') or slug} ({slug})",
        f"Canonical  {canon}" + (f"\nFetch from {base} (preview: domain checks skipped)" if base != canon else ""),
        f"Pages      {', '.join(pages)}" + ("" if paths is not None else f" + up to {cfg.get('sitemap_sample', 3)} from the sitemap"),
        f"Also       robots.txt, sitemap.xml, llms.txt, a 404 probe, {probes} crawler probes, up to {args.max_link_checks} link checks",
        f"Requests   about {n}, one at a time, {args.delay}s apart (about {n * (args.delay + 0.3):.0f}s), timeout {args.timeout}s",
        f"User-Agent {args.user_agent}",
        f"Writes     {Path(args.workspace) / slug}/ (baseline.json, runs/, reports/, history.csv)",
        "Dry run: nothing was fetched."])


TLS_HELP = """Cannot verify the TLS certificate of {url}
  ({err})
This is usually this machine, not the site:
  - Windows installs some root certificates only when a native client first meets them.
    Open the site once in a browser, or run `curl -I {url}` (or PowerShell
    `Invoke-WebRequest {url} -Method Head`), then run the audit again.
  - macOS with a python.org Python: run "Install Certificates.command" in the Python folder.
  - Any OS: `pip install certifi` (picked up automatically), or set SSL_CERT_FILE to a CA bundle.
If it still fails, the site may serve an incomplete certificate chain: test it with an SSL
checker such as https://www.ssllabs.com/ssltest/. To audit anyway, add --insecure."""


def make_context(cafile: str | None = None, insecure: bool = False) -> ssl.SSLContext:
    ctx = ssl.create_default_context(cafile=cafile)
    if insecure:
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
    return ctx


def tls_preflight(url: str, ua: str, timeout: float, insecure: bool) -> tuple[ssl.SSLContext | None, str, str]:
    """Verify the certificate once before the run, so a local trust-store gap is not reported as site failures."""
    if not url.startswith("https://"):
        return None, "skip", "not an https origin"
    tries: list[tuple[str, str | None]] = [("this machine's trust store", None)]
    try:
        import certifi  # optional; the script never requires it
        tries.append(("the certifi CA bundle", certifi.where()))
    except ImportError:
        pass
    last = ""
    for label, cafile in tries:
        ctx = make_context(cafile)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": ua}, method="HEAD")
            urllib.request.urlopen(req, timeout=timeout, context=ctx).close()
            return ctx, "pass", f"chain verified with {label}"
        except urllib.error.HTTPError:
            return ctx, "pass", f"chain verified with {label}"
        except urllib.error.URLError as e:
            if isinstance(e.reason, ssl.SSLCertVerificationError):
                last = str(e.reason)
                continue
            return ctx, "skip", f"preflight got no answer ({e.reason}); see the checks below"
        except (OSError, ValueError, http.client.HTTPException) as e:
            return ctx, "skip", f"preflight failed ({e}); see the checks below"
    if insecure:
        return make_context(insecure=True), "warn", f"NOT verified ({last}); continued because of --insecure"
    die(TLS_HELP.format(url=url, err=last))
    return None, "", ""


def cmd_run(args) -> int:
    cfg, cfg_path, slug = resolve_config(args)
    ws = Path(args.workspace)
    site_dir = ws / slug
    base_path = site_dir / "baseline.json"
    base_run, paths = None, None
    if args.mode == "recheck":
        if not base_path.exists():
            die(f"no baseline for {slug} yet ({base_path}). Run `audit` first.")
        base_run = json.loads(base_path.read_text(encoding="utf-8"))
        if not args.resample:
            paths = base_run["sampled_paths"]
    if args.dry_run:
        print(plan(cfg, args, slug, paths))
        return 0
    ctx, tls_status, tls_note = tls_preflight((args.base or cfg["canonical_host"]).rstrip("/") + "/",
                                              args.user_agent, args.timeout, args.insecure)
    f = Fetcher(args.user_agent, args.timeout, args.delay, context=ctx)
    audit = Audit(cfg, f, args.base, args)
    audit.add("https.certificate", "site", tls_status, tls_note)
    t0 = time.monotonic()
    audit.run(paths)
    now = dt.datetime.now().astimezone()
    run = {"tool": f"seo-geo-audit {VERSION}", "mode": args.mode, "site": slug, "name": cfg.get("name") or slug,
           "timestamp": now.isoformat(timespec="seconds"), "canonical_host": audit.canon, "base": audit.base,
           "preview": audit.preview, "config_file": str(cfg_path), "sampled_paths": audit.sampled,
           "requests": f.count, "seconds": round(time.monotonic() - t0, 1),
           "summary": summarize(audit.results), "results": audit.results, "bots": audit.bots}
    for sub in ("runs", "reports"):
        (site_dir / sub).mkdir(parents=True, exist_ok=True)
    if args.mode == "audit" and (not base_path.exists() or args.rebaseline):
        run["baseline_written"] = True
        base_path.write_text(json.dumps(run, ensure_ascii=False, indent=1), encoding="utf-8")
    tm = None
    if cfg.get("backlog_csv") or cfg.get("ticket_map"):
        rows = []
        if cfg.get("backlog_csv"):
            bpath = Path(cfg["backlog_csv"])
            bpath = bpath if bpath.is_absolute() else (cfg_path.parent / bpath)
            if bpath.exists():
                rows = load_backlog(bpath)
            else:
                print(f"warning: backlog CSV not found: {bpath}", file=sys.stderr)
        tm = TicketMap(rows, cfg.get("ticket_map") or {})
        for r in run["results"]:
            if r["status"] in BAD:
                r["ticket"] = tm.ticket_for(r)
    d = diff(base_run["results"], run["results"]) if base_run else None
    if d:
        run["diff"] = {k: [rkey(r) for r in v] for k, v in d.items()}
    stamp = now.strftime("%Y-%m-%d-%H%M%S")
    run_file = site_dir / "runs" / f"{stamp}-{args.mode}.json"
    run_file.write_text(json.dumps(run, ensure_ascii=False, indent=1), encoding="utf-8")
    report = render_report(run, base_run, d, tm)
    rep_file = site_dir / "reports" / f"{stamp}-{args.mode}.md"
    rep_file.write_text(report, encoding="utf-8")
    append_history(site_dir / "history.csv", run, d)
    s = run["summary"]
    print(f"{run['name']}: pass rate {s['pass_rate']}% ({s['pass']} pass, {s['warn']} warn, {s['fail']} fail) "
          f"in {run['seconds']}s, {f.count} requests")
    if d:
        print(f"Since baseline: {len(d['fixed'])} fixed, {len(d['regressed']) + len(d['worse'])} regressed")
    if args.mode == "audit" and not run.get("baseline_written"):
        print(f"Baseline kept ({base_path}); use `recheck` to compare, or --rebaseline to replace it.")
    print(f"Report:  {rep_file}\nRun:     {run_file}\nHistory: {site_dir / 'history.csv'}")
    if args.ci and ((args.mode == "audit" and s["fail"]) or (d and (d["regressed"] or d["worse"]))):
        return 1
    return 0


def cmd_checks(args) -> int:
    if args.markdown:
        print("| Check | Category | Worst status | What it tests |\n|---|---|---|---|")
        for cid, (cat, worst, what) in CHECKS.items():
            print(f"| `{cid}` | {cat} | {worst} | {what} |")
    else:
        for cid, (cat, worst, what) in CHECKS.items():
            print(f"{cid:28} {cat:12} {worst:5} {what}")
    return 0


def cmd_init(args) -> int:
    path = Path(args.workspace) / "sites" / f"{args.site or slugify(args.url)}.json"
    if path.exists():
        die(f"{path} exists; edit it instead")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(new_config(args.url), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {path}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="seo_geo_audit.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", action="version", version=f"seo-geo-audit {VERSION}")
    sub = ap.add_subparsers(dest="mode", required=True)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--workspace", default=os.environ.get("SEO_GEO_AUDIT_HOME", "seo-geo-audits"),
                        help="folder for configs, baselines, reports (default ./seo-geo-audits or $SEO_GEO_AUDIT_HOME)")
    common.add_argument("--site", help="site slug: <workspace>/sites/<slug>.json")
    common.add_argument("--config", help="explicit path to a site config JSON")
    runo = argparse.ArgumentParser(add_help=False)
    runo.add_argument("--base", help="fetch from this origin (staging or preview) while judging against canonical_host")
    runo.add_argument("--skip-domains", action="store_true", help="skip http/www/HSTS checks")
    runo.add_argument("--max-pages", type=int, default=None, help="cap on sampled pages (default: config max_pages, 8)")
    runo.add_argument("--max-link-checks", type=int, default=12, help="internal links to test (default 12)")
    runo.add_argument("--delay", type=float, default=0.5, help="seconds between requests (default 0.5)")
    runo.add_argument("--timeout", type=float, default=20.0, help="per-request timeout in seconds (default 20)")
    runo.add_argument("--user-agent", default=os.environ.get("SEO_GEO_AUDIT_UA", DEFAULT_UA),
                      help="your honest User-Agent; add a contact URL via $SEO_GEO_AUDIT_UA")
    runo.add_argument("--no-bot-probes", action="store_true", help="do not send requests with AI crawler tokens")
    runo.add_argument("--ignore-robots", action="store_true", help="sample pages robots.txt disallows (your own site only)")
    runo.add_argument("--insecure", action="store_true",
                      help="continue when the TLS chain cannot be verified (reported as a warning)")
    runo.add_argument("--dry-run", action="store_true", help="print the plan and exit without fetching or writing")
    runo.add_argument("--ci", action="store_true", help="exit 1 on any fail (audit) or any regression (recheck)")
    a = sub.add_parser("audit", parents=[common, runo], help="run the checklist; first run = baseline")
    a.add_argument("url", nargs="?", help="site URL (creates sites/<slug>.json on first use)")
    a.add_argument("--rebaseline", action="store_true", help="replace the stored baseline with this run")
    r = sub.add_parser("recheck", parents=[common, runo], help="diff against the baseline, map tickets, add history")
    r.add_argument("--resample", action="store_true", help="sample from config + sitemap again, not the baseline's URLs")
    c = sub.add_parser("checks", help="list every check")
    c.add_argument("--markdown", action="store_true")
    i = sub.add_parser("init", parents=[common], help="write a site config without fetching")
    i.add_argument("url")
    return ap


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)
    if args.mode == "checks":
        return cmd_checks(args)
    if args.mode == "init":
        return cmd_init(args)
    try:
        return cmd_run(args)
    except KeyboardInterrupt:
        print("interrupted", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
