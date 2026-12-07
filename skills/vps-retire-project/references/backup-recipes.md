# Backup recipes (Step 3)

Commands verified against rclone 1.76, PostgreSQL 19 docs, MongoDB Database Tools docs and Docker 28
in December 2026. Flags used here are long-standing; check `--help` on the server if a tool is old.

Conventions below: `STAGE=/var/backups/retire-20261207/portrait-archive`, remote `backup:vps-archives`.

## 1. The off-box remote (once per server)

Any rclone backend works (S3-compatible, B2, SFTP, Google Drive...). An S3-compatible bucket is the
usual choice. rclone's S3 backend knows many providers by name (`AWS`, `Cloudflare`, `Wasabi`,
`Minio`, `Mega`, `Hetzner`, `OVHcloud`, `Scaleway`, `IDrive`, `Storj`... and `Other` for anything
else); run `rclone help backend s3` for the current list.

Keep keys out of the config file and out of chat. Two clean options:

```bash
# Option A: config entry with env_auth, keys only in the environment (AWS_* variable names)
rclone config create backup s3 provider=Other endpoint=https://s3.provider.example env_auth=true
export AWS_ACCESS_KEY_ID=...  AWS_SECRET_ACCESS_KEY=...     # from the user's secret store

# Option B: no config file at all, the whole remote from environment variables
export RCLONE_CONFIG_BACKUP_TYPE=s3
export RCLONE_CONFIG_BACKUP_PROVIDER=Other
export RCLONE_CONFIG_BACKUP_ENDPOINT=https://s3.provider.example
export RCLONE_CONFIG_BACKUP_ACCESS_KEY_ID=...
export RCLONE_CONFIG_BACKUP_SECRET_ACCESS_KEY=...
```

Smoke-test: `rclone lsd backup:` then `rclone mkdir backup:vps-archives`.

Traps:
- Non-AWS endpoints usually need path-style addressing. rclone's default for `force_path_style`
  is `true` and it switches to virtual-host style automatically only for providers that need it
  (AWS and a few others). If a generic endpoint misbehaves, set `provider=Other` explicitly.
- Archives are add-only. Use `rclone copy`, **never `rclone sync`** toward the archive: sync deletes
  remote files that are missing locally, and the local side is about to be erased.
- If the provider offers bucket versioning or object lock, turn it on for the archive bucket. It
  turns a later mistaken command into a recoverable one.
- Encrypted (`crypt`) remotes have no MD5, so `rclone check` cannot compare hashes. Use
  `rclone cryptcheck <local> <cryptremote:path>` in Step 4 instead.

## 2. Data layer: logical dumps first

Always `docker exec` **without `-t`**. A TTY rewrites line endings and silently corrupts binary dumps.
A stopped database container: `docker start <c>`, dump, `docker stop <c>`, and say so in CONTEXT.md.

### PostgreSQL

```bash
# roles and tablespaces (contains password hashes: this file is secret)
docker exec <pg> pg_dumpall -U postgres --globals-only > "$STAGE/pg-globals.sql"
# one custom-format dump per database (compressed, selective restore with pg_restore)
for db in $(docker exec <pg> psql -U postgres -Atc "select datname from pg_database where not datistemplate"); do
  docker exec <pg> pg_dump -U postgres -Fc -d "$db" > "$STAGE/pg-$db.dump"
done
docker exec -i <pg> pg_restore --list < "$STAGE/pg-<db>.dump" > /dev/null && echo dump readable
```
Restore: `psql -U postgres -f pg-globals.sql`, `createdb <db>`, then
`pg_restore -U postgres --no-owner --clean --if-exists -d <db> pg-<db>.dump`.
`pg_dump` dumps one database only; `pg_dumpall` output is always plain SQL (no `-F`), so use it for
globals and `pg_dump -Fc` for the data.

### MySQL / MariaDB

```bash
# the password variable expands inside the container, so it never appears on the host command line
docker exec <db> sh -c 'exec mariadb-dump --all-databases --single-transaction --routines --triggers --events -uroot -p"$MARIADB_ROOT_PASSWORD"' | gzip > "$STAGE/mariadb-all.sql.gz"
# MySQL images: mysqldump ... -p"$MYSQL_ROOT_PASSWORD"
```
Recent MariaDB images ship `mariadb-dump` and may not have the old `mysqldump` name.
Restore: `gunzip -c mariadb-all.sql.gz | docker exec -i <db> sh -c 'exec mariadb -uroot -p"$MARIADB_ROOT_PASSWORD"'`.

### MongoDB

```bash
docker exec <mongo> mongodump --archive --gzip --quiet > "$STAGE/mongo.archive.gz"
# with auth: docker exec <mongo> sh -c 'exec mongodump --uri "$MONGO_URI" --archive --gzip --quiet' > ...
```
Restore: `docker exec -i <mongo> mongorestore --archive --gzip --drop < mongo.archive.gz`.
Credentials in `--uri` are visible in `ps`; keep them inside the container's environment as above.

### SQLite

`sqlite3 /path/app.db ".backup '$STAGE/app.db'"` gives a consistent copy while the app runs. No
`sqlite3` on the host: stop the container and copy the file plus any `-wal` and `-shm` files.

### Redis and other caches

Usually a cache: declare it out of scope in CONTEXT.md. If it holds real data (queues, sessions
that matter): `docker exec <redis> redis-cli SAVE`, then `docker cp <redis>:/data/dump.rdb "$STAGE/"`.

## 3. Raw volume tars (second copy of data, and the media layer)

```bash
# no root needed on the host: a throwaway container mounts the volume read-only
docker run --rm -v <volume>:/v:ro -v "$STAGE":/out alpine tar czf /out/vol-<volume>.tgz -C /v .
# or, with root: tar czf "$STAGE/vol-<volume>.tgz" -C "$(docker volume inspect <volume> -f '{{.Mountpoint}}')" .
```
Stop the writing container first when you can; a tar of a live database volume is a best-effort
copy, which is why the logical dump comes first.

**Media is unique data.** User uploads and AI-generated output cannot be "regenerated later": the
prompts, seeds, source photos or vendor models behind them are gone, and generation is not
deterministic. A retire run once nearly dropped a folder of generated portraits as "derivable".
Archive media in full, uncompressed tars are fine (images and audio do not compress further).

## 4. Code trees

```bash
# --exclude flags must come BEFORE the paths (GNU tar treats excludes positionally)
tar czf "$STAGE/tree-<name>.tgz" --exclude=node_modules --exclude=.next --exclude=.venv \
    --exclude='*.log' --exclude=.cache -C /opt <name>
```
Tar the tree when it is dirty, has unpushed commits, or is not a git repository at all. Clean and
pushed: the repo URL and branch in CONTEXT.md are enough, but a tar is cheap insurance.
Env files inside the tree ride along in the tar; note it under Secrets.

## 5. Infra

```bash
sudo tar czf "$STAGE/infra.tgz" /etc/nginx/sites-available/<site> /etc/systemd/system/<unit>.service /opt/<name>/compose.yml
crontab -l | grep -i '<name>' > "$STAGE/cron-lines.txt"
docker inspect <container>... > "$STAGE/docker-inspect.json"   # contains env vars: secret
```
A container started with plain `docker run` (no compose file) has no record of its flags except
`docker inspect`. Save it.

## 6. Seal the family

```bash
cd "$STAGE" && for f in *.tgz *.gz; do [ -e "$f" ] && gzip -t "$f"; done   # archives readable
cd "$STAGE" && sha256sum -- * > SHA256SUMS                                  # for checks after download
rclone copy "$STAGE" "backup:vps-archives/$(basename "$STAGE")" --checksum
```
Then write CONTEXT.md into `$STAGE`, upload it the same way, and go to Step 4 (verify).

## Restore drill (recommended for anything that matters)

On a scratch machine: `rclone copy backup:vps-archives/<family>-archive ./restore`, then
`sha256sum -c SHA256SUMS`, `pg_restore --list`, `tar tzf`. Ten minutes of drill is the only real
proof that the acid test passes.
