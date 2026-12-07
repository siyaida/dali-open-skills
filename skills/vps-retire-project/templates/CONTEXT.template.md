# Backup context: <PROJECT> (full archive before erasure, <YYYY-MM-DD>)

_Written once at archive time. Lives next to the archive files on the remote. Do not edit after upload;
add a dated note at the bottom instead._

## What is backed up
- `<file>` - <what it is, source path, container or service it belonged to, size>
- `<file>` - ...
- **Deliberately NOT backed up:** docker images (re-pull or rebuild from the repo) · `node_modules`,
  `.venv`, `.next` and other build output (lockfiles are in git) · package caches · redundant dump
  history (kept: first, weekly, last three) · <anything else, and why>

## Six-layer checklist
- [ ] **Code**: repo `<host>/<owner>/<repo>`, branches `<env -> branch>`; working-tree tar included? <yes / no / not needed: clean and pushed>
- [ ] **Data**: dumps `<files>`; raw volume tars `<files>`; DB container was <running / started briefly for the dump>
- [ ] **Media / generated artifacts**: `<files>` | "none existed" (checked: <folders looked at>)
- [ ] **Secrets**: env files inside `<tar>`; canonical copy in `<secret store name>`; `docker-inspect.json` contains env vars
- [ ] **Infra**: `infra.tgz` (vhosts, units, compose); cron lines in `cron-lines.txt`
- [ ] **External state** (cannot be archived; named with what breaks without it):
      - DNS: `<record>` -> currently points to <target>; <what to change on restore>
      - Webhooks / OAuth apps / CI secrets: <where, owner account>
      - Vendor-side assets (voice clones, avatars, payment products): <vendor, id, what is lost if the account goes>

## Linked repo
`<owner>/<repo>` - branches: <env -> branch>. Runbooks: <README / deploy doc in the repo>.

## How to restore (copy-paste)
```bash
# 0. fetch from the remote
rclone copy "<remote>:<base>/<family>-archive/" ./restore/ && cd restore && sha256sum -c SHA256SUMS
# 1. code
git clone <repo-url> /opt/<name> && git -C /opt/<name> checkout <branch>
tar xzf tree-<name>.tgz -C /opt        # only if a working-tree tar exists
# 2. data
docker compose -f /opt/<name>/compose.yml up -d <db-service>
docker exec -i <db> psql -U postgres -f - < pg-globals.sql
docker exec -i <db> createdb -U postgres <db>
docker exec -i <db> pg_restore -U postgres --no-owner --clean --if-exists -d <db> < pg-<db>.dump
# 3. media
docker volume create <media-volume>
docker run --rm -v <media-volume>:/v -v "$PWD":/in alpine tar xzf /in/vol-<media-volume>.tgz -C /v
# 4. secrets and 5. infra
<restore .env from the secret store>; sudo tar xzf infra.tgz -C /
sudo ln -s /etc/nginx/sites-available/<site> /etc/nginx/sites-enabled/ && sudo nginx -t && sudo systemctl reload nginx
docker compose -f /opt/<name>/compose.yml up -d
# 6. external state: <DNS / webhook steps>
# 7. verify
curl -s -o /dev/null -w '%{http_code}\n' https://<public-url>    # expect <code>
```

## What stayed live on the server
<splash or redirect pages, gated static sites, compose dirs, shared files - and why>

## Retention
Archive is add-only; nothing here is auto-deleted. <bucket versioning / object lock: on | off>.
