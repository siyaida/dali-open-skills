#!/usr/bin/env python3
"""Emergent Liberator helper: sibling setup, ownership map, report gates, residue check.

Subcommands
  prepare         copy the source repo into a sibling "<name>-liberated" repo (source untouched)
  plan-ownership  build .liberator/ownership.json from the wave-1 reports (one owner per file)
  validate        check a wave's JSON reports against the schemas
  ownership       after wave 2, compare changed files with the ownership map and agent claims
  residue         zero-residue scan for Emergent markers (exit 1 on any hit)
  status          list reports and their status

Stdlib only, Python 3.10+. Needs git on PATH for prepare and ownership.
Nothing here pushes, deploys or calls a paid service.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

COPY_SKIP = {"node_modules", ".venv", "venv", "__pycache__", ".pytest_cache", ".mypy_cache"}
SCAN_SKIP = {".git", "node_modules", ".venv", "venv", "__pycache__", ".liberator", ".pytest_cache", ".mypy_cache"}

A = "liberator-"
STRUCT, DEPS, FING, ENV, TODO = (A + n for n in (
    "structure-mapper", "dependency-auditor", "fingerprint-scanner", "env-auditor", "completeness-auditor"))
REPL, STUB, CONF, FIN = (A + n for n in ("dependency-replacer", "stub-builder", "config-normalizer", "finish-worker"))
TEST, ART = A + "test-runner", A + "artifact-builder"

REPORTS: dict[int, dict[str, tuple[str, list[str]]]] = {
    1: {
        "structure_report.json": (STRUCT, ["layout", "ecosystems", "entrypoints", "api_routes", "tests",
                                           "infra_files", "package_manager"]),
        "deps_report.json": (DEPS, ["dependencies", "summary"]),
        "fingerprints_report.json": (FING, ["hits", "summary", "integrations_used"]),
        "env_report.json": (ENV, ["env_vars", "hardcoded_secrets", "hardcoded_secrets_present",
                                  "committed_env_files"]),
        "todos_report.json": (TODO, ["items", "coverage"]),
    },
    2: {
        "replacements_report.json": (REPL, ["changes", "files_edited", "model_ids_found", "install_dry_run_passed"]),
        "stubs_report.json": (STUB, ["stubs", "files_created"]),
        "config_report.json": (CONF, ["env_vars", "files_edited", "files_untracked", "leaked_secrets_found"]),
        "completed_report.json": (FIN, ["mode", "items_completed", "items_skipped_needs_spec",
                                        "items_skipped_conflict", "files_edited"]),
    },
    3: {
        "test_report.json": (TEST, ["phase", "result", "iterations", "backend_tests", "frontend_build", "fixes"]),
        "boot_report.json": (TEST, ["phase", "result", "routes_tested", "log_clean", "skipped_routes"]),
        "docker_report.json": (ART, ["files_written", "compose_config_valid"]),
        "docs_report.json": (ART, ["files_written"]),
        "seed_report.json": (ART, ["files_written", "collections"]),
        "deploy_report.json": (ART, ["files_written", "replace_me_count", "leaked_secrets_warning"]),
    },
}

NEW_FILE_ROOTS = {
    STUB: ["backend/selfhost/", "frontend/src/selfhost/", "backend/tests/test_selfhost_"],
    CONF: [".env.example", ".env.production.example", "frontend/.env.example", "backend/.env.example", ".gitignore"],
    REPL: ["backend/tests/test_deps_"],
    FIN: ["backend/tests/test_finish_"],
}
MANIFESTS = ["requirements*.txt", "pyproject.toml", "Pipfile", "Pipfile.lock", "poetry.lock", "uv.lock",
             "package.json", "package-lock.json", "yarn.lock", "pnpm-lock.yaml"]
PLATFORM = [".emergent/*", "test_result.md", "test_reports/*", "memory/test_credentials.md", "auth_testing.md"]

RESIDUE = [
    ("emergentintegrations", r"emergentintegrations"),
    ("universal key var", r"EMERGENT_LLM_KEY|emergent_llm_key"),
    ("universal key value", r"sk-emergent-"),
    ("emergent stripe test key", r"sk_test_emergent"),
    ("emergent hosts", r"emergentagent\.com|emergent\.host\b"),
    ("emergent package index", r"d33sy5i8bnduwe\.cloudfront\.net"),
    ("emergent site/assets", r"(assets\.|app\.)?emergent\.sh\b"),
    ("container paths", r"/app/(backend|frontend)\b"),
    ("supervisor", r"supervisorctl|supervisord"),
]
RESIDUE_ALLOW = ["LIBERATION_REPORT.md", "docs/emergent-history/*"]


def die(msg: str, code: int = 2) -> None:
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(code)


def git(repo: Path, *args: str, check: bool = True) -> str:
    try:
        r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=check)
    except FileNotFoundError:
        die("git not found on PATH")
    except subprocess.CalledProcessError as e:
        die(f"git {' '.join(args)} failed: {e.stderr.strip()}")
    return r.stdout.strip()


def rel(p: Path, root: Path) -> str:
    return p.relative_to(root).as_posix()


def matches(path: str, patterns: list[str]) -> bool:
    """True if path (posix, repo-relative) matches a pattern; 'dir/*' covers the whole subtree."""
    name = path.rsplit("/", 1)[-1]
    for p in patterns:
        if p.endswith("/*") and (path.startswith(p[:-1]) or f"/{p[:-1]}" in f"/{path}"):
            return True
        if fnmatch.fnmatch(path, p) or fnmatch.fnmatch(name, p):
            return True
    return False


def load(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        die(f"{path} not found")
    except json.JSONDecodeError as e:
        die(f"{path} is not valid JSON: {e}")
    return {}


# ------------------------------------------------------------------ prepare
def cmd_prepare(a: argparse.Namespace) -> int:
    src = Path(a.source).expanduser().resolve()
    if not src.is_dir():
        die(f"source not found: {src}")
    dest = Path(a.dest).expanduser().resolve() if a.dest else src.with_name(src.name + "-liberated")
    if dest.exists():
        die(f"{dest} already exists; pick another --dest or remove it yourself")
    is_repo = (src / ".git").exists()
    layout = "app-nested" if (src / "app" / "backend").is_dir() and not (src / "backend").is_dir() else "root"
    root = "app/" if layout == "app-nested" else ""
    env_files = sorted(rel(p, src) for p in src.rglob(".env*")
                       if p.is_file() and not (set(p.relative_to(src).parts) & COPY_SKIP)
                       and not p.name.endswith((".example", ".sample", ".template")))
    print(f"source      {src}  ({'git repo' if is_repo else 'not a git repo'})")
    print(f"sibling     {dest}")
    print(f"layout      {layout}")
    print(f"branch      {a.branch}")
    if env_files:
        print(f"env files   {', '.join(env_files)}  (keys inside must be rotated; they stay in git history)")
    if a.dry_run:
        print("\ndry run: nothing copied")
        return 0

    shutil.copytree(src, dest, symlinks=True, ignore=shutil.ignore_patterns(*COPY_SKIP))
    if not is_repo:
        git(dest, "init", "-q")
        git(dest, "add", "-A")
        r = subprocess.run(["git", "-C", str(dest), "commit", "-qm", "source snapshot before liberation"],
                           capture_output=True, text=True)
        if r.returncode != 0:
            print("warn: could not commit the snapshot (set git user.name / user.email, then commit)")
    for remote in filter(None, git(dest, "remote").splitlines()):
        git(dest, "remote", "set-url", "--push", remote, "PUSH-DISABLED-BY-LIBERATOR")
    git(dest, "checkout", "-q", "-b", a.branch)
    baseline = git(dest, "rev-parse", "HEAD", check=False) or None
    for wave in ("wave1", "wave2", "wave3"):
        (dest / ".liberator" / wave).mkdir(parents=True, exist_ok=True)
    # Keep reports out of git without touching a tracked file.
    exclude = dest / ".git" / "info" / "exclude"
    exclude.parent.mkdir(parents=True, exist_ok=True)
    text = exclude.read_text(encoding="utf-8") if exclude.exists() else ""
    if ".liberator/" not in text.split():
        exclude.write_text(text + ("" if text.endswith("\n") or not text else "\n") + ".liberator/\n", encoding="utf-8")
    run = {"created": datetime.now(timezone.utc).isoformat(timespec="seconds"), "source": str(src),
           "sibling": str(dest), "layout": layout, "project_root": root, "branch": a.branch,
           "baseline_commit": baseline, "committed_env_files": env_files}
    (dest / ".liberator" / "run.json").write_text(json.dumps(run, indent=2), encoding="utf-8")
    print(f"\nready: {dest} on branch {a.branch}; push URLs disabled; reports go to .liberator/")
    return 0


# ------------------------------------------------------------------ plan-ownership
def cmd_plan_ownership(a: argparse.Namespace) -> int:
    repo = Path(a.repo).resolve()
    w1 = repo / ".liberator" / "wave1"
    struct = load(w1 / "structure_report.json")["data"]
    fing = load(w1 / "fingerprints_report.json")["data"]
    env = load(w1 / "env_report.json")["data"]
    todos = load(w1 / "todos_report.json")["data"]
    deps = load(w1 / "deps_report.json")["data"]
    prefix = "app/" if struct.get("layout") == "app-nested" else ""

    owners: dict[str, str] = {}

    def claim(path: str, owner: str) -> None:
        owners.setdefault(path, owner)

    tracked = git(repo, "ls-files").splitlines()
    for path in tracked:  # platform leftovers and secrets first
        if matches(path.removeprefix(prefix), PLATFORM):
            claim(path, CONF)
    for path in env.get("committed_env_files", []):
        claim(path, CONF)
    for var in env.get("env_vars", []):
        for path in var.get("declared_in", []):
            if path.rsplit("/", 1)[-1].startswith(".env"):
                claim(path, CONF)
    for path in tracked:
        if matches(path, MANIFESTS):
            claim(path, REPL)
    for dep in deps.get("dependencies", []):
        if dep.get("manifest"):
            claim(dep["manifest"], REPL)
    for hit in fing.get("hits", []):
        claim(hit["file"], CONF if hit["file"].rsplit("/", 1)[-1].startswith(".env") else REPL)
    conflicts = []
    for item in todos.get("items", []):
        owner = owners.get(item["file"])
        if owner is None:
            claim(item["file"], FIN)
        elif owner != FIN:
            conflicts.append(f"{item['file']}:{item.get('line', '?')} (owned by {owner})")

    out = {"schema_version": "2", "owners": dict(sorted(owners.items())), "new_file_roots": NEW_FILE_ROOTS,
           "finish_worker_deferred": conflicts}
    (repo / ".liberator" / "ownership.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    counts: dict[str, int] = {}
    for o in owners.values():
        counts[o] = counts.get(o, 0) + 1
    for o, n in sorted(counts.items()):
        print(f"{o:32} {n} file(s)")
    if conflicts:
        print(f"\n{len(conflicts)} TODO item(s) sit in files owned by another agent; run the finish worker on them "
              "after wave 2 (wave 2b):")
        for c in conflicts[:20]:
            print(f"  {c}")
    print(f"\nwritten: {repo / '.liberator' / 'ownership.json'}")
    return 0


# ------------------------------------------------------------------ validate
def cmd_validate(a: argparse.Namespace) -> int:
    repo = Path(a.repo).resolve()
    specs = REPORTS[a.wave]
    names = [n.strip() for n in a.reports.split(",")] if a.reports else list(specs)
    errors, warnings = [], []
    for name in names:
        if name not in specs:
            die(f"{name} is not a wave-{a.wave} report; expected one of {', '.join(specs)}")
        agent, keys = specs[name]
        path = repo / ".liberator" / f"wave{a.wave}" / name
        if not path.is_file() or path.stat().st_size == 0:
            errors.append(f"{name}: missing or empty")
            continue
        try:
            rep = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            errors.append(f"{name}: invalid JSON ({e})")
            continue
        for k in ("schema_version", "agent", "wave", "status", "data"):
            if k not in rep:
                errors.append(f"{name}: envelope key '{k}' missing")
        if rep.get("agent") not in (agent, agent.removeprefix(A)):
            warnings.append(f"{name}: agent is {rep.get('agent')!r}, expected {agent!r}")
        if rep.get("status") not in ("ok", "partial", "failed"):
            errors.append(f"{name}: status must be ok, partial or failed")
        elif rep["status"] != "ok":
            errors.append(f"{name}: status is {rep['status']}; show the user before continuing")
        data = rep.get("data") if isinstance(rep.get("data"), dict) else {}
        missing = [k for k in keys if k not in data]
        if missing:
            errors.append(f"{name}: data keys missing: {', '.join(missing)}")
        for k in ("result",):
            if k in data and data[k] != "passed":
                errors.append(f"{name}: result is {data[k]!r}")
        for d in rep.get("needs_decision") or []:
            warnings.append(f"{name}: needs decision: {d.get('topic', d)}")
        if name == "env_report.json" and data.get("hardcoded_secrets_present"):
            warnings.append("env_report.json: secrets are committed; tell the user to rotate them now")
    for e in errors:
        print(f"[FAIL] {e}")
    for w in warnings:
        print(f"[WARN] {w}")
    print(f"\nwave {a.wave}: {'gate closed' if errors else 'gate open'} "
          f"({len(names)} report(s), {len(errors)} error(s), {len(warnings)} warning(s))")
    return 1 if errors else 0


# ------------------------------------------------------------------ ownership
def cmd_ownership(a: argparse.Namespace) -> int:
    repo = Path(a.repo).resolve()
    plan = load(repo / ".liberator" / "ownership.json")
    owners, roots = plan["owners"], plan["new_file_roots"]
    changed = set()
    for line in git(repo, "status", "--porcelain", "--untracked-files=all").splitlines():
        path = line[3:].split(" -> ")[-1].strip('"')
        if not path.startswith(".liberator/"):
            changed.add(path)
    claims: dict[str, set[str]] = {}
    for name, (agent, _) in REPORTS[2].items():
        p = repo / ".liberator" / "wave2" / name
        if not p.is_file():
            continue
        data = json.loads(p.read_text(encoding="utf-8")).get("data", {})
        for k in ("files_edited", "files_created", "files_untracked"):
            for f in data.get(k, []) or []:
                claims.setdefault(f, set()).add(agent)
    problems, notes = [], []
    for path in sorted(changed | set(claims)):
        who = claims.get(path, set())
        owner = owners.get(path)
        allowed = {owner} if owner else {ag for ag, rs in roots.items()
                                          if any(path.startswith(r) or path == r for r in rs)}
        if len(who) > 1:
            problems.append(f"{path}: claimed by {', '.join(sorted(who))}")
        bad = who - allowed if allowed else set()
        if bad:
            problems.append(f"{path}: edited by {', '.join(sorted(bad))}, owner is {', '.join(sorted(allowed))}")
        if path in changed and not who:
            notes.append(f"{path}: changed but not listed in any report (owner: {owner or 'none'})")
        if path in claims and path not in changed and not (repo / path).exists():
            notes.append(f"{path}: listed in a report but no change found")
        if who and not allowed:
            notes.append(f"{path}: new file outside every agent's new-file roots ({', '.join(sorted(who))})")
    for p in problems:
        print(f"[FAIL] {p}")
    for n in notes:
        print(f"[WARN] {n}")
    print(f"\n{len(changed)} changed path(s); {len(problems)} conflict(s); {len(notes)} warning(s)")
    if problems:
        print("Resolve each conflict before committing: keep the owner's version "
              "(git checkout -- <file>) or re-run the owner with the other agent's intent.")
    return 1 if problems else 0


# ------------------------------------------------------------------ residue
def is_binary(p: Path) -> bool:
    try:
        with p.open("rb") as fh:
            return b"\0" in fh.read(8192)
    except OSError:
        return True


def shippable_files(repo: Path) -> list[str]:
    """Tracked plus untracked-but-not-ignored files: what a commit or deploy would carry.
    Falls back to a directory walk when the folder is not a git repo."""
    if (repo / ".git").exists():
        out = git(repo, "ls-files", "--cached", "--others", "--exclude-standard")
        return [p for p in out.splitlines() if p and not (set(p.split("/")) & SCAN_SKIP) and (repo / p).is_file()]
    files = []
    for dirpath, dirnames, filenames in os.walk(repo):
        dirnames[:] = [d for d in dirnames if d not in SCAN_SKIP]
        files += [rel(Path(dirpath) / fn, repo) for fn in filenames]
    return files


def cmd_residue(a: argparse.Namespace) -> int:
    repo = Path(a.repo).resolve()
    allow = RESIDUE_ALLOW + (a.allow or [])
    compiled = [(label, re.compile(rx, re.I)) for label, rx in RESIDUE]
    hits: list[str] = []
    leftovers: set[str] = set()
    for r in shippable_files(repo):
        if matches(r, allow):
            continue
        parts = r.split("/")
        if ".emergent" in parts:
            leftovers.add("/".join(parts[: parts.index(".emergent") + 1]))
        if parts[-1] == "test_result.md":
            leftovers.add(r)
        p = repo / r
        if p.stat().st_size > 5_000_000 or is_binary(p):
            continue
        for i, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            for label, rx in compiled:
                if rx.search(line):
                    hits.append(f"{r}:{i}: {label}: {line.strip()[:120]}")
                    break
    hits = [f"{x}: platform leftover still present" for x in sorted(leftovers)] + hits
    for h in hits[: a.max]:
        print(h)
    if len(hits) > a.max:
        print(f"... and {len(hits) - a.max} more")
    print(f"\nresidue hits: {len(hits)}")
    return 1 if hits else 0


# ------------------------------------------------------------------ status
def cmd_status(a: argparse.Namespace) -> int:
    repo = Path(a.repo).resolve()
    for wave, specs in REPORTS.items():
        for name in specs:
            p = repo / ".liberator" / f"wave{wave}" / name
            if not p.is_file():
                state = "missing"
            else:
                try:
                    state = json.loads(p.read_text(encoding="utf-8")).get("status", "no status")
                except json.JSONDecodeError:
                    state = "invalid JSON"
            print(f"wave {wave}  {state:12} {name}")
    own = repo / ".liberator" / "ownership.json"
    print(f"ownership map: {'present' if own.is_file() else 'not yet'}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("prepare", help="create the sibling working repo")
    p.add_argument("--source", required=True, help="local clone of the Emergent export (left untouched)")
    p.add_argument("--dest", help="sibling path (default: <source>-liberated next to the source)")
    p.add_argument("--branch", default="liberation")
    p.add_argument("--dry-run", action="store_true", help="show what would happen, copy nothing")
    p.set_defaults(fn=cmd_prepare)

    p = sub.add_parser("plan-ownership", help="assign every file one wave-2 owner")
    p.add_argument("--repo", required=True)
    p.set_defaults(fn=cmd_plan_ownership)

    p = sub.add_parser("validate", help="gate check for one wave")
    p.add_argument("--repo", required=True)
    p.add_argument("--wave", type=int, choices=[1, 2, 3], required=True)
    p.add_argument("--reports", help="comma-separated subset, e.g. test_report.json,boot_report.json")
    p.set_defaults(fn=cmd_validate)

    p = sub.add_parser("ownership", help="check wave-2 edits against the ownership map")
    p.add_argument("--repo", required=True)
    p.set_defaults(fn=cmd_ownership)

    p = sub.add_parser("residue", help="zero-residue scan for Emergent markers")
    p.add_argument("--repo", required=True)
    p.add_argument("--allow", action="append", help="extra glob to skip (repeatable)")
    p.add_argument("--max", type=int, default=200, help="max hits to print")
    p.set_defaults(fn=cmd_residue)

    p = sub.add_parser("status", help="list reports and their status")
    p.add_argument("--repo", required=True)
    p.set_defaults(fn=cmd_status)

    a = ap.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
