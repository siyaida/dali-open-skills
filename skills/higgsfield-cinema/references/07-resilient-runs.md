# 07 - Resilient paid runs: journal, idempotency, resume, spend

Generations take one to five minutes each, and a film needs a dozen or more. Long polls
drop. What matters is that a dropped connection or a crash never pays twice.

## What went wrong in 2026-04 (observed)

The SDK's polling loop reused one long-lived connection. On Windows it died with
`WinError 10054` (connection reset) after about 45 seconds of polling a video job. The job
kept running on the server, but the script lost track of it, and a naive retry submitted
(and paid for) a second copy.

## What `submit.py` does about it

| Risk | Defence |
|---|---|
| Crash or Ctrl-C after submitting | `.hf-state/<job>.json` stores `request_id` at once; the next run polls it instead of resubmitting |
| Timeout during the submit call itself | deterministic `Idempotency-Key` (job id + model + resolved args + attempt): resending returns the same request (verified 2026-12) |
| Stale connection while polling | every poll is a fresh HTTP connection (stdlib `urllib`) |
| Queue full | `429` + `Retry-After`: wait and resend with the same key; nothing was charged |
| 5xx, network error | backoff with jitter, same key |
| Long jobs | `--timeout` stops polling, not the job; re-run the same command to resume for free |
| Results expire | outputs are downloaded as soon as a job completes (files are kept about 7 days) |
| Prompt edited after a run | the job shows `changed`; nothing is resubmitted until you `--reset` it |
| Failed or `nsfw` job | stays in the journal; `--reset <id>` bumps the attempt so the key and request are new |

States in the plan table: `new`, `pending` (submitted, resume), `done`, `changed`,
`failed`, `nsfw`, `canceled`.

## Stages and references

Jobs run stage by stage: all submissions of a stage, then polling until they finish, then the
next stage. That is how a portrait (stage 1) feeds character keyframes (stage 2) that feed
motion (stage 3). References inside `args`:

- `@url:<job>`: the job's output URL (no upload; valid for about 7 days)
- `@output:<job>`: the job's downloaded, cropped file, uploaded (cached by hash)
- `@file:<path>`: any local file, uploaded (cached by hash)

A job that references something missing is shown as `blocked` and skipped.

## The spend gate

- Default is a dry run: the plan table, the count of new submissions and the estimate. No
  network calls at all.
- `--run --max-usd N` spends, and stops before any job that would pass the cap.
- If any new job has no price, the run needs `--confirm-unknown-cost` as well; add
  `--max-jobs N` as a hard count cap. Get prices from `pricing_usd` in the jobs file, `--price-usd`
  for `run`, or `--estimate` (the free estimate endpoint).
- Every submission and outcome goes to `hf-ledger.jsonl` next to the jobs file (estimates,
  ids and statuses; never keys). Report the total to the user after each run and compare it
  with the console balance.

## Probing a model's accepted values

`submit.py probe <model>` sends deliberately wrong values (`aspect_ratio: "bogus"`,
`duration: 999`) to the estimate endpoint, which validates without generating. Read the
enums from the error. Only if that tells you nothing, `--submit --run --confirm-unknown-cost`
submits the broken request and cancels it at once (a cancelled queued request is refunded;
one that already started may bill). Observed 2026-04: some DoP models accepted garbage
fields, ran and billed; that is why the estimate path comes first.

## Concurrency

Higgsfield queues requests above your concurrency limit (2026-12 docs), so submitting a whole
stage at once is fine; the queue-full `429` is handled. Two films can run as two batches in
parallel from different folders: their journals never collide.
