# VPS Retire-Project
> A project name on your VPS goes in; a verified off-box archive with restore instructions, a clean server and a before/after space report come out.

Deleting a dead project is easy. Deleting it so that you could still bring it back is not: the
database dump gets taken but the uploaded media is forgotten, the vhost is gone, nobody wrote down
the DNS record. This skill makes the agent prove each project is restore-complete across six layers,
byte-verify the remote copy, and ask you once, with an exact list, before anything is erased.

## What you get

| Output | Where |
|---|---|
| One archive family per project (dumps, volume tars, tree tar, infra tar, `SHA256SUMS`) | your rclone remote |
| `CONTEXT.md` per family: contents, exclusions, six-layer checklist, copy-paste restore commands | next to the archive |
| A scope list (ERASE / KEEP, with sizes) for your approval | in chat, before anything is deleted |
| Verification output (file count, bytes, `rclone check`) per family | in chat |
| Run summary: what went, what stayed, disk and RAM won back, follow-ups | in chat, optionally to a webhook |

## Example

> "Retire `portrait-beta` and the old `labs` site from our VPS. Archive to `backup:vps-archives`."

The agent runs the read-only inventory over SSH and finds two containers, a Postgres volume, a
4 GB `generated/` folder of AI portraits, an nginx vhost for `labs.lumora.example` and two cron
lines. It proposes: erase the containers, volumes, tree and cron lines; keep the shared `postgres`
image and the `labs` splash page that tells visitors the product moved. You say yes. It dumps the
database, tars the media in full, writes CONTEXT.md, uploads, verifies, erases in order, checks
that `labs.lumora.example` still answers 200, and reports 31 GB freed.

## Requirements

- SSH access to a Linux VPS (bash 4+, coreutils); passwordless sudo helps but is not required.
- `rclone` with one configured remote. Any backend works; an S3-compatible bucket is typical.
- The project's own tools on the server: `docker`, `pg_dump`, `mongodump`, `sqlite3`... as needed.
- Optional: a webhook URL for the summary.
- Cost: storage at your provider only. Time: 20-60 minutes per project, mostly upload time.

## Install

```
/plugin install growth-and-ops@dali-open-skills
```
Manual: copy `skills/vps-retire-project` to `~/.claude/skills/`.

## How it works

```
INSPECT -> SCOPE LIST -> [ YOUR YES ] -> BACK UP -> VERIFY -> ERASE -> HEALTH + MEASURE -> SUMMARY
read-only  erase/keep     one gate      6 layers   bytes +   ordered   kept URLs, disk,     what went,
inspect.sh with sizes                   CONTEXT.md rclone    re-check  RAM delta            what stayed
                                                   check     sharing   metrics.sh
```

All three bundled scripts (`inspect.sh`, `verify-remote.sh`, `metrics.sh`) are read-only. The only
destructive commands live in the erase step, run by the agent after your approval.

## Gotchas it already knows

- Media and AI-generated output are unique data, never "derivable". Archive them in full.
- The acid test is a fresh VPS restored from backup plus git alone. "Mostly" fails it.
- Verify count, bytes and hashes on the remote before deleting anything; no match, no erase.
- Re-check image sharing at delete time; database images are usually shared with kept stacks.
- Never `docker system prune -a --volumes`; it eats stacks you kept stopped on purpose.
- `docker exec -t` corrupts binary dumps; `tar --exclude` must come before the paths.
- Archives are add-only: `rclone copy`, never `rclone sync`, toward the backup.
- Keep "we moved" splash pages live; erasing them breaks the public story of a migration.

## Limits

- Linux servers only (systemd, cron, nginx/Caddy/Apache paths). No Kubernetes, no managed PaaS.
- External state (DNS, webhooks, vendor-side assets) is listed, not archived or changed.
- It does not decide retention or delete old archives; archives are kept until you remove them.
- Restore is documented per family, not automated.

## Origin

Distilled from real retire runs on a production VPS (one run archived five stacks and freed about
40 GB). Examples use the fictional brand Lumora.
