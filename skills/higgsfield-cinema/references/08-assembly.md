# 08 - Assembly: beats, voice, music, multi-aspect (ffmpeg)

`build_film.py` turns a JSON manifest into the finished MP4 and a poster frame. Always run
`--dry-run` first: it prints the timeline, the voice fit and every missing file.

## Install ffmpeg (with libass for text)

| OS | Command | Notes |
|---|---|---|
| Windows | `winget install --id Gyan.FFmpeg -e` | full build, has libass; open a new terminal after |
| macOS | `brew install ffmpeg-full` | the plain `ffmpeg` formula has no libass (checked on formulae.brew.sh, 2026-12) |
| Debian/Ubuntu | `sudo apt install ffmpeg` | distro builds normally include libass; check with `ffmpeg -filters | grep subtitles` |

Python 3.10+ and Pillow (`python -m pip install pillow`) for bumpers and keyframes. On
Windows, ffmpeg's `subtitles` filter is run with its working folder set to the `.ass`
file's folder, so drive letters never need escaping.

## The manifest

```json
{"aspect": "9:16", "fps": 30, "bg": "#11141B", "out": "out/Film-EN-9x16.mp4",
 "beats": [{"id": "intro", "clip": "bumpers/intro-9x16.mp4", "dur": 2.5},
           {"id": "s01", "clip": "clips/s01.mp4", "dur": 5.0},
           {"id": "ui", "still": "ui/app.png", "motion": "push-in", "dur": 4.0}],
 "voice": {"mode": "continuous", "file": "audio/vo-en.mp3", "at": 0.3},
 "music": {"file": "audio/bed.mp3", "volume": 0.18, "mode": "constant"},
 "locales": {"ar": {"out": "out/Film-AR-9x16.mp4", "voice": {"file": "audio/vo-ar.mp3"},
                    "beats": {"outro": {"clip": "bumpers/outro-ar-9x16.mp4"}}}}}
```

Full example: `examples/lumora-film.json`. `--locale ar` applies the overrides.

## Beats

- **Clips** are scaled to fill the frame and centre-cropped (`"fit": "cover"`), or padded
  with `bg` (`"fit": "contain"`). A clip shorter than its beat holds its last frame (`tpad`),
  so 5.04 s and 10 s outputs fit any beat length.
- **Stills** (real app screenshots, photos, end cards) get a camera move with no AI:
  `push-in`, `pull-out`, `hold`, `drift-up`, `drift-down`. **Never send UI through a video
  model**: it invents and warps text, especially Arabic, inside screens.
- All beats are re-encoded to the same size, fps and codec, then joined losslessly with the
  concat demuxer.

## Voice

- `continuous`: one file starting at `at`. If it runs past the end, it is sped up with
  `atempo` up to 1.15x (pitch kept); beyond that the dry run tells you to cut the script or
  add a beat. Arabic usually compresses more gracefully than English.
- `per-beat`: `"files": {"s01": "audio/s01.mp3", ...}` and `"offset"`: each file starts that
  many seconds after its beat.
- No voice: music only. No voice and no music: a silent stereo track (platforms prefer one).

## Music bed

| Music type | `volume` |
|---|---|
| Song with vocals | 0.14-0.18 |
| Instrumental with melody | 0.18-0.22 |
| Ambient pad | 0.22-0.30 |

- `constant` (default): a steady carpet under the voice. Some clients prefer this to
  pumping. If the voice gets lost, raise `voice.volume` to 1.2-1.35 rather than lowering the bed.
- `sidechain`: the bed dips while the voice speaks (`sidechaincompress`). The voice track is
  padded to full length so the bed continues after the last line.
- The music input is looped (`-stream_loop -1`), trimmed to the film, faded in and out, and
  only its first audio stream is used (`[N:a:0]`): some MP3s carry cover art or a second stream.
- Keep a no-music render too (drop the `music` key and change `out`), so the client can A/B.
- Above 0.30 with a loud track, add a limiter by hand (`alimiter=limit=0.98`).

## Output and checks

H.264 + AAC 192 kbps 48 kHz, `+faststart`, exact total duration, plus `<name>-poster.jpg`
at `poster_at` (default 1.5 s before the end). The script prints codec, size and duration.
Watch the whole film once with sound before delivering; a file far smaller than its
siblings usually means a black beat.

## Multi-aspect and batches

Make one manifest per aspect (`aspect`, the bumper and clip paths, `out`). On small servers
render films in waves of about four: many parallel ffmpeg encodes can run out of memory.
