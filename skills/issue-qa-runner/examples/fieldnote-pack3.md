# Worked example: Fieldnote, Pack 3

Fieldnote is a fictional B2B SaaS that drafts responses to tenders. Staging admin console:
`https://staging.fieldnote.example`; test tenant: `https://acme.fieldnote.example`. Tracker: GitHub
repo `fieldnote/app`. Everything here is invented to show the shape of a run.

## 1. What a case looks like (issue #42)

```markdown
Title: [Pack 3][FN-07] Gap analysis flags unanswered requirements

Labels: Pack 3, test-result:pending

### Preconditions
Tenant "acme" on the Professional plan. Logged in as a tenant editor.

### Steps
1. Open Analyzer → Upload new tender.
2. Upload tender-fn-2026-014.txt as the tender and proposal-fn-2026-014.txt as the proposal.
3. Click Analyze and wait for the result page.

### Expected
- The result lists R2 (ISO/IEC 27001) and R5 (on-site engineer) as gaps.
- R1, R3 and R4 are marked as answered.
```

## 2. What the agent does

1. `qa_tracker.py show 42` → reads the steps.
2. `make_fixtures.py ./qa-fixtures` → the tender/proposal pair with planted gaps R2 and R5.
3. Opens `https://acme.fieldnote.example/analyzer` (the user is already logged in), checks it is not on
   `/login`, finds the two file inputs with `find`, tries `file_upload` for each 1 KB file. Accepted.
4. Clicks Analyze through `browser_batch`, polls the processing page with `get_page_text`, reads the
   result page.
5. Observes R2 flagged, R5 **not** flagged (the proposal's R4 answer mentions "phone" and the model
   matched it to R5).

## 3. What gets recorded

`c42.md`:
```markdown
## FAIL - [Pack 3][FN-07] Gap analysis flags unanswered requirements
**Env:** https://acme.fieldnote.example/analyzer · Chrome · 2026-12-07
**Actual (does not match Expected):** gaps listed: R2 only. R5 (on-site engineer within 4 hours) is
shown as "answered", citing the proposal's R4 paragraph about phone support.
**Evidence:** result page /analyzer/results/7781; POST /api/analyses -> 201; fixture files
tender-fn-2026-014.txt and proposal-fn-2026-014.txt (attached to this comment).
**Likely root cause:** requirement matching accepts a weak keyword overlap ("support") as an answer.
**Severity:** S2 - a missed gap goes straight into a client's bid.
— <tester> (QA, Pack 3)
```

```bash
python qa_tracker.py record 42 fail --severity S2 --comment c42.md        # team rule: fails stay open
```
Output:
```
authoring as: <tester>
#42 open result=['test-result:fail'] severity=['severity:S2']
```

## 4. End of run (what the user is told)

```
Pack 3: 21/21 recorded - 17 pass, 3 fail, 1 blocked.
Finding clusters:
  - Requirement matching too permissive (FN-07, FN-09): S2.
  - Arabic PDF export leaves the "Quality assessment" heading in English (FN-15): S3.
Blocked: FN-18 "SMTP failure is non-fatal" - the backend still sends mail (email_sent: true), so the
  precondition did not take effect; needs a redeploy with SMTP disabled.
Reverted: acme's max_users override back to {} (verified after reload, PUT 200).
Sweep: CLEAN (fails left open as bugs, per the team rule).
Please rotate the token you pasted earlier in this chat.
```
