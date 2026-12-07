#!/usr/bin/env python3
"""STEP 3 - ElevenLabs music + voice-over. Paid (except `voices`).

Reads MUSIC, VO and CONFIG from shots.py and writes public/audio/. Files that already exist
are skipped, so a re-run only pays for what is missing.

Usage:
  python assets-gen/gen_audio.py                         # plan + estimate (dry run)
  python assets-gen/gen_audio.py --run --max-usd 2       # generate music + VO
  python assets-gen/gen_audio.py --run --max-usd 1 --only vo
  python assets-gen/gen_audio.py voices --language ar --accent saudi --gender female
        # search the public Voice Library (free) to choose CONFIG["vo_voice"] IDs

Env: ELEVENLABS_API_KEY (environment or .env).
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from storyvid_lib import (add_spend_args, env, is_placeholder, ledger, load_shots,  # noqa: E402
                          project_root, spend_gate, utf8_stdout)

API = "https://api.elevenlabs.io/v1"
FALLBACK_TTS = ["eleven_v3", "eleven_multilingual_v2"]


def post(url: str, key: str, body: dict) -> bytes:
    r = urllib.request.Request(url, data=json.dumps(body).encode(),
                               headers={"xi-api-key": key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=300) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:300]}") from None


def tts(key: str, voice: str, text: str, cfg: dict) -> tuple[bytes, str]:
    """Synthesize with CONFIG model; on a 4xx model error fall back to older models."""
    models = [cfg.get("vo_model", "eleven_v4")] + [m for m in FALLBACK_TTS if m != cfg.get("vo_model")]
    last = None
    for model in models:
        body = {"text": text, "model_id": model,
                "voice_settings": cfg.get("vo_settings", {}),
                # off: keeps dialect spelling, numerals and [audio tags] exactly as written
                "apply_text_normalization": "off"}
        # No language_code on purpose: with dialect voices it pulled delivery toward formal
        # Arabic in 2026 tests. Add it only to fix a wrong-language detection.
        try:
            return post(f"{API}/text-to-speech/{voice}?output_format=mp3_44100_128", key, body), model
        except RuntimeError as e:
            last = e
            if "HTTP 4" not in str(e) or "401" in str(e) or "quota" in str(e).lower():
                raise
            print(f"  {model} refused ({e}); trying next model", flush=True)
    raise RuntimeError(f"all TTS models failed: {last}")


def cmd_voices(args) -> int:
    key = env("ELEVENLABS_API_KEY")
    if not key:
        sys.exit("error: ELEVENLABS_API_KEY missing")
    q = {"page_size": args.limit}
    for k in ("language", "accent", "gender", "search", "age"):
        if getattr(args, k):
            q[k] = getattr(args, k)
    url = f"{API}/shared-voices?{urllib.parse.urlencode(q)}"
    r = urllib.request.Request(url, headers={"xi-api-key": key})
    data = json.loads(urllib.request.urlopen(r, timeout=30).read())
    voices = data.get("voices", [])
    if not voices:
        print("no voices matched - loosen the filters (accent labels vary: try without --accent)")
    for v in voices:
        print(f"{v.get('voice_id')}\t{v.get('gender', '?'):<7}\t{v.get('accent', ''):<12}\t"
              f"{v.get('language', '')}/{v.get('locale', '')}\t{v.get('name', '')[:40]}\t"
              f"{v.get('category', '')}\t{v.get('preview_url', '')}")
    print("\nListen to previews, then audition 2-3 voices on YOUR script before committing. "
          "Library voices may need adding to your account (Voice Library > Add) before use.")
    return 0


def main() -> int:
    utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd")
    v = sub.add_parser("voices", help="search the public Voice Library (free)")
    v.add_argument("--language", help="e.g. ar, en")
    v.add_argument("--accent", help="e.g. saudi, emirati, egyptian, british")
    v.add_argument("--gender", choices=("male", "female", "neutral"))
    v.add_argument("--age", help="young, middle_aged, old")
    v.add_argument("--search", help="free text, e.g. narrator")
    v.add_argument("--limit", type=int, default=20)
    ap.add_argument("--only", choices=("music", "vo"), help="generate only one kind")
    add_spend_args(ap)
    args = ap.parse_args()
    if args.cmd == "voices":
        return cmd_voices(args)

    sh = load_shots()
    cfg = sh.CONFIG
    audio = project_root() / "public" / "audio"
    audio.mkdir(parents=True, exist_ok=True)
    music = [] if args.only == "vo" else [(f, ms, p) for f, (ms, p) in sh.MUSIC.items()
                                           if not (audio / f).exists()]
    vo = [] if args.only == "music" else [(f, loc, t) for f, loc, t in sh.VO
                                         if not (audio / f).exists()]
    voices = cfg.get("vo_voice", {})
    missing = sorted({loc for _f, loc, _t in vo if is_placeholder(voices.get(loc))})
    if missing:
        print(f"[stop] no voice ID for locale(s) {missing}. Pick one with "
              "`gen_audio.py voices --language ar` and set CONFIG['vo_voice'].")
        if not args.dry_run and args.run:
            return 1

    chars = sum(len(t) for _f, _l, t in vo)
    music_min = sum(ms for _f, ms, _p in music) / 60000
    pr = cfg.get("pricing") or {}
    parts = []
    if music:
        parts.append(pr["music_usd_per_minute"] * music_min if pr.get("music_usd_per_minute") else None)
    if vo:
        parts.append(pr["tts_usd_per_1k_chars"] * chars / 1000 if pr.get("tts_usd_per_1k_chars") else None)
    est = None if any(p is None for p in parts) else sum(parts)
    for f, ms, _p in music:
        print(f"  - music {f}: {ms / 1000:.0f}s ({cfg.get('music_model', 'music_v2_5')})")
    for f, loc, t in vo:
        print(f"  - vo {f} [{loc}]: {len(t)} chars")
    if not music and not vo:
        print("nothing to generate - all files exist in public/audio/")
        return 0
    if not spend_gate("ElevenLabs audio", est,
                      f"{music_min:.1f} min music + {chars} TTS chars", args):
        return 0
    key = env("ELEVENLABS_API_KEY")
    if not key:
        sys.exit("error: ELEVENLABS_API_KEY missing (environment or .env)")

    for f, ms, prompt in music:
        body = {"prompt": prompt, "music_length_ms": int(ms),
                "model_id": cfg.get("music_model", "music_v2_5"),  # API default is the old music_v1
                "force_instrumental": True}
        (audio / f).write_bytes(post(f"{API}/music", key, body))
        ledger({"step": "music", "file": f, "seconds": ms / 1000})
        print(f"wrote {f}", flush=True)
    for f, loc, text in vo:
        data, model = tts(key, voices[loc], text, cfg)
        (audio / f).write_bytes(data)
        ledger({"step": "tts", "file": f, "chars": len(text), "model": model})
        print(f"wrote {f} ({model})", flush=True)
    print("audio done - listen to every VO line before assembling.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
