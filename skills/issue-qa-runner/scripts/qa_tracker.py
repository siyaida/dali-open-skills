#!/usr/bin/env python3
"""qa_tracker.py - read QA test cases from GitLab or GitHub issues and record verdicts.

Writes are authored by whoever owns the token, so give it the HUMAN tester's personal token.
The script refuses tokens that belong to bots. Python 3.10+, standard library only.

Configuration (flags override environment variables):
  QA_TRACKER          gitlab | github
  QA_PROJECT          GitLab: group/project (or numeric id) · GitHub: owner/repo
  QA_API_URL          default https://gitlab.com/api/v4 or https://api.github.com
                      (self-hosted GitLab: https://gitlab.example/api/v4 ·
                       GitHub Enterprise Server: https://HOST/api/v3)
  QA_TOKEN_FILE       path to a file holding the tester's personal token (preferred)
  QA_TOKEN            the token itself (fallback; avoid, it lands in shell history)
  QA_BOT_NAMES        comma-separated usernames that must never author results
  QA_GITHUB_API_VERSION  X-GitHub-Api-Version header (default 2026-03-10, verified 2026-12;
                      older GitHub Enterprise Server releases may need 2022-11-28)

Commands:
  whoami        show who the token authors as (exit 3 if it looks like a bot)
  fetch         list cases by label / assignee / milestone / state
  show ID       print one case's title, labels and description
  ensure-labels create missing result and severity labels
  record ID RESULT --comment FILE [--severity S1..S4] [--close]
  sweep ID...   check that every case has exactly one result label (exit 1 if not clean)

Every write supports --dry-run, which prints the requests and sends nothing.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

VERSION = "2.0.0"
RESULTS = ("pass", "fail", "blocked", "pending")
SEVERITIES = ("S1", "S2", "S3", "S4")
DEFAULT_API = {"gitlab": "https://gitlab.com/api/v4", "github": "https://api.github.com"}
GITHUB_API_VERSION = "2026-03-10"
LABEL_COLORS = {
    "pass": "1F883D", "fail": "CF222E", "blocked": "9A6700", "pending": "8C959F",
    "S1": "B60205", "S2": "D93F0B", "S3": "FBCA04", "S4": "C2E0C6",
}
BOT_RE = re.compile(r"(^|[_\-\[])bot($|[_\-\]\d])", re.IGNORECASE)


class TrackerError(Exception):
    """A failure worth a clean one-line message instead of a traceback."""


class Tracker:
    def __init__(self, args: argparse.Namespace) -> None:
        self.kind = (args.tracker or os.environ.get("QA_TRACKER", "")).lower()
        if self.kind not in DEFAULT_API:
            raise TrackerError("set --tracker gitlab|github (or QA_TRACKER)")
        self.project = args.project or os.environ.get("QA_PROJECT", "")
        if not self.project:
            raise TrackerError("set --project (or QA_PROJECT): group/project for GitLab, owner/repo for GitHub")
        self.api = (args.api_url or os.environ.get("QA_API_URL") or DEFAULT_API[self.kind]).rstrip("/")
        self.dry_run = bool(getattr(args, "dry_run", False))
        self.token_file = args.token_file or os.environ.get("QA_TOKEN_FILE")
        self._token: str | None = None
        self.gh_version = os.environ.get("QA_GITHUB_API_VERSION", GITHUB_API_VERSION)
        self.bot_names = {n.strip().lower() for n in os.environ.get("QA_BOT_NAMES", "").split(",") if n.strip()}
        if self.kind == "gitlab":
            self.base = f"/projects/{urllib.parse.quote(self.project, safe='')}"
        else:
            if self.project.count("/") != 1:
                raise TrackerError("GitHub project must look like owner/repo")
            self.base = f"/repos/{self.project}"

    # ------------------------------------------------------------------ transport
    @property
    def token(self) -> str:
        if self._token is None:
            tok = ""
            if self.token_file:
                try:
                    with open(os.path.expanduser(self.token_file), encoding="utf-8") as fh:
                        tok = fh.read().strip()
                except OSError as exc:
                    raise TrackerError(f"cannot read token file: {exc}") from exc
            tok = tok or os.environ.get("QA_TOKEN", "").strip()
            if not tok:
                raise TrackerError("no token: set QA_TOKEN_FILE (preferred) or QA_TOKEN to the HUMAN tester's personal token")
            self._token = tok
        return self._token

    def _headers(self) -> dict[str, str]:
        if self.kind == "gitlab":
            return {"PRIVATE-TOKEN": self.token, "Content-Type": "application/json"}
        return {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": self.gh_version,
            "Content-Type": "application/json",
            "User-Agent": "issue-qa-runner",
        }

    def call(self, method: str, path: str, body=None, query=None, write: bool = False, ok_404: bool = False):
        url = self.api + path
        if query:
            url += "?" + urllib.parse.urlencode({k: v for k, v in query.items() if v not in (None, "")})
        if write and self.dry_run:
            print(f"DRY-RUN {method} {url}")
            if body is not None:
                print("        body: " + json.dumps(body, ensure_ascii=False)[:600])
            return None
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(url, data=data, method=method, headers=self._headers())
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read().decode("utf-8") or "null"
                return json.loads(raw)
        except urllib.error.HTTPError as exc:
            if ok_404 and exc.code == 404:
                return None
            detail = exc.read().decode("utf-8", "replace")[:300]
            raise TrackerError(f"{method} {path} -> HTTP {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise TrackerError(f"{method} {path} -> network error: {exc.reason}") from exc

    def paged(self, path: str, query: dict) -> list:
        out: list = []
        for page in range(1, 51):
            batch = self.call("GET", path, query={**query, "per_page": 100, "page": page}) or []
            out.extend(batch)
            if len(batch) < 100:
                break
        return out

    # ------------------------------------------------------------------ model
    def norm(self, raw: dict) -> dict:
        if self.kind == "gitlab":
            return {
                "id": raw["iid"], "title": raw.get("title", ""),
                "state": "open" if raw.get("state") == "opened" else raw.get("state", "?"),
                "labels": list(raw.get("labels") or []), "url": raw.get("web_url", ""),
                "body": raw.get("description") or "",
            }
        return {
            "id": raw["number"], "title": raw.get("title", ""), "state": raw.get("state", "?"),
            "labels": [lb["name"] if isinstance(lb, dict) else lb for lb in raw.get("labels") or []],
            "url": raw.get("html_url", ""), "body": raw.get("body") or "",
        }

    def whoami(self) -> dict:
        user = self.call("GET", "/user") or {}
        name = user.get("username") or user.get("login") or "?"
        is_bot = (
            user.get("bot") is True
            or user.get("type") == "Bot"
            or bool(BOT_RE.search(name))
            or name.lower() in self.bot_names
        )
        return {"name": name, "bot": is_bot}

    def issue(self, iid: int) -> dict:
        return self.norm(self.call("GET", f"{self.base}/issues/{iid}"))

    def list_issues(self, label: str | None, assignee: str | None, milestone: str | None, state: str) -> list[dict]:
        if self.kind == "gitlab":
            q = {"labels": label, "assignee_username": assignee, "milestone": milestone,
                 "state": {"open": "opened", "closed": "closed", "all": "all"}[state]}
            return [self.norm(r) for r in self.paged(f"{self.base}/issues", q)]
        q = {"labels": label, "assignee": assignee, "milestone": milestone, "state": state}
        return [self.norm(r) for r in self.paged(f"{self.base}/issues", q) if "pull_request" not in r]

    def comment(self, iid: int, text: str) -> None:
        path = f"{self.base}/issues/{iid}/notes" if self.kind == "gitlab" else f"{self.base}/issues/{iid}/comments"
        self.call("POST", path, body={"body": text}, write=True)

    def set_labels(self, iid: int, add: list[str], remove: list[str], current: list[str] | None) -> None:
        if self.kind == "gitlab":
            # JSON body with one comma-joined string. Repeated form keys collapse to the last value.
            body: dict = {}
            if add:
                body["add_labels"] = ",".join(add)
            if remove:
                body["remove_labels"] = ",".join(remove)
            if body:
                self.call("PUT", f"{self.base}/issues/{iid}", body=body, write=True)
            return
        if add:
            self.call("POST", f"{self.base}/issues/{iid}/labels", body={"labels": add}, write=True)
        for name in remove:
            if current is not None and name not in current:
                continue
            self.call("DELETE", f"{self.base}/issues/{iid}/labels/{urllib.parse.quote(name, safe='')}",
                      write=True, ok_404=True)

    def close(self, iid: int) -> None:
        if self.kind == "gitlab":
            self.call("PUT", f"{self.base}/issues/{iid}", body={"state_event": "close"}, write=True)
        else:
            self.call("PATCH", f"{self.base}/issues/{iid}", body={"state": "closed", "state_reason": "completed"}, write=True)

    def labels(self) -> set[str]:
        return {lb["name"] for lb in self.paged(f"{self.base}/labels", {})}

    def create_label(self, name: str, color: str) -> None:
        color = f"#{color}" if self.kind == "gitlab" else color
        self.call("POST", f"{self.base}/labels", body={"name": name, "color": color}, write=True)


# ---------------------------------------------------------------------- commands
def guard_identity(t: Tracker, expect: str | None) -> None:
    if t.dry_run:
        print("DRY-RUN identity check skipped (a real run refuses bot tokens)")
        return
    who = t.whoami()
    if who["bot"]:
        print(f"REFUSING: this token authors as '{who['name']}', which looks like a bot. "
              "Use the human tester's personal token.", file=sys.stderr)
        raise SystemExit(3)
    if expect and who["name"].lower() != expect.lower():
        print(f"REFUSING: token authors as '{who['name']}', expected '{expect}'.", file=sys.stderr)
        raise SystemExit(3)
    print(f"authoring as: {who['name']}")


def cmd_whoami(t: Tracker, args) -> int:
    who = t.whoami()
    print(f"{who['name']}  ({'BOT - do not record results with this token' if who['bot'] else 'human'})")
    return 3 if who["bot"] else 0


def cmd_fetch(t: Tracker, args) -> int:
    rows = t.list_issues(args.label, args.assignee, args.milestone, args.state)
    if args.json:
        print(json.dumps([{k: v for k, v in r.items() if k != "body"} for r in rows], indent=2, ensure_ascii=False))
        return 0
    for r in rows:
        res = [lb for lb in r["labels"] if lb.startswith(args.result_prefix)]
        print(f"#{r['id']:<5} {r['state']:<6} {(res[0] if res else '-'):<22} {r['title']}")
    print(f"{len(rows)} case(s)")
    return 0


def cmd_show(t: Tracker, args) -> int:
    r = t.issue(args.id)
    print(f"#{r['id']} [{r['state']}] {r['title']}\nlabels: {', '.join(r['labels']) or '-'}\n{r['url']}\n")
    body = r["body"].split("<details>")[0] if not args.full else r["body"]
    print(body.strip())
    return 0


def cmd_ensure_labels(t: Tracker, args) -> int:
    wanted = {f"{args.result_prefix}{x}": LABEL_COLORS[x] for x in RESULTS}
    wanted.update({f"{args.severity_prefix}{s}": LABEL_COLORS[s] for s in SEVERITIES})
    existing = t.labels()  # a read: runs even with --dry-run
    missing = [n for n in wanted if n not in existing]
    for name in missing:
        t.create_label(name, wanted[name])
        if not t.dry_run:
            print(f"created label {name}")
    print("labels ok" if not missing else f"{len(missing)} label(s) {'would be ' if t.dry_run else ''}created")
    return 0


def read_comment(path: str) -> str:
    if path == "-":
        text = sys.stdin.read()
    else:
        try:
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
        except OSError as exc:
            raise TrackerError(f"cannot read comment file: {exc}") from exc
    if not text.strip():
        raise TrackerError("comment is empty; write the evidence comment first")
    return text


def cmd_record(t: Tracker, args) -> int:
    result = args.result.lower()
    if result not in RESULTS:
        raise TrackerError(f"RESULT must be one of {', '.join(RESULTS)}")
    sev = args.severity.upper() if args.severity else None
    if sev and sev not in SEVERITIES:
        raise TrackerError("--severity must be S1, S2, S3 or S4")
    if result == "fail" and not sev:
        print("warning: a FAIL without --severity is hard to triage", file=sys.stderr)
    text = read_comment(args.comment)
    if not re.search(r"^\s*(—|--|-)\s*\S", text, re.MULTILINE):
        print("warning: the comment has no signature line (e.g. '— <tester> (QA, Pack 3)')", file=sys.stderr)

    guard_identity(t, args.expect_user)
    current = None if t.dry_run else t.issue(args.id)["labels"]

    add = [f"{args.result_prefix}{result}"]
    remove = [f"{args.result_prefix}{x}" for x in RESULTS if x != result]
    if sev:
        add.append(f"{args.severity_prefix}{sev}")
        remove += [f"{args.severity_prefix}{s}" for s in SEVERITIES if s != sev]
    elif result == "pass" and not args.keep_severity:
        # a retest that flips fail -> pass should not keep the old severity
        remove += [f"{args.severity_prefix}{s}" for s in SEVERITIES]
    if current is not None:
        remove = [r for r in remove if r in current]

    t.comment(args.id, text)
    t.set_labels(args.id, add, remove, current)
    if args.close:
        t.close(args.id)
    if t.dry_run:
        return 0

    # Verify, then retry anything that did not stick, one label per request.
    after = t.issue(args.id)
    missing = [a for a in add if a not in after["labels"]]
    for name in missing:
        t.set_labels(args.id, [name], [], after["labels"])
    if missing or (args.close and after["state"] != "closed"):
        if args.close and after["state"] != "closed":
            t.close(args.id)
        after = t.issue(args.id)
    res = [lb for lb in after["labels"] if lb.startswith(args.result_prefix)]
    sv = [lb for lb in after["labels"] if lb.startswith(args.severity_prefix)]
    print(f"#{after['id']} {after['state']} result={res or 'NONE'} severity={sv or 'NONE'}")
    ok = all(a in after["labels"] for a in add) and (not args.close or after["state"] == "closed")
    if not ok:
        print("NOT CLEAN: labels or state did not stick; check the issue by hand", file=sys.stderr)
    return 0 if ok else 1


def cmd_sweep(t: Tracker, args) -> int:
    clean = True
    for iid in args.ids:
        r = t.issue(iid)
        res = [lb for lb in r["labels"] if lb.startswith(args.result_prefix)]
        verdict = res[0] if len(res) == 1 else ("NO-RESULT" if not res else "MULTIPLE:" + ",".join(res))
        ok = len(res) == 1 and not res[0].endswith("pending")
        if r["state"] != "closed" and not (args.allow_open_fails and verdict.endswith("fail")):
            ok = ok and args.allow_open
        print(f"#{r['id']:<5} {r['state']:<6} {verdict:<24} {'ok' if ok else 'NOT CLEAN'}")
        clean = clean and ok
    print("CLEAN" if clean else "NOT CLEAN")
    return 0 if clean else 1


# ---------------------------------------------------------------------- CLI
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="qa_tracker.py",
        description="Read QA cases from GitLab/GitHub issues and record verdicts as the human tester.",
        epilog="Example: QA_TRACKER=github QA_PROJECT=fieldnote/app QA_TOKEN_FILE=~/.qa/token "
               "python qa_tracker.py record 42 fail --severity S2 --comment c42.md --dry-run",
    )
    p.add_argument("--version", action="version", version=VERSION)
    p.add_argument("--tracker", choices=sorted(DEFAULT_API), help="gitlab or github (env QA_TRACKER)")
    p.add_argument("--project", help="group/project or owner/repo (env QA_PROJECT)")
    p.add_argument("--api-url", help="API base URL (env QA_API_URL)")
    p.add_argument("--token-file", help="file with the tester's personal token (env QA_TOKEN_FILE)")
    p.add_argument("--result-prefix", default="test-result:", help="result label prefix (default test-result:)")
    p.add_argument("--severity-prefix", default="severity:", help="severity label prefix (default severity:)")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("whoami", help="show who the token authors as")

    f = sub.add_parser("fetch", help="list cases")
    f.add_argument("--label", help="e.g. 'Pack 3' (GitLab: all listed labels must match)")
    f.add_argument("--assignee", help="username")
    f.add_argument("--milestone", help="GitLab: title · GitHub: number")
    f.add_argument("--state", choices=("open", "closed", "all"), default="open")
    f.add_argument("--json", action="store_true", help="print JSON instead of a table")

    s = sub.add_parser("show", help="print one case")
    s.add_argument("id", type=int)
    s.add_argument("--full", action="store_true", help="do not cut the description at <details>")

    e = sub.add_parser("ensure-labels", help="create missing result/severity labels")
    e.add_argument("--dry-run", action="store_true")

    r = sub.add_parser("record", help="comment + labels (+ close), authored as the token owner")
    r.add_argument("id", type=int)
    r.add_argument("result", help="pass | fail | blocked | pending")
    r.add_argument("--comment", required=True, help="Markdown file with the evidence comment ('-' = stdin)")
    r.add_argument("--severity", help="S1 (critical) .. S4 (cosmetic)")
    r.add_argument("--close", action="store_true", help="close the issue (follow the team's convention)")
    r.add_argument("--keep-severity", action="store_true", help="on a pass, keep existing severity labels")
    r.add_argument("--expect-user", help="refuse unless the token authors as this username")
    r.add_argument("--dry-run", action="store_true", help="print the requests, send nothing")

    w = sub.add_parser("sweep", help="verify every case is recorded")
    w.add_argument("ids", type=int, nargs="+")
    w.add_argument("--allow-open", action="store_true", help="open issues are fine (team leaves all open)")
    w.add_argument("--allow-open-fails", action="store_true", help="fails may stay open as bugs")
    return p


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):  # Arabic titles on a legacy Windows console must not crash
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass
    args = build_parser().parse_args(argv)
    try:
        t = Tracker(args)
        return {
            "whoami": cmd_whoami, "fetch": cmd_fetch, "show": cmd_show,
            "ensure-labels": cmd_ensure_labels, "record": cmd_record, "sweep": cmd_sweep,
        }[args.cmd](t, args)
    except TrackerError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
