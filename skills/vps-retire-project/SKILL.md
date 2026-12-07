---
name: vps-retire-project
description: >-
  Retires a project from a Linux VPS the safe way. Inventories everything the project touches
  (containers, volumes, images, code trees, vhosts, cron, systemd units), backs it up to any rclone
  remote or S3-compatible bucket under a six-layer restore-complete doctrine (code, data, media,
  secrets, infra, external state), writes a CONTEXT.md with exact restore commands next to every
  archive, byte-verifies the remote copy, and only then, behind one explicit confirmation gate,
  erases it and reports the disk, RAM and CPU won back. Use when the user says "retire X from the
  server", "backup and erase X", "decommission X", "clean up the dead stacks on the VPS", "win
  back disk space from old projects" or "archive this project before we delete it".
license: MIT
compatibility: >-
  Needs SSH access to a Linux VPS with bash 4+ and coreutils, rclone (any recent release) with one
  configured remote (an S3-compatible bucket is the usual choice), and the project's own tools on
  the server (docker, pg_dump, mongodump, sqlite3...). Optional: a webhook URL for the final report.
  The operator's machine can be Windows, macOS or Linux.
metadata:
  version: "2.0.0"
  last-verified: "2026-12-07"
---

# VPS retire-project: back up, verify, then erase

This is a conversational wizard with **one hard gate**. You inspect and stage everything on your
own, but you never erase a single byte until the user approves the exact scope list you show them.

> **Prime directive.** A project may be erased only once it is *restore-complete* off the server.
> **The acid test:** could someone stand the full working system back up on a fresh VPS from the
> backup plus the git repository alone? If the answer is "mostly", it is not done.

## Inputs (ask once, in one message)

1. **Server access**: the SSH alias or host the user already uses. Never ask for a password; if
   a step needs `sudo` and passwordless sudo is off, hand the user the exact command to run.
2. **What to retire**: project names or name patterns (one "family" per project).
3. **Off-box target**: an rclone remote and base path, e.g. `backup:vps-archives/`. Any rclone
   backend works; S3-compatible buckets are the common case. No remote yet: set one up with
   [references/backup-recipes.md](references/backup-recipes.md) (keys from env vars, never echoed).
4. **What must stay live**: splash or "we moved" pages, gated static sites, shared files.
5. **Report channel** (optional): a webhook URL the user supplies, or "just tell me".

## The six-layer restore-complete doctrine

A family is complete only when every layer is **archived**, **pointed to a system of record**,
or **explicitly declared out of scope** in its CONTEXT.md.

| # | Layer | Treatment |
|---|-------|-----------|
| 1 | **Code** | Pointer to the git repo and branches. Dirty tree or unpushed commits: tar the working tree. Uncommitted work is unique data. |
| 2 | **Data** | Logical dumps (`pg_dump -Fc` per database + `pg_dumpall -g`, `mongodump --archive --gzip`, `sqlite3 .backup`, `mariadb-dump`). A stopped DB container is started briefly, dumped, stopped again. Also tar the raw volume as a second copy. |
| 3 | **Media / generated artifacts** | **Unique data, never "derivable".** User uploads and AI-generated output (portraits, voices, films) cannot be regenerated: the inputs are gone and generation is non-deterministic. Archive all of it. |
| 4 | **Secrets** | Env files found in the tree go inside the tar. Name the canonical secret store (password manager, vault, private repo) in CONTEXT.md. Shred plaintext hand-off files afterwards. |
| 5 | **Infra** | vhosts, compose files, systemd units, cron lines. Tiny, and restore-critical. |
| 6 | **External state** | Cannot be archived, so it must be **named** in CONTEXT.md with what breaks without it: DNS records, third-party webhooks, OAuth apps, CI secrets, voice clones or avatars at an AI vendor, payment-provider products. |

**Never archived** (say so in CONTEXT.md): docker images (re-pull or rebuild), `node_modules`,
`.venv`, `.next` and other build output (lockfiles are in git), package caches, and redundant
dump history (keep first, weekly and last three of any self-dump hoard).

## Step 1: Inspect (read-only, autonomous)

Run the bundled inventory. It contains no command that changes state.

```bash
ssh <host> 'bash -s -- --project <pattern>' < "${CLAUDE_SKILL_DIR}/scripts/inspect.sh"
```

It lists matching containers (with compose dir and ports), volumes with sizes and link counts,
images and **whether another container still uses them**, code trees with git status, env files,
media folders, vhosts that name the project or proxy to its ports, cron lines, systemd and pm2
units, then prints a draft ERASE/KEEP plan. Then add judgement the script cannot:

- **Trust the live system, not notes.** Memory files and old docs drift.
- **Look inside big volumes before planning.** A "19 GB volume" was once 15 GB of hourly
  self-dumps plus 3 GB of package cache. Plan representative picks, not blind tars.
- **Find what must stay live.** Erasing a "moved to X" splash page breaks the public story of the
  migration. Compose dirs are tiny and make resurrection easy: keep them unless told otherwise.

## Step 2: Present the scope (THE GATE)

Show two lists with sizes, then stop and wait:

1. **ERASE AFTER BACKUP**: containers, volumes, unshared images, trees, vhosts, cron lines, units.
2. **KEEP**: live fronts, shared images, compose dirs, shared assets, anything ambiguous, each with
   a one-line reason.

Rules: ambiguity goes to KEEP, never to ERASE. **No answer means no erase.** Approval covers
exactly the listed items; anything you discover later goes back through the gate.

## Step 3: Back up (autonomous after the gate)

- Stage under `/var/backups/retire-<YYYYMMDD>/<family>-archive/` (or any disk with room; check
  `df` first, staging needs roughly the compressed size of the family).
- Order: **dumps first** (start stopped DB containers briefly), then volume tars, then trees
  (`--exclude` flags go *before* the path arguments), then vhosts, compose files, units, cron.
- Write the family's **CONTEXT.md** from
  [templates/CONTEXT.template.md](templates/CONTEXT.template.md): what is inside, what was
  excluded and why, repo and branches, the six-layer checklist, what stayed live, and **copy-paste
  restore commands** starting from "fetch from the remote".
- Upload: `rclone copy <staging>/<family>-archive "<remote>:<base>/<family>-archive" --checksum`.

Exact commands per database and per layer: [references/backup-recipes.md](references/backup-recipes.md).

## Step 4: Verify (per family, before any deletion)

```bash
# runs on the server, where the staging folder and rclone live
ssh <host> 'bash -s -- <staging>/<family>-archive "<remote>:<base>/<family>-archive"' \
  < "${CLAUDE_SKILL_DIR}/scripts/verify-remote.sh"
```

It compares file count and bytes on both sides with `rclone size --json`, then runs
`rclone check --one-way` (hashes where the backend has them). Exit 0 = verified. Anything else:
**stop and investigate.** That family is not erasable. Add `--download` when the backend has no
usable hashes and the archive is small enough to read back.

## Step 5: Erase (only after the gate and a passing verify)

Capture BEFORE metrics (saved on your machine):
`ssh <host> 'bash -s -- snapshot' < "${CLAUDE_SKILL_DIR}/scripts/metrics.sh" > before.env`.
Then erase in this order, re-checking each item against the approved list:

containers → volumes → images (**re-check sharing now**: `docker ps -a --filter ancestor=<image>`;
skip any image another container uses; database and cache tags are often shared) → trees → vhost
symlinks (**`nginx -t` before every reload**) → cron lines → systemd units + `daemon-reload`.

**Never run `docker system prune -a --volumes`.** It also eats deliberately kept, stopped stacks.
Full order, commands and traps: [references/erase-and-measure.md](references/erase-and-measure.md).

## Step 6: Health-check and measure

- Request every KEPT public URL and compare with its normal status (401 on a gated site and 307 on
  a login redirect are healthy).
- Diff `docker ps` against before; confirm kept services and timers are still active.
- AFTER metrics the same way into `after.env`, then
  `bash "${CLAUDE_SKILL_DIR}/scripts/metrics.sh" diff before.env after.env`: disk (GB and %), RAM,
  containers.
  Load average right after the run is noise from the deletion I/O; attribute CPU wins to the
  containers that stopped.

## Step 7: Report

Tell the user, and post to their webhook if they gave one: what was erased and kept, the deltas,
the remote paths of each family and its CONTEXT.md, and anything external they must still do
(DNS, third-party webhooks). Update any recurring backup job that still lists the retired project,
and remove its dead cron lines. Summary template: [templates/run-summary.template.md](templates/run-summary.template.md).
Webhook post (only to a URL the user gave you):
`curl -fsS -X POST -H 'Content-Type: application/json' --data @summary.json "$RETIRE_WEBHOOK_URL"`
with `{"text": "..."}` (the shape Slack, Mattermost and most chat webhooks accept).

**Explaining the size gap** (people will ask why 40 GB erased became 600 MB archived): backups keep
information, not bytes. Redundant history is thinned, derivable artifacts are excluded and come
back from registries and lockfiles, and real data compresses 8-20x (live database volumes are
mostly preallocation, journals and indexes; the logical dump is small).

## References

- [references/backup-recipes.md](references/backup-recipes.md): read when setting up the rclone
  remote or writing dump, tar and restore commands for a family.
- [references/erase-and-measure.md](references/erase-and-measure.md): read before Step 5; ordered
  erase commands, image-sharing check, vhost and unit removal, health checks, metrics.
- [templates/CONTEXT.template.md](templates/CONTEXT.template.md): the per-family CONTEXT.md.
- [templates/run-summary.template.md](templates/run-summary.template.md): the end-of-run summary.
- Scripts (all read-only): `scripts/inspect.sh`, `scripts/verify-remote.sh`, `scripts/metrics.sh`;
  each has `--help`.
