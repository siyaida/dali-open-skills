# 10 - Motion prompt library

Starting points for image-to-video motion prompts (5 s unless noted), written as
`Camera: ... Action: ...`. Observed to work on Kling in 2026-04; tune per model. Add a short
`negative_prompt` where the model supports it (Kling 2.5 Turbo does): `text, letters,
watermark, face distortion, extra fingers`.

## Brand and B-roll

- **Light shaft**: Camera: static. Action: a shaft of morning light moves slowly across the
  desk; dust drifts through it.
- **Ink on paper (macro)**: Camera: slow push in. Action: a pen finishes a line; fresh ink
  catches the light; paper fibres visible.
- **Ribbon or fabric**: Camera: slow orbit. Action: a silk ribbon unfurls in slow motion
  against a dark void, catching soft volumetric light. No text anywhere.
- **Object hero**: Camera: pull back about 10 cm. Action: reflections glide slowly across the
  product's edge in late-afternoon light.
- **City at dusk**: Camera: slow crane up. Action: window lights come on one by one; traffic
  trails below. Name the real city and its real landmarks, and add a negative for the
  look-alike city models tend to default to.

## People (adults; see reference 06)

- **Focused work**: Camera: gentle arc. Action: she looks up from the sketch, a small breath
  of satisfaction.
- **Relief at a window**: Camera: from behind, slow dolly forward. Action: his shoulders
  drop; a faint smile in three-quarter profile.
- **Hands**: Camera: over the shoulder. Action: a hand picks up a phone; the screen lights
  softly (keep the screen out of focus or dark; real UI goes in a still beat).
- **Two people**: Camera: slow push between them. Action: one passes a folder to the other;
  both nod.

## Logo and reveal

- **Emergence**: Camera: static, very slow push in. Action: points of light gather around the
  mark; the glow breathes once; the mark stays perfectly still and sharp.

## Do not

- Do not animate app screens or any readable text: use a still beat in `build_film.py`.
- No lens flares or heavy blur across anything that must be read.
- No dramatic camera moves on product close-ups; clarity first.
- If letters or shapes warp, add "stays perfectly still and sharp, no morphing" and retry
  once; if it still warps, switch the beat to a still.
- No frontal face close-ups unless the shot needs one; three-quarter holds identity better.
