---
name: issue-qa-runner
description: >-
  Executes a QA test pack whose cases live as GitLab or GitHub issues. Reads each case's steps and
  expected result, drives the live web app through Claude in Chrome, and writes the verdict back to
  the issue as the human tester (result label, severity, signed evidence comment, close per the
  team's convention), with optional chat-webhook progress. Covers feature packs and security,
  edge-case and RTL or localization packs, driving them through page JavaScript where the UI cannot.
  Use when the user says "run the QA pack", "execute the test cases from GitLab", "run the GitHub
  test issues", "run the Pack 3 tests", "test the app and label the issues", "QA from the tracker"
  or "do the QA run in Chrome".
license: MIT
compatibility: >-
  Needs Claude Code with the Claude in Chrome extension connected (start with claude --chrome; a
  direct Anthropic plan is required), Python 3.10+, and the tester's own GitLab or GitHub personal
  token stored in a file (QA_TOKEN_FILE). Optional: glab or gh CLI, and an incoming-webhook URL for
  chat progress. Works on Windows, macOS and Linux (not inside WSL).
metadata:
  version: "2.0.0"
  last-verified: "2026-12-07"
---

# Issue QA runner: tracker test cases, executed in Chrome, recorded as the human

Run a **test pack** whose cases are tracker issues. Execute each case against the live app with the
Claude in Chrome tools and write the verdict back to the issue. This skill executes and records; it
does not patch the app's source.

**Done means:** every targeted issue carries exactly one `test-result:pass|fail|blocked` label, a
severity on fails, and a signed evidence comment, and is closed or left open per the team's rule.

## Golden rules (never break these)

1. **Sign as the human tester, never a bot.** Record with the tester's personal token so the author
   is the person who did the testing. `scripts/qa_tracker.py` refuses bot tokens. Never record under
   someone else's token to make it look like they verified it; see the attribution section in
   [references/tracker-recording.md](references/tracker-recording.md).
2. **Never type passwords.** The user logs into every tab; you drive afterwards. Claude in Chrome
   pauses at login pages and CAPTCHAs by design. No SSH "fixes" to reset credentials.
3. **Uploads: tool first, user fallback.** Generate fixtures with `scripts/make_fixtures.py`. Try
   `file_upload` for files the session can read (10 MB total per call, observed 2026-12). Refused,
   too big, or no file input: tell the user the exact file and the exact dropzone, wait for "dropped".
4. **Revert every test-only change** (overrides, keys, plan tiers, feature flags) and verify after a
   reload. List anything the user must restore.
5. **Usage gates: check metering first.** A budget or quota gate can only fire if usage is counted. If
   the counter reads 0 after real activity, the bug is the metering, not the gate.
6. **Drive security, edge and RTL cases through `javascript_tool`** where the UI cannot: login API
   rate limits (no password typing), offline via fetch override (never toggle real Wi-Fi), session
   expiry via token removal, layout via `innerWidth` and `matchMedia`.
7. **Flag systemic findings and ask.** When one app-wide problem breaks the premise of several cases
   (no language switcher, AI backend down, broken metering), record it once and ask the user for a
   QA-lead decision before scoring the dependent cases.
8. **Never fake a pass.** Blocked or inconclusive cases get `test-result:blocked` (or stay pending)
   with a comment that says exactly what blocked them.
9. **Ask before outward or irreversible steps** (deleting keys, S1 escalations, messages to people)
   unless the user chose fully autonomous mode. At the end, remind the user to rotate any token
   pasted into the chat.

## Inputs (one question round if missing)

- **Tracker**: GitLab or GitHub, API URL (self-hosted is fine), project (`group/project` or
  `owner/repo`), and the path to a file holding the **tester's** personal token. Verify it with
  `python "${CLAUDE_SKILL_DIR}/scripts/qa_tracker.py" whoami`.
- **Which pack**: a label (e.g. `Pack 3`), assignee, or milestone.
- **App**: the URLs to open (for example the admin console `https://staging.fieldnote.example` and a
  tenant `https://acme.fieldnote.example`), and confirmation that the user will log in each tab.
- **Conventions**: close passes only, or passes and fails? Label prefixes if not `test-result:` and
  `severity:`.
- **Mode**: confirm per case, or fully autonomous (stop only on a FAIL at S1 or a blocker).
- **Progress** (optional): an incoming-webhook URL for chat updates.

Export once per session (token file, never the token itself):
`QA_TRACKER`, `QA_PROJECT`, `QA_API_URL`, `QA_TOKEN_FILE`. Never echo the token back.

## Workflow

### Phase 0: Setup
1. Load the browser tools in one call:
   `ToolSearch select:mcp__claude-in-chrome__tabs_context_mcp,mcp__claude-in-chrome__tabs_create_mcp,mcp__claude-in-chrome__navigate,mcp__claude-in-chrome__computer,mcp__claude-in-chrome__get_page_text,mcp__claude-in-chrome__read_page,mcp__claude-in-chrome__find,mcp__claude-in-chrome__form_input,mcp__claude-in-chrome__browser_batch,mcp__claude-in-chrome__javascript_tool,mcp__claude-in-chrome__read_network_requests,mcp__claude-in-chrome__file_upload`
2. `tabs_context_mcp` (`createIfEmpty: true`), open one tab per surface, **ask the user to log in to
   each**, and wait.
3. `qa_tracker.py whoami` (must print a human) and `qa_tracker.py ensure-labels --dry-run`; create
   missing labels only with the user's OK.

### Phase 1: Fetch the pack
`qa_tracker.py fetch --label "Pack 3"`, then `show <id>` per case. Build an ordered work list:
cases needing no seeded data first (admin config), then data-dependent ones, and the **rate-limit /
lockout case last** (it locks the account or IP for minutes). Note up front which cases need uploads.

### Phase 2: Execute each case
- Read Steps and Expected. Drive with `navigate`, `find`, `read_page`, `computer`; batch predictable
  steps with `browser_batch`.
- **Default to text reads** (`get_page_text`, `read_page`, `find`). Screenshots depend on the app's
  renderer: try one; if it hangs, stay on text.
- **Check the session before acting.** Tenant sessions often expire fast and silently land on
  `/login`. If a tab bounced, ask the user to log in again.
- **Trust the authoritative source over the toast:** confirm writes with `read_network_requests`
  (the PUT/POST and its status) and the app's own API read-back.
- Security, edge and RTL packs: follow [references/edge-security-rtl.md](references/edge-security-rtl.md).
- Capture concrete evidence: exact toast text, URL, status codes, scores, the language of a PDF section.

### Phase 3: Record the verdict (as the human)
Write the evidence comment to a file, then:
```bash
python "${CLAUDE_SKILL_DIR}/scripts/qa_tracker.py" record 42 fail --severity S2 --comment c42.md --close
```
It posts the comment, swaps the result label (removes pending and any old result), sets the
severity, closes if asked, then **re-reads the issue and retries any label that did not stick**.
Use `--dry-run` first on a new tracker. Retest that flips a verdict: record again with the new
result; a pass drops old severity labels. Respect a developer's close state unless told to reopen.

### Phase 4: Progress (optional)
One short webhook post per case and a final tally; pattern in
[references/tracker-recording.md](references/tracker-recording.md).

### Close-out
- Revert every test-only change and verify after a reload.
- `qa_tracker.py sweep <ids...>` (add `--allow-open-fails` if fails stay open as bugs) must print
  `CLEAN`.
- Tell the user: N/N recorded, pass/fail/blocked split, finding clusters (same root cause grouped),
  what was reverted, what they must restore, and the token-rotation reminder.
  Worked example: [examples/fieldnote-pack3.md](examples/fieldnote-pack3.md).

## References

- [references/tracker-recording.md](references/tracker-recording.md): read before Phase 3; the script,
  raw GitLab and GitHub REST calls, glab/gh equivalents, label taxonomy, close conventions,
  attribution integrity, comment templates, webhook progress.
- [references/browser-gotchas.md](references/browser-gotchas.md): read before Phase 2; Claude in
  Chrome tool list, uploads, React-controlled inputs, Radix tabs, `javascript_tool` quirks, sessions,
  PDFs and bilingual checks.
- [references/edge-security-rtl.md](references/edge-security-rtl.md): read for security, edge-case,
  RTL/localization, usage-gate and email-delivery cases.
- `scripts/qa_tracker.py` (tracker reads and writes, `--help`, `--dry-run`) and
  `scripts/make_fixtures.py` (upload fixtures, `--help`).
