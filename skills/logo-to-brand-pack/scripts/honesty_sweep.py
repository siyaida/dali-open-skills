#!/usr/bin/env python3
"""List every number, contact detail and risky claim in a brand pack, so a human (or the QA agent) can
check each one against its source.

It does not decide what is true. It makes the list short enough to check: numbers grouped by value,
risky words (guarantee, award, best, leading, number one, certified...) in English, French and Arabic,
e-mail addresses, phone-like strings and domains, each with the files it appears in. Values found in
--facts files (research facts or the dummy-data file) are marked as expected.

    python honesty_sweep.py <root>
    python honesty_sweep.py <root> --facts <root>/00-source/dummy-facts.json --out <root>/08-qa/honesty.md
    python honesty_sweep.py <root> --paths 07-website 02-copy --strict

Exit 0, or 1 with --strict when a risky word is found. Standard library only; PDF text too if PyMuPDF is installed.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

DEFAULT_PATHS = ["02-copy", "05-company-profile", "06-video", "07-website"]
SKIP_DIRS = {"_work", "node_modules", ".git", "frames", "_reports", "prompts", "_deploy", "__pycache__", "assets", "previews"}
TEXT_EXT = {".html", ".htm", ".json", ".md", ".txt", ".vtt", ".srt", ".j2"}
FLAG_KEYS = {"to_confirm", "status", "basis"}

RISKY = [
    # English
    r"guarantee[sd]?", r"award(?:-winning|s)?", r"\bbest\b", r"\bleading\b", r"\bleader\b", r"number one", r"\bno\.? ?1\b",
    r"#1\b", r"world[- ]class", r"top[- ]rated", r"unmatched", r"unrivall?ed", r"certified", r"accredited", r"licen[cs]ed",
    r"years of experience", r"trusted by", r"clients include", r"100 ?%", r"always win", r"never lose", r"fastest", r"cheapest",
    # French
    r"garanti(?:e|s|es|r)?\b", r"meilleure?s?\b", r"\bleader\b", r"n° ?1", r"numéro un", r"primée?s?", r"certifiée?s?",
    r"agréée?s?", r"ans d'expérience", r"nos clients", r"le plus rapide",
    # Arabic
    r"نضمن", r"ضمان", r"الأفضل", r"الرائد", r"رائدة", r"الأولى? في", r"جائزة", r"معتمد", r"مرخص", r"سنوات من الخبرة", r"عملاؤنا", r"رقم 1",
]
RISKY_RE = re.compile("|".join(f"(?:{p})" for p in RISKY), re.I)
NUM_RE = re.compile(r"(?<![\w.])(?:\d{1,3}(?:[ ,.  ]\d{3})+|\d{2,})(?:[.,]\d+)?(?![\w])")
ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE_RE = re.compile(r"(?<![\w])\+?\d[\d  ().-]{6,}\d(?![\w])")
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
DOMAIN_RE = re.compile(r"(?<![@\w.])(?:[a-z0-9-]+\.)+(?:com|net|org|fr|sa|ae|io|co|uk|de|example)(?:/[^\s\"'<>]*)?", re.I)


def texts(path: Path) -> list[tuple[str, str]]:
    """(where, text) pairs: JSON strings with their key path, HTML visible text, raw text otherwise."""
    ext = path.suffix.lower()
    if ext == ".pdf":
        try:
            import fitz  # optional
        except ImportError:
            return []
        with fitz.open(path) as doc:
            return [(f"p{i + 1}", pg.get_text()) for i, pg in enumerate(doc)]
    raw = path.read_text(encoding="utf-8", errors="replace")
    if ext == ".json":
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            return [("", raw)]
        out = []

        def walk(node, where=""):
            if isinstance(node, dict):
                for k, v in node.items():
                    if k in FLAG_KEYS or str(k).startswith("_"):
                        continue
                    walk(v, f"{where}.{k}" if where else k)
            elif isinstance(node, list):
                for i, v in enumerate(node):
                    walk(v, f"{where}[{i}]")
            elif isinstance(node, (str, int, float)) and not isinstance(node, bool):
                out.append((where, str(node)))
        walk(data)
        return out
    if ext in (".html", ".htm"):
        raw = re.sub(r"(?is)<(script|style|svg)\b.*?</\1>", " ", raw)
        raw = html.unescape(re.sub(r"<[^>]+>", " ", raw))
    return [("", raw)]


def expected_values(files: list[Path]) -> set[str]:
    vals: set[str] = set()

    def walk(node):
        if isinstance(node, dict):
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)
        elif isinstance(node, (str, int, float)) and not isinstance(node, bool):
            s = str(node)
            vals.add(norm(s))
            vals.update(norm(m) for m in NUM_RE.findall(s))
    for f in files:
        if f.suffix.lower() == ".json":
            walk(json.loads(f.read_text(encoding="utf-8")))
        else:   # research.md: every number and contact on the page counts as sourced
            t = f.read_text(encoding="utf-8", errors="replace")
            vals.update(norm(m) for m in NUM_RE.findall(t) + EMAIL_RE.findall(t) + PHONE_RE.findall(t))
    return vals


def norm(s: str) -> str:
    return re.sub(r"[\s  ,.()-]", "", s.translate(ARABIC_DIGITS)).lower()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", type=Path, help="project root")
    ap.add_argument("--paths", nargs="*", default=DEFAULT_PATHS, help="folders to scan, relative to root")
    ap.add_argument("--facts", nargs="*", type=Path, default=[], help="JSON or research.md files whose values are expected")
    ap.add_argument("--out", type=Path, help="write the report here instead of stdout")
    ap.add_argument("--strict", action="store_true", help="exit 1 if any risky word is found")
    ap.add_argument("--max", type=int, default=6, help="files listed per finding")
    ns = ap.parse_args()

    files = []
    for rel in ns.paths:
        base = ns.root / rel
        if base.is_file():
            files.append(base)
        elif base.is_dir():
            files += [p for p in base.rglob("*") if p.is_file() and p.suffix.lower() in TEXT_EXT | {".pdf"}
                      and not (set(p.relative_to(ns.root).parts[:-1]) & SKIP_DIRS)]
    if not files:
        print(f"error: nothing to scan under {ns.root} ({', '.join(ns.paths)})", file=sys.stderr)
        return 2
    expected = expected_values([f for f in ns.facts if f.exists()])
    fact_files = {f.resolve() for f in ns.facts if f.exists()}
    files = [f for f in files if f.resolve() not in fact_files]   # sources are not output
    root_name = ns.root.resolve().name

    finds: dict[str, dict[str, dict[str, set[str]]]] = {k: defaultdict(lambda: defaultdict(set)) for k in
                                                       ("risky", "numbers", "emails", "phones", "domains")}
    for f in sorted(set(files)):
        rel = f.relative_to(ns.root).as_posix()
        for where, t in texts(f):
            loc = f"{rel}{'#' + where if where else ''}"
            for m in RISKY_RE.finditer(t):
                ctx = t[max(0, m.start() - 40): m.end() + 40].replace("\n", " ").strip()
                finds["risky"][m.group(0).lower()][ctx].add(loc)
            for m in EMAIL_RE.findall(t):
                finds["emails"][m.lower()]["-"].add(loc)
            for m in PHONE_RE.findall(t):
                if len(re.sub(r"\D", "", m)) >= 7 and not DATE_RE.fullmatch(m.strip()):
                    finds["phones"][m.strip()]["-"].add(loc)
            for m in DOMAIN_RE.findall(t):
                finds["domains"][m.lower()]["-"].add(loc)
            bare = PHONE_RE.sub(" ", DOMAIN_RE.sub(" ", EMAIL_RE.sub(" ", t.translate(ARABIC_DIGITS))))
            for m in NUM_RE.findall(bare):
                finds["numbers"][m]["-"].add(loc)

    lines = [f"# Honesty sweep: {root_name}", "",
             f"Scanned {len(set(files))} files in {', '.join(ns.paths)}. "
             + (f"Expected values from: {', '.join(f.name for f in ns.facts)}." if ns.facts else "No facts file given: nothing is marked as expected."),
             "Check every line below against its source. Remove anything invented; move anything unconfirmed to OPEN-ITEMS.", ""]
    titles = {"risky": "Risky words (claims that need proof)", "phones": "Phone-like strings", "emails": "E-mail addresses",
              "domains": "Domains and URLs", "numbers": "Numbers"}
    for kind in ("risky", "phones", "emails", "domains", "numbers"):
        items = finds[kind]
        lines.append(f"## {titles[kind]} ({len(items)})")
        lines.append("")
        if not items:
            lines += ["None found.", ""]
            continue
        for value in sorted(items, key=lambda v: (-sum(len(x) for x in items[v].values()), v)):
            mark = " (expected)" if norm(value) in expected else ""
            locs = sorted(set().union(*items[value].values()))
            more = f" +{len(locs) - ns.max} more" if len(locs) > ns.max else ""
            if kind == "risky":
                for ctx, where in list(items[value].items())[:3]:
                    lines.append(f"- **{value}**: “{ctx}” in {', '.join(sorted(where)[:ns.max])}")
            else:
                lines.append(f"- `{value}`{mark}: {', '.join(locs[:ns.max])}{more}")
        lines.append("")
    report = "\n".join(lines) + "\n"
    if ns.out:
        ns.out.parent.mkdir(parents=True, exist_ok=True)
        ns.out.write_text(report, encoding="utf-8")
        print(f"wrote {ns.out} ({len(finds['risky'])} risky words, {len(finds['numbers'])} distinct numbers)")
    else:
        sys.stdout.write(report)
    return 1 if (ns.strict and finds["risky"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
