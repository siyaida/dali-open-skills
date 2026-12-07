"""__PROJECT__ - StoryVid config (the single source of truth).

pilot.py and assemble.py both read this file. The shot prompts drive text-to-video, MUSIC and
VO drive ElevenLabs, and STORIES holds the EDL and captions used by BOTH the free pilot and
the final assembly. Segment names in STORIES must match T2V_SHOTS names, an appdemo-* clip,
or one of the tokens WHITE / BLACK / CARD.

The example is Drape, a fictional virtual try-on app for fashion sellers (drape.example).
Replace it with your brand. Keep every cast member an adult.
"""

# ---------------- brand / render config ----------------
CONFIG = {
    "project": "__PROJECT__",
    "W": 1080, "H": 1920, "FPS": 24,      # 9:16 vertical. Use 1920x1080 for 16:9.
    "accent": "#FF6F59",                  # Drape coral (captions, end card, app demo)
    "bg": "#1C1C1E",                      # Drape charcoal
    "font": None,                         # None = an OS default (Segoe UI / Arial / DejaVu Sans).
                                          # Or a family you installed, e.g. "IBM Plex Sans Arabic".
                                          # Drop .ttf/.otf files in public/fonts/ to pin them.
    "logo": "public/brand/logo.png",
    "app_ui": "public/brand/app-ui.png",  # optional, for app_demo.py
    "locales": ["en", "ar"],              # one film per locale

    # Text-to-video (BytePlus ModelArk Seedance). See references/models.md.
    "t2v_model": "dreamina-seedance-2-5-260628",   # fallback: dreamina-seedance-2-0-260128
    "t2v_resolution": "720p",

    # ElevenLabs. Voice IDs are yours to choose (see references/elevenlabs.md):
    #   python assets-gen/gen_audio.py voices --language ar --accent saudi
    "vo_voice": {"ar": "PASTE_ARABIC_VOICE_ID", "en": "PASTE_ENGLISH_VOICE_ID"},
    "vo_model": "eleven_v4",              # fallback: eleven_v3, then eleven_multilingual_v2
    "vo_settings": {"stability": 0.5, "similarity_boost": 0.8, "style": 0.3,
                    "use_speaker_boost": True, "speed": 1.0},
    "music_model": "music_v2_5",

    # Fill from your own price pages; used only for the spend estimate before --run.
    "pricing": {
        "video_usd_per_second": None,     # e.g. your Seedance rate at the chosen resolution
        "tts_usd_per_1k_chars": None,
        "music_usd_per_minute": None,
    },
}

# ---------------- text-to-video shots (public/clips/<name>.mp4) ----------------
# (name, duration_seconds, prompt). People come from TEXT only: never pass a photo of a real
# person as a reference image (the provider rejects it, and you need consent anyway).
_SELLER = ("a fashion seller in her early 30s with warm olive skin and dark eyes, wearing a "
           "sand-coloured hijab and a cream linen overshirt")
_ABAYA = "a black abaya with fine coral embroidery along the cuffs and hem"
_LOOK = ("Photorealistic, cinematic, shallow depth of field, warm premium colour grade, fine film "
         "grain, no readable text, signage blurred, no logos, no watermark.")

T2V_SHOTS = [
    ("hook", 5,
     f"In a small sunlit boutique studio in a Gulf city, {_SELLER} holds up {_ABAYA} on a "
     "wooden hanger and studies it, a little unsure. Slow gentle push-in. " + _LOOK),
    ("snap", 5,
     f"Over-the-shoulder: {_SELLER} photographs {_ABAYA} laid flat on a white table with her "
     "phone; in the final second the phone screen flares bright white. Shallow focus. " + _LOOK),
    ("reveal", 6,
     f"An adult model walks confidently down a sunlit old-town lane wearing {_ABAYA}; the "
     "embroidery catches the light; soft bloom and drifting dust in the air. Slow orbital "
     "pull-back. " + _LOOK),
    ("land", 4,
     f"{_SELLER} looks at her phone and breaks into a delighted, confident smile, warm window "
     "light. Slow push-in, intimate. " + _LOOK),
]

# ---------------- ElevenLabs audio (public/audio/<name>.mp3) ----------------
MUSIC = {
    "demo-track.mp3": (24000,
        "Warm modern score, light Khaleeji-tinged percussion and soft oud over a clean synth "
        "pad, hopeful build, a gentle lift near the 15-second mark, confident warm outro. "
        "Instrumental, no vocals."),
}
# Arabic: Gulf dialect, no tashkeel (diacritics push the voice toward formal Arabic).
VO = [
    # (filename, locale, text)
    ("demo-vo-en-1.mp3", "en", "New collection. No model, no studio."),
    ("demo-vo-en-2.mp3", "en", "Snap it. Drape does the rest."),
    ("demo-vo-ar-1.mp3", "ar", "كولكشن جديد... لا موديل ولا استوديو."),
    ("demo-vo-ar-2.mp3", "ar", "صورها... ودريب يسوي الباقي."),
]

# ---------------- EDL: shared by pilot AND assemble ----------------
# segment    = (source, start_offset_in_clip, duration)
#              source: a T2V_SHOTS name, an appdemo-* clip, or WHITE / BLACK / CARD
# caption    = (style, t_start, t_end, text)  styles: Caption, Punch, CardTitle, CardSub, CardUrl
# music_duck = (start, end) windows where the music dips under the voice
# vo         = {locale: [(filename, t_start), ...]}
STORIES = {
    "demo": {
        "segments": [
            ("hook", 0, 5.0),
            ("snap", 0, 4.5),
            ("WHITE", 0, 0.3),
            ("reveal", 1.0, 5.0),
            ("land", 0, 3.5),
            ("CARD", 0, 3.5),
        ],
        "music": "demo-track.mp3",
        "music_duck": [(0.8, 4.2), (16.8, 19.8)],
        "vo": {
            "en": [("demo-vo-en-1.mp3", 1.0), ("demo-vo-en-2.mp3", 17.0)],
            "ar": [("demo-vo-ar-1.mp3", 1.0), ("demo-vo-ar-2.mp3", 17.0)],
        },
        "captions": {
            "en": [("Caption", 1.0, 4.6, "New collection. No model, no studio."),
                   ("Caption", 17.0, 18.8, "Snap it. Drape does the rest."),
                   ("CardTitle", 18.4, 21.8, "Drape"),
                   ("CardSub", 18.9, 21.8, "Try it on before it exists."),
                   ("CardUrl", 19.4, 21.8, "drape.example")],
            "ar": [("Caption", 1.0, 4.6, "كولكشن جديد... لا موديل ولا استوديو."),
                   ("Caption", 17.0, 18.8, "صورها... ودريب يسوي الباقي."),
                   ("CardTitle", 18.4, 21.8, "دريب"),
                   ("CardSub", 18.9, 21.8, "جربها قبل ما توجد."),
                   ("CardUrl", 19.4, 21.8, "drape.example")],
        },
    },
}

# ---------------- optional: app-UI demo (app_demo.py, free) ----------------
# None skips it. photo_clip = a T2V clip whose frame drops into the UI hotspot; concept_clips =
# clips whose frames fill the results grid; hotspot = (cx, cy, r) in the screenshot's pixels.
APP_DEMO = None
# APP_DEMO = {
#     "name": "tryon",
#     "hotspot": (294, 497, 90),
#     "photo_clip": "snap",
#     "concept_clips": ["reveal", "land", "hook", "reveal", "land"],
#     "header": "5 looks ready",
# }
