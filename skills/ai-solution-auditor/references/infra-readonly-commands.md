# Infrastructure audit: read-only commands and rules

The infra audit touches a live server, often production. It must be impossible for it to change anything,
leak a secret into a report, or hang on a prompt. These rules make that true; the allowlist at the end is
the only set of commands the infra-auditor may run.

## Consent gate (the lead, before phase 1)

Show the user, in one message, and wait for an explicit yes:

1. Host, port and SSH user (`user@host:port`), and the key: a path such as `~/.ssh/id_ed25519` or "ssh-agent".
   Never the key contents. Password logins are out of scope (see "User-run mode").
2. The sections to run (default: all except `deep`) and the exact command list:
   `bash ${CLAUDE_SKILL_DIR}/scripts/infra_snapshot.sh --list`.
3. Whether `--sudo` is allowed (non-interactive `sudo -n` only, for firewall rules, effective SSH settings,
   root crontab and Postgres read-only queries) and whether `--deep` is allowed (filesystem scans at idle I/O priority).
4. That the server is production or staging, and a time window if the owner cares about load.

Record the answer as an **Infra consent** block in `audit-data/audit-target.md` (template in
`examples/fieldnote/audit-data/audit-target.md`). No block, no SSH.

## Connection rules

```bash
ssh -o BatchMode=yes -o ConnectTimeout=10 -p <PORT> <USER>@<HOST> \
  'bash -s -- --sections <list> [--sudo] [--deep]' \
  < "${CLAUDE_SKILL_DIR}/scripts/infra_snapshot.sh" > audit-data/raw/infra-snapshot.txt
```

- `BatchMode=yes`: no password or passphrase prompt can hang the run; key or agent only.
- Never `StrictHostKeyChecking=no`. If SSH says "Host key verification failed", the user connects once
  by hand, checks the fingerprint with the server owner, then you retry.
- One connection per run. The script travels over stdin; nothing is copied to the server, nothing is left behind.
- Each command runs under `timeout` (20 s default), `nice -n 10`, with stdin from `/dev/null`, so nothing
  can wait for input. Deep scans add `ionice -c3`.
- Output is redacted on the server: private key blocks, credentials in URLs, tokens, values after
  password/secret/key names, common API key shapes, JWTs, emails, and the last two octets of IPv4 addresses.
  IPv6 addresses are never printed. Redaction is a safety net: the agent still reads the file before quoting it.

### User-run mode

No key access, password only, or a jump host the agent cannot use? The user runs the same command in their
own terminal and saves the output to `audit-data/raw/infra-snapshot.txt`. Output the user collected some
other way can be cleaned with `bash infra_snapshot.sh --redact < raw.txt > audit-data/raw/infra-snapshot.txt`.

## Never run (and why)

| Command | Why it is excluded |
|---|---|
| `cat .env`, reading keys, `/etc/shadow`, shell history | Prints secrets |
| `printenv`, `env` | The SSH session's environment can hold tokens |
| `ps aux` with arguments | Command lines often carry `--password=` flags; the script prints process names only |
| `docker inspect` without `--format` | Dumps every container's environment variables, secrets included |
| `docker compose config` | Prints the resolved file with secrets interpolated |
| `docker logs` | Application logs often contain personal data and tokens |
| `nginx -T` | Dumps every config file; the script greps a few key lines instead |
| `pm2 list` | Starts a PM2 daemon when none is running: not read-only |
| `pm2 monit`, `top` without `-b`, `iftop`, `nethogs` | Interactive or long-running |
| `fdisk -l`, `du -sh /*` on the default run | Root-only or heavy I/O; disk hogs live in the opt-in `deep` section |
| `psql`, `mysql`, `mongosh` without flags | Can prompt for a password; only `sudo -n -u postgres psql -X` with a read-only transaction is allowed |
| `apt update`, `dnf check-update` without `-C` | Write package caches; the script reads caches only |
| Anything with `restart`, `reload`, `install`, `rm`, `chmod`, `kill`, `>` | Changes the server |

Need something that is not on the list? Write the exact command under "Questions for the owner". The lead
asks the user; if approved, it runs once, by hand, and the report says so.

## Reading the output: what usually matters

| Signal | Why |
|---|---|
| A database, cache, vector store or model server listening on `0.0.0.0` or `[::]` | Reachable from the network unless a firewall stops it. Common defaults: Postgres 5432, MySQL 3306, MongoDB 27017, Redis 6379, Qdrant 6333, Milvus 19530, Ollama 11434, Chroma and vLLM 8000 (confirm the process; ports are only hints) |
| A Docker container publishing such a port (`0.0.0.0:5432->5432/tcp`) | Docker writes its own iptables rules, so ufw does not block published ports. Bind to `127.0.0.1:5432:5432`, or filter in the `DOCKER-USER` chain |
| `passwordauthentication yes` or `permitrootlogin yes` | A drop-in file in `sshd_config.d/` can set it even when the main file says no; the first value read wins. `sshd -T` (with `--sudo`) shows the effective value |
| No active host firewall | May be fine behind a cloud firewall or security group, which is invisible from inside. Ask |
| Many pending security updates, `reboot required` | Patching has stalled. `apt list --upgradable` is only as fresh as the cache date shown |
| Backups only on the same disk or host | Not a backup. Ask for the last successful restore test date |
| No metrics agent, no alerting | Outages are found by customers |
| OOM kills, swap in use, disk over 85% | Capacity trouble before it becomes an outage |
| Containers running as root or privileged | Larger blast radius if the app is compromised |
| A world-readable `.env` (mode ending in 4 or more, `--deep`) | Any local user can read the secrets |

## The allowlist

Generated by `bash scripts/infra_snapshot.sh --list --deep`. The script is the source of truth; regenerate
this block after editing it.

```text
infra_snapshot.sh 2.0.0: commands by section (sections: system,resources,network,ssh,firewall,updates,services,containers,logs,backups,ai,db,deep; sudo: 0; deep: 1)
[sudo] runs only with --sudo, through 'sudo -n'. [deep] runs only with --deep.
'(sudo -n)' is added only with --sudo; without it the command runs as the SSH user.

== system
  os release                
      grep -E '^(PRETTY_NAME|ID|VERSION_ID)=' /etc/os-release
  kernel                    
      uname -srm
  uptime                    
      uptime
  platform                  
      hostnamectl 2>/dev/null | grep -i -E 'operating system|kernel|architecture|virtualization|hardware'
  cpu                       
      nproc; lscpu 2>/dev/null | grep -E '^(Model name|Architecture|Socket|Core|Thread)'
  memory and swap           
      free -h; swapon --show
  recent reboots            
      last -n 5 reboot 2>/dev/null | head -6
  time sync                 
      timedatectl 2>/dev/null | grep -i -E 'synchronized|ntp|time zone'

== resources
  disk use                  
      df -hT -x tmpfs -x devtmpfs -x squashfs -x overlay 2>/dev/null || df -h
  inode use                 
      df -i -x tmpfs -x devtmpfs -x squashfs -x overlay 2>/dev/null || df -i
  load                      
      cat /proc/loadavg; vmstat 1 3
  top memory (names only)   
      ps -eo pid,user,%cpu,%mem,rss,etime,comm --sort=-%mem | head -15
  top cpu (names only)      
      ps -eo pid,user,%cpu,%mem,etime,comm --sort=-%cpu | head -15
  oom kills, 7 days         
      (sudo -n) journalctl -k --since '7 days ago' --no-pager -q 2>/dev/null | grep -i -E 'out of memory|oom-kill|killed process' | tail -10

== network
  listening sockets         
      (sudo -n) ss -tulpn
  socket summary            
      ss -s
  interfaces                
      ip -brief link 2>/dev/null | awk '{print $1, $2}'
  ipv4 addresses            
      ip -brief -4 address 2>/dev/null
  ipv6 address count        
      ip -brief -6 address 2>/dev/null | awk '{print $1, $2, NF-2, "address(es)"}'
  default route             
      ip route show default 2>/dev/null

== ssh
  sshd_config               
      grep -h -i -E '^[[:space:]]*(Include|Port|PermitRootLogin|PasswordAuthentication|KbdInteractiveAuthentication|ChallengeResponseAuthentication|PubkeyAuthentication|PermitEmptyPasswords|AllowUsers|AllowGroups|MaxAuthTries|X11Forwarding)\b' /etc/ssh/sshd_config 2>/dev/null
  sshd_config.d drop-ins    
      for f in /etc/ssh/sshd_config.d/*.conf; do [ -r "$f" ] && echo "# $f" && grep -h -i -E '^[[:space:]]*(Include|Port|PermitRootLogin|PasswordAuthentication|KbdInteractiveAuthentication|ChallengeResponseAuthentication|PubkeyAuthentication|PermitEmptyPasswords|AllowUsers|AllowGroups|MaxAuthTries|X11Forwarding)\b' "$f"; done; true
  effective sshd settings    [sudo]
      (sudo -n) sshd -T 2>/dev/null | grep -i -E '^(port|permitrootlogin|passwordauthentication|kbdinteractiveauthentication|pubkeyauthentication|permitemptypasswords|maxauthtries|x11forwarding|allowusers|allowgroups) '
  login-capable accounts    
      awk -F: '$7 !~ /(nologin|false|sync|shutdown|halt)$/ {n++} END {print n+0, "account(s) with a login shell"}' /etc/passwd
  uid 0 accounts            
      awk -F: '$3 == 0 {print $1}' /etc/passwd
  admin group sizes         
      for g in sudo wheel admin; do getent group $g >/dev/null && getent group $g | awk -F: '{n=($4=="")?0:split($4,a,","); print $1": "n" member(s)"}'; done; true
  login sources, last 20    
      last -n 20 -i 2>/dev/null | awk 'NF>3 && $1!="reboot" && $1!="wtmp" {print $3}' | sort | uniq -c | sort -rn | head -10
  fail2ban                   [sudo]
      (sudo -n) fail2ban-client status 2>/dev/null

== firewall
  firewall services         
      for u in ufw nftables firewalld; do printf '%s: ' $u; systemctl is-active $u 2>/dev/null || true; done
  ufw                        [sudo]
      (sudo -n) ufw status verbose
  nftables                   [sudo]
      (sudo -n) nft list ruleset 2>/dev/null | head -80
  iptables                   [sudo]
      (sudo -n) iptables -S 2>/dev/null | head -60
  docker iptables chain      [sudo]
      (sudo -n) iptables -S DOCKER-USER 2>/dev/null | head -20

== updates
  apt upgradable            
      command -v apt >/dev/null && apt list --upgradable 2>/dev/null | head -40; true
  apt security upgrades     
      command -v apt >/dev/null && apt list --upgradable 2>/dev/null | grep -c -i security; true
  apt cache age             
      ls -l --time-style=long-iso /var/lib/apt/periodic/update-success-stamp /var/cache/apt/pkgcache.bin 2>/dev/null; true
  unattended upgrades       
      systemctl is-enabled unattended-upgrades 2>/dev/null; grep -h -E 'Unattended-Upgrade|Update-Package-Lists' /etc/apt/apt.conf.d/20auto-upgrades 2>/dev/null; true
  dnf updates (cache only)  
      command -v dnf >/dev/null && dnf -q -C check-update 2>/dev/null | head -40; true
  reboot required           
      [ -f /var/run/reboot-required ] && echo 'reboot required' || echo 'no reboot flag'

== services
  running services          
      systemctl list-units --type=service --state=running --no-pager --no-legend | awk '{print $1}'
  failed units              
      systemctl --failed --no-pager --no-legend
  timers                    
      systemctl list-timers --all --no-pager --no-legend | head -30
  runtimes                  
      for v in 'python3 --version' 'node --version' 'php --version' 'java -version' 'go version' 'ruby --version'; do set -- $v; command -v "$1" >/dev/null && $v 2>&1 | head -1; done; true
  database binaries         
      for v in 'psql --version' 'mysql --version' 'mongod --version' 'redis-server --version'; do set -- $v; command -v "$1" >/dev/null && $v 2>&1 | head -1; done; true
  web servers               
      nginx -v 2>&1; apache2 -v 2>/dev/null | head -1; httpd -v 2>/dev/null | head -1; caddy version 2>/dev/null; true
  nginx sites               
      ls /etc/nginx/sites-enabled/ /etc/nginx/conf.d/ 2>/dev/null; true
  nginx tls and limits (key lines only)
      grep -h -r -E '^[[:space:]]*(server_name|listen|ssl_protocols|add_header Strict-Transport-Security|client_max_body_size)' /etc/nginx/ 2>/dev/null | sed -E 's/^[[:space:]]+//' | sort | uniq -c | head -40
  nginx config test          [sudo]
      (sudo -n) nginx -t 2>&1
  supervisor                 [sudo]
      (sudo -n) supervisorctl status 2>/dev/null

== containers
  docker server version     
      (sudo -n) docker version --format '{{.Server.Version}}' 2>&1 | head -2
  containers                
      (sudo -n) docker ps -a --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}' 2>&1 | head -40
  container security fields 
      (sudo -n) docker ps -q 2>/dev/null | head -20 | xargs -r (sudo -n) docker inspect --format '{{.Name}} user={{.Config.User}} privileged={{.HostConfig.Privileged}} network={{.HostConfig.NetworkMode}} restart={{.HostConfig.RestartPolicy.Name}}' 2>&1
  images                    
      (sudo -n) docker images --format 'table {{.Repository}}\t{{.Tag}}\t{{.CreatedSince}}\t{{.Size}}' 2>&1 | head -30
  docker disk use           
      (sudo -n) docker system df 2>&1
  container resources       
      (sudo -n) docker stats --no-stream --format 'table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}' 2>&1 | head -30
  compose projects          
      (sudo -n) docker compose ls 2>&1 | head -20

== logs
  errors, 24 hours          
      (sudo -n) journalctl -p err --since '24 hours ago' --no-pager -q 2>/dev/null | tail -40
  nginx errors              
      (sudo -n) tail -n 40 /var/log/nginx/error.log 2>/dev/null; true
  nginx status codes        
      (sudo -n) tail -n 5000 /var/log/nginx/access.log 2>/dev/null | awk '{print $9}' | sort | uniq -c | sort -rn | head -10
  journal disk use          
      journalctl --disk-usage 2>/dev/null; true
  log rotation              
      ls /etc/logrotate.d/ 2>/dev/null; true

== backups
  user crontab              
      crontab -l 2>/dev/null || echo 'no crontab for this user'
  system cron               
      ls -la /etc/cron.d /etc/cron.daily /etc/cron.weekly 2>/dev/null; true
  backup-like cron lines    
      grep -h -i -E 'backup|dump|restic|borg|rsync|rclone|snapshot' /etc/crontab /etc/cron.d/* 2>/dev/null; true
  root crontab               [sudo]
      (sudo -n) crontab -l -u root 2>/dev/null
  backup-like timers        
      systemctl list-timers --all --no-pager --no-legend | grep -i -E 'backup|dump|restic|borg|snapshot'; true
  backup tools              
      for b in restic borg rclone duplicity pgbackrest wal-g; do command -v $b >/dev/null && echo "$b installed"; done; true
  newest backup files       
      find /var/backups /backup /backups /srv/backup /srv/backups -maxdepth 2 -type f -printf '%TY-%Tm-%Td %s %p\n' 2>/dev/null | sort -r | head -10

== ai
  gpu                       
      nvidia-smi --query-gpu=name,memory.total,memory.used,utilization.gpu,driver_version --format=csv 2>/dev/null || echo 'no nvidia-smi'
  cuda                      
      nvcc --version 2>/dev/null | tail -1; true
  ai python packages (system)
      python3 -m pip list --format=freeze 2>/dev/null | grep -i -E '^(torch|tensorflow|transformers|vllm|llama|langchain|llama-index|openai|anthropic|google-genai|cohere|mistralai|sentence-transformers|chromadb|qdrant|pinecone|weaviate|pgvector|faiss|ragas|litellm|langfuse)'; true
  ai container images       
      (sudo -n) docker images --format '{{.Repository}}:{{.Tag}}' 2>/dev/null | grep -i -E 'ollama|vllm|text-generation|tgi|triton|qdrant|chroma|weaviate|milvus|litellm|langfuse|open-webui|infinity|tei'; true
  local models (ollama)     
      command -v ollama >/dev/null && ollama list 2>/dev/null; true

== db
  redis info                
      command -v redis-cli >/dev/null && redis-cli INFO server 2>&1 | grep -E 'redis_version|uptime_in_days|tcp_port|NOAUTH|denied' ; true
  postgres listen addresses  [sudo]
      cd /tmp && sudo -n -u postgres env PGOPTIONS='-c default_transaction_read_only=on' psql -X -A -t -c 'SHOW listen_addresses;'
  postgres databases         [sudo]
      cd /tmp && sudo -n -u postgres env PGOPTIONS='-c default_transaction_read_only=on' psql -X -A -t -c 'SELECT datname, pg_size_pretty(pg_database_size(datname)) FROM pg_database WHERE NOT datistemplate;'
  postgres connections       [sudo]
      cd /tmp && sudo -n -u postgres env PGOPTIONS='-c default_transaction_read_only=on' psql -X -A -t -c 'SELECT state, count(*) FROM pg_stat_activity GROUP BY state;'

== deep
  suid files                 [deep]
       find / -xdev -perm -4000 -type f 2>/dev/null | head -50
  .env files: mode, owner, path [deep]
       find /srv /opt /var/www /home -maxdepth 4 -name '.env*' -type f -printf '%m %u %p\n' 2>/dev/null | head -30
  app manifests              [deep]
       find /srv /opt /var/www /home -maxdepth 4 \( -name package.json -o -name requirements.txt -o -name pyproject.toml -o -name docker-compose.yml -o -name compose.yaml -o -name Dockerfile \) -not -path '*/node_modules/*' 2>/dev/null | head -40
  python virtualenvs         [deep]
       find /srv /opt /var/www /home -maxdepth 5 -name pyvenv.cfg 2>/dev/null | head -20
  model files over 50 MB     [deep]
       find / -xdev \( -name '*.gguf' -o -name '*.safetensors' -o -name '*.onnx' -o -name '*.pt' \) -size +50M -printf '%s %p\n' 2>/dev/null | sort -rn | head -20
  largest directories        [deep]
       du -xsh /var/* /srv/* /opt/* /home/* 2>/dev/null | sort -rh | head -15
```
