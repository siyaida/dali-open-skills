# Optional visible mode: one tmux window per agent

The default mode (Agent tool subagents) works everywhere and needs nothing extra. Use this mode
only when the user wants to watch each agent work live. Requires tmux (macOS, Linux, or WSL on
Windows) and the `claude` CLI on PATH.

## How it works

`scripts/run-tmux.sh` opens a tmux session and starts one **interactive** `claude` session per
agent, each seeded with that agent's full prompt. The sessions behave like any Claude Code session:
they ask before using tools that need permission, and you answer in their window. Agents write
`<!-- studio:done -->` at the end of their output file; the orchestrator waits on those files, not
on the windows.

This mode never passes `--dangerously-skip-permissions`. To cut down prompts, pass an allowlist or
a permission mode you are comfortable with (see below).

## Steps (the orchestrator does 1-3, the user watches)

1. For each agent in the phase, write `RUN/prompts/<agent>.md`: the agent body (without
   frontmatter) followed by its run brief.
2. Start the phase:

   ```bash
   bash "${CLAUDE_SKILL_DIR}/scripts/run-tmux.sh" RUN posthog-scanner posthog-mapper posthog-gap-analyst
   ```

   It prints `tmux attach -t posthog-studio-<run>`; give that to the user.
3. Wait for the outputs:

   ```bash
   python "${CLAUDE_SKILL_DIR}/scripts/studio.py" wait --run-dir RUN --phase 1 --timeout 2400
   ```

4. Continue with the next phase the same way. The approval gate still happens in your own session.
5. When finished: `tmux kill-session -t posthog-studio-<run>`.

## Reducing permission prompts

Environment variables read by `run-tmux.sh`:

| Variable | Passed as | Example |
|---|---|---|
| `STUDIO_ALLOWED_TOOLS` | `--allowedTools` | `"Read Grep Glob Write"` for read-only phases |
| `STUDIO_PERMISSION_MODE` | `--permission-mode` | `acceptEdits` for the implementer, if you accept file edits without prompts |
| `STUDIO_MODEL` | `--model` | `sonnet` |

Read-only phases (1, 2, 6) are safe with an allowlist of `Read Grep Glob Write`. For the
implementer, keep prompts on or use `acceptEdits`; Bash commands still ask.

Only in a disposable sandbox (a throwaway VM or container with no credentials) would skipping
permissions be reasonable, and this skill does not do it for you.

## Windows

Native Windows has no tmux. Use the default Agent mode, or run Claude Code inside WSL and use this
mode there.
