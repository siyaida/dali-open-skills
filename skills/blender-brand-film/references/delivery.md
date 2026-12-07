# Delivery (optional, outward-facing)

Everything in this file publishes something. Do it only when the user asked for it, and confirm the
exact destination before each step.

## The package

- `deliver/film_4k.mp4` (CRF 15) and `deliver/film_1080p.mp4` (CRF 20) from `08_assemble.py`, both
  with `LEVELS OK`.
- A poster frame: `ffmpeg -ss 50 -i deliver/film_4k.mp4 -frames:v 1 deliver/poster.jpg` (pick a
  second inside the hero shot).
- `blend/film.blend`, the project's `scripts/`, `audio/mix.wav`, and a short README with the real
  render time, GPU hours and costs (Runpod spend, ElevenLabs credits).

## A simple viewing page

A single static `index.html` with a `<video controls preload="metadata" poster="poster.jpg">`, the
1080p file as the default source and a link to the 4K file. Put the page, the poster and the MP4s in
a dedicated folder (for example `deliver/site/`) and publish only that folder, never the project root:
the project holds the .blend, the audio sources and possibly a `.env`.

Any static host works. Before sharing the link, check that the MP4 is served with range requests
(seeking works): a `HEAD` request should report the full size, and a request with
`Range: bytes=0-1023` should return `206 Partial Content`.

## Telling people

Most chat tools' incoming webhooks accept text and links, not video files. Post the page link and a
one-line description. Keep any webhook URL in the environment, never in the project.
