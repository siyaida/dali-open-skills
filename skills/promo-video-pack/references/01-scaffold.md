# 01 - Remotion project scaffold

Engine: **Remotion 4** (React video). Latest on npm on 2026-12-07: `remotion@4.0.548`
(`npm view remotion version`). Remotion renders type and UI deterministically, which is why
the pack never asks an AI video model to draw text.

## Licence - check before you start (verified 2026-12-07)

Remotion is source-available, not MIT. The Free License covers individuals and organisations
of **up to 3 people** (and qualifying non-profits), commercial use included. Bigger companies
need a Company License (at the time of writing: per-seat "Remotion for Creators", or
per-render "Remotion for Automators" with a monthly minimum). Terms are due to change in
Remotion 5.0. Read https://www.remotion.dev/docs/license and tell the user if they need one.

## Install

Fastest: `npx create-video@latest` and pick the blank TypeScript template. Or manually:

```
npm init -y
npm i --save-exact remotion@4.0.548 @remotion/cli@4.0.548 @remotion/media@4.0.548 @remotion/google-fonts@4.0.548 react react-dom
npm i -D typescript @types/react
```

Keep **every `remotion` and `@remotion/*` package on the exact same version** (hence
`--save-exact`); mixed versions break renders. `npx remotion versions` reports mismatches and
`npx remotion upgrade` moves them together.

## Filesystem

```
<workspace>/
  package.json  tsconfig.json  remotion.config.ts  .env  .gitignore  jobs.json
  ref/                         reference video, frames, contact sheet, analysis.json
  public/
    brand/                     logo and mark SVGs from the repo
    showcase/                  v1 stills (product-1.webp ... product-9.webp, before-after_*)
    clips/                     v1 motion clips (product-1.mp4 ...)
    showcase-v2/  clips-v2/    next asset batch, SAME basenames (added on regeneration)
    audio/                     one music track per vibe
    video/                     atmospheric plates (bg-plate.mp4)
  src/
    index.ts  Root.tsx  theme.ts  fonts.ts  copy.ts  pack.ts  Media.tsx
    components/                BrandMark, Background, GlassPanel, KineticText, Heading, Transition
    hype/  elegant/  pulse/  reveal/  editorial/  origin/  cyber/     one folder per vibe
  out/launch-pack/<aspect>/<LOCALE>/<Brand>-<Vibe>.mp4
```

`.gitignore`: `.env`, `node_modules/`, `out/`, `ref/`, `*.state.json`.

## Key files

**remotion.config.ts**
```ts
import {Config} from '@remotion/cli/config';
Config.setVideoImageFormat('jpeg');
Config.setCodec('h264');
Config.setCrf(16);
Config.setOverwriteOutput(true);
```

**theme.ts** - brand tokens from the repo (bg, panel, brand, bright, deep, text, glow) and
`{width, height, fps, durationInFrames}` per vibe. Lumora example: ink `#11141B`, paper
`#F6F4EF`, signal blue `#5B8CFF`, ember `#F2B84B`.

**fonts.ts** - load with `@remotion/google-fonts/<Family>`. `fontFor(locale)` returns the Latin
family (Lumora: Inter) or the Arabic family (Lumora: IBM Plex Sans Arabic; Cairo is a good
default). Export a mono family for tech vibes.

**copy.ts** - `type Locale = 'en' | 'ar'`, `isRTL(locale)`, a `pick()` helper, and one COPY
object per vibe where every string is `{en, ar}`.

**pack.ts** - the asset-batch switch:
```ts
export const PACK: 'v1' | 'v2' = 'v1';
export const packPath = (p: string): string => {
  if (PACK === 'v1') return p;
  if (p.startsWith('showcase/')) return `showcase-${PACK}/` + p.slice('showcase/'.length);
  if (p.startsWith('clips/'))    return `clips-${PACK}/`    + p.slice('clips/'.length);
  return p;
};
```

**Media.tsx** - the single choke point for assets. Video files render with `<Video>` from
`@remotion/media` (`muted`, `loop` as needed); stills with `<Img>` from `remotion`; both
through `staticFile(packPath(src))`. Every beat uses `<Media>`, so `packPath` covers the whole
project.

**Soundtrack** - `<Audio>` from `@remotion/media` with a **number** for `volume`, computed per
frame (the callback form is no longer recommended):
```tsx
const f = useCurrentFrame();
const vol = interpolate(f, [0, 14, DUR - 22, DUR], [0, 0.9, 0.9, 0],
  {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
<Audio src={staticFile('audio/hype-track.mp3')} volume={vol} />
```

**Root.tsx** - generate compositions from maps, never by hand:
```tsx
{VIBES.flatMap(v => LOCALES.flatMap(loc => ASPECTS.map(a => (
  <Composition key={`${v.name}-${loc}-${a.tag}`}
    id={`${v.name}-${loc.toUpperCase()}-${a.tag}`} component={v.component}
    durationInFrames={v.dur} fps={30} width={a.width} height={a.height}
    defaultProps={{locale: loc}} />
))))}
```
`ASPECTS = [{tag: '16x9', width: 1920, height: 1080}, {tag: '9x16', width: 1080, height: 1920},
{tag: '1x1', width: 1080, height: 1080}]`.

**Local frame proxy** - beats take a local frame `f`; inside a `<Sequence>`:
```tsx
const Local = ({children}: {children: (f: number) => React.ReactNode}) => <>{children(useCurrentFrame())}</>;
// <Sequence from={..} durationInFrames={..}><Local>{f => <Beat f={f} />}</Local></Sequence>
```

## Aspect awareness

Each beat reads `useVideoConfig()`: `portrait = height >= width` (square takes the portrait
branch). Drive font sizes, the spread of 3D layouts and bottom offsets from that flag. Add an
explicit `square` case (`Math.abs(width - height) < 4`) for bottom-anchored captions:
offsets tuned for 1920-tall frames collide with content at 1080.

## Render

```
npx remotion still Hype-EN-16x9 out/check.png --frame=120     # spot-check first, always
npx remotion render Hype-EN-16x9 out/launch-pack/16x9/EN/Lumora-Hype.mp4 --concurrency=4
```
