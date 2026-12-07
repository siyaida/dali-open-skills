# ffmpeg assembly - captions, ducking, transitions

## Install an ffmpeg that can burn Arabic captions (verified 2026-12-07)

Captions need libass (with fribidi + harfbuzz for Arabic shaping). Check with
`ffmpeg -hide_banner -filters | grep subtitles` (PowerShell: `| Select-String subtitles`).

| OS | Command | Note |
|---|---|---|
| Windows | `winget install --id Gyan.FFmpeg -e` | Full build, includes libass. Open a new terminal so PATH updates. |
| macOS | `brew install ffmpeg-full` | The plain `ffmpeg` formula **no longer includes libass**; `ffmpeg-full` does. |
| Debian/Ubuntu | `sudo apt install ffmpeg` | Distro builds include libass. |
| Fedora | enable RPM Fusion, then `sudo dnf install ffmpeg` | |

`pilot.py` and `assemble.py` stop with a clear message if the `subtitles` filter is missing.

## Arabic captions via libass (.ass) - the gotchas

- **Every ASS style's `Spacing` must be 0.** Any other value detaches Arabic letters into
  isolated forms. This is the most common Arabic caption bug.
- Write the `.ass` as UTF-8 with BOM (`utf-8-sig`).
- Do **not** pre-reverse Arabic text. fribidi handles right-to-left order.
- Fonts: libass asks the OS for the family named in the style and falls back per glyph.
  For a fixed look, put the `.ttf`/`.otf` files in `public/fonts/` and set
  `CONFIG["font"]` to the family name; the scripts pass `fontsdir` to the filter. Good OFL
  families that cover Arabic and Latin: IBM Plex Sans Arabic, Noto Sans Arabic, Cairo.
- Pillow (used for the pilot cards) cannot shape Arabic unless it was built with raqm.
  Keep card text Latin and put all Arabic in the ASS captions.
- Path escaping in `subtitles=` is fragile on Windows (`C:` needs `C\:`). The scripts avoid
  it by running ffmpeg with the `.ass` folder as the working directory and passing a bare
  filename.
- Middle-aligned ASS styles ignore `MarginV`. For stacked end-card lines use top alignment
  (8) and give each line its own `MarginV`.

## Fit any clip to the frame

`scale=W:H:force_original_aspect_ratio=increase,crop=W:H,fps=FPS,setsar=1` fills the frame
with a centre crop (no letterbox). Generated clips arrive at 720p or other sizes; this makes
every segment identical before `concat`.

## Music ducking under the voice

```
[music:a:0]volume='if(0+between(t,0.8,4.2)+between(t,16.8,19.8),0.25,0.85)':eval=frame,
           atrim=0:TOTAL,afade=out:st=TOTAL-1.2:d=1.2[mus]
[vo0:a:0]adelay=1000|1000,volume=1.5[v0]
[mus][v0]amix=inputs=2:normalize=0[afin]
```

- The `between()` sum is the duck mask, built from the story's `music_duck` windows.
- `adelay` places each voice line at its EDL time (milliseconds, once per channel).
- `amix ... normalize=0` keeps levels. The default normalisation lowers every input as you add
  more, and the voice gets quieter with each line.
- `:a:0` picks the first audio stream; some MP3s carry cover art or a second stream.

## Transitions

- Hard cuts on the beat for montages. A 0.3 s `WHITE` segment reads as a camera flash.
- Cross-fade a state sequence (the app demo) with `xfade=transition=fade:duration=0.35:offset=<t>`
  chained pairwise.

## End card

A static PNG (logo on the brand background) held for N seconds with `fade=in:0:8`; captions
add CardTitle / CardSub / CardUrl over it.

## Encode

`-c:v libx264 -preset medium -crf 19 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart`,
total pinned with `-t`. A 20-30 s vertical film at 1080x1920 lands around 12-20 MB.
