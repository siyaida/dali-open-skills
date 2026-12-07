# Retire run summary: <server> - <YYYY-MM-DD>

**Retired:** <family 1>, <family 2>
**Kept live:** <splash page, gated site, shared images> - <one-line reason each>

## Archives (verified: count, bytes and rclone check)
| Family | Remote path | Size | CONTEXT.md |
|---|---|---|---|
| <family>-archive | `<remote>:<base>/<family>-archive/` | <MB> | yes |

## Erased
- Containers: <n> · volumes: <n> (<GB>) · images: <n> (shared ones kept: <list>)
- Trees: <paths> · vhosts: <sites> · cron lines: <n> · units: <names>

## Won back
| Metric | Before | After | Delta |
|---|---|---|---|
| Disk used | <GB> (<%>) | <GB> (<%>) | -<GB> |
| RAM available | <MB> | <MB> | +<MB> |
| Containers running | <n> | <n> | -<n> |

Why the archive is so much smaller than what was erased: redundant history thinned, derivable files
excluded (they come back from registries and lockfiles), real data compressed.

## Health
All kept URLs returned their usual status: <url> <code>, <url> <code>. No failed units.

## Left for the user
- [ ] <DNS record to remove or repoint>
- [ ] <third-party webhook or OAuth app to disable>
- [ ] Rotate any credential that was pasted during the run.
