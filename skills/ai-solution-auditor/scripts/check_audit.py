#!/usr/bin/env python3
"""check_audit.py - quality gates for an ai-solution-auditor run.

Checks the files in audit-data/ after each phase:

  intake  audit-target.md and vision-components.md exist; infra consent recorded when infra is in scope
  1       each in-scope layer file has scores, IDs with severities, and a "Not assessed" section
  2       ideation-results.md has a Vision Reflection Table naming every vision component
  3       roadmap.md has a Vision Achievement Tracker naming every component, 5+ risks, measurable metrics
  final   the report has the required sections, every vision component, every Critical finding,
          and no IDs that do not exist in the source files
  all     every phase above

Every run also scans audit-data/ for secrets (keys, tokens, passwords, private keys, credentials in URLs).

Exit code: 0 when there are no errors (warnings allowed), 1 on errors, 2 on usage errors.
Python 3.10+, standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

VERSION = "2.0.0"

LAYERS = {  # scope key -> (file, ID prefix)
    "website": ("website-audit.md", "WEB"),
    "backoffice": ("backoffice-audit.md", "BO"),
    "infra": ("infra-audit.md", "INF"),
    "ai": ("ai-audit.md", "AI"),
    "competitors": ("competitor-analysis.md", "CMP"),
    "regional": ("regional-analysis.md", "REG"),
}
ALIASES = {"back office": "backoffice", "back-office": "backoffice", "infrastructure": "infra",
           "ai layer": "ai", "competitor": "competitors", "competition": "competitors", "market": "regional"}
DEFAULT_SCOPE = {"website": True, "backoffice": True, "infra": True, "ai": True,
                 "competitors": True, "regional": False}
ID_RE = re.compile(r"\b(WEB|BO|INF|AI|CMP|REG|IDEA|RM)-\d{2,3}\b")
SEVERITY_RE = re.compile(r"\b(Critical|High|Medium|Low)\b")
SCORE_RE = re.compile(r"\b(10|[1-9])\s*/\s*10\b")
REPORT_HEADINGS = ["Executive summary", "Scope and method", "Health scorecard", "Vision gap analysis",
                   "Roadmap", "Vision Achievement Tracker", "Risk register", "Recommendations"]

SECRET_PATTERNS = [
    ("private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("credentials in URL", re.compile(r"://[^/\s:@\[]+:[^/\s@\[]+@")),
    ("API key (sk-)", re.compile(r"(?<![A-Za-z0-9])(sk|rk)-[A-Za-z0-9_-]{16,}")),
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("GitHub token", re.compile(r"\b(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})")),
    ("Slack token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{30,}")),
    ("JWT", re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}")),
    ("password or secret value", re.compile(
        r"(?i)(?<![A-Za-z])(password|passwd|pwd|secret|api[_-]?key|access[_-]?key|token|client[_-]?secret)"
        r"[A-Za-z0-9_]*[\"']?\s*[:=]\s*[\"']?(?=[^\s\"'\[]*\d)(?=[^\s\"'\[]*[A-Za-z])[^\s\"'\[,;]{8,}")),
]


class Result:
    def __init__(self) -> None:
        self.items: list[dict] = []

    def add(self, level: str, phase: str, msg: str) -> None:
        self.items.append({"level": level, "phase": phase, "message": msg})

    def error(self, phase: str, msg: str) -> None:
        self.add("ERROR", phase, msg)

    def warn(self, phase: str, msg: str) -> None:
        self.add("WARN", phase, msg)

    def ok(self, phase: str, msg: str) -> None:
        self.add("OK", phase, msg)

    @property
    def errors(self) -> int:
        return sum(1 for i in self.items if i["level"] == "ERROR")


def read(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def strip_code(text: str) -> str:
    return re.sub(r"```.*?```", "", text, flags=re.S)


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("*", "").replace("`", "")).strip().lower()


def parse_scope(target: str) -> dict[str, bool]:
    scope = dict(DEFAULT_SCOPE)
    for m in re.finditer(r"(?im)^\s*[-*]\s*([a-z][a-z \-]*?)\s*:\s*(.+)$", target):
        key = m.group(1).strip().lower()
        key = ALIASES.get(key, key)
        if key in scope:
            val = m.group(2).strip().lower()
            scope[key] = bool(re.match(r"(in scope|yes|assessed|included)", val))
    return scope


def parse_vision(text: str) -> list[str]:
    comps = []
    for line in strip_code(text).splitlines():
        m = re.match(r"^\s*[-*]\s+(.+)$", line)
        if not m:
            continue
        item = m.group(1).strip()
        bold = re.match(r"\*\*(.+?)\*\*", item)
        name = bold.group(1) if bold else re.split(r"\s+[—-]\s+|:\s", item, maxsplit=1)[0]
        name = name.strip().rstrip(".")
        if name and not name.startswith("["):
            comps.append(name)
    return comps


def table_rows_after(text: str, heading_word: str) -> int:
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.lstrip().startswith("#") and heading_word.lower() in line.lower():
            rows = 0
            for nxt in lines[i + 1:]:
                if nxt.lstrip().startswith("#"):
                    break
                if nxt.strip().startswith("|") and not re.match(r"^\|\s*:?-{3,}", nxt.strip()):
                    rows += 1
            return max(rows - 1, 0)  # minus header row
    return -1


def check_components(res: Result, phase: str, fname: str, text: str, comps: list[str]) -> None:
    hay = norm(text)
    missing = [c for c in comps if norm(c) not in hay]
    if missing:
        res.error(phase, f"{fname}: vision components not named: {', '.join(missing)}")
    elif comps:
        res.ok(phase, f"{fname}: all {len(comps)} vision components named")


def phase_intake(res: Result, ad: Path) -> tuple[dict[str, bool], list[str]]:
    target = read(ad / "audit-target.md")
    vision = read(ad / "vision-components.md")
    if not target:
        res.error("intake", "audit-target.md missing")
    if not vision:
        res.error("intake", "vision-components.md missing")
    scope = parse_scope(target)
    comps = parse_vision(vision)
    if vision and not comps:
        res.error("intake", "vision-components.md lists no components (use '- **Name**: description')")
    elif comps:
        res.ok("intake", f"{len(comps)} vision components")
    if target and scope.get("infra"):
        block = re.search(r"(?is)#+\s*Infra consent(.*?)(\n#+\s|\Z)", target)
        if not block:
            res.error("intake", "infra is in scope but there is no 'Infra consent' block in audit-target.md")
        elif not re.search(r"(?im)^\s*[-*]?\s*\**status\**\s*:\s*approved\b", block.group(1)):
            res.error("intake", "infra consent block has no 'Status: approved' line")
        else:
            res.ok("intake", "infra consent recorded")
    in_scope = [k for k, v in scope.items() if v]
    res.ok("intake", f"in scope: {', '.join(in_scope) or 'nothing'}")
    return scope, comps


def phase_1(res: Result, ad: Path, scope: dict[str, bool]) -> None:
    for key, (fname, prefix) in LAYERS.items():
        if not scope.get(key):
            continue
        text = read(ad / fname)
        if not text:
            res.error("1", f"{fname} missing (layer '{key}' is in scope)")
            continue
        body = strip_code(text)
        problems = []
        if len(text) < 400:
            problems.append("very short")
        if not SCORE_RE.search(body) and not re.search(r"(?i)not assessed", body):
            problems.append("no N/10 scores")
        ids = sorted(set(m.group(0) for m in re.finditer(rf"\b{prefix}-\d{{2,3}}\b", body)))
        if not ids and not re.search(r"(?i)no findings", body):
            problems.append(f"no {prefix}- finding IDs")
        for line in body.splitlines():
            if re.match(rf"^\|\s*{prefix}-\d{{2,3}}\s*\|", line.strip()) and not SEVERITY_RE.search(line):
                problems.append(f"row without severity: {line.strip()[:60]}")
        if problems:
            res.error("1", f"{fname}: " + "; ".join(problems))
        else:
            res.ok("1", f"{fname}: {len(ids)} findings")
        if not re.search(r"(?im)^#+\s*not assessed", body):
            res.warn("1", f"{fname}: no 'Not assessed' section")
        if key == "ai":
            for word in ("eval", "injection", "retention"):
                if word not in body.lower():
                    res.warn("1", f"{fname}: nothing about {word}")


def phase_2(res: Result, ad: Path, comps: list[str]) -> None:
    text = read(ad / "ideation-results.md")
    if not text:
        res.error("2", "ideation-results.md missing")
        return
    if "vision reflection" not in text.lower():
        res.error("2", "ideation-results.md: no Vision Reflection Table")
    check_components(res, "2", "ideation-results.md", text, comps)
    if not re.search(r"\bIDEA-\d{2,3}\b", text):
        res.error("2", "ideation-results.md: no IDEA- IDs")
    if "fast-track" not in text.lower() and "fast track" not in text.lower():
        res.warn("2", "ideation-results.md: no fast-track list")


def phase_3(res: Result, ad: Path, comps: list[str]) -> None:
    text = read(ad / "roadmap.md")
    if not text:
        res.error("3", "roadmap.md missing")
        return
    if "vision achievement tracker" not in text.lower():
        res.error("3", "roadmap.md: no Vision Achievement Tracker")
    check_components(res, "3", "roadmap.md", text, comps)
    risks = table_rows_after(text, "risk")
    if risks < 5:
        res.error("3", f"roadmap.md: risk register has {max(risks, 0)} rows (need 5 or more)")
    if not re.search(r"\bRM-\d{2,3}\b", text):
        res.error("3", "roadmap.md: no RM- IDs")
    vague = [ln.strip()[:70] for ln in text.splitlines()
             if re.search(r"(?i)success metric", ln) and ":" in ln and not re.search(r"\d", ln)]
    if vague:
        res.warn("3", f"roadmap.md: {len(vague)} success metric line(s) without a number, e.g. '{vague[0]}'")


def phase_final(res: Result, ad: Path, comps: list[str]) -> None:
    reports = sorted(ad.glob("audit-report-*.md"), key=lambda p: p.stat().st_mtime)
    if not reports:
        res.error("final", "no audit-data/audit-report-*.md")
        return
    rep = reports[-1]
    text = read(rep)
    heads = [norm(h) for h in re.findall(r"(?m)^#+\s+(.+)$", text)]
    for h in REPORT_HEADINGS:
        if not any(norm(h) in x for x in heads):
            res.error("final", f"{rep.name}: missing section '{h}'")
    check_components(res, "final", rep.name, text, comps)
    source_ids: set[str] = set()
    critical: set[str] = set()
    for f in ad.glob("*.md"):
        if f == rep or f.name.startswith("audit-report-"):
            continue
        body = read(f)
        source_ids.update(m.group(0) for m in ID_RE.finditer(body))
        for line in body.splitlines():
            m = re.match(r"^\|\s*((WEB|BO|INF|AI|CMP|REG)-\d{2,3})\s*\|", line.strip())
            if m and re.search(r"\|\s*Critical\s*\|", line):
                critical.add(m.group(1))
    used = set(m.group(0) for m in ID_RE.finditer(text))
    if source_ids:
        dangling = sorted(used - source_ids)
        if dangling:
            res.error("final", f"{rep.name}: IDs not found in any source file: {', '.join(dangling)}")
        else:
            res.ok("final", f"{rep.name}: {len(used)} IDs, all traceable")
    else:
        res.warn("final", "no source files with IDs found next to the report; traceability not checked")
    left_out = sorted(critical - used)
    if left_out:
        res.error("final", f"{rep.name}: Critical findings not in the report: {', '.join(left_out)}")


def scan_secrets(res: Result, ad: Path) -> None:
    hits = 0
    for f in sorted(ad.rglob("*")):
        if not f.is_file() or f.suffix.lower() not in {".md", ".txt", ".json", ".csv", ".log", ".yaml", ".yml"}:
            continue
        for n, line in enumerate(read(f).splitlines(), 1):
            for label, rx in SECRET_PATTERNS:
                m = rx.search(line)
                if m:
                    hits += 1
                    shown = m.group(0)[:6] + "..."
                    res.error("secrets", f"{f.relative_to(ad.parent)}:{n}: possible {label} ({shown})")
                    break
    if hits == 0:
        res.ok("secrets", "no secrets found")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Quality gates for an ai-solution-auditor run (phases, vision coverage, traceability, secrets).")
    ap.add_argument("workdir", nargs="?", default=".",
                    help="folder that contains audit-data/ (or the audit-data folder itself); default: current folder")
    ap.add_argument("--phase", choices=["intake", "1", "2", "3", "final", "all"], default="all",
                    help="which gate to check (default: all)")
    ap.add_argument("--json", action="store_true", help="print results as JSON")
    ap.add_argument("--version", action="version", version=f"check_audit.py {VERSION}")
    args = ap.parse_args(argv)

    wd = Path(args.workdir)
    ad = wd if wd.name == "audit-data" else wd / "audit-data"
    if not ad.is_dir():
        print(f"check_audit.py: no audit-data folder at {ad}", file=sys.stderr)
        return 2

    res = Result()
    scope, comps = phase_intake(res, ad)
    if args.phase != "intake":
        res.items = [i for i in res.items if i["level"] != "OK"] if args.phase != "all" else res.items
    if args.phase in ("1", "all"):
        phase_1(res, ad, scope)
    if args.phase in ("2", "all"):
        phase_2(res, ad, comps)
    if args.phase in ("3", "all"):
        phase_3(res, ad, comps)
    if args.phase in ("final", "all"):
        phase_final(res, ad, comps)
    scan_secrets(res, ad)

    if args.json:
        print(json.dumps({"errors": res.errors, "results": res.items}, indent=2))
    else:
        for i in res.items:
            print(f"{i['level']:5} [{i['phase']}] {i['message']}")
        print(f"\n{'PASS' if res.errors == 0 else 'FAIL'}: {res.errors} error(s), "
              f"{sum(1 for i in res.items if i['level'] == 'WARN')} warning(s)")
    return 0 if res.errors == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
