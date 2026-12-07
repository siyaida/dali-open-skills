# Designing a story this engine can carry

## The world

A real-scale studio desk: wood top at z = 0, the camera side is -Y. A plaster back wall with an
arched niche, side walls with lattice windows. A low sun through the left lattice gives the
golden-hour pattern; a second window on the right gives sunrise. The practical desk lamp is the night
light. `scene_build.py` builds all of it, plus a laptop with individual keys, the logo sculpture
(a stone slab, the traced logo pieces in lacquer or metal, a basalt plinth) and the small companion
character. Props pick up the brand colours from `film.BRAND`.

Stories happen at toy scale on the desk: characters are 3-10 cm tall, the logo is 20-40 cm wide.
That is why macro lenses, raking light and "monumental" low angles work.

## Shape of a film (45-60 s, 10-13 shots)

1. Golden hour, a wide that establishes the desk, the hero and the blank thing (a sleeping laptop, an
   empty page).
2. The idea, in close-up.
3. The act of making, with one extreme close-up that proves the synchronisation (keys, pencil tip).
4. The idea becomes physical. Stage it with the logo's or the story's real forms.
5. One struggle and one clever solution using a prop already on the desk (a pencil seesaw, the lamp
   as a crane).
6. Macro detail: bevels, reflections, contact shadows.
7. Time passes: dusk to night, the lamp clicks on.
8. Sunrise: a change of lens and height for architectural scale.
9. Pride, then a quiet final pose.
10. 2D end card: the exact logo and the tagline, dissolving from where the 3D logo sits.

Vary wide, medium and extreme close-up. Cut on action (a slab lowering in the wide, landing in the
macro). Give every camera move a reason.

The two examples follow this shape:

| Example | Beats |
| --- | --- |
| `claude-builds-the-logo` | the companion wakes the laptop, types an idea key by key; the Lumora pieces rise as stone and lacquer; the spark falls off and is seesawed back with a pencil; dusk, lamp, sunrise, pride |
| `founder-at-the-desk` | Sami, a fictional founder, gets a pencil from the companion and draws a plan; one tap of the pencil and three pillars rise; the desk lamp cranes the logo onto them; night, sunrise, Sami waves |

## film.py

```python
SHOTS = [("S01_page", 0, 96, "intent"), ...]      # name, first frame, last frame (exclusive), one line
TIME_KEYS = [(0, 0.0), (588, 0.25), (700, 1.0), (726, 2.0), (768, 2.0), (769, 3.0), (CG_END, 3.25)]
BRAND = dict(name=..., tagline=..., ink=..., paper=..., accent=..., warm=..., font_regular=..., font_bold=...)
```
The light clock is 0 golden hour, 1 dusk, 2 night, 3 sunrise. Put the jump to 3 on a cut.
Story beats are plain frame constants (`TAP = 334`, `RISE = [340, 364, 388]`) that both the animation
and the mix import. `LAST_CAM` names the camera of the last 3D shot (the end card starts from it).

## Characters without a skeleton

Characters are rigid parts on parented empties, animated by tracks. It reads as a designer toy and
never breaks.

- **The companion** (`scene_build.build_claude`): a coral rounded block with two eyes and stub arms
  and legs, a small tribute to the assistant that writes the film. Moves are
  `(f0, f1, kind, p0, p1, hop_height)` with kind `walk`, `hop`, `drop` or `path` (a function of the
  frame, for riding something). Tracks: yaw, pitch, sit, arm_fwd, arm_out, squint, stretch, lean;
  plus blink frames. Recolour or rename it freely.
- **A founder figure** (`examples/founder-at-the-desk/story_build.py: build_founder`): Sami has short
  dark hair, glasses and a navy overshirt. A long garment hides the legs, so walking is a glide with
  a waddle and arm swing. The head sits on a neck pivot (nod, turn), one rigid arm per side, eyes that
  blink, brows and a smile that scale.

### A stylized figure of a real person

The engine can turn a photo into a small figure like Sami. Do it **only with that person's
permission**, and say so to the user before starting if they have not confirmed it.

- Use only what is visible and what the user tells you: clothing, headwear, hair or facial hair,
  glasses, expression. Do not guess identity, age, ethnicity or other traits from the face.
- Keep the likeness kind and simple: a designer toy, not a caricature.
- Show the close-up still to the user early; that shot decides whether the likeness works.
- Keep head turns under about 25 degrees if cloth hangs from the head.
- Do not ship a real person's photo or figure in a public repository.

## Choreography rules

- Write positions as named points and tracks as `(frame, value)` lists. The front of a character is
  local -Y; `face(a, b)` gives the yaw to look from a to b.
- Put every teleport on the first frame of a shot.
- A held prop is placed from the hand: compute the hand point from the pose and aim the prop at it
  (the pencil is "tip position + direction to the hand").
- When something must follow something else (a camera on a pencil tip, a body behind a drawn line),
  average the target over about +/-6 to 9 frames so it glides.

## Cameras

`cam_keys()` returns, per shot, `(frame, position, target, lens_mm, fstop, focus)`. Focus is `None`
(distance to the target) or a name in `C["focus"]` (per-frame world points: a character, the pencil
tip, the slab). One camera per shot, bound to timeline markers, so a single animation render cuts
itself.

Starting points: wide 35-40 mm from 0.7-0.9 m; medium 50 mm; macro 85-100 mm at f/6-9; monumental
18-21 mm from 1-3 cm above the desk; hero 45-50 mm frontal from about 1 m.

## Screens and pages

Anything on a screen or a page is an HTML page with no clocks, rendered frame by frame with
Playwright from the numbers in `film.py` (`02_render_ui.py`) and mapped into the scene as an image
sequence: `ui/frames/screen_0000.png` for the laptop, `ui/page/page_0000.png` for the sketch pad.
Without a sequence the laptop shows `ui/screen_still.png`, and without that a plain dark screen.

## The end card

`03_build_scene.py` projects the 3D logo's front faces in the last 3D frame and writes
`assets/endcard_match.json`. `06_endcard.py` starts the flat logo (`assets/logo_traced.svg`) on that
rectangle and eases it to the centre during a 12-frame dissolve, so the sculpture appears to settle
into the mark. The tagline comes from `film.BRAND`.
