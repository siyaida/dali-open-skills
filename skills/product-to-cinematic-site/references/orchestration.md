# Orchestration — launching the build agents

Read this at phase 4, when BRIEF.md, facts.md, the logo files and the copy skeleton exist.

Every agent's job is written once, in `${CLAUDE_SKILL_DIR}/agents/<name>.md`. Both paths below use those
files, so they never drift apart.

## Parameters every agent gets

Resolve these once and pass them in each task message, as `KEY: value` lines:

| Key | Value |
|---|---|
| `ROOT` | absolute path of the project root |
| `SKILL_DIR` | the resolved value of `${CLAUDE_SKILL_DIR}` |
| `BRAND` | the brand the site carries |
| `MASTER` | master language code (copy master, transcreators) |
| `LANGUAGE`, `GUIDANCE` | one language and its register (one transcreator each) |
| `ALL_LANGS` | every language code, master first |
| `CAP` | USD cap for that agent (stills, films) |
| `REPORTS` / `INTEGRATION REPORT` | the summaries and weak points of the agents before (integrator, QA) |
| `RESUME NOTE` | only after an interruption: what already exists on disk and was paid for |

## Default: the Agent tool

For each agent: if a subagent with that name is installed (`cinematic-copy-master` and so on, copied
from `${CLAUDE_SKILL_DIR}/agents/` into `~/.claude/agents/` or the project's `.claude/agents/`), spawn it
with the parameters. Otherwise spawn a general-purpose agent with the task "Read
`<SKILL_DIR>/agents/<name>.md` and follow it exactly (ignore its front matter)" plus the parameters, and
set the model from the table in [models.md](models.md).

Waves (spawn the agents of one wave in a single message so they run in parallel; run them in the
background and wait for the notifications):

| Wave | Agents | Starts when |
|---|---|---|
| A | `cinematic-copy-master`, `cinematic-stills`, `cinematic-engine` | the brief and skeleton exist |
| B | one `cinematic-transcreator` per language | the copy master is done |
| B' | `cinematic-films` | the stills agent is done |
| C | `cinematic-integrator` | copy, films and engine are all done |
| D | `cinematic-qa` | integration is done |

The engine runs the longest; B and B' fit inside it. Between waves, read each report's weak points and
pass them on. Do not relay a "could not do it" about models or scheduling to the next agent: that was the
orchestrator's business.

Tell the user, at launch: what is being built, where, the caps, the model mix and the rough time (about
three hours for three languages on the reference run).

## Optional: the workflow script

Only when the user asked for a workflow run. Load the workflow-authoring guidance if your environment has
it, then run `${CLAUDE_SKILL_DIR}/workflow/cinematic-site.workflow.js` with `args`:

```json
{
  "root": "/path/to/maison-nadi",
  "brand": "Maison Nadi",
  "skillDir": "/path/to/skills/product-to-cinematic-site",
  "masterLang": "en",
  "languages": [
    { "code": "fr", "name": "French", "guidance": "French typography (narrow no-break spaces, guillemets), vous, the register of a Paris fragrance house. The owner reads this version first." },
    { "code": "ar", "name": "Arabic", "guidance": "Modern Standard Arabic with the warmth of Gulf luxury writing; short verbal sentences; no calques; Western digits; no italic, emphasis in colour." }
  ],
  "caps": { "stillsUsd": 7, "filmsUsd": 25 },
  "models": { "copyMaster": null, "copy": "opus", "stills": "sonnet", "films": "sonnet", "engine": null, "integrate": "opus", "qa": "opus" }
}
```

`null` means the session model. Decide the mix before launch: any change to a running workflow means stop
and resume, and every in-flight agent starts again (only finished calls replay).

If something must change mid-run: stop it, edit, relaunch with the run's resume option and
`args.resumeNotes`, for example
`{"stills": "29 images already paid for are in 03-assets/_raw with calls.jsonl; review them first"}`.
Keys: `copyMaster`, `copy_<code>`, `stills`, `films`, `engine`, `integrate`, `qa`.

Check the script after editing: `node --check --input-type=module < cinematic-site.workflow.js`. A
"return outside function" error is expected (the runner wraps the script); any other error is real.
