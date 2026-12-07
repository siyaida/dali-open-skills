# Seedance on BytePlus ModelArk - text-to-video

Verified against the ModelArk docs on 2026-12-07 unless a line says "observed".

**Endpoint:** `POST https://ark.ap-southeast.bytepluses.com/api/v3/contents/generations/tasks`
**Auth:** `Authorization: Bearer $ARK_API_KEY`
**Poll:** `GET .../tasks/{id}` until `status` is `succeeded`, `failed` or `expired`
(in progress: `queued`, `running`). On success, download `content.video_url` at once; it is a
signed URL that expires.

## Submit (what `t2v_pipeline.py` sends)

```json
{
  "model": "dreamina-seedance-2-5-260628",
  "content": [{"type": "text", "text": "<prompt>"}],
  "ratio": "9:16",
  "duration": 5,
  "resolution": "720p",
  "generate_audio": false,
  "watermark": false
}
```

- `ratio`: `21:9`, `16:9`, `4:3`, `1:1`, `3:4`, `9:16`, `adaptive` (the 2.x default).
- `duration`: integer seconds. 2.5 series 4-30, 2.0 series 4-15, or `-1` to let the model choose.
- `resolution`: `480p`, `720p`, `1080p`, `4k` (flash, fast and mini stop at 720p).
- `generate_audio` defaults to **true** on 2.x. Send `false`: music and voice come later, and
  generated audio would fight your mix.
- Optional: `seed` (-1 to 2147483647), `camera_fixed` (not with reference images),
  `return_last_frame`, `callback_url`, and on 2.5 a `draft` flag for a cheap 480p preview.

## The rule that decides the casting: people from TEXT, never from photos

- Verified 2026-12: the 2.0 and 2.5 series **do not accept reference images or videos that
  contain real human faces**. Observed in 2026: the error is
  `InputImageSensitiveContentDetected.PrivacyInformation`, and it fires even on AI-generated
  faces.
- Describe the person fully in the prompt instead. Text-to-video makes people well.
- Products and objects are fine as `image_url` references (role `first_frame` or
  `reference_image`). For one product across shots, either describe it identically in every
  prompt or pass the same hosted product image each time.
- Consent: only depict a real, identifiable person (likeness or voice) with their written
  consent, even when a provider would allow it. Never generate a photorealistic minor; keep
  every cast member an adult.

## Identity across separate clips

Pure text-to-video will not lock a face across clips, but a strong identical identity block
(age, skin tone, hair or headscarf, wardrobe) pasted verbatim into every prompt holds it well,
and fast cuts hide what drift remains. `shots.template.py` does this with `_SELLER` and
`_ABAYA`. Good enough for montages and story films; not for long dialogue close-ups.

## Prompt shape that works

`[identity + wardrobe] in [specific real place], [beat-by-beat action over N s], Camera: [one
move], Grade: [palette], Photorealistic, no readable text, signage blurred, no logos.`

- End every prompt with the no-text / blurred-signage / no-logo clause. Seedance invents
  garbled lettering on shop windows and screens otherwise; crop or blur what slips through.
- If a city drifts to a generic look, name the country or city and a local detail.
- One primary action per shot. Chain at most two small ones.

## Reliability

- Submit every shot first, then poll: generation runs in parallel on the server.
- The task id is written to `assets-gen/t2v-tasks.json` the moment it exists. A crash or a
  re-run resumes polling; it never re-submits (and re-bills) that shot.
- Retry submits on network errors and 429/5xx with back-off; stop on other 4xx (bad prompt
  or parameter) and fix the cause.
- After download, pull one frame from every clip and look at it before assembly
  (`ffmpeg -ss 2 -i public/clips/hook.mp4 -frames:v 1 hook.png`).
