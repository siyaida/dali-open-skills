#!/usr/bin/env bash
# infra_snapshot.sh - read-only Linux server snapshot for the ai-solution-auditor skill.
#
# Runs a fixed list of read-only, non-interactive commands, each under a timeout and a low CPU
# priority, and redacts secrets, emails and IPv4 addresses on the machine it runs on, before any
# output leaves it. It installs, restarts, edits and deletes nothing.
#
# Typical use (from the auditor's machine; the script travels over stdin, nothing is copied):
#   bash infra_snapshot.sh --list
#   ssh -o BatchMode=yes -o ConnectTimeout=10 -p 22 user@host 'bash -s -- --sections all' \
#       < infra_snapshot.sh > audit-data/raw/infra-snapshot.txt
#
# Run with --help for every option.

set -u
VERSION="2.0.0"
DEFAULT_SECTIONS="system,resources,network,ssh,firewall,updates,services,containers,logs,backups,ai,db"
ALL_SECTIONS="$DEFAULT_SECTIONS,deep"

MODE="run"
SECTIONS="$DEFAULT_SECTIONS"
SUDO=0
DEEP=0
TIMEOUT_S=20
MAX_LINES=200

usage() {
  cat <<'EOF'
infra_snapshot.sh - read-only server snapshot (ai-solution-auditor)

Usage:
  bash infra_snapshot.sh [options]                      run on this machine
  ssh -o BatchMode=yes user@host 'bash -s -- [options]' < infra_snapshot.sh   run on a server

Options:
  --list, --dry-run     Print every command that would run, by section, and exit. Runs nothing.
  --sections LIST       Comma-separated sections, or "all". Default:
                        system,resources,network,ssh,firewall,updates,services,containers,
                        logs,backups,ai,db
  --sudo                Also run the commands marked [sudo], through "sudo -n" (never prompts;
                        they fail cleanly if a password would be needed). Off by default.
  --deep                Add the "deep" section: filesystem scans (SUID files, .env file
                        permissions, model files, disk hogs) at idle I/O priority. Off by default.
  --timeout SECONDS     Per-command timeout (default 20).
  --max-lines N         Output lines kept per command (default 200).
  --redact              Read text on stdin, write it redacted to stdout (for output the user
                        collected themselves). Runs nothing else.
  --version             Print the version.
  -h, --help            This help.

What is redacted: private key blocks, credentials in URLs, Bearer/Basic tokens, values after
password/secret/token/api-key style keys, common API key shapes (sk-, AKIA, ghp_, github_pat_,
xox*, AIza), JWTs, email addresses, and the last two octets of IPv4 addresses (0.0.0.0 and
127.0.0.1 are kept). IPv6 addresses are not printed; interfaces show an address count instead.
Redaction is a safety net, not a guarantee: read the output before sharing it.

Never run by design: reading .env files, keys, /etc/shadow or shell history; printenv;
docker inspect without a field filter; docker compose config; pm2 list (it starts a daemon);
anything that installs, restarts, reloads, edits or deletes.
EOF
}

REDACT_SED=$(cat <<'SED'
/-----BEGIN [A-Z ]*PRIVATE KEY-----/,/-----END [A-Z ]*PRIVATE KEY-----/c [REDACTED PRIVATE KEY BLOCK]
s#://[^/@[:space:]:]+:[^/@[:space:]]+@#://[REDACTED]@#g
s/(Bearer|Basic)[[:space:]]+[A-Za-z0-9._~+/=-]{8,}/\1 [REDACTED]/g
s/((pass(word|wd)?|pwd|secret|token|api[_-]?key|access[_-]?key|private[_-]?key|client[_-]?secret|auth[_-]?token|authorization|credentials?)[A-Za-z0-9_.-]*["']?[[:space:]]*[:=][[:space:]]*)["']?[^[:space:]"',;]+["']?/\1[REDACTED]/gI
s/(^|[^A-Za-z0-9])(sk|pk|rk)-[A-Za-z0-9_-]{16,}/\1[REDACTED_KEY]/g
s/AKIA[0-9A-Z]{16}/[REDACTED_KEY]/g
s/gh[pousr]_[A-Za-z0-9]{20,}/[REDACTED_KEY]/g
s/github_pat_[A-Za-z0-9_]{20,}/[REDACTED_KEY]/g
s/xox[abprs]-[A-Za-z0-9-]{10,}/[REDACTED_KEY]/g
s/AIza[0-9A-Za-z_-]{30,}/[REDACTED_KEY]/g
s/eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}/[REDACTED_JWT]/g
s/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/[email]/g
s/(^|[^0-9.])0\.0\.0\.0([^0-9.]|$)/\1@ANY4@\2/g
s/(^|[^0-9.])127\.0\.0\.1([^0-9.]|$)/\1@LO4@\2/g
s/(^|[^0-9.])([0-9]{1,3}\.[0-9]{1,3})\.[0-9]{1,3}\.[0-9]{1,3}([^0-9.]|$)/\1\2.x.x\3/g
s/(^|[^0-9.])([0-9]{1,3}\.[0-9]{1,3})\.[0-9]{1,3}\.[0-9]{1,3}([^0-9.]|$)/\1\2.x.x\3/g
s/@ANY4@/0.0.0.0/g
s/@LO4@/127.0.0.1/g
SED
)

redact() { LC_ALL=C sed -E -e "$REDACT_SED"; }

die() { echo "infra_snapshot.sh: $*" >&2; exit 2; }

while [ $# -gt 0 ]; do
  case "$1" in
    --list|--dry-run) MODE="list" ;;
    --sections) [ $# -ge 2 ] || die "--sections needs a value"; SECTIONS="$2"; shift ;;
    --sections=*) SECTIONS="${1#*=}" ;;
    --sudo) SUDO=1 ;;
    --deep) DEEP=1 ;;
    --timeout) [ $# -ge 2 ] || die "--timeout needs a value"; TIMEOUT_S="$2"; shift ;;
    --max-lines) [ $# -ge 2 ] || die "--max-lines needs a value"; MAX_LINES="$2"; shift ;;
    --redact) MODE="redact" ;;
    --version) echo "infra_snapshot.sh $VERSION"; exit 0 ;;
    -h|--help) usage; exit 0 ;;
    *) die "unknown option: $1 (see --help)" ;;
  esac
  shift
done

case "$TIMEOUT_S" in ''|*[!0-9]*) die "--timeout must be a whole number of seconds" ;; esac
case "$MAX_LINES" in ''|*[!0-9]*) die "--max-lines must be a whole number" ;; esac
[ "$SECTIONS" = "all" ] && SECTIONS="$DEFAULT_SECTIONS"
[ "$DEEP" = 1 ] && SECTIONS="$SECTIONS,deep"
for s in ${SECTIONS//,/ }; do
  case ",$ALL_SECTIONS," in *",$s,"*) ;; *) die "unknown section: $s (valid: $ALL_SECTIONS)" ;; esac
done

if [ "$MODE" = "redact" ]; then redact; exit 0; fi

SUDO_PREFIX=""
[ "$SUDO" = 1 ] && SUDO_PREFIX="sudo -n"
WRAP=""
if [ "$MODE" = "run" ]; then
  command -v timeout >/dev/null 2>&1 && WRAP="timeout -k 5 $TIMEOUT_S"
  command -v nice >/dev/null 2>&1 && WRAP="$WRAP nice -n 10"
fi
IDLE_IO=""
command -v ionice >/dev/null 2>&1 && IDLE_IO="ionice -c3"

N_OK=0; N_FAIL=0; N_SKIP=0; N_TIMEOUT=0
want() { case ",$SECTIONS," in *",$1,"*) return 0 ;; *) return 1 ;; esac; }

show() { # how a command reads with or without sudo
  local c="$1"
  if [ "$SUDO" = 1 ]; then c="${c//\$S -u /sudo -n -u }"; c="${c//\$S /sudo -n }"
  elif [ "$MODE" = "list" ]; then c="${c//\$S -u /sudo -n -u }"; c="${c//\$S /(sudo -n) }"
  else c="${c//\$S -u /}"; c="${c//\$S /}"; fi
  c="${c//\$IO /$IDLE_IO }"
  printf '%s' "$c"
}

# c SECTION NEEDS LABEL COMMAND
#   NEEDS: "-" always, "sudo" only with --sudo, "deep" only with --deep.
#   In COMMAND, "$S " becomes "sudo -n " with --sudo (and disappears without it); "$IO " is idle I/O priority.
c() {
  local section="$1" needs="$2" label="$3" cmd="$4"
  want "$section" || return 0
  if [ "$MODE" = "list" ]; then
    local tag=""; [ "$needs" = "sudo" ] && tag=" [sudo]"; [ "$needs" = "deep" ] && tag=" [deep]"
    printf '  %-26s%s\n      %s\n' "$label" "$tag" "$(show "$cmd")"
    return 0
  fi
  printf '\n### [%s] %s\n' "$section" "$label"
  if [ "$needs" = "sudo" ] && [ "$SUDO" != 1 ]; then echo "(skipped: needs --sudo)"; N_SKIP=$((N_SKIP + 1)); return 0; fi
  if [ "$needs" = "deep" ] && [ "$DEEP" != 1 ]; then echo "(skipped: needs --deep)"; N_SKIP=$((N_SKIP + 1)); return 0; fi
  printf '$ %s\n' "$(show "$cmd")"
  local rc
  # shellcheck disable=SC2086
  S="$SUDO_PREFIX" IO="$IDLE_IO" $WRAP bash -c "$cmd" </dev/null 2>&1 | redact | head -n "$MAX_LINES"
  rc=${PIPESTATUS[0]}
  case "$rc" in
    0|141) N_OK=$((N_OK + 1)) ;;
    124|137) echo "(timed out after ${TIMEOUT_S}s)"; N_TIMEOUT=$((N_TIMEOUT + 1)) ;;
    *) echo "(exit $rc)"; N_FAIL=$((N_FAIL + 1)) ;;
  esac
}

SSHD_RE='^[[:space:]]*(Include|Port|PermitRootLogin|PasswordAuthentication|KbdInteractiveAuthentication|ChallengeResponseAuthentication|PubkeyAuthentication|PermitEmptyPasswords|AllowUsers|AllowGroups|MaxAuthTries|X11Forwarding)\b'
AI_PKGS='^(torch|tensorflow|transformers|vllm|llama|langchain|llama-index|openai|anthropic|google-genai|cohere|mistralai|sentence-transformers|chromadb|qdrant|pinecone|weaviate|pgvector|faiss|ragas|litellm|langfuse)'
AI_IMAGES='ollama|vllm|text-generation|tgi|triton|qdrant|chroma|weaviate|milvus|litellm|langfuse|open-webui|infinity|tei'

define_commands() {
  # system
  c system - "os release" "grep -E '^(PRETTY_NAME|ID|VERSION_ID)=' /etc/os-release"
  c system - "kernel" "uname -srm"
  c system - "uptime" "uptime"
  c system - "platform" "hostnamectl 2>/dev/null | grep -i -E 'operating system|kernel|architecture|virtualization|hardware'"
  c system - "cpu" "nproc; lscpu 2>/dev/null | grep -E '^(Model name|Architecture|Socket|Core|Thread)'"
  c system - "memory and swap" "free -h; swapon --show"
  c system - "recent reboots" "last -n 5 reboot 2>/dev/null | head -6"
  c system - "time sync" "timedatectl 2>/dev/null | grep -i -E 'synchronized|ntp|time zone'"
  # resources
  c resources - "disk use" "df -hT -x tmpfs -x devtmpfs -x squashfs -x overlay 2>/dev/null || df -h"
  c resources - "inode use" "df -i -x tmpfs -x devtmpfs -x squashfs -x overlay 2>/dev/null || df -i"
  c resources - "load" "cat /proc/loadavg; vmstat 1 3"
  c resources - "top memory (names only)" "ps -eo pid,user,%cpu,%mem,rss,etime,comm --sort=-%mem | head -15"
  c resources - "top cpu (names only)" "ps -eo pid,user,%cpu,%mem,etime,comm --sort=-%cpu | head -15"
  c resources - "oom kills, 7 days" "\$S journalctl -k --since '7 days ago' --no-pager -q 2>/dev/null | grep -i -E 'out of memory|oom-kill|killed process' | tail -10"
  # network
  c network - "listening sockets" "\$S ss -tulpn"
  c network - "socket summary" "ss -s"
  c network - "interfaces" "ip -brief link 2>/dev/null | awk '{print \$1, \$2}'"
  c network - "ipv4 addresses" "ip -brief -4 address 2>/dev/null"
  c network - "ipv6 address count" "ip -brief -6 address 2>/dev/null | awk '{print \$1, \$2, NF-2, \"address(es)\"}'"
  c network - "default route" "ip route show default 2>/dev/null"
  # ssh
  c ssh - "sshd_config" "grep -h -i -E '$SSHD_RE' /etc/ssh/sshd_config 2>/dev/null"
  c ssh - "sshd_config.d drop-ins" "for f in /etc/ssh/sshd_config.d/*.conf; do [ -r \"\$f\" ] && echo \"# \$f\" && grep -h -i -E '$SSHD_RE' \"\$f\"; done; true"
  c ssh sudo "effective sshd settings" "\$S sshd -T 2>/dev/null | grep -i -E '^(port|permitrootlogin|passwordauthentication|kbdinteractiveauthentication|pubkeyauthentication|permitemptypasswords|maxauthtries|x11forwarding|allowusers|allowgroups) '"
  c ssh - "login-capable accounts" "awk -F: '\$7 !~ /(nologin|false|sync|shutdown|halt)\$/ {n++} END {print n+0, \"account(s) with a login shell\"}' /etc/passwd"
  c ssh - "uid 0 accounts" "awk -F: '\$3 == 0 {print \$1}' /etc/passwd"
  c ssh - "admin group sizes" "for g in sudo wheel admin; do getent group \$g >/dev/null && getent group \$g | awk -F: '{n=(\$4==\"\")?0:split(\$4,a,\",\"); print \$1\": \"n\" member(s)\"}'; done; true"
  c ssh - "login sources, last 20" "last -n 20 -i 2>/dev/null | awk 'NF>3 && \$1!=\"reboot\" && \$1!=\"wtmp\" {print \$3}' | sort | uniq -c | sort -rn | head -10"
  c ssh sudo "fail2ban" "\$S fail2ban-client status 2>/dev/null"
  # firewall
  c firewall - "firewall services" "for u in ufw nftables firewalld; do printf '%s: ' \$u; systemctl is-active \$u 2>/dev/null || true; done"
  c firewall sudo "ufw" "\$S ufw status verbose"
  c firewall sudo "nftables" "\$S nft list ruleset 2>/dev/null | head -80"
  c firewall sudo "iptables" "\$S iptables -S 2>/dev/null | head -60"
  c firewall sudo "docker iptables chain" "\$S iptables -S DOCKER-USER 2>/dev/null | head -20"
  # updates
  c updates - "apt upgradable" "command -v apt >/dev/null && apt list --upgradable 2>/dev/null | head -40; true"
  c updates - "apt security upgrades" "command -v apt >/dev/null && apt list --upgradable 2>/dev/null | grep -c -i security; true"
  c updates - "apt cache age" "ls -l --time-style=long-iso /var/lib/apt/periodic/update-success-stamp /var/cache/apt/pkgcache.bin 2>/dev/null; true"
  c updates - "unattended upgrades" "systemctl is-enabled unattended-upgrades 2>/dev/null; grep -h -E 'Unattended-Upgrade|Update-Package-Lists' /etc/apt/apt.conf.d/20auto-upgrades 2>/dev/null; true"
  c updates - "dnf updates (cache only)" "command -v dnf >/dev/null && dnf -q -C check-update 2>/dev/null | head -40; true"
  c updates - "reboot required" "[ -f /var/run/reboot-required ] && echo 'reboot required' || echo 'no reboot flag'"
  # services
  c services - "running services" "systemctl list-units --type=service --state=running --no-pager --no-legend | awk '{print \$1}'"
  c services - "failed units" "systemctl --failed --no-pager --no-legend"
  c services - "timers" "systemctl list-timers --all --no-pager --no-legend | head -30"
  c services - "runtimes" "for v in 'python3 --version' 'node --version' 'php --version' 'java -version' 'go version' 'ruby --version'; do set -- \$v; command -v \"\$1\" >/dev/null && \$v 2>&1 | head -1; done; true"
  c services - "database binaries" "for v in 'psql --version' 'mysql --version' 'mongod --version' 'redis-server --version'; do set -- \$v; command -v \"\$1\" >/dev/null && \$v 2>&1 | head -1; done; true"
  c services - "web servers" "nginx -v 2>&1; apache2 -v 2>/dev/null | head -1; httpd -v 2>/dev/null | head -1; caddy version 2>/dev/null; true"
  c services - "nginx sites" "ls /etc/nginx/sites-enabled/ /etc/nginx/conf.d/ 2>/dev/null; true"
  c services - "nginx tls and limits (key lines only)" "grep -h -r -E '^[[:space:]]*(server_name|listen|ssl_protocols|add_header Strict-Transport-Security|client_max_body_size)' /etc/nginx/ 2>/dev/null | sed -E 's/^[[:space:]]+//' | sort | uniq -c | head -40"
  c services sudo "nginx config test" "\$S nginx -t 2>&1"
  c services sudo "supervisor" "\$S supervisorctl status 2>/dev/null"
  # containers
  c containers - "docker server version" "\$S docker version --format '{{.Server.Version}}' 2>&1 | head -2"
  c containers - "containers" "\$S docker ps -a --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}' 2>&1 | head -40"
  c containers - "container security fields" "\$S docker ps -q 2>/dev/null | head -20 | xargs -r \$S docker inspect --format '{{.Name}} user={{.Config.User}} privileged={{.HostConfig.Privileged}} network={{.HostConfig.NetworkMode}} restart={{.HostConfig.RestartPolicy.Name}}' 2>&1"
  c containers - "images" "\$S docker images --format 'table {{.Repository}}\t{{.Tag}}\t{{.CreatedSince}}\t{{.Size}}' 2>&1 | head -30"
  c containers - "docker disk use" "\$S docker system df 2>&1"
  c containers - "container resources" "\$S docker stats --no-stream --format 'table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}' 2>&1 | head -30"
  c containers - "compose projects" "\$S docker compose ls 2>&1 | head -20"
  # logs
  c logs - "errors, 24 hours" "\$S journalctl -p err --since '24 hours ago' --no-pager -q 2>/dev/null | tail -40"
  c logs - "nginx errors" "\$S tail -n 40 /var/log/nginx/error.log 2>/dev/null; true"
  c logs - "nginx status codes" "\$S tail -n 5000 /var/log/nginx/access.log 2>/dev/null | awk '{print \$9}' | sort | uniq -c | sort -rn | head -10"
  c logs - "journal disk use" "journalctl --disk-usage 2>/dev/null; true"
  c logs - "log rotation" "ls /etc/logrotate.d/ 2>/dev/null; true"
  # backups
  c backups - "user crontab" "crontab -l 2>/dev/null || echo 'no crontab for this user'"
  c backups - "system cron" "ls -la /etc/cron.d /etc/cron.daily /etc/cron.weekly 2>/dev/null; true"
  c backups - "backup-like cron lines" "grep -h -i -E 'backup|dump|restic|borg|rsync|rclone|snapshot' /etc/crontab /etc/cron.d/* 2>/dev/null; true"
  c backups sudo "root crontab" "\$S crontab -l -u root 2>/dev/null"
  c backups - "backup-like timers" "systemctl list-timers --all --no-pager --no-legend | grep -i -E 'backup|dump|restic|borg|snapshot'; true"
  c backups - "backup tools" "for b in restic borg rclone duplicity pgbackrest wal-g; do command -v \$b >/dev/null && echo \"\$b installed\"; done; true"
  c backups - "newest backup files" "find /var/backups /backup /backups /srv/backup /srv/backups -maxdepth 2 -type f -printf '%TY-%Tm-%Td %s %p\n' 2>/dev/null | sort -r | head -10"
  # ai
  c ai - "gpu" "nvidia-smi --query-gpu=name,memory.total,memory.used,utilization.gpu,driver_version --format=csv 2>/dev/null || echo 'no nvidia-smi'"
  c ai - "cuda" "nvcc --version 2>/dev/null | tail -1; true"
  c ai - "ai python packages (system)" "python3 -m pip list --format=freeze 2>/dev/null | grep -i -E '$AI_PKGS'; true"
  c ai - "ai container images" "\$S docker images --format '{{.Repository}}:{{.Tag}}' 2>/dev/null | grep -i -E '$AI_IMAGES'; true"
  c ai - "local models (ollama)" "command -v ollama >/dev/null && ollama list 2>/dev/null; true"
  # db (read-only)
  c db - "redis info" "command -v redis-cli >/dev/null && redis-cli INFO server 2>&1 | grep -E 'redis_version|uptime_in_days|tcp_port|NOAUTH|denied' ; true"
  c db sudo "postgres listen addresses" "cd /tmp && \$S -u postgres env PGOPTIONS='-c default_transaction_read_only=on' psql -X -A -t -c 'SHOW listen_addresses;'"
  c db sudo "postgres databases" "cd /tmp && \$S -u postgres env PGOPTIONS='-c default_transaction_read_only=on' psql -X -A -t -c 'SELECT datname, pg_size_pretty(pg_database_size(datname)) FROM pg_database WHERE NOT datistemplate;'"
  c db sudo "postgres connections" "cd /tmp && \$S -u postgres env PGOPTIONS='-c default_transaction_read_only=on' psql -X -A -t -c 'SELECT state, count(*) FROM pg_stat_activity GROUP BY state;'"
  # deep (opt-in, idle I/O)
  c deep deep "suid files" "\$IO find / -xdev -perm -4000 -type f 2>/dev/null | head -50"
  c deep deep ".env files: mode, owner, path" "\$IO find /srv /opt /var/www /home -maxdepth 4 -name '.env*' -type f -printf '%m %u %p\n' 2>/dev/null | head -30"
  c deep deep "app manifests" "\$IO find /srv /opt /var/www /home -maxdepth 4 \\( -name package.json -o -name requirements.txt -o -name pyproject.toml -o -name docker-compose.yml -o -name compose.yaml -o -name Dockerfile \\) -not -path '*/node_modules/*' 2>/dev/null | head -40"
  c deep deep "python virtualenvs" "\$IO find /srv /opt /var/www /home -maxdepth 5 -name pyvenv.cfg 2>/dev/null | head -20"
  c deep deep "model files over 50 MB" "\$IO find / -xdev \\( -name '*.gguf' -o -name '*.safetensors' -o -name '*.onnx' -o -name '*.pt' \\) -size +50M -printf '%s %p\n' 2>/dev/null | sort -rn | head -20"
  c deep deep "largest directories" "\$IO du -xsh /var/* /srv/* /opt/* /home/* 2>/dev/null | sort -rh | head -15"
}

if [ "$MODE" = "list" ]; then
  echo "infra_snapshot.sh $VERSION: commands by section (sections: $SECTIONS; sudo: $SUDO; deep: $DEEP)"
  echo "[sudo] runs only with --sudo, through 'sudo -n'. [deep] runs only with --deep."
  echo "'(sudo -n)' is added only with --sudo; without it the command runs as the SSH user."
  for s in ${SECTIONS//,/ }; do
    echo; echo "== $s"
    SECTIONS_SAVE="$SECTIONS"; SECTIONS="$s"; define_commands; SECTIONS="$SECTIONS_SAVE"
  done
  exit 0
fi

echo "# infra snapshot"
echo "script: infra_snapshot.sh $VERSION"
echo "date (UTC): $(date -u '+%Y-%m-%d %H:%M')"
echo "sections: $SECTIONS"
echo "sudo: $([ "$SUDO" = 1 ] && echo 'requested (sudo -n)' || echo 'not used')"
if [ "$SUDO" = 1 ]; then
  if sudo -n true 2>/dev/null; then echo "sudo -n: available"; else echo "sudo -n: NOT available (commands marked sudo will fail cleanly)"; fi
fi
echo "running as root: $([ "$(id -u)" = 0 ] && echo yes || echo no)"
echo "timeout per command: ${TIMEOUT_S}s; lines kept per command: $MAX_LINES"
echo "output is redacted on this machine before it is printed"
[ -z "$WRAP" ] && echo "note: 'timeout' not found; commands run without a time limit"

define_commands

echo
echo "# summary: ok=$N_OK failed=$N_FAIL timed_out=$N_TIMEOUT skipped=$N_SKIP"
exit 0
