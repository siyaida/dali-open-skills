#!/usr/bin/env python3
"""ElevenLabs voice-over, auditions, music beds and sound effects for a film.

Commands
  voices    search the public Voice Library (free, needs a key)
  models    list the models your key can use (free)
  synth     one voice-over file           (paid: dry run unless --run)
  audition  one script x several voices x registers, to pick by ear (paid)
  music     an instrumental bed, music_v2_5 (paid)
  sfx       a sound effect (paid)

Defaults follow references/05-voice-and-dialect.md: model eleven_v4 with fallback to
eleven_v3 and eleven_multilingual_v2, apply_text_normalization "off", and NO language_code
(sending one pulled Gulf-dialect voices toward formal Arabic in 2026 runs). The key comes
from ELEVENLABS_API_KEY (environment or ./.env) and is never printed.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hf_common import (HttpError, Ledger, add_spend_args, env, gate_exit, http, is_placeholder,
                       spend_gate, utf8_stdout)  # noqa: E402

API = "https://api.elevenlabs.io/v1"
MODELS = ["eleven_v4", "eleven_v3", "eleven_multilingual_v2"]
# Starting points by register (observed 2026-04 on v3; audition before a batch).
REGISTERS = {
    "brand":       {"stability": 0.30, "similarity_boost": 0.85, "style": 0.80, "speed": 0.92},
    "urgent":      {"stability": 0.38, "similarity_boost": 0.85, "style": 0.70, "speed": 1.02},
    "documentary": {"stability": 0.50, "similarity_boost": 0.85, "style": 0.60, "speed": 0.97},
    "playful":     {"stability": 0.25, "similarity_boost": 0.80, "style": 0.80, "speed": 1.05},
    "neutral":     {"stability": 0.50, "similarity_boost": 0.80, "style": 0.30, "speed": 1.00},
}


def key() -> dict:
    k = env("ELEVENLABS_API_KEY")
    if is_placeholder(k):
        sys.exit("error: ELEVENLABS_API_KEY is not set (environment or ./.env). Never paste it in chat.")
    return {"xi-api-key": k}


def read_text(a) -> str:
    if getattr(a, "text_file", None):
        return Path(a.text_file).read_text(encoding="utf-8").strip()
    if getattr(a, "text", None):
        return a.text.strip()
    sys.exit("error: give --text or --text-file")


def est_cost(chars: int, a) -> float | None:
    return chars / 1000 * a.usd_per_1k_chars if a.usd_per_1k_chars is not None else None


def tts_request(voice: str, text: str, model: str, settings: dict, lang: str | None, fmt: str) -> bytes:
    body = {"text": text, "model_id": model, "voice_settings": {**settings, "use_speaker_boost": True},
            "apply_text_normalization": "off"}
    if lang:
        body["language_code"] = lang
    url = f"{API}/text-to-speech/{voice}?output_format={fmt}"
    return http("POST", url, {**key(), "Accept": "audio/mpeg"}, body, timeout=180, raw=True)


def synth_with_fallback(voice: str, text: str, model: str, settings: dict, lang: str | None,
                        fmt: str) -> tuple[bytes, str]:
    chain = [model] + [m for m in MODELS if m != model]
    last = None
    for m in chain:
        try:
            return tts_request(voice, text, m, settings, lang, fmt), m
        except HttpError as e:
            last = e
            msg = e.body.lower()
            if e.status in (400, 404, 422) and ("model" in msg or "not supported" in msg or "invalid" in msg):
                print(f"  [fallback] {m} refused ({e.status}); trying the next model")
                continue
            raise
    raise RuntimeError(f"every model refused the request: {last}")


def to_wav(mp3: Path) -> Path:
    exe = shutil.which("ffmpeg")
    if not exe:
        print("  [warn] ffmpeg not found - kept the MP3 only")
        return mp3
    wav = mp3.with_suffix(".wav")
    subprocess.run([exe, "-y", "-loglevel", "error", "-i", str(mp3), "-ac", "1", "-ar", "48000",
                    "-sample_fmt", "s16", str(wav)], check=True)
    return wav


def settings_from(a) -> dict:
    s = dict(REGISTERS[a.register])
    for k in ("stability", "similarity_boost", "style", "speed"):
        if getattr(a, k, None) is not None:
            s[k] = getattr(a, k)
    if not 0.7 <= s["speed"] <= 1.2:
        sys.exit("error: speed must be between 0.7 and 1.2")
    return s


def main(argv=None) -> int:
    utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    v = sub.add_parser("voices", help="search the public Voice Library")
    v.add_argument("--language", help="e.g. ar, en")
    v.add_argument("--accent", help="e.g. saudi, emirati, egyptian, british")
    v.add_argument("--gender", choices=("male", "female", "neutral"))
    v.add_argument("--age", choices=("young", "middle_aged", "old"))
    v.add_argument("--search", help="free text, e.g. 'narrator calm'")
    v.add_argument("--page-size", type=int, default=20)
    sub.add_parser("models", help="list models your key can use")

    def voice_flags(p):
        p.add_argument("--text")
        p.add_argument("--text-file")
        p.add_argument("--model", default=MODELS[0], choices=MODELS)
        p.add_argument("--register", default="brand", choices=sorted(REGISTERS))
        for k in ("stability", "similarity_boost", "style", "speed"):
            p.add_argument(f"--{k.replace('_', '-')}", dest=k, type=float, default=None)
        p.add_argument("--lang", default=None, help="force language_code (only if the language is mis-detected)")
        p.add_argument("--format", default="mp3_44100_128", help="output_format (192 kbps needs a higher plan)")
        p.add_argument("--usd-per-1k-chars", type=float, default=None,
                       help="your plan's price per 1000 characters, for the estimate")
        add_spend_args(p)

    s = sub.add_parser("synth", help="one voice-over file")
    s.add_argument("--voice", required=True, help="voice id from your account or the Voice Library")
    s.add_argument("--out", required=True, help="output .mp3")
    s.add_argument("--wav", action="store_true", help="also write a 48 kHz mono WAV")
    voice_flags(s)

    au = sub.add_parser("audition", help="same script, several voices and registers")
    au.add_argument("--voices", required=True, help="comma-separated voice ids")
    au.add_argument("--registers", default="brand,documentary")
    au.add_argument("--out-dir", default="auditions")
    voice_flags(au)

    m = sub.add_parser("music", help="instrumental music bed")
    m.add_argument("--prompt", required=True)
    m.add_argument("--seconds", type=float, default=30.0)
    m.add_argument("--out", required=True)
    m.add_argument("--model", default="music_v2_5")
    m.add_argument("--price-usd", type=float, default=None, help="your price per track, for the estimate")
    add_spend_args(m)

    fx = sub.add_parser("sfx", help="sound effect")
    fx.add_argument("--text", required=True)
    fx.add_argument("--seconds", type=float, default=2.0)
    fx.add_argument("--loop", action="store_true")
    fx.add_argument("--out", required=True)
    fx.add_argument("--price-usd", type=float, default=None)
    add_spend_args(fx)

    a = ap.parse_args(argv)
    ledger = Ledger(Path.cwd() / "out" / "spend-ledger.jsonl")

    if a.cmd == "voices":
        q = {k: val for k, val in {"language": a.language, "accent": a.accent, "gender": a.gender, "age": a.age,
                                   "search": a.search, "page_size": a.page_size}.items() if val}
        data = http("GET", f"{API}/shared-voices?{urllib.parse.urlencode(q)}", key())
        for vo in data.get("voices", []):
            print(f"{vo.get('voice_id', '?'):<22} {vo.get('name', '')[:34]:<34} {vo.get('gender', ''):<7} "
                  f"{vo.get('age', ''):<11} {vo.get('accent', ''):<12} {vo.get('language', ''):<4} "
                  f"{vo.get('use_case', '')}")
        print("\nAdd a library voice to your account before using it; audition 2-3 before a batch.")
        return 0
    if a.cmd == "models":
        for mo in http("GET", f"{API}/models", key()):
            print(f"{mo.get('model_id', ''):<28} tts={mo.get('can_do_text_to_speech')} {mo.get('name', '')}")
        return 0

    if a.cmd == "synth":
        if is_placeholder(a.voice):
            sys.exit("error: --voice is a placeholder. Pick one with `tts.py voices ...` (criteria in "
                     "references/05-voice-and-dialect.md).")
        text = read_text(a)
        st = settings_from(a)
        if not spend_gate(f"TTS {a.model} -> {a.out}", est_cost(len(text), a), f"{len(text)} characters", a):
            print(f"[plan] settings {json.dumps(st)}; language_code {'=' + a.lang if a.lang else 'not sent'}")
            return gate_exit(a)
        audio, used = synth_with_fallback(a.voice, text, a.model, st, a.lang, a.format)
        out = Path(a.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(audio)
        ledger.write(event="tts", model=used, chars=len(text), est_usd=est_cost(len(text), a), out=out.name)
        print(out if not a.wav else f"{out}\n{to_wav(out)}")
        return 0

    if a.cmd == "audition":
        text = read_text(a)
        voices = [x.strip() for x in a.voices.split(",") if x.strip()]
        if any(is_placeholder(x) for x in voices):
            sys.exit("error: a voice id is a placeholder")
        regs = [r for r in a.registers.split(",") if r]
        for r in regs:
            if r not in REGISTERS:
                sys.exit(f"error: unknown register {r} ({', '.join(REGISTERS)})")
        n = len(voices) * len(regs)
        if not spend_gate("TTS audition", est_cost(len(text) * n, a), f"{n} takes x {len(text)} characters", a):
            return gate_exit(a)
        outdir = Path(a.out_dir)
        outdir.mkdir(parents=True, exist_ok=True)
        lines = ["# Auditions", "", f"Script: {text}", ""]
        for vid in voices:
            for r in regs:
                a.register = r
                audio, used = synth_with_fallback(vid, text, a.model, settings_from(a), a.lang, a.format)
                f = outdir / f"{vid[:10]}-{r}.mp3"
                f.write_bytes(audio)
                lines.append(f"- {f.name}: voice {vid}, register {r}, model {used}")
                ledger.write(event="tts-audition", model=used, chars=len(text), out=f.name)
                print(f"  {f}")
        (outdir / "AUDITIONS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
        return 0

    if a.cmd == "music":
        ms = int(a.seconds * 1000)
        if not 3000 <= ms <= 600000:
            sys.exit("error: music length must be 3-600 seconds")
        if not spend_gate(f"Music {a.model} -> {a.out}", a.price_usd, f"{a.seconds:.0f} s instrumental", a):
            return gate_exit(a)
        body = {"prompt": a.prompt, "music_length_ms": ms, "model_id": a.model, "force_instrumental": True}
        audio = http("POST", f"{API}/music", key(), body, timeout=600, raw=True)
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_bytes(audio)
        ledger.write(event="music", model=a.model, seconds=a.seconds, est_usd=a.price_usd, out=Path(a.out).name)
        print(a.out)
        return 0

    if a.cmd == "sfx":
        if not 0.5 <= a.seconds <= 30:
            sys.exit("error: sound effects are 0.5-30 seconds")
        if not spend_gate(f"SFX -> {a.out}", a.price_usd, f"{a.seconds:.1f} s", a):
            return gate_exit(a)
        body = {"text": a.text, "duration_seconds": a.seconds, "model_id": "eleven_text_to_sound_v3", "loop": a.loop}
        audio = http("POST", f"{API}/sound-generation", key(), body, timeout=180, raw=True)
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_bytes(audio)
        ledger.write(event="sfx", seconds=a.seconds, est_usd=a.price_usd, out=Path(a.out).name)
        print(a.out)
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
