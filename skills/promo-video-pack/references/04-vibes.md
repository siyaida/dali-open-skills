# 04 - The vibe library

A vibe is a self-contained composition with its own concept, beat structure, motion language,
music track and (where useful) Seedance assets. All vibes share the brand system
(`theme.ts`, `fonts.ts`, the mark) and are locale- and aspect-aware.

Build 5-7 unless the user asks otherwise. Each must feel genuinely different, so the user
picks from a real range of tones.

## 1 - Hype: kinetic launch trailer (~26 s)
Cold-open punch lines, a signature transition (the brand mark used as a wipe), a 3D wall of
real assets flown through, rapid feature cuts, one power statement, call to action. The
flagship cut.

## 2 - Elegant: slow luxury film (~24 s)
Mark plus one refined line, full-screen product films that linger, thin letter-spaced
captions, a graceful three-up reveal, calm logo close.

## 3 - Pulse: maximum-energy montage (~22 s)
Words slam full-screen on hard cuts and white flash frames, rapid montage with shake and
chromatic edges, power slam, call to action.

## 4 - Reveal: before and after (~20 s)
"Watch this" hook, slider reveals (a glowing divider wipes raw to polished), escalating lines,
a gallery burst of results, call to action. Social-native.

## 5 - Editorial: fashion magazine (~20 s)
Masthead cover over a hero image, full-bleed spreads with rising headlines and page-turn
sweeps, giant index numerals, a contact-sheet index, back cover.

## 6 - Origin: emotional manifesto (~26 s)
One continuous horizontal parallax pan across layered imagery, manifesto copy surfacing as
the camera travels, warm grade, arriving at logo and call to action. A different technique:
one move, no cuts.

## 7 - Cyber: futuristic AI-tech (~22 s)
Boot-up HUD, products materialise from digital noise via a scan reveal, neon perspective
grid, glitch and RGB split, power line, call to action.

## How to build a vibe

1. **Beats** - a `timeline.ts` with `{from, dur}` per beat, slight overlaps for crossfades.
   The sum is `durationInFrames`.
2. **Beat components** - each takes `{f, dur, locale}` and reads `useVideoConfig()` for the
   aspect. Animate with `interpolate` / `spring` (input ranges strictly ascending).
3. **Copy** - every string through `copy.ts` as `{en, ar}`; flip `direction` for RTL text.
4. **Assets** - every image and clip through `<Media>` so the v2 swap works.
5. **Music** - one track, faded with a per-frame numeric `volume`.
6. **Register** - add `{name, component, dur}` to `VIBES` in `Root.tsx`.

## Shared components (build once)

`BrandMark` (trace the repo's SVG into a component), `Background` (plate plus subtle code or
grid accents), `GlassPanel`, `KineticText` (word-by-word snap-in), `Heading` (kicker + title),
`Transition` (an iris or wipe derived from the mark).

## Deliverable matrix

Vibes x locales (default `en`, `ar`) x aspects (`16x9`, `9x16`, `1x1`). Seven vibes make
42 files: `out/launch-pack/<aspect>/<LOCALE>/<Brand>-<Vibe>.mp4`. Add a `README.md` index, one
caption file per vibe (platform copy and hashtags, localised), and optionally an HTML launch
playbook.

## Example (Lumora, fictional)

Lumora is a small AI product studio; tagline "Ideas, built in light." / «أفكار تُبنى من الضوء».
Hype opens on "Ideas start small." then the signal-blue mark irises into a wall of product
stills, drops at 7 s with "Built in light.", and lands on `lumora.example`. Origin pans across
sketches, screens and a city at dawn while the manifesto writes itself in Inter / IBM Plex Sans
Arabic.
