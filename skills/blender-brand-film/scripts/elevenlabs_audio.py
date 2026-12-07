"""ElevenLabs score, sound effects and optional voice line for a film. A story's 05_audio_generate.py
defines MUSIC / SFX / VOICE and calls run(); this module does the requests, the cap and the report.

Endpoints and models (checked against elevenlabs.io/docs, Dec 2026):
  POST /v1/music              prompt, music_length_ms (3,000-600,000), model_id, force_instrumental
  POST /v1/sound-generation   text, duration_seconds (0.5-30), prompt_influence (0-1), model_id
  POST /v1/text-to-speech/{voice_id}   text, model_id, voice_settings
  GET  /v1/user/subscription  character_count / character_limit = credits used / allowed
  GET  /v2/voices             list voices (the premade ones have stable public names)
Model ids change: music_v1 is retired on 2027-01-31 and eleven_text_to_sound_v2 on 2027-03-01, so the
defaults below are the successors. Override with ELEVENLABS_MUSIC_MODEL / ELEVENLABS_SFX_MODEL /
ELEVENLABS_TTS_MODEL when ElevenLabs moves on again (models list: elevenlabs.io/docs/overview/models).

Spending: without --max-credits nothing is sent (a dry run prints the plan and an estimate).
Sound effects cost about 40 credits per second of requested duration; music is billed per minute of
output at a plan-dependent credit rate, so the real spend is measured from the subscription counter
before and after every file, and the run stops as soon as the measured spend passes the cap.
Files that already exist in audio/src are skipped, so a re-run never pays twice. Delete one to redo it.
"""
import argparse, json, os, sys, time, urllib.error, urllib.request

API = "https://api.elevenlabs.io"
MUSIC_MODEL = os.environ.get("ELEVENLABS_MUSIC_MODEL", "music_v2_5")
SFX_MODEL = os.environ.get("ELEVENLABS_SFX_MODEL", "eleven_text_to_sound_v3")
TTS_MODEL = os.environ.get("ELEVENLABS_TTS_MODEL", "eleven_multilingual_v2")
SFX_CREDITS_PER_SECOND = 40


def _key():
    k = os.environ.get("ELEVENLABS_API_KEY") or os.environ.get("ELEVEN_API_KEY")
    if not k:
        sys.exit("ELEVENLABS_API_KEY is not set (export it in your shell or put it in a gitignored .env)")
    return k


def _req(method, path, body=None, query="", key=None, timeout=600):
    req = urllib.request.Request(API + path + query, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"xi-api-key": key, "Content-Type": "application/json"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            raise SystemExit("ElevenLabs %s %s -> HTTP %s: %s" % (method, path, e.code, e.read().decode(errors="replace")[:400]))
        except (urllib.error.URLError, ConnectionError, TimeoutError) as e:      # connections occasionally reset mid-run
            if attempt == 2:
                raise SystemExit("ElevenLabs %s %s failed: %s (re-run: finished files are skipped)" % (method, path, e))
            time.sleep(3 * (attempt + 1))


def credits_used(key):
    d = json.loads(_req("GET", "/v1/user/subscription", key=key, timeout=60))
    return d.get("tier"), d.get("character_count"), d.get("character_limit")


def pick_voice(key, prefer):
    try:
        voices = json.loads(_req("GET", "/v2/voices", query="?page_size=100", key=key, timeout=60))["voices"]
    except SystemExit:
        voices = json.loads(_req("GET", "/v1/voices", key=key, timeout=60))["voices"]
    return next((v for n in prefer for v in voices if v["name"].split(" ")[0] == n), voices[0])


def plan(out_dir, music, sfx, voice, only):
    todo = []
    for kind, table in (("sfx", sfx), ("music", music), ("voice", voice)):
        for name, spec in table.items():
            if only and name not in only:
                continue
            if os.path.exists(os.path.join(out_dir, name + ".mp3")):
                continue
            todo.append((kind, name, spec))
    return todo


def run(root, music, sfx, voice=None, argv=None):
    voice = voice or {}
    try:
        from toolpaths import load_env
        load_env(root)                       # ELEVENLABS_API_KEY may live in the project's gitignored .env
    except ImportError:
        pass
    ap = argparse.ArgumentParser(description="Generate the film's score and sound effects with ElevenLabs (paid).")
    ap.add_argument("--max-credits", type=int, help="spending cap in ElevenLabs credits; required to send anything")
    ap.add_argument("--dry-run", action="store_true", help="print the plan and the estimate, send nothing")
    ap.add_argument("--only", help="comma-separated names to generate")
    ap.add_argument("--quota", action="store_true", help="print the plan's credit counter and exit")
    a = ap.parse_args(argv)
    out_dir = os.path.join(root, "audio", "src")
    os.makedirs(out_dir, exist_ok=True)
    only = set(a.only.split(",")) if a.only else None
    todo = plan(out_dir, music, sfx, voice, only)
    sfx_sec = sum(spec[0] for k, _, spec in todo if k == "sfx")
    music_min = sum(spec[0] for k, _, spec in todo if k == "music") / 60000
    chars = sum(len(spec[0]) for k, _, spec in todo if k == "voice")
    print("to generate: %d files (%d already in audio/src are skipped)" % (len(todo), len(music) + len(sfx) + len(voice) - len(todo)))
    for kind, name, spec in todo:
        print("  %-6s %-16s %s" % (kind, name, ("%.1f s" % spec[0]) if kind == "sfx" else ("%.0f s" % (spec[0] / 1000)) if kind == "music" else "%d chars" % len(spec[0])))
    print("estimate: sound effects %.1f s ~ %d credits; music %.2f min (plan-dependent credits, about USD %.2f at API pay-as-you-go); voice %d chars"
          % (sfx_sec, sfx_sec * SFX_CREDITS_PER_SECOND, music_min, music_min * 0.15, chars))
    print("models: music %s, sound effects %s, voice %s" % (MUSIC_MODEL, SFX_MODEL, TTS_MODEL))
    if a.dry_run or (not a.quota and a.max_credits is None):
        if not a.dry_run:
            print("\nNothing sent. Ask the user for a credit cap, then re-run with --max-credits N.")
        return
    key = _key()
    tier, used0, lim = credits_used(key)
    print("plan: %s   credits used %s of %s" % (tier, used0, lim))
    if a.quota or not todo:
        return
    if sfx_sec * SFX_CREDITS_PER_SECOND > a.max_credits:
        sys.exit("the sound effects alone are estimated above the cap (%d > %d): raise the cap or trim the list" % (sfx_sec * SFX_CREDITS_PER_SECOND, a.max_credits))
    spent = 0
    for kind, name, spec in todo:
        p = os.path.join(out_dir, name + ".mp3")
        if kind == "sfx":
            sec, infl, prompt = spec
            data = _req("POST", "/v1/sound-generation", {"text": prompt, "duration_seconds": sec, "prompt_influence": infl, "model_id": SFX_MODEL},
                        "?output_format=mp3_44100_128", key)
        elif kind == "music":
            ms, prompt = spec
            data = _req("POST", "/v1/music", {"prompt": prompt, "music_length_ms": ms, "model_id": MUSIC_MODEL, "force_instrumental": True},
                        "?output_format=mp3_44100_192", key)
        else:
            text, prefer = spec
            v = pick_voice(key, prefer)
            data = _req("POST", "/v1/text-to-speech/" + v["voice_id"], {"text": text, "model_id": TTS_MODEL,
                        "voice_settings": {"stability": 0.55, "similarity_boost": 0.8, "style": 0.15}}, "?output_format=mp3_44100_192", key)
            name = "%s (voice %s)" % (name, v["name"])
        with open(p, "wb") as f:
            f.write(data)
        _, used, _ = credits_used(key)
        spent = (used or 0) - (used0 or 0)
        print("%-6s %-28s %4d KB   spent so far %s credits" % (kind, name, len(data) // 1024, spent))
        if spent >= a.max_credits:
            print("STOP: measured spend %d reached the cap %d. Remaining files were not generated." % (spent, a.max_credits))
            break
    print("credits spent this run: %s (cap %s)" % (spent, a.max_credits))
