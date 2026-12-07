#!/usr/bin/env bash
# inspect.sh - READ-ONLY inventory of a Linux VPS before retiring a project.
#
# Lists what a project touches (docker containers, volumes, images, compose projects,
# code trees, env files, media folders, web-server vhosts, cron lines, systemd and pm2
# units) and prints a draft ERASE/KEEP plan for the vps-retire-project skill.
#
# It changes nothing. Every command in this file only reads state. git runs with
# --no-optional-locks so it does not even refresh the index.
#
# On the server:          bash inspect.sh --project portrait
# From your own machine:  ssh myvps 'bash -s -- --project portrait' < inspect.sh

set -uo pipefail

VERSION="2.0.0"
PATTERNS=()
ROOTS="/opt /srv /var/www /home"
DEPTH=3
ALL=0

usage() {
  cat <<'EOF'
Usage: inspect.sh [-p PATTERN]... [-r "DIR DIR"] [-d DEPTH] [-a] [-h]

Read-only inventory of a VPS for the vps-retire-project skill. Prints what a
project touches and a draft ERASE/KEEP plan. Changes nothing.

  -p, --project PATTERN  Case-insensitive extended regex naming the project.
                         Repeatable. Matched against container, image, volume,
                         compose, directory, vhost, cron and unit names.
  -r, --roots "DIRS"     Space-separated directories searched for code trees
                         (default: "/opt /srv /var/www /home").
  -d, --depth N          How deep to look for matching directories (default 3).
  -a, --all              Inventory everything instead of matches (long output).
  -h, --help             Show this help and exit.
      --version          Print the version and exit.

sudo is used only when it works without a password (sudo -n). Otherwise the
script skips what it cannot read and says so. Exit code is 0 unless the
arguments are wrong.

Example:
  ssh myvps 'bash -s -- -p portrait -p "labs-site"' < inspect.sh
EOF
}

die() { echo "error: $*" >&2; exit 2; }

while [ $# -gt 0 ]; do
  case "$1" in
    -p|--project) [ $# -ge 2 ] || die "$1 needs a value"; PATTERNS+=("$2"); shift 2 ;;
    -r|--roots)   [ $# -ge 2 ] || die "$1 needs a value"; ROOTS="$2"; shift 2 ;;
    -d|--depth)   [ $# -ge 2 ] || die "$1 needs a value"; DEPTH="$2"; shift 2 ;;
    -a|--all)     ALL=1; shift ;;
    -h|--help)    usage; exit 0 ;;
    --version)    echo "$VERSION"; exit 0 ;;
    *)            die "unknown option '$1' (see --help)" ;;
  esac
done

case "$DEPTH" in ''|*[!0-9]*) die "--depth must be a number" ;; esac
if [ "${#PATTERNS[@]}" -eq 0 ] && [ "$ALL" -eq 0 ]; then
  die "give at least one --project PATTERN, or --all"
fi

REGEX="."
if [ "${#PATTERNS[@]}" -gt 0 ]; then
  REGEX="$(IFS='|'; printf '%s' "${PATTERNS[*]}")"
fi

have()    { command -v "$1" >/dev/null 2>&1; }
matches() { [ "$ALL" -eq 1 ] && return 0; printf '%s\n' "$1" | grep -qiE -- "$REGEX"; }
filter()  { if [ "$ALL" -eq 1 ]; then cat; else grep -iE -- "$REGEX" || true; fi; }
section() { printf '\n== %s ==\n' "$1"; }
note()    { printf '   (%s)\n' "$1"; }
redact()  { sed -E 's#://[^/@ ]+@#://***@#g'; }

SUDO=""
if [ "$(id -u)" -ne 0 ] && have sudo && sudo -n true 2>/dev/null; then
  SUDO="sudo -n"
fi

# Plan accumulators (plain arrays: works on bash 4+, no associative arrays needed).
P_CONTAINERS=(); P_VOLUMES=(); P_BINDS=(); P_IMAGES=(); P_IMG_SHARED=(); P_IMG_FREE=()
P_COMPOSE=(); P_TREES=(); P_MEDIA=(); P_ENV=(); P_GIT_RISK=(); P_DB=(); P_VHOSTS=()
P_CRON=0; P_UNITS=(); PORTS=()

contains() { local x="$1"; shift; local e; for e in "$@"; do [ "$e" = "$x" ] && return 0; done; return 1; }

# ---------------------------------------------------------------- host
section "Host"
printf 'host: %s   user: %s   sudo: %s   date: %s\n' "$(hostname 2>/dev/null)" "$(id -un)" \
  "${SUDO:-no (passwordless sudo unavailable)}" "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
[ -r /proc/loadavg ] && printf 'load: %s\n' "$(cut -d' ' -f1-3 /proc/loadavg)"
df -h / 2>/dev/null
have free && free -m

# ---------------------------------------------------------------- docker
DOCKER=""
if have docker; then
  if docker info >/dev/null 2>&1; then DOCKER="docker"
  elif [ -n "$SUDO" ] && $SUDO docker info >/dev/null 2>&1; then DOCKER="$SUDO docker"
  fi
fi

if [ -z "$DOCKER" ]; then
  section "Docker"
  note "docker not found or not readable by this user; skipped"
else
  section "Docker disk usage (docker system df)"
  $DOCKER system df 2>/dev/null

  section "Containers matching"
  echo "NAME | IMAGE | STATUS | COMPOSE PROJECT | COMPOSE DIR | PORTS"
  CTR_LIST="$($DOCKER ps -a --format '{{.Names}}|{{.Image}}|{{.Status}}|{{.Label "com.docker.compose.project"}}|{{.Label "com.docker.compose.project.working_dir"}}|{{.Ports}}' 2>/dev/null)"
  while IFS='|' read -r name image status proj wdir ports; do
    [ -n "$name" ] || continue
    matches "$name $image $proj $wdir" || continue
    echo "$name | $image | $status | $proj | $wdir | $ports"
    P_CONTAINERS+=("$name")
    contains "$image" "${P_IMAGES[@]+"${P_IMAGES[@]}"}" || P_IMAGES+=("$image")
    if [ -n "$wdir" ] && ! contains "$wdir" "${P_COMPOSE[@]+"${P_COMPOSE[@]}"}"; then P_COMPOSE+=("$wdir"); fi
    if printf '%s' "$image" | grep -qiE 'postgres|postgis|timescale|mysql|mariadb|mongo|redis|valkey|clickhouse|elastic|opensearch|minio|sqlite'; then
      P_DB+=("$name ($image, $status)")
    fi
    for p in $(printf '%s' "$ports" | grep -oE '[0-9]+->' | tr -d '>-'); do
      contains "$p" "${PORTS[@]+"${PORTS[@]}"}" || PORTS+=("$p")
    done
    for v in $($DOCKER inspect -f '{{range .Mounts}}{{if eq .Type "volume"}}{{.Name}} {{end}}{{end}}' "$name" 2>/dev/null); do
      contains "$v" "${P_VOLUMES[@]+"${P_VOLUMES[@]}"}" || P_VOLUMES+=("$v")
    done
    for b in $($DOCKER inspect -f '{{range .Mounts}}{{if eq .Type "bind"}}{{.Source}} {{end}}{{end}}' "$name" 2>/dev/null); do
      contains "$b" "${P_BINDS[@]+"${P_BINDS[@]}"}" || P_BINDS+=("$b")
    done
  done <<< "$CTR_LIST"
  [ "${#P_CONTAINERS[@]}" -eq 0 ] && note "no matching containers"

  # Volumes whose own name matches, even if no container uses them any more.
  for v in $($DOCKER volume ls -q 2>/dev/null); do
    matches "$v" || continue
    contains "$v" "${P_VOLUMES[@]+"${P_VOLUMES[@]}"}" || P_VOLUMES+=("$v")
  done

  section "Volumes (name, links, size) - from docker system df -v, can take a while"
  if [ "${#P_VOLUMES[@]}" -gt 0 ]; then
    $DOCKER system df -v 2>/dev/null | awk -v names="${P_VOLUMES[*]}" '
      BEGIN { n = split(names, a, " "); for (i = 1; i <= n; i++) want[a[i]] = 1 }
      /^VOLUME NAME/ { f = 1; print; next }
      f && NF == 0   { f = 0 }
      f && ($1 in want) { print }'
  else
    note "no matching volumes"
  fi
  [ "${#P_BINDS[@]}" -gt 0 ] && { echo "bind mounts (back these up as trees):"; printf '   %s\n' "${P_BINDS[@]}"; }

  section "Images used by matching containers - shared or free?"
  for img in "${P_IMAGES[@]+"${P_IMAGES[@]}"}"; do
    others=""
    for c in $($DOCKER ps -a --filter "ancestor=$img" --format '{{.Names}}' 2>/dev/null); do
      contains "$c" "${P_CONTAINERS[@]}" || others="$others $c"
    done
    if [ -n "$others" ]; then
      echo "SHARED  $img   also used by:$others   -> KEEP"
      P_IMG_SHARED+=("$img")
    else
      echo "free    $img"
      P_IMG_FREE+=("$img")
    fi
  done
  [ "${#P_IMAGES[@]}" -eq 0 ] && note "none"

  section "Compose projects (docker compose ls -a)"
  if $DOCKER compose version >/dev/null 2>&1; then
    $DOCKER compose ls -a --format json 2>/dev/null | grep -oE '\{[^}]*\}' | filter
  else
    note "docker compose plugin not available"
  fi
fi

# ---------------------------------------------------------------- pm2
if have pm2; then
  section "pm2 processes matching"
  pm2 ls --no-color 2>/dev/null | filter
fi

# ---------------------------------------------------------------- code trees
section "Code trees under: $ROOTS (depth $DEPTH)"
CANDIDATES=""
for root in $ROOTS; do
  [ -d "$root" ] || continue
  CANDIDATES="$CANDIDATES
$($SUDO find "$root" -maxdepth "$DEPTH" \( -name node_modules -o -name .git -o -name .venv -o -name vendor -o -name .cache \) -prune -o -type d -print 2>/dev/null)"
done
while IFS= read -r d; do
  [ -n "$d" ] || continue
  b="$(basename "$d")"
  matches "$b" || contains "$d" "${P_COMPOSE[@]+"${P_COMPOSE[@]}"}" || continue
  skip=0
  for t in "${P_TREES[@]+"${P_TREES[@]}"}"; do case "$d" in "$t"/*) skip=1 ;; esac; done
  [ "$skip" -eq 1 ] && continue
  [ -d "$d" ] || continue
  P_TREES+=("$d")
done <<< "$(printf '%s\n' "$CANDIDATES" "${P_COMPOSE[@]+"${P_COMPOSE[@]}"}" "${P_BINDS[@]+"${P_BINDS[@]}"}" | sed '/^$/d' | LC_ALL=C sort -u)"

# git, read-only: --no-optional-locks stops "status" from refreshing the index.
g() { git --no-optional-locks -c safe.directory='*' -C "$GIT_DIR_ARG" "$@"; }

for d in "${P_TREES[@]+"${P_TREES[@]}"}"; do
  size="$($SUDO du -sh "$d" 2>/dev/null | cut -f1)"
  echo "$d   [${size:-?}]"
  if [ -d "$d/.git" ] && have git; then
    GIT_DIR_ARG="$d"
    remote="$(g remote get-url origin 2>/dev/null | redact)"
    branch="$(g rev-parse --abbrev-ref HEAD 2>/dev/null)"
    dirty="$(g status --porcelain 2>/dev/null | wc -l | tr -d ' ')"
    ahead="$(g rev-list --count '@{u}..HEAD' 2>/dev/null || echo '?')"
    echo "   git: ${remote:-no origin} @ ${branch:-?}   dirty files: $dirty   unpushed commits: $ahead"
    if [ "$dirty" != "0" ] || [ "$ahead" != "0" ]; then P_GIT_RISK+=("$d (dirty $dirty, unpushed $ahead)"); fi
  else
    echo "   git: not a repository (the tree itself is the only copy of this code)"
    P_GIT_RISK+=("$d (no git)")
  fi
  while IFS= read -r e; do
    [ -n "$e" ] && { echo "   env file: $e"; P_ENV+=("$e"); }
  done <<< "$($SUDO find "$d" -maxdepth 3 \( -name node_modules -o -name .git \) -prune -o -type f \( -name '.env' -o -name '.env.*' -o -name '*.env' \) -print 2>/dev/null)"
  while IFS= read -r m; do
    [ -n "$m" ] || continue
    msize="$($SUDO du -sh "$m" 2>/dev/null | cut -f1)"
    echo "   MEDIA: $m [${msize:-?}]"
    P_MEDIA+=("$m [${msize:-?}]")
  done <<< "$($SUDO find "$d" -maxdepth 4 \( -name node_modules -o -name .git \) -prune -o -type d \( -iname uploads -o -iname media -o -iname storage -o -iname generated -o -iname outputs -o -iname assets-user \) -print 2>/dev/null)"
done
[ "${#P_TREES[@]}" -eq 0 ] && note "no matching directories"

# ---------------------------------------------------------------- web server
section "Web server config naming the project or proxying to its ports"
PORT_RE=""
if [ "${#PORTS[@]}" -gt 0 ]; then
  PORT_RE=":($(IFS='|'; printf '%s' "${PORTS[*]}"))([^0-9]|$)"
  echo "host ports of matching containers: ${PORTS[*]}"
fi
for f in /etc/nginx/sites-enabled/* /etc/nginx/conf.d/*.conf /etc/caddy/Caddyfile /etc/apache2/sites-enabled/*; do
  [ -e "$f" ] || continue
  hit=0
  if [ "$ALL" -eq 1 ] || $SUDO grep -qiE -- "$REGEX" "$f" 2>/dev/null || matches "$(basename "$f")"; then hit=1; fi
  if [ "$hit" -eq 0 ] && [ -n "$PORT_RE" ] && $SUDO grep -qE -- "$PORT_RE" "$f" 2>/dev/null; then hit=1; fi
  [ "$hit" -eq 1 ] || continue
  target=""; [ -L "$f" ] && target=" -> $(readlink -f "$f")"
  echo "$f$target"
  $SUDO grep -nE 'server_name|proxy_pass|root |reverse_proxy|ServerName|ProxyPass' "$f" 2>/dev/null | sed 's/^/   /'
  P_VHOSTS+=("$f")
done
[ "${#P_VHOSTS[@]}" -eq 0 ] && note "no matching vhosts (checked nginx, caddy, apache paths)"

# ---------------------------------------------------------------- cron
section "Cron lines"
lines="$(crontab -l 2>/dev/null | grep -vE '^[[:space:]]*(#|$)' | filter)"
[ -n "$lines" ] && { printf '%s\n' "$lines" | sed "s/^/[$(id -un)] /"; P_CRON=$((P_CRON + $(printf '%s\n' "$lines" | wc -l))); }
for f in /etc/cron.d/* /etc/crontab; do
  [ -r "$f" ] || continue
  lines="$(grep -vE '^[[:space:]]*(#|$)' "$f" 2>/dev/null | filter)"
  [ -n "$lines" ] && { printf '%s\n' "$lines" | sed "s#^#[$f] #"; P_CRON=$((P_CRON + $(printf '%s\n' "$lines" | wc -l))); }
done
if [ -n "$SUDO" ] || [ "$(id -u)" -eq 0 ]; then
  for u in $(cut -d: -f1 /etc/passwd); do
    [ "$u" = "$(id -un)" ] && continue
    lines="$($SUDO crontab -l -u "$u" 2>/dev/null | grep -vE '^[[:space:]]*(#|$)' | filter)"
    [ -n "$lines" ] && { printf '%s\n' "$lines" | sed "s/^/[$u] /"; P_CRON=$((P_CRON + $(printf '%s\n' "$lines" | wc -l))); }
  done
else
  note "other users' crontabs not readable without sudo"
fi

# ---------------------------------------------------------------- systemd
section "systemd units and timers"
if have systemctl; then
  units="$( { systemctl list-unit-files --type=service,timer --no-pager --no-legend 2>/dev/null
              systemctl --user list-unit-files --type=service,timer --no-pager --no-legend 2>/dev/null; } | filter)"
  if [ -n "$units" ]; then
    printf '%s\n' "$units"
    while read -r u _; do [ -n "$u" ] && P_UNITS+=("$u"); done <<< "$units"
  else
    note "no matching units"
  fi
else
  note "systemctl not available"
fi

# ---------------------------------------------------------------- plan
list() { if [ "$#" -eq 0 ]; then echo "      (none)"; else printf '      %s\n' "$@"; fi; }
section "DRAFT PLAN - refine it, then show the gate. Ambiguity goes to KEEP."
echo "ERASE after a verified backup (candidates):"
echo "   containers:";        list "${P_CONTAINERS[@]+"${P_CONTAINERS[@]}"}"
echo "   volumes:";           list "${P_VOLUMES[@]+"${P_VOLUMES[@]}"}"
echo "   images (unshared):"; list "${P_IMG_FREE[@]+"${P_IMG_FREE[@]}"}"
echo "   trees:";             list "${P_TREES[@]+"${P_TREES[@]}"}"
echo "   vhosts:";            list "${P_VHOSTS[@]+"${P_VHOSTS[@]}"}"
echo "   cron lines: $P_CRON"
echo "   units:";             list "${P_UNITS[@]+"${P_UNITS[@]}"}"
echo "KEEP:"
echo "   images shared with other containers:"; list "${P_IMG_SHARED[@]+"${P_IMG_SHARED[@]}"}"
echo "   compose dirs (tiny; keep unless the user says otherwise):"; list "${P_COMPOSE[@]+"${P_COMPOSE[@]}"}"
echo "   + any splash, redirect or gated page the user wants live (ask)"
echo "LAYER HINTS:"
echo "   data   - dump these first (start stopped ones briefly):"; list "${P_DB[@]+"${P_DB[@]}"}"
echo "   media  - UNIQUE DATA, archive in full:";                  list "${P_MEDIA[@]+"${P_MEDIA[@]}"}"
echo "   code   - tar the working tree (dirty, unpushed or no git):"; list "${P_GIT_RISK[@]+"${P_GIT_RISK[@]}"}"
echo "   secrets- env files to include in the tar:";                list "${P_ENV[@]+"${P_ENV[@]}"}"
echo "   external state - not visible from here: ask about DNS, webhooks, OAuth apps, CI secrets, vendor-side assets."
exit 0
