# Gotchas — every trap from the production runs, rule plus reason

Read this before launching the build agents, and again before a deploy.

## Logo

- **Describe the construction, not the mood.** A first round asking for "a ribbon that reads as a letter in
  two scripts" gave braids and snakes. A second round that named the pieces ("exactly two identical hooks,
  each a three-quarter ring, rotated 180°; the white space where they meet forms a drop") produced the
  mark. Ask for pure black on pure white, flat, no text: it traces cleanly.
- **Two rounds on two or three models, judged on one contact sheet**, not fifteen separate images.
- **The image model draws the symbol only.** The newest model spelled an Arabic name correctly when asked
  for the full lockup, but it redrew the mark. Typeset name and baseline with `make_lockups.py`.
- **A negative-space shape is not a hole.** A drop between two separate pieces with a hairline gap is not a
  closed contour. `trace_mark.py --negative` closes small gaps and traces the enclosed space as its own
  piece, which is what lets it be coloured and animated.
- **Rename the traced pieces** (`--names upper,drop,lower`). The site code finds pieces by name; ids like
  `p1` break every beat that animates one piece.
- **Settle name, baseline and languages before launch.** Adding a baseline after the first launch meant
  stopping every agent.
- **A short Latin baseline under a long name needs tracking.** `make_lockups.py` fits the baseline to the
  name's width; check the sheet for a baseline that looks spaced out, and shorten it rather than track it
  past about 0.4 em.

## Orchestration

- **Decide the model mix before launch.** Changing it means stopping and restarting in-flight agents.
- **After an interruption, pass a resume note.** A stills agent had paid for 29 images when it was stopped;
  the note told its successor to review `_raw/` and `calls.jsonl` first. Nothing was paid twice.
  `gen_video.py --resume <job_id>` fetches a film that was submitted but never downloaded.
- **A copy skeleton with fixed keys is what makes parallel work possible.** The engine builds against the
  skeleton while copy and media are being made; integration is then a switch, not a rewrite.
- **Sub-agents may see a later user message and report they "could not do it".** Three agents reported that
  they could not change the model mix. The shared rules now say that workflow requests are the
  orchestrator's.
- **Windows paths in template literals** need `\\`; a single `\0…` is an octal-escape syntax error. Pass
  paths with forward slashes; they work on every OS.

## Assets

- **Tell agents to look models up, not remember them.** With that instruction they found the newest
  video models; without it they would have used what the orchestrator remembered.
- **AI video does not hold a logo.** A first-and-last-frame "cloth slides off the mark" film deformed the
  mark twice (USD 2.31) and was rejected. Budget one attempt; design the beat so a still also works.
- **Ask for 8 s loops.** A 4 s hero loop shows its crossfade.
- **Films are judged from sampled frames**, never watched. Say so in the report.
- **Some video models add audio by default.** The site plays films muted; `gen_video.py` asks for no audio
  unless told otherwise.
- **Real packshots are white-background photos.** On a dark page they are white boxes: put them on light
  panels with multiply blending, in a "day" beat.
- **Real labels may carry claims the site must not state** (a spray's label promised disinfection). QA looks
  at the photos at display size and reports it; a human decides.

## Copy and languages

- **Transcreate from a master, with a glossary.** The master's notes list the terms every language keeps
  consistent, and which keys use which sense of an ambiguous word (French "linge" or "lin" for linen).
- **Arabic:** no italic (emphasis by colour), no letter-spacing, Western digits, units after the number
  ("500 مل"), no tashkeel unless needed. The copywriter lists the lines it is unsure of for a native reader.
- **French:** narrow no-break space (U+202F) before `; : ? !` and inside « ». Many display fonts lack that
  glyph, so the font stack needs a system fallback that has it.
- **A bad regex escape can leave control characters in a copy file** (a `\x01` where a back-reference was
  meant). The HTML parser then warns at build time. `validate_copy.py` checks for them.
- **Moods and evocations written from names are guesses.** The owner will know. List them for confirmation.

## Build and QA

- **Check the port before you shoot.** Another dev server already held the preview port once, and the first
  screenshots showed a different site. Read the served `<title>` before any capture.
- **Headless Chromium renders WebGL in software at a few frames a second.** Agents judge stills. Motion,
  scrub feel and frame rate need a human on a real screen, and the report must say so.
- **Playwright's WebKit on Windows is not Safari.** It drew a variable font at the wrong weight and never
  loaded the films. Treat it as a reason to test real Safari, not as a verdict.
- **Controls hidden until WebGL loads are unreachable by keyboard.** Keep them in the tab order.
- **A transparent header ghosts headlines scrolling under it.** Give it a veil of the page colour.
- **A pinned beat should not end on an empty frame.** Hold the last state for half a screen.

## Deploy

All in [deploy.md](deploy.md): stale `NETLIFY_AUTH_TOKEN`, deploy only `dist/` (the CLI ignores
`.gitignore`), always `--site <id>`, a parent `netlify.toml` taking over, form detection off on new sites,
`SITE_URL` rebuild after a domain change.
