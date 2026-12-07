# Running the nine agents

Read this before you launch the first agent, and again when one fails, stalls or must be re-run.

The default path uses Claude Code's **Agent** tool from the orchestrating session. An optional
Workflow script does the same thing for installs that have a Workflow tool. Both read the same prompt
files, so they cannot drift apart.

## 1. Render the prompts

```bash
python "${CLAUDE_SKILL_DIR}/scripts/render_prompts.py" render "<root>/00-source/args.json" --dry-run   # validate
python "${CLAUDE_SKILL_DIR}/scripts/render_prompts.py" render "<root>/00-source/args.json"
```

This fills `prompts/_shared.md` and `prompts/<role>.md` from `args.json` and writes one complete prompt per
agent to `<root>/00-source/prompts/<role>.md`. It also creates `<root>/_reports/`. Unknown template
variables fail loudly. Read one rendered prompt (`render_prompts.py show args.json film`) before the first
launch of a new kind of job: it is exactly what the agent will see.

## 2. Launch in waves

The dependency graph (do not flatten it; stills → bumper → film is the long chain):

```
brand ─┐               ┌─ profile ─┐
       ├─┬─ images ────┼─ website ─┤
copy  ─┘ │             │           ├─ qa
         └─ stills ─ bumper ─ film ┘
```

| Wave | Launch when | Agents |
|---|---|---|
| 1 | the brief and the prompts exist | `brand`, `copy` |
| 2 | brand and copy reported | `images`, `stills` |
| 3a | stills reported | `bumper` |
| 3b | images and stills reported | `profile`, `website` |
| 4 | images and bumper reported | `film` |
| 5 | all eight reported | `qa` |

After each agent finishes, ask the script what can start:

```bash
python "${CLAUDE_SKILL_DIR}/scripts/render_prompts.py" status "<root>/00-source/args.json"
# reported:        brand=done, copy=done, stills=done
# ready to launch: bumper, images
# waiting:         profile (needs images) ...
```

### The Agent call

One call per agent. Put every agent of a wave in **one message** so they run at the same time.

```
Agent(
  subagent_type: "general-purpose",
  description:   "brand pack: stills",
  prompt:        "Read the file \"<root>/00-source/prompts/stills.md\" with the Read tool and follow it
                  exactly. It is your complete brief, including where to write your report
                  (<root>/_reports/stills.json). Your final message repeats that report."
)
```

- No custom subagent is needed. If the user has a specialised agent installed (for example a Blender
  agent), you may pass its name as `subagent_type` for the stills and bumper jobs; the prompt file stays
  the same.
- Model: leave it unset so agents inherit the session's model. If the user wants to save tokens,
  `model: "sonnet"` is fine for `copy` and `images`; keep the stronger model for `brand`, `bumper`,
  `website`, `film` and `qa`, where looking at output and fixing it is most of the work.
- Permissions: the agents run Python, Blender, ffmpeg, Node and Playwright. Either answer the prompts as
  they come, or add an allowlist to the project's `.claude/settings.json` before launch, for example
  `"permissions": {"allow": ["Bash(python:*)", "Bash(blender:*)", "Bash(ffmpeg:*)", "Bash(ffprobe:*)", "Bash(node:*)"]}`.
  Do not run the pipeline with permission checks switched off, except in a disposable sandbox the user
  set up for that purpose.

While agents run, tell the user what is being built, where, and the caps. Do not poll files in a loop;
wait for the completion notices.

## 3. When an agent finishes

1. Read `<root>/_reports/<role>.json` (status, outputs, summary, weak_points, spend_usd). The agent's final
   message repeats it; the file is the record.
2. `status` says `partial` or `failed`: read the weak points, look in the agent's folder, decide with the
   user whether to re-run it or accept the gap. Downstream agents are told to work around a missing input.
3. Run `render_prompts.py status` and launch whatever became ready.

## 4. Failures and resumes

**An agent can die without a report** (an API error mid-run, a context limit). It then has no
`_reports/<role>.json`, and `status` keeps it out of "reported" forever, so the agents after it never
become ready. Each time a wave should have finished, compare what you launched with what `status`
reports.

Re-run it with a resume note, so it reuses what exists and pays for nothing twice:

```bash
python "${CLAUDE_SKILL_DIR}/scripts/render_prompts.py" render args.json \
  --resume film="voice: 12 takes already paid for in 06-video/_work/; clips 1-5 rendered; do not regenerate them"
```

then launch that one agent again with the same Agent call. The note goes at the top of its prompt.
`_work/spend.jsonl` keeps the dead run's spend, so the totals stay right. Resume notes can also live in
`args.json` under `resumeNotes.<role>`.

**A setting must change mid-run** (resolution, languages, caps): stop launching, let running agents
finish if their work stays valid, edit `args.json`, render again, and re-run only the agents the change
touches, each with a resume note. Changing render settings after the bumper has rendered costs a
re-render; that is why they are agreed before launch.

## 5. The optional Workflow script

`workflow/brand-pack.workflow.js` launches the same nine agents in the same graph, with the same
one-line instruction to read the prompt file. Use it only if your Claude Code install has a Workflow
tool and the user asked for a workflow run.

- Render the prompts first; pass `{"root": "<root with forward slashes>"}` as the workflow's args.
- An agent that dies resolves to `null` inside the script and nothing else notices. After the run, check
  `render_prompts.py status` exactly as above, re-render with `--resume`, and resume the workflow (or
  re-run that agent with the Agent tool).
- To change a prompt mid-run: stop the workflow, render again, resume. Agents whose prompt file did not
  change can be skipped by the resume mechanism of your Workflow tool, if it has one.
