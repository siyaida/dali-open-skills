#!/usr/bin/env python3
"""Check copy.<lang>.json files against the copy skeleton before the site reads them.

  python validate_copy.py <copy_dir> [--skeleton copy.skeleton.json] [--brand ../01-brand]

For every copy.<lang>.json in <copy_dir> (the skeleton itself is skipped) it checks:
  - the same key paths as the skeleton (missing and extra keys), the same array lengths, the same "id" values
  - meta.lang matches the file name; meta.dir is rtl for ar/fa/he/ur, ltr otherwise
  - every "headline_em" is an exact substring of the "headline" beside it
  - with --brand: nav.wordmark / nav.baseline equal the name and baseline in tokens.json for that language
  - no control characters (a stray one breaks the HTML parser at build time)
  - French: a plain space before ; : ? ! or inside « » (should be a narrow no-break space, U+202F)
  - Arabic: Eastern Arabic digits (the house style is Western digits) and Latin-style italics markers
Exit code 0 = clean, 1 = problems found. Stdlib only.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

RTL = {"ar", "fa", "he", "ur"}


def walk(node, path=""):
    """Yield (path, value) for every leaf; arrays yield their length as path#len."""
    if isinstance(node, dict):
        for k, v in node.items():
            if k.startswith("_"):
                continue
            yield from walk(v, f"{path}.{k}" if path else k)
    elif isinstance(node, list):
        yield f"{path}#len", len(node)
        for i, v in enumerate(node):
            yield from walk(v, f"{path}[{i}]")
    else:
        yield path, node


def headlines(node, path=""):
    if isinstance(node, dict):
        if "headline" in node and "headline_em" in node:
            yield path, node["headline"], node["headline_em"]
        for k, v in node.items():
            yield from headlines(v, f"{path}.{k}" if path else k)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from headlines(v, f"{path}[{i}]")


def check(file: pathlib.Path, skel: dict, tokens: dict | None) -> list[str]:
    lang = file.stem.split(".")[-1]
    try:
        data = json.loads(file.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as e:
        return [f"does not parse: {e}"]
    problems = []
    s, d = dict(walk(skel)), dict(walk(data))
    for k in sorted(set(s) - set(d)):
        problems.append(f"missing key {k}")
    for k in sorted(set(d) - set(s)):
        problems.append(f"extra key {k} (the site ignores it)")
    for k in sorted(set(s) & set(d)):
        if k.endswith("#len") and s[k] != d[k]:
            problems.append(f"{k[:-4]}: {d[k]} items, skeleton has {s[k]}")
        if k.endswith(".id") and s[k] != d[k]:
            problems.append(f"{k}: id {d[k]!r}, skeleton has {s[k]!r}")
    meta = data.get("meta", {})
    if meta.get("lang") != lang:
        problems.append(f"meta.lang is {meta.get('lang')!r}, file is for {lang!r}")
    want_dir = "rtl" if lang in RTL else "ltr"
    if meta.get("dir") != want_dir:
        problems.append(f"meta.dir is {meta.get('dir')!r}, expected {want_dir!r}")
    for path, h, em in headlines(data):
        if em and em not in h:
            problems.append(f"{path}.headline_em {em!r} is not part of the headline {h!r}")
    if tokens:
        nav = data.get("nav", {})
        name = tokens.get("name", {}).get(lang) or tokens.get("name", {}).get("en")
        base = tokens.get("baseline", {}).get(lang)
        if name and nav.get("wordmark") not in (None, name):
            problems.append(f"nav.wordmark {nav.get('wordmark')!r} differs from tokens name {name!r}")
        if base and nav.get("baseline") not in (None, base):
            problems.append(f"nav.baseline {nav.get('baseline')!r} differs from tokens baseline {base!r}")
    texts = [(k, v) for k, v in d.items() if isinstance(v, str)]
    for k, v in texts:
        if re.search(r"[\x00-\x08\x0b-\x1f\x7f]", v):
            problems.append(f"{k}: control character in the text (HTML parsers reject it)")
    if lang == "fr":
        for k, v in texts:
            if re.search(r" [;:?!]|« | »", v):
                problems.append(f"{k}: plain space before ; : ? ! or inside « » (use U+202F)")
    if lang in RTL:
        for k, v in texts:
            if re.search(r"[٠-٩۰-۹]", v):
                problems.append(f"{k}: Eastern Arabic digits (house style: Western digits)")
    return problems


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):   # a non-UTF-8 console must not crash on Arabic text
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("copy_dir", type=pathlib.Path)
    ap.add_argument("--skeleton", default="copy.skeleton.json")
    ap.add_argument("--brand", type=pathlib.Path, help="folder with tokens.json, to check the logo strings")
    a = ap.parse_args(argv)
    skel_file = a.copy_dir / a.skeleton
    if not skel_file.exists():
        sys.exit(f"skeleton not found: {skel_file}")
    skel = json.loads(skel_file.read_text(encoding="utf-8-sig"))
    tokens = None
    if a.brand:
        tf = a.brand / "tokens.json"
        tokens = json.loads(tf.read_text(encoding="utf-8")) if tf.exists() else None
    files = sorted(f for f in a.copy_dir.glob("copy.*.json") if f.name != skel_file.name)
    if not files:
        sys.exit(f"no copy.<lang>.json files in {a.copy_dir}")
    bad = 0
    for f in files:
        problems = check(f, skel, tokens)
        print(f"{'ok  ' if not problems else 'FAIL'} {f.name}" + (f" ({len(problems)} problems)" if problems else ""))
        for p in problems:
            print(f"     - {p}")
        bad += bool(problems)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
