#!/usr/bin/env bash
# Optional visible mode: one tmux window per agent, each an INTERACTIVE claude session.
# Never passes --dangerously-skip-permissions. See references/tmux-mode.md.
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: run-tmux.sh [--dry-run] RUN_DIR AGENT [AGENT ...]

Starts tmux session "posthog-studio-<run>" with one window per agent. Each window runs an
interactive `claude` session told to read RUN_DIR/prompts/<agent>.md and follow it. You approve
tool use in each window as usual.

Environment (all optional):
  STUDIO_ALLOWED_TOOLS    passed as --allowedTools, e.g. "Read Grep Glob Write"
  STUDIO_PERMISSION_MODE  passed as --permission-mode (default, acceptEdits, plan, ...).
                          bypassPermissions is refused by this script.
  STUDIO_MODEL            passed as --model, e.g. sonnet
  CLAUDE_BIN              claude executable (default: claude)

Options:
  --dry-run   print the tmux and claude commands without running them
  -h, --help  show this help
EOF
}

DRY=0
case "${1:-}" in
  -h|--help) usage; exit 0 ;;
  --dry-run) DRY=1; shift ;;
esac
[ $# -ge 2 ] || { usage >&2; exit 2; }

RUN_DIR=$(cd "$1" 2>/dev/null && pwd) || { echo "error: run dir not found: $1" >&2; exit 2; }
shift
SKILL_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
CLAUDE_BIN=${CLAUDE_BIN:-claude}

[ -f "$RUN_DIR/config.json" ] || { echo "error: $RUN_DIR/config.json missing; run studio.py init" >&2; exit 2; }
PY=$(command -v python3 || command -v python || true)
[ -n "$PY" ] || { echo "error: python3 not found" >&2; exit 2; }
CODEBASE=$("$PY" -c 'import json,sys; print(json.load(open(sys.argv[1]))["codebase"])' "$RUN_DIR/config.json")

if [ "${STUDIO_PERMISSION_MODE:-}" = "bypassPermissions" ]; then
  echo "error: this script does not start sessions with permissions bypassed." >&2
  echo "       Use acceptEdits or an allowlist, or start such a session yourself in a sandbox." >&2
  exit 2
fi

if [ "$DRY" -eq 0 ]; then
  command -v tmux >/dev/null || { echo "error: tmux not found (on Windows use the default Agent mode or WSL)" >&2; exit 2; }
  command -v "$CLAUDE_BIN" >/dev/null || { echo "error: $CLAUDE_BIN not found on PATH" >&2; exit 2; }
fi

SESSION="posthog-studio-$(basename "$RUN_DIR" | tr -c 'A-Za-z0-9_-' '-' | sed 's/-*$//')"

build_cmd() {
  local agent=$1 prompt_file=$2
  local -a args=("$CLAUDE_BIN" --add-dir "$RUN_DIR" --add-dir "$SKILL_DIR")
  [ -n "${STUDIO_ALLOWED_TOOLS:-}" ] && args+=(--allowedTools "$STUDIO_ALLOWED_TOOLS")
  [ -n "${STUDIO_PERMISSION_MODE:-}" ] && args+=(--permission-mode "$STUDIO_PERMISSION_MODE")
  [ -n "${STUDIO_MODEL:-}" ] && args+=(--model "$STUDIO_MODEL")
  args+=("You are the $agent agent. Read $prompt_file and follow it exactly. Write only the output file it names, and end it with <!-- studio:done -->.")
  printf '%q ' "${args[@]}"
}

first=1
for agent in "$@"; do
  prompt="$RUN_DIR/prompts/$agent.md"
  if [ ! -f "$prompt" ]; then
    echo "error: $prompt not found; the orchestrator writes it first (tmux-mode.md step 1)" >&2
    exit 2
  fi
  cmd=$(build_cmd "$agent" "$prompt")
  if [ "$DRY" -eq 1 ]; then
    if [ $first -eq 1 ]; then echo "tmux new-session -d -s $SESSION -n $agent -c $CODEBASE"
    else echo "tmux new-window -t $SESSION -n $agent -c $CODEBASE"; fi
    echo "  $cmd"
  else
    if [ $first -eq 1 ]; then
      if tmux has-session -t "$SESSION" 2>/dev/null; then
        tmux new-window -t "$SESSION" -n "$agent" -c "$CODEBASE"
      else
        tmux new-session -d -s "$SESSION" -n "$agent" -c "$CODEBASE"
      fi
    else
      tmux new-window -t "$SESSION" -n "$agent" -c "$CODEBASE"
    fi
    tmux send-keys -t "$SESSION:$agent" "$cmd" C-m
  fi
  first=0
done

echo
echo "Watch:  tmux attach -t $SESSION"
echo "Wait:   python \"$SKILL_DIR/scripts/studio.py\" wait --run-dir \"$RUN_DIR\" --phase <n>"
echo "Close:  tmux kill-session -t $SESSION"
