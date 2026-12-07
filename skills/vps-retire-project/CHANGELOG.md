# Changelog

## 2.0.0 — 2026-12-07

- Generalized the off-box target: any rclone remote or S3-compatible bucket, configured with keys from
  environment variables (no provider, host, user or path from the original server remains).
- New `scripts/inspect.sh`: a read-only inventory (containers with compose dir and ports, volumes with
  sizes, image sharing, code trees with git state, env files, media folders, vhosts matched by name or
  proxied port, cron, systemd, pm2) that prints a draft ERASE/KEEP plan.
- New `scripts/verify-remote.sh`: replaces the `du -sb` vs `rclone size` comparison (which also counted
  directory entries) with `rclone size --json` on both sides plus `rclone check --one-way`.
- New `scripts/metrics.sh`: before/after snapshots and a delta printout for the final summary.
- Corrected the image-sharing check: `docker system df -v` "SHARED SIZE" means shared layers, not shared
  use; the skill now uses `docker ps -a --filter ancestor=<image>` at plan time and again at delete time.
- Added per-database dump recipes (PostgreSQL 19 docs, MariaDB, MongoDB tools, SQLite, Redis) and traps
  found on real runs: `docker exec -t` corrupting dumps, `pg_dumpall` being plain-SQL only, add-only
  `rclone copy` instead of `sync`, crypt remotes needing `cryptcheck`.
- Notification is now an optional generic webhook; the private chat app, member map and personal report
  files are gone.
- Split the long SKILL.md into a wizard plus `references/backup-recipes.md` and
  `references/erase-and-measure.md`; added a run-summary template; CONTEXT template gained a restore drill.
