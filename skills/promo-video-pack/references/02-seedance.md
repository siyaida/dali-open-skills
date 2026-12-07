# 02 - Seedance motion (BytePlus ModelArk)

Used for **motion only**: animating real product or brand stills, and atmospheric plates.
Never for UI or text - it warps both. Verified against ModelArk docs on 2026-12-07 unless a
line says "observed". `scripts/gen_assets.py` implements everything below.

## Auth, endpoint, models

- Header `Authorization: Bearer $ARK_API_KEY`.
- Submit `POST https://ark.ap-southeast.bytepluses.com/api/v3/contents/generations/tasks`,
  poll `GET .../tasks/{id}`: `queued`, `running`, then `succeeded`, `failed` or `expired`.
  On success download `content.video_url` immediately (signed, expires).
- Models (ModelArk model list, 2026-12): `dreamina-seedance-2-5-260628` (4-30 s, up to 4K),
  `dreamina-seedance-2-5-flash-261115` (up to 720p, cheaper), `dreamina-seedance-2-0-260128`
  (4-15 s, up to 4K), `dreamina-seedance-2-0-fast-260128` and `-mini-260615` (720p).
  The model must be enabled in your ModelArk console first.

## Image-to-video (animate a real image)

```json
{
  "model": "dreamina-seedance-2-5-260628",
  "content": [
    {"type": "text", "text": "<5-beat prompt + IDENTITY LOCK>"},
    {"type": "image_url", "image_url": {"url": "<public URL or data URI>"}, "role": "first_frame"}
  ],
  "ratio": "adaptive", "duration": 5, "resolution": "1080p",
  "generate_audio": false, "watermark": false
}
```

- `role: "first_frame"` starts the clip on your exact image. The API **requires
  `ratio: "adaptive"`** for first-frame tasks (the output follows the image's shape).
- `role: "reference_image"` treats the image as a reference; you choose `ratio`
  (`16:9`, `9:16`, `1:1`, `4:3`, `3:4`, `21:9`). Expect more reinterpretation.
- Public `.webp`/`.jpg` URLs from the brand's live site work (observed); local files can be sent
  as `data:image/...;base64,...` URIs (observed).
- **Real human faces in reference images or videos are not supported** on 2.0/2.5. Animate
  products and places; keep people as stills, or describe a fictional adult in text-only shots.
  Never use a real person's likeness without consent.
- `generate_audio` defaults to true on 2.x: send `false`; the soundtrack comes from ElevenLabs.

## Text-to-video (atmospheric plate)

Same payload without the image item. Nebula, light shafts, neon grid, haze. A 10 s plate
slowed 2x in ffmpeg (`setpts=2.0*PTS`) gives a 20 s ambient background with no loop seam.

## Prompt shape for product motion

Opening frame anchored in the image, slow push-in, light travels across the subject, subtle
parallax orbit, settle on a hero frame. End with an **IDENTITY LOCK** paragraph: the product,
its colours and printed marks stay pixel-identical; only light and camera move.

## Submit and poll pattern

Submit every job, journal the task ids, then run one poll loop (every ~20 s) that downloads
each clip as it lands. Typical completion: a few minutes per clip. `gen_assets.py` journals to
`<jobs>.state.json` so a re-run never re-submits. Strip any audio track if one sneaks in
(`ffmpeg -i in.mp4 -an -c copy out.mp4`).
