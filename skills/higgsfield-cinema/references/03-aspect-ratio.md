# 03 - Aspect ratio: traps and the one-flag switch

Wrong aspect was the single most expensive mistake of the 2026-04 run. The rule that
survives every model change: **check the pixel size of every output, and crop locally.**
`submit.py` does that automatically: set `"aspect": "9:16"` at the top of the jobs file (or
`crop_to` per job) and every image output that does not match is centre-cropped, with the
original kept as `<id>.orig.<ext>`.

## Per-model behaviour

| Model | Aspect control | Status |
|---|---|---|
| `higgsfield-ai/soul/standard` | `aspect_ratio` enum incl. 9:16, 16:9, 1:1, 4:5, 21:9 | verified 2026-12 (spec); observed honoured in 2026-04 |
| `kling-video/v2.5-turbo/*/image-to-video` | no aspect field: the clip follows the keyframe's shape | spec verified 2026-12; "follows the keyframe" is inferred, check the first clip |
| `minimax/hailuo-2.3/standard/image-to-video` | no aspect field | spec verified 2026-12 |
| `bytedance/seedream/v4/text-to-image` | accepted `aspect_ratio` and ignored it: always 2048x2048 | observed 2026-04, re-check |
| `bytedance/seedream/v4/edit` | same square output | observed 2026-04, re-check |
| `higgsfield-ai/dop/turbo` | 960x960 square even from 9:16 input | observed 2026-04, re-check |
| `kling-video/v2.1/pro/image-to-video` | `aspect_ratio` honoured, 1080x1920 | observed 2026-04 |

Because the motion models follow the keyframe, **the keyframe's aspect decides the clip's
aspect**. Crop keyframes first (`keyframe_tools.py crop`), then animate.

## Crop with a focus point

A centre crop of a square portrait can cut a face. Move the window:

```
python ${CLAUDE_SKILL_DIR}/scripts/keyframe_tools.py crop square.png key-916.jpg --aspect 9:16 --focus 0.35,0.5
```

`--focus x,y` is the point (as fractions of width and height) the crop centres on.

## Multi-aspect is a one-flag move

| Layer | 9:16 (social) | 16:9 (web, TV) |
|---|---|---|
| Jobs file `aspect` | `"9:16"` | `"16:9"` |
| Soul `aspect_ratio` | `"9:16"` | `"16:9"` |
| Keyframe crop | 9:16 | 16:9 |
| Bumpers | `logo_bumper.py --aspect 9:16` | `--aspect 16:9` |
| Film manifest `aspect` | `"9:16"` (1080x1920) | `"16:9"` (1920x1080) |

- Write composition words that match: "vertical, medium close-up" for 9:16; "horizontal,
  cinematic wide composition" for 16:9. A prompt that says "vertical" fights a 16:9 request.
- Do not letterbox a 9:16 clip into 16:9. Regenerate the keyframe and the clip at the new
  aspect. The voice, music and script carry over unchanged.
- Bumpers must match the film's aspect; a letterboxed bumper looks broken.
- `build_film.py` crops clips to fill the frame (`"fit": "cover"`, the default). Use
  `"fit": "contain"` on a beat to pad instead.
