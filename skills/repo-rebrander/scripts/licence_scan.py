#!/usr/bin/env python3
"""Heuristic licence audit of a local repository. NOT LEGAL ADVICE.

Finds every licence-like file, guesses its SPDX family, flags open-core folders
(`ee/`, `enterprise/`, ...), "AGPL/GPL plus additional terms" riders, per-package
licence fields, SPDX headers, trademark policies and fragile install hooks
(postinstall scripts that clone or download things).

Verdict:
  GREEN   only permissive licences found
  YELLOW  copyleft obligations (GPL, AGPL, LGPL, MPL...) - allowed with conditions
  RED     no licence, source-available / commercial terms, added restrictions,
          or an open-core folder under a separate licence - stop and ask

Usage:
  python licence_scan.py PATH [--json] [--fail-on red|yellow]

Exit codes: 0 scan done (or below --fail-on threshold), 2 threshold reached,
1 usage error. Python 3.10+, stdlib only.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", ".venv", "venv",
             "__pycache__", ".turbo", ".cache", "coverage", "target", "vendor"}
LICENCE_NAME = re.compile(
    r"^(un)?licen[cs]e([-_.].*)?$|^copying([-_.].*)?$|^notice([-_.].*)?$|"
    r"^.*\.licen[cs]e$|^licen[cs]e[-_].*$", re.I)
TRADEMARK_NAME = re.compile(r"^trademarks?([-_.].*)?$", re.I)
OPEN_CORE_DIR = re.compile(r"^(ee|enterprise|commercial|premium|proprietary|"
                           r".*[-_]ee|ee[-_].*)$", re.I)

# Non-GNU licences: (spdx, family, signature regexes - all must match).
# GNU licences are detected from their title block in classify().
SIGNATURES: list[tuple[str, str, list[str]]] = [
    ("MPL-2.0", "weak-copyleft", [r"Mozilla Public License,? (Version|v\.?) ?2\.0"]),
    ("EPL-2.0", "weak-copyleft", [r"Eclipse Public License"]),
    ("BUSL-1.1", "source-available", [r"Business Source License"]),
    ("SSPL-1.0", "source-available", [r"Server Side Public License"]),
    ("Elastic-2.0", "source-available", [r"Elastic License"]),
    ("FSL", "source-available", [r"Functional Source License"]),
    ("Sustainable-Use", "source-available", [r"Sustainable Use License"]),
    ("Commons-Clause", "source-available", [r"Commons Clause"]),
    ("PolyForm", "source-available", [r"PolyForm"]),
    ("Apache-2.0", "permissive", [r"Apache License", r"Version 2\.0"]),
    ("MIT", "permissive", [r"Permission is hereby granted, free of charge"]),
    ("BSD-3-Clause", "permissive", [r"Redistribution and use in source and binary forms",
                                    r"(Neither the name|names of its contributors)"]),
    ("BSD-2-Clause", "permissive", [r"Redistribution and use in source and binary forms"]),
    ("ISC", "permissive", [r"Permission to use, copy, modify, and(/or)? distribute this software"]),
    ("Unlicense", "public-domain", [r"free and unencumbered software released into the public domain"]),
    ("CC0-1.0", "public-domain", [r"CC0 1\.0|Creative Commons Zero"]),
    ("Commercial", "commercial", [r"(commercial licen[cs]e|commercial subscription|"
                                  r"enterprise edition|all rights reserved)"]),
]
ADDED_TERMS = re.compile(
    r"(additional terms|further restriction|commercial (monetization|purposes|use)|"
    r"may not (use|sell|offer)|without (explicit )?(prior )?written permission|"
    r"enterprise licen[cs]e|five \(5\)|employees|non-compete|competing (product|service))",
    re.I)
SEVERITY = {"permissive": 0, "public-domain": 0, "weak-copyleft": 1, "copyleft": 1,
            "network-copyleft": 1, "unknown": 2, "source-available": 2, "commercial": 2}
RISKY_HOOK = re.compile(r"(git clone|curl |wget |\.sh\b|bash |sh |Invoke-WebRequest|npx )", re.I)


def walk(root: Path, max_depth: int = 8):
    root_depth = len(root.parts)
    for dirpath, dirnames, filenames in os.walk(root):
        d = Path(dirpath)
        dirnames[:] = [n for n in dirnames if n not in SKIP_DIRS]
        if len(d.parts) - root_depth > max_depth:
            dirnames[:] = []
            continue
        yield d, dirnames, filenames


def read_text(p: Path, limit: int = 200_000) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="replace")[:limit]
    except OSError:
        return ""


GNU_TITLES = [("GNU AFFERO GENERAL PUBLIC LICENSE", "AGPL", "network-copyleft"),
              ("GNU LESSER GENERAL PUBLIC LICENSE", "LGPL", "weak-copyleft"),
              ("GNU LIBRARY GENERAL PUBLIC LICENSE", "LGPL", "weak-copyleft"),
              ("GNU GENERAL PUBLIC LICENSE", "GPL", "copyleft")]
# Standard boilerplate that looks restrictive but is part of the canonical texts.
STANDARD_PHRASES = re.compile(
    r"(except in compliance with the License|endorse or promote|WITHOUT ANY WARRANTY|"
    r"This program is free software|GNU (Affero |Lesser )?General Public License for more details)",
    re.I)


def classify(text: str) -> tuple[str, str]:
    # GNU texts cross-reference each other (GPL-3.0 section 13 names the AGPL), so
    # decide GNU licences from the title block only.
    header = text[:1500].upper()
    for title, short, family in GNU_TITLES:
        if title in header:
            ver = "3.0" if "VERSION 3" in header else "2.1" if "VERSION 2.1" in header else "2.0"
            return f"{short}-{ver}", family
    for spdx, family, sigs in SIGNATURES:
        if all(re.search(s, text, re.I) for s in sigs):
            return spdx, family
    return "unknown", "unknown"


def _outside_canonical_body(text: str) -> str:
    """Return the parts of a GNU/Apache licence that sit outside the standard body.

    Riders are usually inserted before the preamble or appended after
    'END OF TERMS AND CONDITIONS'; the body itself legitimately says
    'additional terms' many times (GPL section 7)."""
    start = None
    for marker in ("Preamble", "TERMS AND CONDITIONS FOR USE", "TERMS AND CONDITIONS"):
        i = text.find(marker)
        if i != -1:
            start = i
            break
    end = text.find("END OF TERMS AND CONDITIONS")
    if start is None or end == -1 or end < start:
        return text
    return text[:start] + "\n" + text[end:]


def added_terms(text: str, family: str) -> list[str]:
    """Lines suggesting extra restrictions bolted onto a standard licence."""
    if family not in {"copyleft", "network-copyleft", "permissive", "weak-copyleft"}:
        return []
    hits = []
    for line in _outside_canonical_body(text).splitlines():
        s = line.strip()
        if not s or len(s) > 300 or STANDARD_PHRASES.search(s):
            continue
        if ADDED_TERMS.search(s):
            hits.append(s[:160])
    return hits[:12]


def scan(root: Path) -> dict:
    report: dict = {"root": str(root), "licence_files": [], "open_core_dirs": [],
                    "package_licences": [], "spdx_headers": {}, "trademark_files": [],
                    "install_hooks": [], "reasons": []}
    spdx_counts: dict[str, int] = {}
    header_budget = 3000
    for d, dirnames, filenames in walk(root):
        rel_d = d.relative_to(root)
        for n in list(dirnames):
            if OPEN_CORE_DIR.match(n):
                sub = d / n
                own = [f for f in os.listdir(sub) if LICENCE_NAME.match(f)] if sub.is_dir() else []
                report["open_core_dirs"].append({"path": str(rel_d / n).replace("\\", "/"),
                                                 "own_licence": own})
        for f in filenames:
            p = d / f
            rel = str(rel_d / f).replace("\\", "/")
            if LICENCE_NAME.match(f):
                text = read_text(p)
                spdx, family = classify(text)
                if f.lower().startswith("notice") and family == "unknown":
                    family, spdx = "notice", "NOTICE"
                report["licence_files"].append({
                    "path": rel, "spdx_guess": spdx, "family": family,
                    "added_terms": added_terms(text, family)})
            elif TRADEMARK_NAME.match(f):
                report["trademark_files"].append(rel)
            elif f == "package.json":
                try:
                    pkg = json.loads(read_text(p))
                except (json.JSONDecodeError, ValueError):
                    continue
                lic = pkg.get("license") or pkg.get("licenses")
                if lic:
                    report["package_licences"].append({"path": rel, "license": lic})
                for hook in ("preinstall", "install", "postinstall", "prepare"):
                    cmd = (pkg.get("scripts") or {}).get(hook)
                    if cmd and RISKY_HOOK.search(cmd):
                        report["install_hooks"].append({"path": rel, "hook": hook, "cmd": cmd[:200]})
            elif f == "pyproject.toml":
                m = re.search(r'^\s*license\s*=\s*(.+)$', read_text(p), re.M)
                if m:
                    report["package_licences"].append({"path": rel, "license": m.group(1).strip()[:80]})
            elif header_budget > 0 and p.suffix in {".ts", ".tsx", ".js", ".jsx", ".py", ".go",
                                                     ".rs", ".java", ".c", ".h", ".cpp", ".rb", ".php"}:
                header_budget -= 1
                head = read_text(p, 600)
                m = re.search(r"SPDX-License-Identifier:\s*([^\s*]+)", head)
                if m:
                    spdx_counts[m.group(1)] = spdx_counts.get(m.group(1), 0) + 1
    report["spdx_headers"] = spdx_counts
    report["verdict"], report["reasons"] = verdict(report)
    return report


def verdict(r: dict) -> tuple[str, list[str]]:
    reasons: list[str] = []
    files = [f for f in r["licence_files"] if f["family"] != "notice"]
    root_files = [f for f in files if "/" not in f["path"]]
    level = 0
    if not root_files:
        level = 2
        reasons.append("No licence file at the repository root: default copyright applies "
                       "(no permission to copy, modify or sell).")
    for f in files:
        sev = SEVERITY.get(f["family"], 2)
        if f["family"] == "unknown":
            reasons.append(f"{f['path']}: licence text not recognised - read it in full.")
        elif sev == 2:
            reasons.append(f"{f['path']}: {f['spdx_guess']} ({f['family']}) - resale/hosting "
                           "is restricted; read the terms.")
        elif sev == 1:
            reasons.append(f"{f['path']}: {f['spdx_guess']} - copyleft obligations apply.")
        if f["added_terms"]:
            sev = 2
            reasons.append(f"{f['path']}: standard licence with ADDED TERMS (e.g. "
                           f"\"{f['added_terms'][0][:90]}\") - treat as not freely resellable.")
        level = max(level, sev)
    for oc in r["open_core_dirs"]:
        if oc["own_licence"]:
            level = 2
            reasons.append(f"{oc['path']}/ has its own licence ({', '.join(oc['own_licence'])}) - "
                           "open-core trap: prove it is never invoked in production, or license it.")
        else:
            reasons.append(f"{oc['path']}/ looks like an open-core folder - check which licence covers it.")
    for h in r["install_hooks"]:
        reasons.append(f"{h['path']}: '{h['hook']}' runs `{h['cmd'][:60]}` - fragile or private "
                       "upstream hook; review before distributing.")
    if r["trademark_files"]:
        reasons.append("Trademark policy present: " + ", ".join(r["trademark_files"]) +
                       " - read it before reusing names or logos.")
    return ["GREEN", "YELLOW", "RED"][level], reasons


def to_markdown(r: dict) -> str:
    out = [f"# Licence scan: {r['root']}", "",
           "_Heuristic scan, not legal advice. A human reads every licence file listed below._", "",
           f"**Verdict: {r['verdict']}**", ""]
    out += [f"- {x}" for x in r["reasons"]] or ["- No issues found."]
    out += ["", "## Licence files", "", "| Path | Guess | Family | Added terms |", "|---|---|---|---|"]
    for f in r["licence_files"]:
        out.append(f"| `{f['path']}` | {f['spdx_guess']} | {f['family']} | "
                   f"{len(f['added_terms']) or ''} |")
    if r["open_core_dirs"]:
        out += ["", "## Open-core folders", ""]
        out += [f"- `{o['path']}/` own licence: {', '.join(o['own_licence']) or 'none'}"
                for o in r["open_core_dirs"]]
    if r["package_licences"]:
        out += ["", "## Package licence fields", ""]
        out += [f"- `{p['path']}`: {p['license']}" for p in r["package_licences"][:40]]
    if r["spdx_headers"]:
        out += ["", "## SPDX headers (sampled source files)", ""]
        out += [f"- {k}: {v}" for k, v in sorted(r["spdx_headers"].items())]
    for f in r["licence_files"]:
        if f["added_terms"]:
            out += ["", f"## Added-terms lines in `{f['path']}`", ""]
            out += [f"> {line}" for line in f["added_terms"]]
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0],
                                 epilog="Not legal advice. Exit 2 when --fail-on threshold is reached.")
    ap.add_argument("path", help="local repository folder")
    ap.add_argument("--json", action="store_true", help="print JSON instead of Markdown")
    ap.add_argument("--fail-on", choices=["red", "yellow"], help="exit 2 at or above this verdict")
    a = ap.parse_args(argv)
    root = Path(a.path).resolve()
    if not root.is_dir():
        print(f"error: {root} is not a folder", file=sys.stderr)
        return 1
    r = scan(root)
    print(json.dumps(r, indent=2, ensure_ascii=False) if a.json else to_markdown(r))
    order = {"GREEN": 0, "YELLOW": 1, "RED": 2}
    if a.fail_on and order[r["verdict"]] >= order[a.fail_on.upper()]:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
