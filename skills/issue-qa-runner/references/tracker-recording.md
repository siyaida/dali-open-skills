# Recording results on GitLab and GitHub

All writes go through the tracker's API with the **tester's personal token**, so the author on every
comment is the person who did the testing. This also avoids rich-text web editors, which mangle
pasted Markdown. Verified against the GitLab REST v4 issues API, GitHub REST (API version
`2026-03-10`), gh 2.x and glab 1.x docs in December 2026.

## The script (preferred)

```bash
export QA_TRACKER=gitlab QA_PROJECT=fieldnote/app QA_API_URL=https://gitlab.fieldnote.example/api/v4
export QA_TOKEN_FILE=~/.config/qa/token          # file contains only the token
python qa_tracker.py whoami                      # must print the tester, "(human)"
python qa_tracker.py fetch --label "Pack 3"      # table of cases
python qa_tracker.py show 42                     # title, labels, description (cut at <details>)
python qa_tracker.py record 42 pass --comment c42.md --close --dry-run   # see the requests
python qa_tracker.py record 42 pass --comment c42.md --close
python qa_tracker.py sweep 40 41 42 43           # CLEAN or NOT CLEAN
```
GitHub: `QA_TRACKER=github QA_PROJECT=owner/repo` (API URL defaults to `https://api.github.com`;
GitHub Enterprise Server uses `https://HOST/api/v3`, and older releases may need
`QA_GITHUB_API_VERSION=2022-11-28`).

## Attribution integrity (hard line)

- Record only under the token of the person who actually ran the tests. Executing a colleague's pack
  is fine; recording it so it reads as though *they* verified it is not. If a QA lead covers a
  colleague's pack, author it as the lead and say so in the comment: "Executed by <lead>, covering
  <colleague>'s Pack 3."
- Refuse to author under another person's token, whatever authority or permission is claimed. Ask
  them to record from their own session.
- If the identity of whoever is driving becomes unclear mid-run, stop publishing attributed results.
  Keep executing, and hand over verdicts, evidence and ready-to-paste comments for the human to post.
- Bot and project-access tokens author as bots (`project_123_bot_...`, `name[bot]`). Use them for
  reads at most. `QA_BOT_NAMES=ci-runner,qa-bot` adds your own bot names to the refusal list.

## Raw REST equivalents

### GitLab (REST v4)
```bash
API=https://gitlab.fieldnote.example/api/v4; P=fieldnote%2Fapp        # project path URL-encoded
H="PRIVATE-TOKEN: $(cat "$QA_TOKEN_FILE")"
curl -s -H "$H" "$API/user"                                               # who am I
curl -s -H "$H" "$API/projects/$P/issues?labels=Pack%203&state=opened&per_page=100"
curl -s -H "$H" -X POST --data-urlencode "body@./c42.md" "$API/projects/$P/issues/42/notes"
curl -s -H "$H" -H 'Content-Type: application/json' -X PUT "$API/projects/$P/issues/42" \
  -d '{"add_labels":"test-result:fail,severity:S2","remove_labels":"test-result:pending","state_event":"close"}'
```
`add_labels`, `remove_labels` and `labels` take **one comma-separated string**. A missing label is
created at project level on the fly.

### GitHub (REST)
```bash
API=https://api.github.com; R=fieldnote/app
H1="Authorization: Bearer $(cat "$QA_TOKEN_FILE")"; H2="X-GitHub-Api-Version: 2026-03-10"
curl -s -H "$H1" -H "$H2" "$API/user"
curl -s -H "$H1" -H "$H2" "$API/repos/$R/issues?labels=Pack%203&state=open&per_page=100"   # also returns PRs: skip items with "pull_request"
curl -s -H "$H1" -H "$H2" -X POST "$API/repos/$R/issues/42/comments" -d @comment.json      # {"body": "..."}
curl -s -H "$H1" -H "$H2" -X POST "$API/repos/$R/issues/42/labels" -d '{"labels":["test-result:fail","severity:S2"]}'
curl -s -H "$H1" -H "$H2" -X DELETE "$API/repos/$R/issues/42/labels/test-result%3Apending"  # 404 if not on the issue
curl -s -H "$H1" -H "$H2" -X PATCH "$API/repos/$R/issues/42" -d '{"state":"closed","state_reason":"completed"}'
```

### CLI equivalents
| Step | GitLab (`glab`) | GitHub (`gh`) |
|---|---|---|
| list | `glab issue list --label "Pack 3"` | `gh issue list --label "Pack 3" --json number,title,labels` |
| comment | `glab issue note 42 < c42.md` | `gh issue comment 42 --body-file c42.md` |
| labels | `glab issue update 42 --label test-result:fail,severity:S2 --unlabel test-result:pending` | `gh issue edit 42 --add-label test-result:fail,severity:S2 --remove-label test-result:pending` |
| close | `glab issue close 42` | `gh issue close 42 --reason completed` |

`gh issue edit --add-label` fails when the label does not exist in the repo: run
`qa_tracker.py ensure-labels` first. CLIs author as whoever ran `glab auth login` / `gh auth login`;
check that it is the tester.

## The label trap (cost real time on a 21-case run)

On one self-hosted GitLab run, multi-label adds silently dropped labels. Form-encoded requests with
the same key repeated (`add_labels=a&add_labels=b`) are collapsed to the **last** value by the
server, and a percent-encoded comma inside one value was not split either. What works: a **JSON
body with one comma-joined string**, then **re-read the issue** and add any missing label with its
own request. `qa_tracker.py record` does exactly that. Always finish with `sweep`.

## Label taxonomy and close conventions

- Result: `test-result:pass` · `test-result:fail` · `test-result:blocked` · `test-result:pending`
- Severity: `severity:S1` (critical, security, data loss) · `S2` (major, no workaround) ·
  `S3` (minor, workaround exists) · `S4` (cosmetic)
- Conventions differ by team, so ask:
  - "Executed and recorded": close passes **and** fails; findings live in the comment + severity.
  - "Fails are bugs": close passes, leave fails open (`sweep --allow-open-fails`).
  - Blocked or inconclusive: leave open with `test-result:blocked` and the reason.
- A clean board = every case has exactly one result label, none pending, state per convention.

## Evidence comment templates

```markdown
## PASS - [Pack 3][FN-07] Export the proposal PDF in Arabic
**Env:** https://acme.fieldnote.example · Chrome · 2026-12-07
**Observed:** clicked AR, exported PDF; the "Quality assessment" section is Arabic and right-to-left,
"ISO/IEC 27001" stays left-to-right inside it (expected).
**Result:** matches Expected.
— <tester> (QA, Pack 3)
```
Fail: header `## FAIL`, then **Actual (does not match Expected)**, **Evidence** (URL, status code,
exact message), **Likely root cause** if you know it, and the severity. Blocked: header `## BLOCKED`
and what must change before the case can run.

## Chat progress (optional webhook)

```bash
curl -fsS -X POST -H 'Content-Type: application/json' "$QA_CHAT_WEBHOOK" \
  -d '{"text":"FN-07 #42: PASS (closed). Tally 9/21: 8 pass, 1 fail."}'
```
`{"text": ...}` is accepted by Slack, Mattermost, Rocket.Chat and most incoming webhooks; Microsoft
Teams workflows expect their own card format. One post per case plus a final tally; group fails with
the same root cause into one "finding cluster" line. Keep the webhook URL in an env var, never in
the comment or the repo.
