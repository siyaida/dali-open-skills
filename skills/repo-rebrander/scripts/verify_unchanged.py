#!/usr/bin/env python3
"""Prove a rebrand did not change behaviour: classify the diff, then run the same
commands on the original and the rebranded tree and compare.

Step 1 - diff audit (always). Every file changed since --base is classified:
  safe       images, fonts, stylesheets, docs, licence/attribution files
  text-only  code or markup whose changed lines carry no behaviour tokens
  review     changed lines touch behaviour tokens (fetch, env, routes, ids, names,
             form actions, handlers, imports, exports, functions, SQL...)
  high       package.json fields other than metadata, deleted or renamed code files

Step 2 - parity (only with --cmd). Creates a temporary git worktree at --base, runs
each command there and in the rebranded tree, and compares exit codes (and full
output with --compare-output). Typical commands: "npm ci && npm test",
"npm run build", "pytest -q".

Usage:
  python verify_unchanged.py --repo . --base upstream-base [--head HEAD]
        [--cmd "npm test" ...] [--compare-output] [--timeout 900] [--dry-run] [--json]

Without --head the working tree (including uncommitted and untracked files) is compared.
Exit codes: 0 PASS, 1 usage or git error, 2 REVIEW needed, 3 FAIL. Python 3.10+, stdlib.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SAFE_EXT = {".svg", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif", ".ico", ".bmp",
            ".woff", ".woff2", ".ttf", ".otf", ".eot", ".css", ".scss", ".sass", ".less",
            ".styl", ".md", ".mdx", ".txt", ".rst"}
SAFE_NAMES = re.compile(r"^(license|licence|copying|notice|attribution|credits|authors|changelog)"
                        r"([-_.].*)?$|^(site\.webmanifest|manifest\.json|browserconfig\.xml|"
                        r"robots\.txt|\.gitignore)$", re.I)
META_KEYS = {"name", "description", "author", "homepage", "repository", "bugs", "keywords",
             "contributors", "displayName", "publisher", "icon", "funding", "private"}
RISK = re.compile(
    r"fetch\(|axios|XMLHttpRequest|WebSocket|EventSource|process\.env|import\.meta\.env|"
    r"os\.environ|getenv|\b(id|name|for|action|method|href|to|src|key|type|value|data-[\w-]+)\s*=|"
    r"\bon[A-Z]\w*\s*=|addEventListener|\buse[A-Z]\w*\(|dispatch\(|router\.|navigate\(|"
    r"redirect\(|^\s*(import|export|from)\b|require\(|\bfunction\b|\bdef \b|\bclass \w|=>|"
    r"\b(SELECT|INSERT|UPDATE|DELETE)\b|\bawait\b|\breturn\b|\bif\s*\(|\bfor\s*\(")
BRAND_SAFE_LINE = re.compile(r"<meta\b|<title>|rel=\"?(icon|apple-touch-icon|manifest|"
                             r"preconnect|stylesheet|mask-icon)|fonts\.(googleapis|gstatic)\.com|"
                             r"^\s*<img\b[^>]*\bsrc\s*=\s*[\"'{][^\"'}]*\.(svg|png|jpe?g|webp|gif|ico|avif)"
                             r"[\"'}][^>]*>\s*$", re.I)


def git(repo: Path, *args: str, check: bool = True) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if check and r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr.strip()}")
    return r.stdout


def changed_files(repo: Path, base: str, head: str | None) -> list[tuple[str, str, str]]:
    """(status, path, old_path)"""
    rng = [base, head] if head else [base]
    out = git(repo, "diff", "--name-status", "-M", *rng)
    files = []
    for line in out.splitlines():
        parts = line.split("\t")
        st = parts[0][0]
        if st == "R":
            files.append(("R", parts[2], parts[1]))
        else:
            files.append((st, parts[1], parts[1]))
    if not head:
        for p in git(repo, "ls-files", "--others", "--exclude-standard").splitlines():
            files.append(("A", p, p))
    return files


def changed_lines(repo: Path, base: str, head: str | None, path: str) -> list[str]:
    rng = [base, head] if head else [base]
    out = git(repo, "diff", "-U0", *rng, "--", path, check=False)
    return [ln[1:] for ln in out.splitlines()
            if ln[:1] in "+-" and not ln.startswith(("+++", "---"))]


def package_json_diff(repo: Path, base: str, head: str | None, path: str) -> list[str]:
    try:
        old = json.loads(git(repo, "show", f"{base}:{path}"))
        new = json.loads(git(repo, "show", f"{head}:{path}") if head
                         else (repo / path).read_text(encoding="utf-8"))
    except (RuntimeError, json.JSONDecodeError, OSError):
        return ["could not parse both versions"]
    keys = set(old) | set(new)
    return sorted(k for k in keys if old.get(k) != new.get(k) and k not in META_KEYS)


def classify(repo: Path, base: str, head: str | None) -> list[dict]:
    result = []
    for st, path, old in changed_files(repo, base, head):
        name = path.rsplit("/", 1)[-1]
        ext = ("." + name.rsplit(".", 1)[-1].lower()) if "." in name else ""
        entry = {"path": path, "status": st, "level": "safe", "why": ""}
        if name == "package.json":
            bad = package_json_diff(repo, base, head, path) if st == "M" else ["added/removed"]
            if bad:
                entry.update(level="high", why="non-metadata keys changed: " + ", ".join(bad))
            else:
                entry["why"] = "metadata only"
        elif ext in SAFE_EXT or SAFE_NAMES.match(name):
            entry["why"] = "asset, style or doc"
            if st == "D" and ext in {".css", ".scss", ".sass", ".less"}:
                entry.update(level="review", why="stylesheet deleted - check nothing imports it")
        elif st == "D":
            entry.update(level="high", why="code or markup file deleted")
        elif st == "R" and old != path:
            entry.update(level="high", why=f"renamed from {old}")
        else:
            lines = changed_lines(repo, base, head, path) if st != "A" else \
                (repo / path).read_text(encoding="utf-8", errors="replace").splitlines() if not head \
                else git(repo, "show", f"{head}:{path}", check=False).splitlines()
            risky = [ln.strip()[:120] for ln in lines
                     if ln.strip() and RISK.search(ln) and not BRAND_SAFE_LINE.search(ln)]
            if st == "A":
                entry.update(level="review", why="new code/markup file - check it only adds presentation")
            elif risky:
                entry.update(level="review", why=f"{len(risky)} changed line(s) touch behaviour",
                             sample=risky[:5])
            else:
                entry.update(level="text-only", why=f"{len(lines)} changed line(s), no behaviour tokens")
        result.append(entry)
    return result


def run(cmd: str, cwd: Path, timeout: int) -> dict:
    try:
        r = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout)
        out = (r.stdout or "") + (r.stderr or "")
        return {"exit": r.returncode, "output": out}
    except subprocess.TimeoutExpired:
        return {"exit": None, "output": f"timed out after {timeout}s"}


def parity(repo: Path, base: str, head: str | None, cmds: list[str], compare_output: bool,
           timeout: int, keep: bool) -> list[dict]:
    tmp = Path(tempfile.mkdtemp(prefix="rebrand-verify-"))
    base_dir = tmp / "base"
    head_dir = repo
    git(repo, "worktree", "add", "--detach", str(base_dir), base)
    if head:
        head_dir = tmp / "head"
        git(repo, "worktree", "add", "--detach", str(head_dir), head)
    results = []
    try:
        for cmd in cmds:
            b, h = run(cmd, base_dir, timeout), run(cmd, head_dir, timeout)
            same = b["exit"] == h["exit"] and (not compare_output or b["output"] == h["output"])
            counts = [re.findall(r"(\d+)\s+(?:tests?|passing|passed)\b", x["output"]) for x in (b, h)]
            if counts[0] and counts[1] and counts[0][-1] != counts[1][-1]:
                same = False
            results.append({"cmd": cmd, "base_exit": b["exit"], "head_exit": h["exit"],
                            "same": same, "base_tail": b["output"].splitlines()[-8:],
                            "head_tail": h["output"].splitlines()[-8:]})
    finally:
        if not keep:
            for d in (base_dir, tmp / "head"):
                if d.exists():
                    git(repo, "worktree", "remove", "--force", str(d), check=False)
            shutil.rmtree(tmp, ignore_errors=True)
            git(repo, "worktree", "prune", check=False)
    return results


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--repo", default=".", help="the rebranded git repo (default .)")
    ap.add_argument("--base", required=True, help="original commit or tag, e.g. upstream-base")
    ap.add_argument("--head", help="rebranded commit (default: the working tree)")
    ap.add_argument("--cmd", action="append", default=[], help="command to run in both trees (repeatable)")
    ap.add_argument("--compare-output", action="store_true", help="require identical command output")
    ap.add_argument("--timeout", type=int, default=900, help="seconds per command run (default 900)")
    ap.add_argument("--keep-worktree", action="store_true", help="keep the temporary worktrees")
    ap.add_argument("--dry-run", action="store_true", help="classify the diff, print the command plan, run nothing")
    ap.add_argument("--json", action="store_true", help="print JSON")
    a = ap.parse_args(argv)
    repo = Path(a.repo).resolve()
    try:
        git(repo, "rev-parse", "--verify", a.base + "^{commit}")
        files = classify(repo, a.base, a.head)
    except RuntimeError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    runs: list[dict] = []
    if a.cmd and not a.dry_run:
        try:
            runs = parity(repo, a.base, a.head, a.cmd, a.compare_output, a.timeout, a.keep_worktree)
        except RuntimeError as e:
            print(f"error: {e}", file=sys.stderr)
            return 1
    levels = {f["level"] for f in files}
    broken = [r for r in runs if not r["same"]]
    verdict = "FAIL" if "high" in levels or broken else "REVIEW" if "review" in levels else "PASS"
    report = {"repo": str(repo), "base": a.base, "head": a.head or "(working tree)",
              "verdict": verdict, "files": files, "parity": runs,
              "planned_commands": a.cmd if a.dry_run else []}
    if a.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"# Behaviour check: {report['base']} -> {report['head']}\n")
        print(f"**Verdict: {verdict}**\n")
        print("| Level | File | Why |\n|---|---|---|")
        order = {"high": 0, "review": 1, "text-only": 2, "safe": 3}
        for f in sorted(files, key=lambda x: (order[x["level"]], x["path"])):
            print(f"| {f['level']} | `{f['path']}` ({f['status']}) | {f['why']} |")
            for s in f.get("sample", []):
                print(f"|  |  | `{s}` |")
        if a.dry_run and a.cmd:
            print("\nDry run. Would create a worktree at the base and run in both trees:")
            for c in a.cmd:
                print(f"- `{c}`")
        for r in runs:
            print(f"\n## `{r['cmd']}`: base exit {r['base_exit']}, rebrand exit {r['head_exit']} "
                  f"-> {'same' if r['same'] else 'DIFFERENT'}")
            if not r["same"]:
                print("base tail:\n```\n" + "\n".join(r["base_tail"]) + "\n```")
                print("rebrand tail:\n```\n" + "\n".join(r["head_tail"]) + "\n```")
        if not a.cmd:
            print("\nNo --cmd given: behaviour parity was not run. Add the project's build and test commands.")
    return {"PASS": 0, "REVIEW": 2, "FAIL": 3}[verdict]


if __name__ == "__main__":
    sys.exit(main())
