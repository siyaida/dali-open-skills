#!/usr/bin/env python3
"""Inventory (before) or prove the absence of (after) an upstream brand in a repo.

Finds every occurrence of the original product / organisation names, optional
brand colours, logo-like assets, and borrowed trust claims (SOC 2, ISO 27001,
HIPAA, awards, testimonials, "trusted by", star ratings...). Hits are sorted into:

  user-facing  text a user sees (UI files, docs, manifests, locale strings) - rebrand it
  review       inside code files but not an import - a human decides
  code-ref     imports, package scopes, API hosts - usually must stay
  attribution  LICENSE / NOTICE / ATTRIBUTION / CHANGELOG - must stay
  claim        a compliance or social-proof claim - true for upstream, not for you

Usage:
  python brand_scan.py PATH --name "Original Name" [--name other] [--color "#1a2b3c"]
                       [--claims] [--assets] [--json] [--fail-on-hit] [--limit 300]

Exit codes: 0 done, 1 usage error, 2 user-facing or claim hits remain and
--fail-on-hit was given. Python 3.10+, stdlib only.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import sys
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", ".venv", "venv", "__pycache__",
             ".turbo", ".cache", "coverage", "target", ".svelte-kit", ".nuxt", ".output", "vendor"}
SKIP_FILES = {"package-lock.json", "pnpm-lock.yaml", "yarn.lock", "bun.lockb", "poetry.lock",
              "Cargo.lock", "composer.lock", "Gemfile.lock", "uv.lock"}
UI_EXT = {".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte", ".astro", ".md", ".mdx", ".txt",
          ".webmanifest", ".hbs", ".ejs", ".njk", ".liquid", ".erb", ".twig", ".po", ".xml", ".svg"}
CODE_EXT = {".js", ".mjs", ".cjs", ".ts", ".py", ".go", ".rb", ".php", ".rs", ".java", ".kt",
            ".swift", ".cs", ".dart", ".sh", ".ps1"}
DATA_EXT = {".json", ".yml", ".yaml", ".toml", ".ini", ".env", ".example", ".css", ".scss",
            ".sass", ".less", ".conf"}
DEFAULT_ALLOW = ["LICENSE*", "LICENCE*", "COPYING*", "NOTICE*", "ATTRIBUTION*", "CHANGELOG*",
                 "CREDITS*", "AUTHORS*", "*/LICENSE*", "*/NOTICE*"]
LOCALE_HINT = re.compile(r"(^|/)(locales?|i18n|lang|messages|translations?)(/|$)", re.I)
CODE_REF = re.compile(r"^\s*(import\b|export\b.*\bfrom\b|from\s+\S+\s+import\b)|require\(|"
                      r"@[a-z0-9-]+/|https?://(api|cdn|registry)\.", re.I)
ASSET = re.compile(r"^(logo|favicon|icon|apple-touch-icon|og|opengraph|twitter-image|splash|"
                   r"brand|wordmark|mark)([-_.@].*)?\.(svg|png|ico|jpe?g|webp|gif|avif)$|"
                   r"^(site\.webmanifest|manifest\.json|browserconfig\.xml)$", re.I)
CLAIMS = re.compile(
    r"\b(SOC ?[- ]?2( Type ?(I|II|1|2))?|ISO[ /-]?27001|ISO[ /-]?27701|HIPAA|PCI[- ]DSS|"
    r"FedRAMP|GDPR[- ]compliant|CASA( Tier ?\d)?|penetration[- ]tested|certified|compliant|"
    r"award[- ]winning|winner of|testimonials?|trusted by|as seen (on|in)|"
    r"[0-9][0-9,.]*k?\+? (users|customers|companies|teams|downloads)|"
    r"backed by|Y Combinator|Product Hunt|rated [0-9.]+|five[- ]star)\b|★{3,}", re.I)


def name_pattern(names: list[str]) -> re.Pattern:
    parts = []
    for n in names:
        words = [re.escape(w) for w in re.split(r"[\s_-]+", n.strip()) if w]
        if words:
            parts.append(r"[\s_-]?".join(words))
    return re.compile("(" + "|".join(parts) + ")", re.I)


def is_text(p: Path) -> bool:
    try:
        with p.open("rb") as fh:
            return b"\0" not in fh.read(2048)
    except OSError:
        return False


def kind_for(rel: str, ext: str, line: str, allow: list[str]) -> str:
    base = rel.rsplit("/", 1)[-1]
    if any(fnmatch.fnmatch(rel, g) or fnmatch.fnmatch(base, g) for g in allow):
        return "attribution"
    if CODE_REF.search(line):
        return "code-ref"
    if ext in UI_EXT or LOCALE_HINT.search(rel) or base in {"package.json", "manifest.json"}:
        return "user-facing"
    if ext in DATA_EXT:
        return "user-facing" if ext in {".json", ".yml", ".yaml"} and re.search(
            r'"(title|name|description|short_name|site_name|label|text)"|title:|description:',
            line, re.I) else "review"
    return "review"


def scan(root: Path, names: list[str], colors: list[str], claims: bool, assets: bool,
         allow: list[str]) -> dict:
    npat = name_pattern(names) if names else None
    cpat = re.compile("(" + "|".join(re.escape(c.lstrip("#")) for c in colors) + r")\b", re.I) \
        if colors else None
    hits: list[dict] = []
    color_hits: dict[str, int] = {}
    asset_files: list[str] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for f in filenames:
            p = Path(dirpath) / f
            rel = str(p.relative_to(root)).replace("\\", "/")
            if assets and ASSET.match(f):
                asset_files.append(rel)
            if f in SKIP_FILES:
                continue
            ext = p.suffix.lower() or ("." + f.lower().lstrip("."))
            if ext not in UI_EXT | CODE_EXT | DATA_EXT and not f.lower().startswith(
                    ("license", "licence", "notice", "readme", "changelog", ".env")):
                continue
            try:
                if p.stat().st_size > 2_000_000 or not is_text(p):
                    continue
                lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
            except OSError:
                continue
            for i, line in enumerate(lines, 1):
                if npat and npat.search(line):
                    hits.append({"file": rel, "line": i, "kind": kind_for(rel, ext, line, allow),
                                 "text": line.strip()[:160]})
                if claims and CLAIMS.search(line) and not any(
                        fnmatch.fnmatch(rel, g) for g in allow):
                    hits.append({"file": rel, "line": i, "kind": "claim",
                                 "text": line.strip()[:160]})
                if cpat:
                    for m in cpat.finditer(line):
                        key = "#" + m.group(1).lower()
                        color_hits[f"{key} {rel}"] = color_hits.get(f"{key} {rel}", 0) + 1
    counts: dict[str, int] = {}
    for h in hits:
        counts[h["kind"]] = counts.get(h["kind"], 0) + 1
    return {"root": str(root), "names": names, "counts": counts, "hits": hits,
            "colors": color_hits, "assets": sorted(asset_files)}


def to_markdown(r: dict, limit: int) -> str:
    out = [f"# Brand scan: {r['root']}", "", f"Names: {', '.join(r['names']) or '(none)'}", "",
           "| Kind | Hits |", "|---|---|"]
    for k in ("user-facing", "claim", "review", "code-ref", "attribution"):
        out.append(f"| {k} | {r['counts'].get(k, 0)} |")
    order = {"user-facing": 0, "claim": 1, "review": 2, "code-ref": 3, "attribution": 4}
    hits = sorted(r["hits"], key=lambda h: (order[h["kind"]], h["file"], h["line"]))
    if hits:
        out += ["", f"## Hits (first {limit})", ""]
        out += [f"- [{h['kind']}] `{h['file']}:{h['line']}` {h['text']}" for h in hits[:limit]]
    if r["colors"]:
        out += ["", "## Brand colours still present", ""]
        out += [f"- {k}: {v}" for k, v in sorted(r["colors"].items())[:limit]]
    if r["assets"]:
        out += ["", "## Logo / icon / manifest assets to replace", ""]
        out += [f"- `{a}`" for a in r["assets"][:limit]]
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("path", help="local repository folder")
    ap.add_argument("--name", action="append", default=[], help="original brand name (repeatable)")
    ap.add_argument("--color", action="append", default=[], help="original brand hex colour (repeatable)")
    ap.add_argument("--claims", action="store_true", help="also flag compliance / social-proof claims")
    ap.add_argument("--assets", action="store_true", help="list logo, favicon, OG and manifest files")
    ap.add_argument("--allow", action="append", default=[], help="extra glob treated as attribution")
    ap.add_argument("--json", action="store_true", help="print JSON")
    ap.add_argument("--limit", type=int, default=300, help="max hits printed in Markdown (default 300)")
    ap.add_argument("--fail-on-hit", action="store_true",
                    help="exit 2 if user-facing or claim hits remain (use after the rebrand)")
    a = ap.parse_args(argv)
    root = Path(a.path).resolve()
    if not root.is_dir():
        print(f"error: {root} is not a folder", file=sys.stderr)
        return 1
    if not (a.name or a.color or a.claims or a.assets):
        print("error: give at least one of --name, --color, --claims, --assets", file=sys.stderr)
        return 1
    r = scan(root, a.name, a.color, a.claims, a.assets, DEFAULT_ALLOW + a.allow)
    print(json.dumps(r, indent=2, ensure_ascii=False) if a.json else to_markdown(r, a.limit))
    if a.fail_on_hit and (r["counts"].get("user-facing", 0) or r["counts"].get("claim", 0)):
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
