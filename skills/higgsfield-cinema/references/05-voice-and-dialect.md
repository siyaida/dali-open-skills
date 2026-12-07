# 05 - Voice-over and dialect (ElevenLabs)

API facts verified 2026-12-07 against the ElevenLabs models page and the text-to-speech,
shared-voices, music and sound-generation references. Delivery advice is "observed 2026-04"
on `eleven_v3`; re-check it on `eleven_v4` with a short audition before a batch.

## The request `tts.py synth` sends

```json
{"text": "...", "model_id": "eleven_v4",
 "voice_settings": {"stability": 0.30, "similarity_boost": 0.85, "style": 0.80,
                    "speed": 0.92, "use_speaker_boost": true},
 "apply_text_normalization": "off"}
```

- Models: `eleven_v4` (current flagship), `eleven_v3` (previous generation, still live),
  `eleven_multilingual_v2`. `tts.py` falls back down that list if a model refuses.
- `speed` 0.7-1.2. `apply_text_normalization` is `auto` (default), `on` or `off`; use `off`
  for Arabic, for audio tags and for numbers you wrote exactly as they should be read.
- `output_format=mp3_44100_128` works on every plan; 192 kbps needs a higher plan.
- `--wav` also writes a 48 kHz mono WAV for editing.

## Audio tags (v4 and v3)

A short direction in square brackets where the delivery should change:
`[warm]`, `[whispers]`, `[sighs]`, `[excited]`, `[curious]`, `[sad]`, `[laughs]`.

- One tag per emotional beat, not per line. The direction carries a phrase or two.
- Single adjectives work; abstract tags ("[deeply moving]") do not.
- No SSML `<break>`: v3 and v4 ignore it. Use `...` for a breath, two for a longer pause.
- Do not stack three tags on one phrase.

## Starting settings by register (observed 2026-04 on v3)

| Register | stability | style | speed | `tts.py --register` |
|---|---|---|---|---|
| Brand film, heartfelt | 0.28-0.32 | 0.80-0.85 | 0.90-0.95 | `brand` |
| Problem / urgency | 0.35-0.40 | 0.65-0.75 | 1.00-1.05 | `urgent` |
| Calm documentary | 0.45-0.55 | 0.55-0.65 | 0.95-1.00 | `documentary` |
| Playful | 0.20-0.30 | 0.75-0.85 | 1.00-1.10 | `playful` |

Default voice settings are tuned for utility reading; a brand film needs lower stability and
higher style. Always audition before assembly: voice is the cheapest layer to change.

## Arabic that sounds local (observed 2026-04, re-check on v4)

1. **Leave `language_code` out.** Sending `ar` pulled Gulf-accented voices toward formal
   Modern Standard Arabic. Pass `--lang` only if the model detects the wrong language.
2. **No tashkeel (vowel marks) in the voice script.** Marks push the voice toward classical
   reading. The on-screen brand line may keep its official marks; the VO copy drops them.
3. **Write the dialect you want to hear.** An accented voice reading formal Arabic still
   sounds like a news anchor. Elevated but everyday: dialect words, clean sentences.

Gulf (Saudi, Hijazi, Najdi) swaps:

| Formal | Gulf | Meaning |
|---|---|---|
| لكن | بس | but |
| لا تعرف | ما تدري | doesn't know |
| تريد أن | تبغى | wants to |
| أين | وين | where |
| ماذا | وش / ايش | what |
| لماذا | ليش | why |
| هكذا | كذا | like this |
| الآن | الحين | now |
| ذهب | راح | went |
| رأى | شاف | saw |
| كثيرا | واجد / مرة | a lot |
| قليلا | شوي | a little |
| حتى | لين | until |

Keep poetic imagery and `...` breathing; avoid case endings, classical particles (`قد`,
`لقد`) and over-formal verbs. Other dialects (Egyptian, Levantine, Maghrebi) need a native
writer; do not machine-translate.

Pace: about 2.5 words per second with pauses, so 10-13 Arabic words per 5-second beat.

## One continuous narration, or one file per beat

- **Continuous** (default for 30 s spots): write 25-28 s of prose that flows over all beats.
  `build_film.py` starts it at `at` (0.2-0.3 s, so the voice leads the intro bumper) and
  speeds it up with `atempo` (pitch kept) if it runs long, up to 1.15x.
- **Per beat**: one file per scene, each placed at its beat start. Better for longer films
  with distinct scenes.
- **External narration**: if a client supplies a recorded voice, skip `tts.py`, measure the
  file (`ffprobe`), and plan beats to its length (30 s: six 5 s beats; 60 s: six 10 s or
  twelve 5 s). Point the manifest's `voice.file` at it.

## Choosing a voice (this skill ships no voice IDs)

Library voices come and go and some are private clones, so pick per film:

1. **Language and accent** match the audience (Saudi or Emirati for a Gulf spot).
2. **Gender and age** match the narrator you wrote.
3. **Register**: conversational, documentary, broadcaster, warm.
4. **Audition** two or three on your own script with the same settings:

```
python ${CLAUDE_SKILL_DIR}/scripts/tts.py voices --language ar --accent saudi --gender female
python ${CLAUDE_SKILL_DIR}/scripts/tts.py audition --voices ID1,ID2,ID3 --registers brand,documentary --text-file vo-ar.txt
```

`voices` searches the public Voice Library (`GET /v1/shared-voices`; filters language,
accent, gender, age, search). Add a library voice to your account before using it.

**Consent**: never clone or imitate a real person's voice without their written permission.
Library voices are shared by their owners for use; a clone of your own talent needs that
person's signed consent.

## Music and sound effects

```
python ${CLAUDE_SKILL_DIR}/scripts/tts.py music --prompt "warm ambient piano and soft pads, gentle lift at 15 s" --seconds 30 --out audio/bed.mp3
python ${CLAUDE_SKILL_DIR}/scripts/tts.py sfx --text "soft paper rustle" --seconds 1.5 --out audio/rustle.mp3
```

Music: `POST /v1/music`, 3-600 s, always `model_id: music_v2_5` and `force_instrumental`.
Sound effects: `POST /v1/sound-generation`, 0.5-30 s, `eleven_text_to_sound_v3`, `--loop`
for ambience. Describe where the musical lift lands, then cut to it.
