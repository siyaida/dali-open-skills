# 04 - Characters that stay the same, and prompts that move

The method was observed over a four-film run in 2026-04. It is model-agnostic; re-check the
exact reference field on whichever model you use.

## Portrait first, then every scene from the portrait

1. Generate **one canonical portrait per character** (Soul, 9:16): three-quarter or front
   angle, even light, neutral expression, solo, plain soft backdrop (it keeps backgrounds
   from leaking into later scenes).
2. Keep its URL and file (`submit.py` stores both in `.hf-state/<id>.json`).
3. For every scene with that character, call a reference-image model with the portrait
   (`"image_urls": ["@url:portrait-sami"]` in the jobs file; observed as a list on Seedream
   v4 Edit in 2026-04: one URL for a solo scene, two for a two-shot).
4. Crop the result to the film's aspect, then animate it.

Output URLs expire after about 7 days. For a longer project, reference the downloaded file
instead: `"@output:portrait-sami"` uploads it again when needed.

## The identity block (never changes)

Write the character once and paste it verbatim into every keyframe prompt:

```
ID_SAMI = "an adult man in his early 30s, short dark hair, rectangular dark-rimmed glasses,
           navy overshirt over a white T-shirt, calm focused expression"
```

Drift signals and fixes: hairline or glasses change - tighten the descriptors; age shifts -
state the age; skin tone shifts - state it; clothing changes - name every garment, every time.

## Keyframe prompt and motion prompt are separate

Identity lives in the keyframe (a still state). Motion lives in the motion prompt. Mixing
them makes faces drift.

```
Keyframe: Subject: {ID_SAMI}, sketching a small glowing circle in a sketchbook at a wooden
          desk, three-quarter profile. Look: {LOOK}. Composition: vertical, medium close-up, 50mm.
Motion:   Camera: gentle arc to the right. Action: his pencil finishes the circle and he looks up.
```

The five layers (Model, Camera, Subject, Look, Action): the model is the API call; Subject
and Look go in the keyframe; Camera and Action go in the motion prompt.

## One LOOK token for the whole film

```
LOOK = "photorealistic, soft dawn window light, ink-blue shadows with warm ember highlights,
        35mm film grain, shallow depth of field, no text, no logos, no watermarks"
```

Same grade, lens and grain in every keyframe is what makes cuts feel like one film.

## Camera and shot vocabulary

- Moves: dolly in/out, truck left/right, crane up/down, arc, 360 orbit, handheld, whip pan,
  crash zoom, dolly zoom, FPV drone, static. Kling reads plain cinematography language.
- Sizes: extreme wide, wide, medium long, medium, medium close-up, close-up, extreme
  close-up, over-the-shoulder, POV.
- **Double-contrast cut rule**: each cut changes both shot size and camera character
  (wide/dolly, then MCU/arc, then CU/static). Two neighbours with the same pair: rewrite one.
- One primary action per 5-second clip. Short chains ("finishes the circle, then looks up")
  work at 5-10 s; save single-action rigour for big physical moves.

## Faces

Three-quarter, profile, over-the-shoulder and silhouettes hold up best across clips. Frontal
close-ups drift most between shots.

## Illustrated style is a prompt change, not a tool change

Swap the LOOK token and lead each identity block with the style (observed 2026-04 on Soul +
Kling; re-check on current models):

```
LOOK_ILLUSTRATED = "painterly hand-drawn animation look with warm cinematic lighting, soft
  watercolour washes, cel-shaded characters, glowing volumetric light, no photoreal skin
  textures, no text, no logos"
ID_SAMI_ILLUSTRATED = "an illustrated adult man in his early 30s rendered in a painterly
  animated style, short dark hair, rectangular glasses, navy overshirt (no photoreal skin)"
```

Other registers: children's-book gouache, anime line art, pastel storybook, 1930s rubber-hose
cartoon. Describe the qualities, not a studio's name. The motion model keeps the illustrated
look; use painterly motion words ("soft watercolour light drifts").

- Do not mix registers in one film: a real photo dropped into an illustrated cut breaks it.
- Illustrated suits abstract promises, many cultures at once, and warm brand lines;
  photoreal suits product truth and testimonial-style films.
- A useful deliverable: both registers from the same script and audio, so the client picks.
