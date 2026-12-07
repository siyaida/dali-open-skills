#!/usr/bin/env bash
# metrics.sh - before/after numbers for a retire run. Read-only.
#
#   bash metrics.sh snapshot [MOUNT] > before.env    # take a snapshot (default mount: /)
#   ...erase...
#   bash metrics.sh snapshot [MOUNT] > after.env
#   bash metrics.sh diff before.env after.env         # print the deltas

set -uo pipefail

VERSION="2.0.0"

usage() {
  cat <<'EOF'
Usage:
  metrics.sh snapshot [MOUNT]        Print key=value metrics (default MOUNT is /).
  metrics.sh diff BEFORE AFTER       Print deltas between two snapshot files.
  metrics.sh -h | --help | --version

Snapshot keys: ts, mount, disk_used_bytes, disk_avail_bytes, disk_size_bytes,
mem_total_kb, mem_avail_kb, load1, load5, load15, containers_running,
containers_total, images_total, volumes_total.

Load average right after a big deletion is noise from the I/O itself;
take the AFTER snapshot a few minutes later for CPU and load.
EOF
}

have() { command -v "$1" >/dev/null 2>&1; }

snapshot() {
  local mount="${1:-/}" used avail size
  echo "ts=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "mount=$mount"
  # --output avoids the filesystem-name column (it can contain spaces); GNU coreutils 8.21+.
  if read -r size used avail < <(df -B1 --output=size,used,avail "$mount" 2>/dev/null | awk 'NR==2 {print $1, $2, $3}') \
     && [ -n "$size" ]; then
    echo "disk_size_bytes=$size"; echo "disk_used_bytes=$used"; echo "disk_avail_bytes=$avail"
  fi
  if [ -r /proc/meminfo ]; then
    awk '/^MemTotal:/ {print "mem_total_kb=" $2} /^MemAvailable:/ {print "mem_avail_kb=" $2}' /proc/meminfo
  fi
  if [ -r /proc/loadavg ]; then
    awk '{print "load1=" $1; print "load5=" $2; print "load15=" $3}' /proc/loadavg
  fi
  local d=""
  if have docker && docker info >/dev/null 2>&1; then d="docker"
  elif have docker && sudo -n docker info >/dev/null 2>&1; then d="sudo -n docker"; fi
  if [ -n "$d" ]; then
    echo "containers_running=$($d ps -q | wc -l | tr -d ' ')"
    echo "containers_total=$($d ps -aq | wc -l | tr -d ' ')"
    echo "images_total=$($d images -q | sort -u | wc -l | tr -d ' ')"
    echo "volumes_total=$($d volume ls -q | wc -l | tr -d ' ')"
  fi
}

# Read key=value without sourcing the file.
val() { sed -n "s/^$1=//p" "$2" | head -n1; }

diffs() {
  local before="$1" after="$2"
  [ -r "$before" ] && [ -r "$after" ] || { echo "error: cannot read $before or $after" >&2; exit 2; }
  awk -v bu="$(val disk_used_bytes "$before")" -v au="$(val disk_used_bytes "$after")" \
      -v bs="$(val disk_size_bytes "$before")" \
      -v bm="$(val mem_avail_kb "$before")" -v am="$(val mem_avail_kb "$after")" \
      -v tm="$(val mem_total_kb "$before")" \
      -v bl="$(val load15 "$before")" -v al="$(val load15 "$after")" '
    BEGIN {
      if (bu != "" && au != "") {
        freed = bu - au
        printf "disk freed     : %.2f GB", freed / 1e9
        if (bs > 0) printf "  (used %.1f%% -> %.1f%% of %.0f GB)", 100 * bu / bs, 100 * au / bs, bs / 1e9
        printf "\n"
      }
      if (bm != "" && am != "") {
        printf "RAM available  : %+.0f MB", (am - bm) / 1024
        if (tm > 0) printf "  (%.1f%% -> %.1f%% available)", 100 * bm / tm, 100 * am / tm
        printf "\n"
      }
      if (bl != "" && al != "") printf "load (15 min)  : %s -> %s\n", bl, al
    }'
  local k b a
  for k in containers_running containers_total images_total volumes_total; do
    b="$(val "$k" "$before")"; a="$(val "$k" "$after")"
    [ -n "$b" ] && [ -n "$a" ] && printf '%-15s: %s -> %s (%+d)\n' "$k" "$b" "$a" "$((a - b))"
  done
  echo "before: $(val ts "$before")   after: $(val ts "$after")"
}

case "${1:-}" in
  snapshot) shift; snapshot "${1:-/}" ;;
  diff) [ $# -eq 3 ] || { usage >&2; exit 2; }; diffs "$2" "$3" ;;
  -h|--help) usage ;;
  --version) echo "$VERSION" ;;
  *) usage >&2; exit 2 ;;
esac
