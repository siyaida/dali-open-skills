# ElevenLabs - music and voice-over

Auth header on every call: `xi-api-key: $ELEVENLABS_API_KEY`. Verified against the API
reference on 2026-12-07 unless a line says "observed".

## Music (`POST /v1/music`)

```json
{"prompt": "<style>", "music_length_ms": 24000, "model_id": "music_v2_5", "force_instrumental": true}
```

- `music_length_ms`: 3000-600000. Make it the film length or slightly longer; assembly trims
  and fades.
- Always send `model_id`: the API default is `music_v1`, scheduled for removal 2027-01-31.
- `force_instrumental: true` guarantees no vocals (more reliable than writing "no vocals").
- Prompt with genre, mood, instrumentation and **where the lift lands** ("a gentle lift near
  the 15-second mark"). Generate music before you fine-tune cuts, then cut to the lift.
  Regional colour works well: "soft oud", "darbuka", "Khaleeji-tinged percussion".

## Voice-over (`POST /v1/text-to-speech/{voice_id}`)

```json
{"text": "...", "model_id": "eleven_v4",
 "voice_settings": {"stability": 0.5, "similarity_boost": 0.8, "style": 0.3,
                    "use_speaker_boost": true, "speed": 1.0},
 "apply_text_normalization": "off"}
```

- Models: `eleven_v4` (current flagship), `eleven_v3`, `eleven_multilingual_v2`.
  `gen_audio.py` falls back down that list if a model refuses the request.
- `speed`: 0.7-1.2. 0.90-0.95 gives weight to brand lines.
- `apply_text_normalization`: `auto` (default), `on`, `off`. Use `off` for Arabic and for any
  script with audio tags or numerals you wrote exactly as they should be read.
- Audio tags work on v4 and v3: a short direction in square brackets where the delivery
  should change, e.g. `[warm] Snap it.` One tag per emotional beat, not per line.
- v4 and v3 ignore SSML `<break>` tags. Use `...` for a breath, or split the line.
- `output_format=mp3_44100_128` works on every plan; 192 kbps MP3 needs Creator tier or above.

## Arabic voice-over that sounds local (observed in 2026 runs, re-check on new models)

- **Write the dialect you want to hear.** A Gulf-accented voice reading formal Arabic
  (fusha) still sounds like a news anchor. Use everyday words: `وش` not `ماذا`, `الحين` not
  `الآن`, `يسوي` not `يفعل`, `بس` not `لكن`.
- **No tashkeel (diacritics).** Vowel marks push the voice toward classical reading.
- **Leave `language_code` out.** Sending `ar` pulled dialect voices toward formal Arabic.
  Add it only if the model detects the wrong language.
- On-screen Arabic can keep a brand's official spelling (including marks); the VO script
  drops them. Two strings, on purpose.

## Choosing a voice (IDs are yours to pick)

This skill ships no voice IDs: library voices come and go, and some are private clones.
Pick per film, by these criteria, in this order:

1. **Language and accent** match the audience (e.g. Saudi or Emirati for a Gulf ad; British
   or American for English).
2. **Gender and age** match the narrator you wrote.
3. **Register**: conversational for social ads, calm for documentary, warm for brand lines.
4. **Audition on your own script**, two or three candidates, same settings, before batch.

Search the public Voice Library (free):

```
python assets-gen/gen_audio.py voices --language ar --accent saudi --gender female
```

That calls `GET /v1/shared-voices` (filters: `language`, `accent`, `gender`, `age`, `search`,
`page_size`). Library voices may need adding to your account before use. Put the chosen IDs
in `CONFIG["vo_voice"]`.

**Consent:** never clone or imitate a real person's voice without their written permission.
Library voices are offered by their owners for use; your own clones need the speaker's
consent.

## Sound effects (optional)

`POST /v1/sound-generation` with `{"text": "soft camera shutter", "duration_seconds": 1.0,
"model_id": "eleven_text_to_sound_v3"}`. Duration 0.5-30 s; `loop: true` for ambience.
Add the file to the EDL's audio mix by hand (an extra `adelay` input in `assemble.py`).
