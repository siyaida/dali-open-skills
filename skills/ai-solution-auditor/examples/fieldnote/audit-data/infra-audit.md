# Infrastructure audit: Fieldnote
Date: 2026-12-07 · Environment: production · Assessed by: infra-auditor
Snapshot: `infra_snapshot.sh` 2.0.0, default sections, `--sudo` approved, `--deep` not approved. Nothing was changed.

## Scores
| Dimension | Score | Status | One-line reason |
|---|---|---|---|
| System health | 7/10 | Green | 8 vCPU, 32 GB, disk 61%, no OOM kills |
| Security | 3/10 | Red | Database published to the internet through Docker (INF-01) |
| Stack currency | 6/10 | Yellow | Supported OS; 12 security updates pending |
| Backup and recovery | 3/10 | Red | Backups on the same disk, never restored |
| Monitoring | 3/10 | Red | No metrics agent or alerting |

Server: Ubuntu LTS, 8 vCPU, 32 GB RAM, 320 GB disk, no GPU. Services: nginx, Docker with 6 containers
(web, api, worker, postgres with pgvector, redis, flower).

## Findings
| ID | Severity | Finding | Evidence | Recommended fix | Effort |
|---|---|---|---|---|---|
| INF-01 | Critical | Postgres reachable from the internet | `docker ps`: `0.0.0.0:5432->5432/tcp`; ufw denies 5432 but Docker rules bypass ufw; `DOCKER-USER` chain empty | Publish as `127.0.0.1:5432:5432` or drop the port; rotate the database password | S |
| INF-02 | High | Backups not off-site and never restored | Cron `pg_dump` to `/var/backups` on the root disk; owner has no restore test on record | Encrypted off-site copies, quarterly restore test | S |
| INF-03 | Medium | 37 pending updates (12 security), reboot required | `apt list --upgradable` (cache 2 days old); reboot flag set | Patch window this week, then unattended security upgrades | S |
| INF-04 | Medium | No metrics or alerting | No exporter or agent among services | Host and container metrics with disk, memory and error alerts | M |
| INF-05 | Low | 4 of 6 containers run as root | `docker inspect --format` user field empty | Non-root users in Dockerfiles | S |

## Not assessed
- Cloud provider firewall (not visible from the host)
- Filesystem scans (`--deep` not approved)

## Questions for the owner
- Is there a cloud firewall in front of the host? It changes INF-01 from Critical to High only if it blocks 5432.
