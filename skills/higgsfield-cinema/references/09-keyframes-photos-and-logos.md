# 09 - Keyframes from real photos and from the real logo

Two ways to put true pixels into an otherwise generated film. Both skip text-to-image and
let the motion model animate real content.

## Real photos for real places

A generated landmark gets proportions and details wrong. A licensed photo does not.

```
python ${CLAUDE_SKILL_DIR}/scripts/keyframe_tools.py commons "File:<name>.jpg" keyframes/harbour.jpg --contact you@yourdomain.example
python ${CLAUDE_SKILL_DIR}/scripts/keyframe_tools.py crop keyframes/harbour.jpg keyframes/harbour-916.jpg --aspect 9:16 --focus 0.5,0.45
```

- **User-Agent**: Wikimedia requires an identifying User-Agent with real contact details
  (an email or a URL); missing or generic agents get HTTP 403 (Wikimedia User-Agent policy,
  checked 2026-12-07). `--contact` is mandatory and must be the operator's real contact. Ask
  the user; never invent one.
- The script asks the Commons API for a scaled copy (`--width 3000`) and writes
  `<file>.credit.txt` with source, author, licence and date.
- **Licences**: CC BY and CC BY-SA require attribution (put it in the end card or the
  video description); CC0 and public domain do not, but keep the record. Do not use a photo
  whose licence you cannot confirm.
- Aim for 3000 px or more on the long side, so a 9:16 crop still has detail.
- Good uses: a city skyline, a harbour, a market street, a mountain road, a named building
  the story is set in. For a generic place (any desk, any lobby) a generated establisher
  matches the film's grade better.
- Do not drop a sharp documentary photo into an illustrated film (reference 04).
- Motion prompt for a photo keyframe: slow and physical ("the camera glides forward; light
  moves across the facade; a few birds cross the sky"). Big moves tear real photos apart.

## The real logo as a keyframe ("logo emergence")

Generated logos drift from the real mark. Build the keyframe from the vector instead:

```
python ${CLAUDE_SKILL_DIR}/scripts/keyframe_tools.py svg2png ${CLAUDE_SKILL_DIR}/assets/lumora-mark.svg keyframes/mark.png --size 1200
python ${CLAUDE_SKILL_DIR}/scripts/keyframe_tools.py emergence keyframes/mark.png keyframes/logo-emergence-9x16.jpg --aspect 9:16 --bg "#11141B" --glow "#5B8CFF"
```

- `svg2png` tries Playwright's headless Chromium (`python -m pip install playwright` then
  `python -m playwright install chromium`), then `rsvg-convert`, then Inkscape. It loads the SVG
  with `set_content`, not a `file://` URL, which sandboxed browsers block.
- `emergence` paints a radial glow, a soft halo and drifting particles, then places the mark
  pixel-exact in the centre. `--soften 0.5-1` blurs the edges slightly for illustrated films.
- Motion prompt: keep the mark still ("points of light drift inward and gather around the
  mark; the glow breathes once; the mark stays perfectly still and sharp"). Kling handled
  simple emergence well in 2026-04 (observed), but it can still warp shapes and any letters.
- **The final lockup is never AI.** End on `logo_bumper.py outro`, where the mark and the
  type are drawn, not generated. A motion model on static typography adds morphing artefacts
  (observed 2026-04). Use an AI-animated bumper only if the keyframe has no readable text and
  the client wants that extra motion.

## Brand assets in this skill

`assets/lumora-mark.svg` (and a 960 px PNG) is a simple mark authored for the fictional
example brand Lumora. Replace it with the client's own logo; never ship a real brand's assets
in examples.
