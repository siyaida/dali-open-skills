# 05 - Hard-won gotchas

Each one cost a debug cycle on a real launch-pack build (observed in 2026). Items marked
"verified 2026-12" were re-checked against vendor docs on 2026-12-07.

## Tools and environment

- yt-dlp needs **yt-dlp-ejs plus a JavaScript runtime** (deno recommended and enabled by
  default) for full YouTube support (verified 2026-12). Without one, downloads fail or offer
  fewer formats. `brew install yt-dlp` pulls deno in; on Windows add
  `winget install --id DenoLand.Deno -e`. Keep yt-dlp current: YouTube breaks old versions.
- Format string that works: `-f "bv*[height<=1080]+ba/b" --merge-output-format mp4`.
- On Windows, `choco install` needs an admin shell; `winget` installs per user without one.
  A new terminal is needed before winget-installed tools appear on PATH.
- ffmpeg on Windows does not support `-pattern_type glob`. Use numbered sequences
  (`f_%04d.jpg`) and the `tile` filter for contact sheets (`analyze_reference.py` does).
- Headless Chrome screenshots into a deep folder can fail with "Access is denied" on Windows;
  write to a top-level `out/` file, then move it.

## Remotion (verified 2026-12 where marked)

- Keep `remotion` and every `@remotion/*` package on the **same exact version**
  (verified 2026-12). Use `--save-exact`; check with `npx remotion versions`.
- `interpolate` input ranges must be strictly ascending. Map descending values by flipping
  the output: `interpolate(x, [lo, hi], [1, 0])`.
- `staticFile()` reads from `public/`. Route every asset through one helper (`packPath`) so a
  new asset batch is a one-line switch.
- For video, prefer `<Video>` from `@remotion/media` (verified 2026-12). `<OffthreadVideo>`
  still works but does **not** implement `loop`, and fails in client-side rendering.
- Audio `volume` callbacks are no longer recommended (verified 2026-12): compute a number
  from `useCurrentFrame()` + `interpolate()` and pass that.
- A composition's aspect is just its width and height. Treat square as portrait, but give
  bottom-anchored elements an explicit square case.
- Beats inside `<Sequence>` get a local frame from `useCurrentFrame()`; pass it down via a
  small `Local` proxy.

## Bilingual and right-to-left

- Arabic needs an Arabic font (Cairo, IBM Plex Sans Arabic, Noto Sans Arabic via
  `@remotion/google-fonts`) and `direction: 'rtl'` on text containers.
- **Do not flip motion direction blindly for RTL.** A parallax field laid out left to right
  and panned the other way runs off-screen into black (a tiny output file is the tell). Keep
  camera and layout direction constant; only text is RTL.
- Mirror the position of side-anchored labels (`right` vs `left`), and drop negative letter
  spacing for Arabic.
- Write real market Arabic (dialect for social, clean standard Arabic for formal brands), not
  machine translation. Localise hashtags too.

## Render matrix

- Render the full matrix only after the user approves the hero cut. 42 files take roughly
  45-70 minutes on a laptop; run it as one background job.
- Verify every file afterwards: an `aac` audio stream, the right dimensions, a plausible size.
  A file far smaller than its siblings is a broken render (often a beat rendering black).
- `npx remotion still` on a few key frames per vibe catches layout bugs before the long render.

## Assets and approach

- AI video cannot keep UI panels or text crisp: use it for product motion and plates only.
- The brand's live site is the best asset source: real logo, exact colours, fonts, real copy,
  marketing imagery. Scraped QA screenshots are weak hero material.
- Before/after pairs without a real "before": derive one from the "after" (desaturate, blur,
  darken) and label it as illustrative if it could be mistaken for a real customer result.
- The YouTube reference defines style only. Never reuse its footage, music, voice or exact edit.
- First-frame image-to-video requires `ratio: "adaptive"` on Seedance (verified 2026-12).

## Process

- Show the user at each gate (mockup, real-asset cut, hero cut, full pack). Do not render 42
  files before the style is approved.
- Ask for a spending cap before any paid step; dry-run first; report the spend.
- Keys live in a gitignored `.env`; never commit them, never paste them in chat, never invent them.
