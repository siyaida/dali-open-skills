# Optional: run the waves as a Claude Code agent team

The default (plain Agent subagents, wave by wave) needs nothing extra and works on Windows, macOS
and Linux. Agent teams add live teammate sessions you can watch and talk to. As of 2026-12-07
(code.claude.com/docs/en/agent-teams) they are **experimental**; re-check that page before use.

## What changes

| | Default: subagents | Agent team |
|---|---|---|
| Setup | none | `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1` (Claude Code 2.1.32+) |
| Session type | any, including `claude -p` | interactive only |
| Visibility | final reports | each teammate's session; split panes with tmux or iTerm2 |
| Talking to agents | no | message a teammate directly |
| Shared task list | no (reports on disk) | yes |
| Limits | none extra | one team per session, no nested teams, in-process teammates are not restored by `/resume` |

The report files, ownership map, validation and gates are identical in both modes.

## Enable

In `~/.claude/settings.json` (or the project's `.claude/settings.json`):

```json
{
  "env": { "CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS": "1" },
  "teammateMode": "tmux"
}
```

`teammateMode` accepts `in-process`, `auto`, `tmux` and `iterm2`. Split panes need tmux (macOS,
Linux, WSL) or iTerm2; they do not work in the VS Code terminal, Windows Terminal or Ghostty. Use
`in-process` anywhere else and switch between teammates from the lead session.

Start the lead inside tmux: `tmux new -s liberator`, then `claude` in the sibling repo.

## Run

1. Do pre-flight, `prepare` and everything up to the first wave exactly as in SKILL.md.
2. Ask the lead in plain words: "Create an agent team for wave 1 with five teammates named
   liberator-structure-mapper, ... Each teammate's instructions are the body of
   `agents/<name>.md` plus this run brief." Current versions spawn each teammate through the Agent
   tool with a `name`; the lead handles that.
3. Wait for all wave-1 teammates to finish, then run the same `validate` gate. Shut the wave-1
   teammates down before starting wave 2, so no more than five run at once.
4. Wave 2 and wave 3 follow the same pattern. The test runner still fixes its own failures; it
   does not start a nested team.
5. At the end, ask the lead to clean up the team, then `tmux kill-session -t liberator`.

## Permissions

Teammates ask for permission like any session. Approve in their pane, or pre-approve safe tools in
settings (`permissions.allow`). Split-pane teammates do not inherit `--allowedTools` from the lead's
command line, so put allow rules in settings instead. Do not start the lead with
`--dangerously-skip-permissions`; the sibling copy protects the source repo, not your machine,
your credentials or the network.
