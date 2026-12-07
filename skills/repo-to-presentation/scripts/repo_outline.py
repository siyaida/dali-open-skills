#!/usr/bin/env python3
"""Scan a local repository and write a slide outline (JSON) built only from facts.

Facts come from manifests (package.json, pyproject.toml, Cargo.toml, go.mod), the
README, the licence file, the file tree, CI workflows, tests and git history. Nothing
is invented: slides that need human judgement carry a "todo" field instead.

The outline feeds outline_to_pptx.py (editable PowerPoint) or is turned into Marp,
Slidev or reveal.js by Claude. Slide types: cover, section, bullets, stats, table,
code, diagram, closing.

Usage:
  python repo_outline.py PATH [--template overview|deep-dive|release|lightning|onboarding]
        [--title T] [--subtitle S] [--audience A] [--repo-url URL] [--out outline.json]
        [--facts-only]

Exit codes: 0 written, 1 usage error. Python 3.10+, stdlib only (git optional).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys

try:  # Python 3.11+
    import tomllib
except ImportError:  # Python 3.10: TOML manifests are read with a regex fallback
    tomllib = None  # type: ignore[assignment]
from collections import Counter
from pathlib import Path

SKIP = {".git", "node_modules", "dist", "build", ".next", ".venv", "venv", "__pycache__",
        "target", "vendor", ".turbo", ".cache", "coverage", ".idea", ".vscode", "out"}
LANG = {".py": "Python", ".js": "JavaScript", ".mjs": "JavaScript", ".cjs": "JavaScript",
        ".ts": "TypeScript", ".tsx": "TypeScript", ".jsx": "JavaScript", ".go": "Go",
        ".rs": "Rust", ".java": "Java", ".kt": "Kotlin", ".rb": "Ruby", ".php": "PHP",
        ".cs": "C#", ".cpp": "C++", ".cc": "C++", ".c": "C", ".h": "C", ".swift": "Swift",
        ".dart": "Dart", ".vue": "Vue", ".svelte": "Svelte", ".astro": "Astro",
        ".css": "CSS", ".scss": "CSS", ".html": "HTML", ".sh": "Shell", ".ps1": "PowerShell",
        ".sql": "SQL", ".lua": "Lua", ".ex": "Elixir", ".exs": "Elixir", ".scala": "Scala"}
TEST_FILE = re.compile(r"(^test_.*\.py$|_test\.(py|go)$|\.(test|spec)\.[jt]sx?$|^test\.[jt]s$|"
                       r"Test\.java$|_spec\.rb$)")
TEST_FW = ["vitest", "jest", "mocha", "ava", "playwright", "cypress", "pytest", "unittest",
           "tap", "uvu", "node:test"]


def sh(args: list[str], cwd: Path) -> str:
    try:
        r = subprocess.run(args, cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=60)
        return r.stdout.strip() if r.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def read(p: Path, limit: int = 400_000) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="replace")[:limit]
    except OSError:
        return ""


def find_first(root: Path, names: list[str]) -> Path | None:
    for n in names:
        for p in root.iterdir():
            if p.is_file() and p.name.lower() == n.lower():
                return p
    return None


def toml_load(text: str) -> dict:
    """tomllib when available, else a tiny fallback for flat name/description/version keys."""
    if tomllib is not None:
        try:
            return tomllib.loads(text)
        except tomllib.TOMLDecodeError:
            return {}
    out: dict = {}
    section = None
    for line in text.splitlines():
        h = re.match(r"^\s*\[([\w.-]+)\]\s*$", line)
        if h:
            section = h.group(1)
            continue
        kv = re.match(r'^\s*(name|description|version|license)\s*=\s*"([^"]*)"', line)
        if kv and section in {"project", "package", "tool.poetry"}:
            out.setdefault(section.split(".")[-1] if section != "tool.poetry" else "project", {})[kv.group(1)] = kv.group(2)
    return out


def manifest(root: Path) -> dict:
    m: dict = {"kind": None, "name": None, "description": None, "version": None,
               "license": None, "scripts": {}, "deps": [], "dev_deps": [], "entry": []}
    pj = root / "package.json"
    if pj.is_file():
        try:
            d = json.loads(read(pj))
            m.update(kind="npm", name=d.get("name"), description=d.get("description"),
                     version=d.get("version"), license=d.get("license"),
                     scripts=d.get("scripts") or {}, deps=list((d.get("dependencies") or {})),
                     dev_deps=list((d.get("devDependencies") or {})))
            for k in ("main", "module", "bin", "exports"):
                if d.get(k):
                    m["entry"].append(f"{k}: {json.dumps(d[k])[:80]}")
        except json.JSONDecodeError:
            pass
    pp = root / "pyproject.toml"
    if pp.is_file() and not m["kind"]:
        d = toml_load(read(pp))
        if d:
            proj = d.get("project", {}) or d.get("tool", {}).get("poetry", {})
            lic = proj.get("license")
            m.update(kind="python", name=proj.get("name"), description=proj.get("description"),
                     version=proj.get("version"),
                     license=lic.get("text") if isinstance(lic, dict) else lic,
                     deps=[re.split(r"[<>=!~ \[;]", x)[0] for x in proj.get("dependencies", [])
                           if isinstance(x, str)],
                     scripts=proj.get("scripts", {}))
    ct = root / "Cargo.toml"
    if ct.is_file() and not m["kind"]:
        d = toml_load(read(ct))
        if d:
            pkg = d.get("package", {})
            m.update(kind="cargo", name=pkg.get("name"), description=pkg.get("description"),
                     version=pkg.get("version"), license=pkg.get("license"),
                     deps=list(d.get("dependencies", {})))
    gm = root / "go.mod"
    if gm.is_file() and not m["kind"]:
        mod = re.search(r"^module\s+(\S+)", read(gm), re.M)
        m.update(kind="go", name=mod.group(1).rsplit("/", 1)[-1] if mod else None,
                 deps=re.findall(r"^\s+([\w./-]+)\s+v", read(gm), re.M))
    mk = root / "Makefile"
    if mk.is_file() and not m["scripts"]:
        m["scripts"] = {t: "make " + t for t in re.findall(r"^([a-zA-Z][\w-]*):", read(mk), re.M)[:12]}
    return m


def readme(root: Path) -> dict:
    p = find_first(root, ["README.md", "readme.md", "README.rst", "README.txt", "README"])
    r: dict = {"path": p.name if p else None, "title": None, "intro": None, "sections": [],
               "features": [], "api": [], "install": None, "usage": None}
    if not p:
        return r
    text = read(p)
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    h1 = re.search(r"^#\s+(.+)$", text, re.M)
    r["title"] = re.sub(r"[<\[].*?[>\]]|\(.*?\)", "", h1.group(1)).strip() if h1 else None
    for para in re.split(r"\n\s*\n", text):
        s = para.strip()
        if s and not s.startswith(("#", "[!", "![", "<", "```", "|", "-", "*", ">")) and len(s) > 30:
            r["intro"] = re.sub(r"\s+", " ", re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s))[:300]
            break
    parts = re.split(r"^##\s+(.+)$", text, flags=re.M)
    for i in range(1, len(parts) - 1, 2):
        head, body = parts[i].strip(), parts[i + 1]
        r["sections"].append(head)
        low = head.lower()
        code = re.search(r"```[\w-]*\n(.*?)```", body, re.S)
        if re.search(r"feature|highlight|why|what it does|overview", low) and not r["features"]:
            r["features"] = [re.sub(r"\*\*|`|\[([^\]]+)\]\([^)]+\)", r"\1", b).strip()[:110]
                             for b in re.findall(r"^\s*[-*]\s+(.+)$", body, re.M)][:6]
        if re.search(r"^(api|usage|options|reference|commands|cli)", low) and not r["api"]:
            r["api"] = [re.sub(r"[`*]|\[([^\]]+)\]\([^)]+\)", r"\1", h).strip()[:80]
                        for h in re.findall(r"^#{3,5}\s+(.+)$", body, re.M)][:6]
        if re.search(r"install|getting started|quick ?start|setup", low) and code and not r["install"]:
            r["install"] = code.group(1).strip()
        if re.search(r"usage|example|api", low) and code and not r["usage"]:
            r["usage"] = code.group(1).strip()
    return r


def licence(root: Path, m: dict) -> str | None:
    p = find_first(root, ["LICENSE", "LICENSE.md", "LICENSE.txt", "LICENCE", "license",
                          "license.md", "COPYING"])
    if p:
        head = read(p, 3000)
        for pat, name in [(r"GNU AFFERO", "AGPL-3.0"), (r"GNU LESSER", "LGPL"),
                          (r"GNU GENERAL PUBLIC LICENSE\s+Version 3", "GPL-3.0"),
                          (r"GNU GENERAL PUBLIC LICENSE\s+Version 2", "GPL-2.0"),
                          (r"Apache License", "Apache-2.0"), (r"Mozilla Public License", "MPL-2.0"),
                          (r"Permission is hereby granted, free of charge", "MIT"),
                          (r"Redistribution and use in source", "BSD"),
                          (r"Business Source License", "BUSL-1.1"), (r"CC0", "CC0-1.0"),
                          (r"Permission to use, copy, modify, and/or distribute", "ISC")]:
            if re.search(pat, head, re.I):
                return name
        return "custom (read it)"
    return m.get("license")


def walk(root: Path) -> dict:
    by_lang: Counter = Counter()
    tests, files = 0, 0
    top: Counter = Counter()
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP and not d.startswith("."))
        rel = Path(dirpath).relative_to(root)
        for f in filenames:
            files += 1
            ext = Path(f).suffix.lower()
            if ext in LANG:
                try:
                    by_lang[LANG[ext]] += (Path(dirpath) / f).stat().st_size
                except OSError:
                    pass
            if TEST_FILE.search(f) or (rel.parts and rel.parts[0] in {"test", "tests", "__tests__", "spec"}):
                tests += 1
            top[rel.parts[0] if rel.parts else f] += 1
    total = sum(by_lang.values()) or 1
    langs = [(k, round(100 * v / total)) for k, v in by_lang.most_common(6) if v / total >= 0.02]
    tree = []
    for name in sorted(top, key=lambda n: (not (root / n).is_dir(), n.lower()))[:18]:
        tree.append(f"{name}/  ({top[name]} files)" if (root / name).is_dir() else name)
    ci = []
    wf = root / ".github" / "workflows"
    if wf.is_dir():
        for p in sorted(wf.glob("*.y*ml")):
            n = re.search(r"^name:\s*(.+)$", read(p), re.M)
            ci.append(n.group(1).strip().strip("'\"") if n else p.stem)
    return {"files": files, "languages": langs, "tree": tree, "test_files": tests, "ci": ci,
            "docker": any((root / n).exists() for n in ("Dockerfile", "docker-compose.yml",
                                                         "compose.yaml", "docker-compose.yaml")),
            "docs_dir": (root / "docs").is_dir(),
            "changelog": bool(find_first(root, ["CHANGELOG.md", "CHANGES.md", "HISTORY.md"]))}


def git_facts(root: Path) -> dict:
    if not (root / ".git").exists():
        return {}
    shallow = sh(["git", "rev-parse", "--is-shallow-repository"], root) == "true"
    return {
        "commits": int(sh(["git", "rev-list", "--count", "HEAD"], root) or 0),
        "contributors": len(sh(["git", "shortlog", "-sn", "--no-merges", "HEAD"], root).splitlines()),
        "first_commit": sh(["git", "log", "--reverse", "--format=%as", "--max-parents=0", "HEAD"], root)[:10],
        "last_commit": sh(["git", "log", "-1", "--format=%as"], root),
        "latest_tag": sh(["git", "describe", "--tags", "--abbrev=0"], root),
        "recent": sh(["git", "log", "-12", "--no-merges", "--format=%s"], root).splitlines(),
        "shallow": shallow,
    }


def stack_rows(m: dict, w: dict) -> list[list[str]]:
    rows = []
    if w["languages"]:
        rows.append(["Languages", ", ".join(f"{k} {v}%" for k, v in w["languages"][:4])])
    if m["kind"]:
        rows.append(["Package", f"{m['kind']} {m['name'] or ''} {m['version'] or ''}".strip()])
    if m["deps"]:
        rows.append(["Key dependencies", ", ".join(m["deps"][:6])])
    fw = [f for f in TEST_FW if any(f in d for d in m["deps"] + m["dev_deps"])]
    rows.append(["Tests", f"{w['test_files']} test files" + (f" ({', '.join(fw)})" if fw else "")])
    if w["ci"]:
        rows.append(["CI", ", ".join(w["ci"][:4])])
    if w["docker"]:
        rows.append(["Containers", "Dockerfile / compose present"])
    return rows


def diagram_nodes(root: Path, w: dict) -> list[str]:
    for mono in ("packages", "apps", "services", "crates", "cmd"):
        d = root / mono
        if d.is_dir():
            subs = sorted(p.name for p in d.iterdir() if p.is_dir() and not p.name.startswith("."))
            if subs:
                return subs[:6]
    dirs = [t.split("/")[0] for t in w["tree"] if "/" in t]
    keep = [d for d in dirs if d not in {"test", "tests", "docs", "examples", "scripts", "assets",
                                         "public", "static", "images", ".github"}]
    return keep[:5]  # fewer than 2 -> no diagram slide; never invent modules


def build(root: Path, a: argparse.Namespace) -> dict:
    m, r, w, g = manifest(root), readme(root), walk(root), git_facts(root)
    lic = licence(root, m)
    name = a.title or r["title"] or m["name"] or root.name
    desc = a.subtitle or m["description"] or r["intro"] or ""
    url = a.repo_url or sh(["git", "remote", "get-url", "origin"], root)
    url = re.sub(r"^git@([^:]+):", r"https://\1/", url or "")
    url = re.sub(r"\.git$", "", url)
    short = re.split(r"(?<=[.!?])\s", desc, maxsplit=1)[0][:140] if desc else ""
    facts = {"name": name, "description": desc, "licence": lic, "manifest": m, "readme": r,
             "tree": w, "git": g, "repo_url": url}
    if a.facts_only:
        return {"facts": facts}
    today = dt.date.today().isoformat()
    S: dict[str, dict] = {}
    S["cover"] = {"type": "cover", "title": name, "subtitle": short,
                  "meta": " · ".join(x for x in (url, a.audience, today) if x),
                  "notes": "Source: README title / manifest description."}
    S["problem"] = {"type": "bullets", "title": "The problem",
                    "bullets": [desc] if desc else ["(state the problem in one sentence)"],
                    "todo": "Rewrite as the audience's pain in their words; the README rarely says it.",
                    "notes": "Source: README intro. Confirm with the team."}
    if r["features"]:
        S["features"] = {"type": "bullets", "title": "What it does", "bullets": r["features"],
                         "notes": "Source: README feature list."}
    elif r["api"]:
        S["features"] = {"type": "bullets", "title": "API at a glance", "bullets": r["api"],
                         "notes": "Source: README API headings.",
                         "todo": "No feature list in the README; turn these into benefits."}
    else:
        S["features"] = {"type": "bullets", "title": "What it does", "bullets": ["(key features)"],
                         "todo": "No feature list or API section in the README; ask the team."}
    nodes = diagram_nodes(root, w)
    if len(nodes) >= 2:
        S["map"] = {"type": "diagram", "title": "Repository map", "nodes": nodes,
                    "notes": "Top-level modules from the file tree. Arrows show reading order, not "
                             "proven data flow.", "todo": "Confirm the real data flow before presenting."}
    S["stack"] = {"type": "table", "title": "Tech stack", "columns": ["Layer", "Detail"],
                  "rows": stack_rows(m, w), "notes": "Source: manifests, file extensions, CI files."}
    stats = []
    if g.get("commits"):
        stats.append({"value": f"{g['commits']:,}", "label": "commits" + (" (shallow clone)" if g.get("shallow") else "")})
    if g.get("contributors"):
        stats.append({"value": str(g["contributors"]), "label": "contributors"})
    stats.append({"value": str(w["test_files"]), "label": "test files"})
    if g.get("latest_tag"):
        stats.append({"value": g["latest_tag"], "label": "latest release tag"})
    elif lic:
        stats.append({"value": lic, "label": "licence"})
    S["stats"] = {"type": "stats", "title": "By the numbers", "stats": stats[:4],
                  "notes": f"Source: git history as of {g.get('last_commit') or today}. Not stars or downloads."}
    if r["install"]:
        S["install"] = {"type": "code", "title": "Getting started", "language": "bash",
                        "code": "\n".join(r["install"].splitlines()[:14]), "notes": "Source: README."}
    if r["usage"]:
        S["usage"] = {"type": "code", "title": "Usage", "language": "",
                      "code": "\n".join(r["usage"].splitlines()[:16]), "notes": "Source: README."}
    S["tree"] = {"type": "code", "title": "Project structure", "language": "text",
                 "code": "\n".join(w["tree"][:16]), "notes": "Top level, vendor folders excluded."}
    if g.get("recent"):
        S["recent"] = {"type": "bullets", "title": "Recent changes", "bullets": g["recent"][:6],
                       "notes": "Source: last non-merge commit subjects."}
    S["next"] = {"type": "bullets", "title": "What's next",
                 "bullets": ["(roadmap item)", "(open question)"],
                 "todo": "Fill from ROADMAP, milestones or the team. Do not guess."}
    S["closing"] = {"type": "closing", "title": "Thank you", "subtitle": url or name,
                    "meta": f"Licence: {lic}" if lic else ""}
    plans = {
        "overview": ["cover", "problem", "features", "map", "stack", "install", "usage", "stats", "next", "closing"],
        "deep-dive": ["cover", "problem", "map", "stack", "tree", "usage", "stats", "recent", "next", "closing"],
        "release": ["cover", "recent", "features", "install", "next", "closing"],
        "lightning": ["cover", "problem", "features", "usage", "install", "closing"],
        "onboarding": ["cover", "problem", "tree", "map", "stack", "install", "stats", "recent", "closing"],
    }
    slides = [S[k] for k in plans[a.template] if k in S]
    return {"meta": {"title": name, "template": a.template, "audience": a.audience or "",
                     "generated": today, "source": str(root.name), "repo_url": url},
            "facts": facts, "slides": slides}


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("path", help="local repository folder (clone it first)")
    ap.add_argument("--template", default="overview",
                    choices=["overview", "deep-dive", "release", "lightning", "onboarding"])
    ap.add_argument("--title")
    ap.add_argument("--subtitle")
    ap.add_argument("--audience", help="e.g. 'Engineering all-hands'")
    ap.add_argument("--repo-url", help="shown on cover and closing (default: git remote origin)")
    ap.add_argument("--out", help="write JSON here (default: print)")
    ap.add_argument("--facts-only", action="store_true", help="emit facts without slides")
    a = ap.parse_args(argv)
    root = Path(a.path).resolve()
    if not root.is_dir():
        print(f"error: {root} is not a folder", file=sys.stderr)
        return 1
    data = build(root, a)
    text = json.dumps(data, indent=2, ensure_ascii=False)
    if a.out:
        Path(a.out).write_text(text + "\n", encoding="utf-8")
        n = len(data.get("slides", []))
        todo = sum(1 for s in data.get("slides", []) if s.get("todo"))
        print(f"wrote {a.out}: {n} slides, {todo} need human input (see 'todo')")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
