# App-UI composite beat (free)

Shows that the product's own app is the mechanism - more convincing than a generic phone,
and the UI stays pixel-true because no AI model touches it.

## Inputs

- `public/brand/app-ui.png` (or `.jpg`): a real screenshot of the app's key screen, full phone
  screen. Use a staging build with demo data: no real customer names, emails or photos.
- `APP_DEMO` in `shots.py`:
  ```python
  APP_DEMO = {
      "name": "tryon",
      "hotspot": (cx, cy, r),        # circle where the "uploaded" photo drops in
      "photo_clip": "snap",          # a generated clip; its frame becomes the photo
      "concept_clips": [...],        # up to 5 clips; their frames fill the results grid
      "header": "5 looks ready",
  }
  ```

## Finding the hotspot

Open the screenshot in any image viewer, read the pixel centre and radius of the upload
circle (or the region where the product should appear). Coordinates are in the screenshot's
own pixels; the script scales the whole phone to the video frame afterwards.

## What it renders (about 6 s, cross-faded)

1. The clean screen. 2. The photo composited into the hotspot with an accent ring. 3. A scan
line ("analysing"). 4. A results grid of concept frames plus a logo cell, as a floating
phone on an accent glow, logo at the bottom.

Output: `public/clips2/appdemo-<name>.mp4`. Reference it from a STORIES segment like any clip,
e.g. `("appdemo-tryon", 0, 5.5)`. It needs the referenced clips to exist, so run it after
`t2v_pipeline.py`.

## Gotchas

- Keep the results panel opaque and sized so the grid fits; a grid taller than the panel lets
  the old UI bleed through.
- Draw the check mark (circle + two lines). A check glyph renders as an empty box in many
  fonts.
- A screenshot narrower than about 590 px looks soft once scaled to 81% of a 1920 frame; take
  it at device pixel ratio 2 or 3.
