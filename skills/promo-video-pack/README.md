# Promo Video Pack

> A YouTube style reference and a code repo go in; a bilingual launch video pack in several vibes and three aspect ratios comes out.

Launch videos usually stall between "make it feel like this trailer" and a dozen files in
different formats and languages. This skill reads the reference's beats and look, pulls the
real brand from the repo, and builds a Remotion project that renders every vibe, language and
aspect from one codebase. AI video only animates real images and makes plates, so text and UI
stay sharp.

## What you get

| Output | Notes |
|---|---|
| `ref/analysis.json` + `ref/contact.jpg` | duration, aspect, detected cuts, average shot length, frame grid |
| A style brief and a brand brief | beats, palette, type, motion; real logo, colours, fonts, copy |
| A Remotion project | generated compositions for every vibe x locale x aspect |
| Mockup, real-asset and hero cuts | reviewed at approval gates |
| `out/launch-pack/<aspect>/<LOCALE>/<Brand>-<Vibe>.mp4` | e.g. 7 vibes x 2 languages x 3 aspects = 42 files |
| Caption files and a README index | per vibe, localised |
| `jobs.json` + state + spend ledger | the paid assets, resumable |

## Example

"Here's a launch trailer I like on YouTube, and our repo. Make a promo pack for Lumora in
English and Arabic."

Claude checks tools, analyses the trailer (26 s, 14 cuts, 1.9 s average shot), pulls Lumora's
mark, ink/paper/signal-blue/ember palette and tagline "Ideas, built in light." from the repo,
renders a mockup for approval, then a real-asset cut. With a spending cap agreed, it animates
three product stills, makes a light-shaft plate and a 27 s score, and shows the hero cut.
After approval it builds five more vibes and renders `out/launch-pack/9x16/AR/Lumora-Hype.mp4`
and the rest of the matrix.

## Requirements

- Node.js LTS, Python 3.10+, git, ffmpeg/ffprobe, yt-dlp (plus deno for YouTube).
- Remotion 4: free for individuals and organisations up to 3 people; bigger companies need a
  Remotion Company License.
- Optional paid keys: `ARK_API_KEY` (BytePlus ModelArk, Seedance) and `ELEVENLABS_API_KEY`.
- Cost: the mockup and real-asset cuts are free. The hero cut and vibes cost what your
  providers charge for roughly 30-90 s of generated video and a few minutes of music. Time:
  a working day for a full 42-file pack; the matrix render alone is about an hour.

## Install

```
/plugin install brand-and-media@dali-open-skills
```

Manual: copy `skills/promo-video-pack` to `~/.claude/skills/`.

## How it works

```
reference URL --> analyse beats + look --.
repo ----------> brand scan -------------+--> Remotion scaffold
                                              |
   GATE 1 mockup --> GATE 2 real assets --> GATE 3 hero cut (Seedance motion + ElevenLabs score)
                                              |
                     vibes (5-7) --> GATE 4: EN/AR x 16:9 / 9:16 / 1:1 --> launch pack
```

## Gotchas it already knows

- Seedance first-frame image-to-video requires `ratio: "adaptive"`; real faces are refused as references.
- The ElevenLabs Music API still defaults to a model being retired; always send `music_v2_5`.
- Every `@remotion/*` package must sit on the exact same version.
- `<OffthreadVideo>` has no `loop`; prefer `<Video>` from `@remotion/media`, and use numeric volumes.
- Flipping camera motion for right-to-left layouts pans into black; only the text is RTL.
- yt-dlp needs a JavaScript runtime (deno) for YouTube now.
- ffmpeg on Windows has no glob input; contact sheets use numbered frames and `tile`.
- A render far smaller than its siblings is broken; the checklist catches it before delivery.

## Limits

- It matches a reference's style; it does not copy footage, music or an exact edit.
- AI video is limited to motion on real images and abstract plates; no UI or text generation.
- It does not write ad strategy or buy media; captions are drafts for a human to approve.
- Remotion licensing is the user's responsibility for teams larger than three.

## Origin

Distilled from a real 2026 launch-video build (seven vibes, two languages, three aspects).
Examples use the fictional brand Lumora.
