# VPS deployment: Docker Compose + Caddy

For the docs and deploy roles of `liberator-artifact-builder`, and for the user. Target: Ubuntu
26.04 LTS or 24.04 LTS, 2 vCPU / 2 GB RAM minimum (CRA builds need the memory), 20 GB disk.
Commands follow docs.docker.com/engine/install/ubuntu and caddyserver.com/docs as of 2026-12-07.
Nothing here runs without the user: the skill writes files; the user (or the skill, after an
explicit yes) runs them.

## Shape

```
internet :80 :443 -> caddy -> /api/*  -> backend (uvicorn :8000) -> mongo (internal only)
                           -> /*      -> frontend (nginx :80, static build)
```

Caddy gets certificates automatically once DNS points at the server and ports 80 and 443 are open.
MongoDB publishes no port.

## 1. Server basics (once)

```bash
# as root on first login: a sudo user with your SSH key, then no root or password logins
adduser deploy && usermod -aG sudo deploy
rsync --archive --chown=deploy:deploy ~/.ssh ~deploy/
# /etc/ssh/sshd_config: PermitRootLogin no, PasswordAuthentication no; then: systemctl restart ssh
ufw allow OpenSSH && ufw allow 80/tcp && ufw allow 443/tcp && ufw enable
```

Docker-published ports bypass ufw. That is why only Caddy publishes ports; never add
`ports: ["27017:27017"]` to mongo.

## 2. Docker Engine and the Compose plugin

```bash
sudo apt-get update && sudo apt-get install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
sudo tee /etc/apt/sources.list.d/docker.sources >/dev/null <<EOF
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}")
Components: stable
Signed-By: /etc/apt/keyrings/docker.asc
EOF
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo usermod -aG docker deploy   # log out and in again
docker --version && docker compose version
```

If Docker does not list your Ubuntu release yet, use the previous LTS.

## 3. Code and config

```bash
sudo mkdir -p /opt/fieldnote && sudo chown deploy:deploy /opt/fieldnote
git clone <your liberated repo> /opt/fieldnote    # or let scripts/deploy.sh rsync it
cd /opt/fieldnote && cp .env.production.example .env && chmod 600 .env
```

Fill every `REPLACE_ME` using `DEPLOYMENT_INPUTS.md`. Generate secrets on the server:
`openssl rand -hex 32`. `DOMAIN=app.fieldnote.example`, `PUBLIC_BASE_URL=https://app.fieldnote.example`,
`CORS_ORIGINS=https://app.fieldnote.example`.

## 4. DNS, then first boot

Create an A record for the domain to the server IP (for example `203.0.113.10`) and wait until
`dig +short app.fieldnote.example` returns it. Then:

```bash
docker compose up -d --build
docker compose ps                     # all services healthy
curl -fsS https://app.fieldnote.example/api/health
```

Optional demo data, only on a fresh database you are happy to fill with fake records:
`docker compose exec backend python scripts/seed.py --dry-run`, then again with `--yes`.

## 5. Backups

```bash
# scripts/backup-mongo.sh, run daily from cron as the deploy user
set -euo pipefail
cd /opt/fieldnote
stamp=$(date +%Y%m%d-%H%M%S); mkdir -p backups
docker compose exec -T mongo mongodump --archive --gzip --db "$DB_NAME" > "backups/dump-$stamp.gz"
find backups -name 'dump-*.gz' -mtime +14 -delete
```

`0 3 * * * /opt/fieldnote/scripts/backup-mongo.sh >> /opt/fieldnote/backups/backup.log 2>&1`.
Copy dumps off the server (object storage or another host); a backup on the same disk is not a
backup. Test a restore once: `mongorestore --archive --gzip`.

## 6. Day 2

| Task | Command |
|---|---|
| Update | `git pull && docker compose up -d --build` (or `scripts/deploy.sh`) |
| Roll back | `git checkout <previous commit> && docker compose up -d --build` |
| Logs | `docker compose logs -f backend` |
| Rotate a secret | edit `.env`, `docker compose up -d` |
| Disk | `docker system df`; prune old images with `docker image prune` |

Compose services use `logging: json-file` with `max-size: 10m`, `max-file: 3`.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| No certificate | DNS not pointing here yet, or port 80 closed (needed for the HTTP challenge) |
| `/api/...` returns 502 | backend unhealthy: `docker compose logs backend`; often a missing env var |
| Requests go to `/api/api/...` | `REACT_APP_BACKEND_URL` was set to `/api`; it must be empty |
| Requests go to `undefined/api/...` | `REACT_APP_BACKEND_URL` unset at build time; it is a build arg, not a runtime env |
| Login works, then logs out immediately | cookie `secure` on plain HTTP, or `SameSite=None` without HTTPS |
| Uploads vanish after deploy | files written inside the container; set `UPLOAD_DIR` to the mounted volume |
| Frontend build killed | not enough RAM; add swap or build the image elsewhere |

## Small servers (1 GB RAM)

Build images on another machine (`docker buildx build --push` to a registry you control) and only
pull on the server, or add 2 GB of swap for the build.
