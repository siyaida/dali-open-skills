# Erase and measure (Steps 5 and 6)

Read this only after the user approved the scope list and every family printed `VERIFIED`.

## Preconditions (all must be true)

- [ ] The approved ERASE list is pasted in the conversation, item by item.
- [ ] `verify-remote.sh` exited 0 for every family that covers those items.
- [ ] `metrics.sh snapshot > before.env` has run, and
      `docker ps --format '{{.Names}} {{.Status}}' > ps.before` for the health diff.
- [ ] Every KEPT public URL has a known "normal" status code (check it now, before erasing).

Work from the approved list literally. Something not on it (a volume you only noticed now) goes back
through the gate.

## Order and commands

1. **Containers**
   ```bash
   docker stop <c1> <c2> && docker rm <c1> <c2>
   # compose projects: docker compose -f /opt/<name>/compose.yml down   (no -v: volumes go in step 2, by name)
   ```
2. **Volumes**: `docker volume rm <v1> <v2>`. It refuses while a container still uses the volume,
   which is a useful last guard. Never add `-f`.
3. **Images**: re-check sharing at delete time, then remove one by one.
   ```bash
   for img in <img1> <img2>; do
     if [ -z "$(docker ps -a --filter "ancestor=$img" -q)" ]; then docker image rm "$img"
     else echo "KEEP $img (still used by another container)"; fi
   done
   ```
   Database and cache images (`postgres:16`, `redis:7`) are the ones most often shared with stacks
   you are keeping.
4. **Trees**: exact paths only, with a guard against empty or root paths.
   ```bash
   d="/opt/<name>"; [ -n "$d" ] && [ "$d" != "/" ] && [ -d "$d" ] && sudo rm -rf --one-file-system -- "$d"
   ```
5. **vhosts**: remove the `sites-enabled` symlink; keep or remove `sites-available` per scope.
   ```bash
   sudo rm /etc/nginx/sites-enabled/<site> && sudo nginx -t && sudo systemctl reload nginx
   ```
   Always `nginx -t` before reload; a broken config takes every kept site down with it. For Caddy:
   `caddy validate --config /etc/caddy/Caddyfile` then reload. If the domain had a Let's Encrypt
   certificate and is in scope, remove it (`sudo certbot delete --cert-name <name>`), otherwise
   renewals fail noisily once DNS moves.
6. **Cron**: `crontab -l > cron.before`, write the edited copy, `crontab cron.after`, show
   `diff cron.before cron.after` to the user. Same for other users (`crontab -u <user>`) and files in
   `/etc/cron.d/`.
7. **systemd and pm2**
   ```bash
   sudo systemctl disable --now <unit> && sudo rm /etc/systemd/system/<unit> && sudo systemctl daemon-reload
   systemctl --user disable --now <unit>   # user units live in ~/.config/systemd/user/
   pm2 delete <name> && pm2 save
   ```
8. **Leftovers worth asking about**: `/var/log/<name>`, `/etc/logrotate.d/<name>`, firewall rules
   for the freed ports (`sudo ufw status numbered`), backup jobs that still list the project.

**Never** `docker system prune -a --volumes`: it removes every stopped container's volumes and
every unused image, including stacks the user deliberately keeps stopped.

## Health checks

```bash
for url in https://labs.lumora.example https://app.lumora.example/login; do
  printf '%s %s\n' "$(curl -s -o /dev/null -w '%{http_code}' "$url")" "$url"
done
docker ps --format '{{.Names}} {{.Status}}' > ps.after && diff ps.before ps.after
systemctl list-units --state=failed --no-pager
```
A 401 on a gated site and a 307 on a login redirect are healthy if that is what they returned before.

## Measure

Wait a few minutes after the deletions (the I/O itself inflates load), then:

```bash
bash metrics.sh snapshot > after.env
bash metrics.sh diff before.env after.env
```

Report disk freed (GB and % of the disk), RAM available before and after, container and image
counts. Attribute CPU and RAM wins to the containers that stopped, not to the deleted files.
