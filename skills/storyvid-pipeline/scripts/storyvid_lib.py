"""Shared helpers for the StoryVid pipeline.

Config loading (shots.py), .env reading, cross-platform fonts, the ASS caption builder,
ffmpeg checks and the spend gate used by every paid step. pilot.py and assemble.py both
build captions here, so the free pilot and the final film share one EDL.
"""
from __future__ import annotations

import importlib.util
import json
import os
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

PLACEHOLDER_PREFIX = "PASTE_"


# ---------------------------------------------------------------- project + config
def project_root() -> Path:
    """The project folder: $STORYVID_ROOT, else the folder that holds shots.py."""
    if os.environ.get("STORYVID_ROOT"):
        return Path(os.environ["STORYVID_ROOT"]).resolve()
    cwd = Path.cwd()
    if (cwd / "shots.py").exists():
        return cwd
    here = Path(__file__).resolve().parent.parent  # assets-gen/.. when copied into a project
    if (here / "shots.py").exists():
        return here
    return cwd


def load_shots():
    """Import the project's shots.py (the single source of truth)."""
    path = project_root() / "shots.py"
    if not path.exists():
        sys.exit(f"error: no shots.py in {project_root()} - run scaffold.py first, "
                 "or cd into the project, or set STORYVID_ROOT.")
    spec = importlib.util.spec_from_file_location("shots", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod


def env(key: str, default: str = "") -> str:
    """Environment variable first, then the project's .env file. Never printed."""
    if os.environ.get(key):
        return os.environ[key]
    envf = project_root() / ".env"
    if envf.exists():
        for line in envf.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("export "):
                line = line[7:]
            if line.startswith(key + "="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return default


def utf8_stdout() -> None:
    """Windows consoles default to a legacy code page that cannot print Arabic."""
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except Exception:
        pass


# ---------------------------------------------------------------- ffmpeg
def require_ffmpeg(need_libass: bool = False) -> str:
    exe = shutil.which("ffmpeg")
    if not exe:
        sys.exit("error: ffmpeg not found on PATH. Install it (see references/ffmpeg-assembly.md):\n"
                 "  Windows: winget install --id Gyan.FFmpeg -e\n"
                 "  macOS:   brew install ffmpeg-full   (the plain 'ffmpeg' formula has no libass)\n"
                 "  Linux:   sudo apt install ffmpeg")
    if need_libass:
        out = subprocess.run([exe, "-hide_banner", "-filters"], capture_output=True,
                             text=True, encoding="utf-8", errors="replace").stdout
        if " subtitles " not in out and " ass " not in out:
            sys.exit("error: this ffmpeg has no libass (no 'subtitles' filter), so captions "
                     "cannot be burned in. Install a full build (Windows: Gyan.FFmpeg, "
                     "macOS: brew install ffmpeg-full, Linux: distro ffmpeg).")
    return exe


# ---------------------------------------------------------------- fonts (Pillow cards)
def _font_dirs() -> list[Path]:
    home = Path.home()
    dirs = [project_root() / "public" / "fonts"]
    system = platform.system()
    if system == "Windows":
        local = Path(os.environ.get("LOCALAPPDATA", str(home / "AppData" / "Local")))
        dirs += [Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts",
                 local / "Microsoft" / "Windows" / "Fonts"]
    elif system == "Darwin":
        dirs += [Path("/System/Library/Fonts"), Path("/System/Library/Fonts/Supplemental"),
                 Path("/Library/Fonts"), home / "Library/Fonts"]
    else:
        dirs += [Path("/usr/share/fonts"), Path("/usr/local/share/fonts"),
                 home / ".local/share/fonts", home / ".fonts"]
    return [d for d in dirs if d.exists()]


_FONT_CANDIDATES = {
    True: ["Inter-Bold.ttf", "segoeuib.ttf", "arialbd.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf",
           "NotoSans-Bold.ttf", "LiberationSans-Bold.ttf", "Helvetica.ttc"],
    False: ["Inter-Regular.ttf", "segoeui.ttf", "arial.ttf", "Arial.ttf", "DejaVuSans.ttf",
            "NotoSans-Regular.ttf", "LiberationSans-Regular.ttf", "Helvetica.ttc"],
}


def pil_font(size: int, bold: bool = True, font_file: str | None = None):
    """Find a usable TrueType font on any OS; fall back to Pillow's default."""
    from PIL import ImageFont
    if font_file:
        try:
            return ImageFont.truetype(font_file, size)
        except Exception:
            pass
    for d in _font_dirs():
        for name in _FONT_CANDIDATES[bold]:
            for p in [d / name, *d.rglob(name)] if d.name in ("fonts", "share") else [d / name]:
                if p.exists():
                    try:
                        return ImageFont.truetype(str(p), size)
                    except Exception:
                        continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def default_caption_font() -> str:
    """A family libass can find on each OS. Arabic glyphs fall back via the OS font system."""
    return {"Windows": "Segoe UI", "Darwin": "Arial"}.get(platform.system(), "DejaVu Sans")


# ---------------------------------------------------------------- ASS captions
def hex_to_ass(h: str) -> str:
    """#RRGGBB -> ASS &H00BBGGRR."""
    h = h.lstrip("#")
    r, g, b = h[0:2], h[2:4], h[4:6]
    return f"&H00{b}{g}{r}".upper()


def ts(t: float) -> str:
    h = int(t // 3600)
    m = int(t % 3600 // 60)
    s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def ass_header(W: int, H: int, accent_hex: str, font: str) -> str:
    accent = hex_to_ass(accent_hex)
    k = H / 1920  # scale sizes for 16:9 or square projects
    f = lambda n: max(10, int(n * k))  # noqa: E731
    # Spacing (the 14th style field) MUST be 0 in every style, or Arabic letters detach.
    return f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,{font},{f(64)},&H00FFFFFF,&H00FFFFFF,&H96000000,&H64000000,-1,0,0,0,100,100,0,0,1,3,2,2,60,60,{f(300)},1
Style: Punch,{font},{f(120)},&H00FFFFFF,&H00FFFFFF,&HC8000000,&H96000000,-1,0,0,0,100,100,0,0,1,5,3,5,40,40,0,1
Style: CardTitle,{font},{f(72)},&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,8,60,60,{int(H * 0.55)},1
Style: CardSub,{font},{f(46)},{accent},&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,8,60,60,{int(H * 0.55) + f(110)},1
Style: CardUrl,{font},{f(50)},{accent},&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,8,60,60,{int(H * 0.55) + f(200)},1
Style: PilotTag,{font},{f(40)},&H0080FFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,2,0,8,40,40,{f(60)},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def build_ass(story: dict, loc: str, path: Path, W: int, H: int, accent_hex: str,
              font: str, pilot: bool = False) -> Path:
    lines = [ass_header(W, H, accent_hex, font)]
    for style, t0, t1, text in story["captions"].get(loc, []):
        lines.append(f"Dialogue: 0,{ts(t0)},{ts(t1)},{style},,0,0,0,,{{\\fad(160,160)}}{text}")
    if pilot:
        total = sum(d for (_, _, d) in story["segments"])
        lines.append(f"Dialogue: 0,{ts(0)},{ts(total)},PilotTag,,0,0,0,,PILOT - {loc.upper()}")
    path.parent.mkdir(parents=True, exist_ok=True)
    # UTF-8 with BOM; do NOT pre-reverse Arabic - libass + fribidi handle RTL.
    path.write_text("\n".join(lines) + "\n", encoding="utf-8-sig")
    return path


def subtitles_filter(ass_name: str, fonts_dir: Path | None) -> str:
    """Filter string for an .ass file that sits in ffmpeg's working directory.

    Running ffmpeg with cwd = the .ass folder avoids Windows drive-colon escaping entirely.
    """
    f = f"subtitles={ass_name}"
    if fonts_dir and fonts_dir.exists() and any(fonts_dir.iterdir()):
        f += f":fontsdir={fonts_dir.resolve().as_posix().replace(':', chr(92) + ':')}"
    return f


# ---------------------------------------------------------------- spend gate
def is_placeholder(v) -> bool:
    return v is None or (isinstance(v, str) and (not v.strip() or v.startswith(PLACEHOLDER_PREFIX)))


def spend_gate(label: str, est_usd: float | None, units: str, args) -> bool:
    """Print the plan; return True only when the user explicitly allowed spending.

    Default is a dry run. Spending needs --run plus a cap (--max-usd) when the price is known,
    or --run --confirm-unknown-cost when no price is configured.
    """
    est = f"~USD {est_usd:.2f}" if est_usd is not None else "unknown (set CONFIG['pricing'])"
    print(f"[plan] {label}: {units}; estimated cost {est}")
    if getattr(args, "dry_run", False) or not getattr(args, "run", False):
        print("[plan] dry run - nothing was sent. Re-run with --run --max-usd N to spend.")
        return False
    cap = getattr(args, "max_usd", None)
    if est_usd is None:
        if not getattr(args, "confirm_unknown_cost", False):
            print("[stop] price unknown. Fill CONFIG['pricing'] from your provider's price page, "
                  "or pass --confirm-unknown-cost after agreeing a cap with the user.")
            return False
        return True
    if cap is None:
        print("[stop] --max-usd is required for paid runs (ask the user for a cap first).")
        return False
    if est_usd > cap:
        print(f"[stop] estimate USD {est_usd:.2f} is above the cap USD {cap:.2f}. "
              "Cut shots, shorten durations, or raise the cap with the user's approval.")
        return False
    return True


def ledger(event: dict) -> None:
    """Append one line per paid call to out/spend-ledger.jsonl (estimates, never secrets)."""
    p = project_root() / "out" / "spend-ledger.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    event = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"), **event}
    with p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(event, ensure_ascii=False) + "\n")


def add_spend_args(ap) -> None:
    ap.add_argument("--dry-run", action="store_true", help="print the plan and exit (default)")
    ap.add_argument("--run", action="store_true", help="actually call the paid API")
    ap.add_argument("--max-usd", type=float, default=None, help="spending cap for this run")
    ap.add_argument("--confirm-unknown-cost", action="store_true",
                    help="allow --run when CONFIG['pricing'] has no price for this step")
