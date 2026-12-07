#!/usr/bin/env bash
# verify-remote.sh - prove that a staged backup family landed intact on an rclone remote.
#
# Read-only: it lists and hashes, it never copies, moves or deletes.
# Exit 0 = VERIFIED (same file count, same bytes, rclone check clean). Anything else = do not erase.

set -uo pipefail

VERSION="2.0.0"

usage() {
  cat <<'EOF'
Usage: verify-remote.sh LOCAL_DIR REMOTE:PATH [--download] [--size-only]

Compares a local staging folder with its copy on an rclone remote:
  1. rclone size --json on both sides: file count and total bytes must match,
     and the remote must report no objects of unknown size.
  2. rclone check --one-way: every local file exists remotely with the same
     size and, where both sides have a common hash, the same hash.

Options:
  --download    Make rclone check read the remote data back and compare bytes
                (slow, uses egress; use it when the backend has no usable hash).
  --size-only   Skip hashes in step 2 (fast smoke test, weaker proof).
  -h, --help    Show this help.  --version  Print the version.

Example:
  verify-remote.sh /var/backups/retire-20261207/portrait-archive \
                   backup:vps-archives/portrait-archive

Exit codes: 0 verified, 1 mismatch, 2 usage or missing tool.
EOF
}

LOCAL=""; REMOTE=""; EXTRA=()
while [ $# -gt 0 ]; do
  case "$1" in
    -h|--help) usage; exit 0 ;;
    --version) echo "$VERSION"; exit 0 ;;
    --download) EXTRA+=(--download); shift ;;
    --size-only) EXTRA+=(--size-only); shift ;;
    -*) echo "error: unknown option '$1' (see --help)" >&2; exit 2 ;;
    *) if [ -z "$LOCAL" ]; then LOCAL="$1"; elif [ -z "$REMOTE" ]; then REMOTE="$1"; else echo "error: too many arguments" >&2; exit 2; fi; shift ;;
  esac
done

[ -n "$LOCAL" ] && [ -n "$REMOTE" ] || { usage >&2; exit 2; }
command -v rclone >/dev/null 2>&1 || { echo "error: rclone not found in PATH" >&2; exit 2; }
[ -d "$LOCAL" ] || { echo "error: local folder not found: $LOCAL" >&2; exit 2; }

field() { printf '%s' "$2" | sed -nE "s/.*\"$1\":([0-9]+).*/\1/p"; }

echo "local : $LOCAL"
echo "remote: $REMOTE"

L_JSON="$(rclone size --json "$LOCAL" 2>/dev/null)" || { echo "error: rclone size failed on local side" >&2; exit 1; }
R_JSON="$(rclone size --json "$REMOTE" 2>/dev/null)" || { echo "MISMATCH: rclone size failed on the remote (missing path or bad credentials?)"; exit 1; }

L_COUNT="$(field count "$L_JSON")"; L_BYTES="$(field bytes "$L_JSON")"
R_COUNT="$(field count "$R_JSON")"; R_BYTES="$(field bytes "$R_JSON")"
R_SIZELESS="$(field sizeless "$R_JSON")"

printf 'files : local %s  remote %s\n' "${L_COUNT:-?}" "${R_COUNT:-?}"
printf 'bytes : local %s  remote %s\n' "${L_BYTES:-?}" "${R_BYTES:-?}"

STATUS=0
if [ -z "$L_COUNT" ] || [ "$L_COUNT" != "$R_COUNT" ] || [ "$L_BYTES" != "$R_BYTES" ]; then
  echo "MISMATCH: count or bytes differ"
  STATUS=1
fi
if [ -n "$R_SIZELESS" ] && [ "$R_SIZELESS" != "0" ]; then
  echo "MISMATCH: remote reports $R_SIZELESS object(s) of unknown size"
  STATUS=1
fi
if [ "$L_COUNT" = "0" ]; then
  echo "MISMATCH: local folder is empty - nothing was staged"
  STATUS=1
fi

echo "running: rclone check --one-way ${EXTRA[*]+"${EXTRA[*]}"}"
if ! rclone check "$LOCAL" "$REMOTE" --one-way "${EXTRA[@]+"${EXTRA[@]}"}"; then
  echo "MISMATCH: rclone check reported differences or errors (see above)"
  STATUS=1
fi

if [ "$STATUS" -eq 0 ]; then
  echo "VERIFIED: $LOCAL == $REMOTE"
else
  echo "NOT VERIFIED: do not erase this family. Re-upload and run again."
fi
exit "$STATUS"
