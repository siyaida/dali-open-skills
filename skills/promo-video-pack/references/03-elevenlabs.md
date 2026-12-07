# 03 - ElevenLabs music (and optional voice-over)

One instrumental track per vibe, shaped to that vibe's beats. Verified against the ElevenLabs
API reference on 2026-12-07.

## Endpoint

```
POST https://api.elevenlabs.io/v1/music
Header: xi-api-key: $ELEVENLABS_API_KEY
Body:   {"prompt": "...", "music_length_ms": 27000, "model_id": "music_v2_5", "force_instrumental": true}
Returns audio bytes -> public/audio/<vibe>-track.mp3
```

- `music_length_ms`: 3000-600000. Match the composition length or go slightly over; the
  soundtrack fades out in Remotion.
- **Always send `model_id`.** The API default is still `music_v1`, which is scheduled for
  removal on 2027-01-31. Current: `music_v2_5` (fallback `music_v2`).
- `force_instrumental: true` guarantees no vocals.
- Check the key without spending: `GET /v1/user/subscription` (401 means a bad or rotated key).

## Prompt craft

- Length, instrumental, mood, style and instrumentation, stated plainly.
- The arc **with timestamps** matching the video beats: "soft ambient intro for 3 s, arpeggio
  build, hard drop at 7 s, climax near 20 s, clean resolve by 26 s".
- Do not name real artists or songs; describe the sound instead.

## Per-vibe direction (defaults)

| Vibe | Track feel |
|---|---|
| Hype | cinematic tech trailer, drop ~7 s, climax ~20 s |
| Elegant | neo-classical, piano and strings, slow build |
| Pulse | hard trap-trailer, breakdown and slam |
| Reveal | clean satisfying pop, clicks and plucks |
| Editorial | filtered disco-house, runway groove |
| Origin | emotional cinematic, piano to strings to swell |
| Cyber | dark synthwave, arpeggiated bass, neon leads |

## Optional voice-over

Most promo vibes are music plus on-screen text. Add narration only if the user asks:
`POST /v1/text-to-speech/{voice_id}` with `model_id: "eleven_v4"` (fallback `eleven_v3`),
`apply_text_normalization: "off"` for Arabic. Write Arabic in the target dialect without
diacritics, and pick the voice by language, accent, gender and register, then audition two or
three on the real script. Search public voices with `GET /v1/shared-voices?language=ar`.
Never clone or imitate a real person's voice without their written consent.
