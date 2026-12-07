# Issue QA Runner
> A QA pack of GitLab or GitHub issues goes in; every case executed in your real browser and recorded on its issue (label, severity, signed evidence, close) comes out.

Manual QA packs die in the last mile: the tests get run, but results end up in a chat thread, signed
by a bot, with half the labels missing. This skill runs each case through Claude in Chrome, records
the verdict as the human tester through the tracker's API, re-reads every issue to prove the labels
stuck, and knows the browser and platform traps that cost real hours on earlier runs.

## What you get

| Output | Where |
|---|---|
| One evidence comment per case (observed vs expected, URLs, status codes, severity) | on each issue, authored by the tester |
| `test-result:pass/fail/blocked` + `severity:S1-S4` labels, close per your team's rule | on each issue |
| A final sweep proving N/N recorded, none pending | in chat |
| Finding clusters, reverted test config, things left to restore | in chat |
| Optional per-case progress and a final tally | your chat webhook |

## Example

> "Run the Pack 3 tests from `fieldnote/app` on GitHub against staging. Fails stay open as bugs."

The agent checks the token belongs to a human, lists the 21 cases, opens
`https://staging.fieldnote.example` and `https://acme.fieldnote.example`, and waits for you to log in.
It generates upload fixtures, runs the cases in a blocker-aware order (the rate-limit case last),
drives the React admin console through page JavaScript where clicks do not land, and records each
verdict. It ends with: 21/21 recorded, 17 pass, 3 fail, 1 blocked, a sweep that prints CLEAN, and a
reminder to rotate the token you pasted. See `examples/fieldnote-pack3.md`.

## Requirements

- Claude Code with the Claude in Chrome extension (start with `claude --chrome`; needs a direct
  Anthropic plan, not available inside WSL).
- Python 3.10+ (standard library only).
- The tester's own GitLab or GitHub personal token, saved in a file (`QA_TOKEN_FILE`). Scope: issues
  read/write on the project.
- Optional: `glab` or `gh`, and an incoming-webhook URL for progress.
- Cost: nothing beyond your plan. Time: roughly 3-8 minutes per case.

## Install

```
/plugin install product-engineering@dali-open-skills
```
Manual: copy `skills/issue-qa-runner` to `~/.claude/skills/`.

## How it works

```
SETUP          FETCH            EXECUTE (per case)          RECORD (as the human)       CLOSE-OUT
tools, tabs -> pack via API  -> read steps, drive Chrome -> comment + labels + close -> revert config,
you log in     blocker-aware    text reads, JS where UI     re-read, retry labels       sweep = CLEAN,
whoami=human   order            cannot, evidence            optional webhook            rotate tokens
```

## Gotchas it already knows

- Results are signed with the tester's token; bot tokens are refused, and nobody is impersonated.
- You log in; it never types a password, and it tests lockout at the login API instead.
- Repeated form keys collapse to the last label on GitLab; it sends one JSON string, then re-reads.
- React-controlled inputs ignore `form_input`; `execCommand('insertText')` plus a DOM click works.
- Trust `read_network_requests` and the app's own API over toasts; never reload right after Save.
- `resize_window` does not change the viewport; layout is read with `innerWidth` and `matchMedia`.
- Usage gates depend on metering; a counter stuck at zero is the bug, not each gate.
- `file_upload` takes shared files up to 10 MB per call (observed 2026-12); bigger ones go to you.

## Limits

- Web apps only, in a Chromium browser on your machine. No native mobile apps.
- It executes and records; it does not fix the app's code.
- Cases must be written as issues with steps and an expected result; it will not invent acceptance
  criteria.
- Login, CAPTCHA, MFA and file drags beyond the upload tool's limits stay with you.

## Origin

Distilled from real QA runs (21-case feature and security/edge/RTL packs on self-hosted GitLab).
Examples use the fictional brand Fieldnote.
