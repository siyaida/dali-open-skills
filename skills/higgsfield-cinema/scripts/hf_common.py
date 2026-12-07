"""Shared helpers for the higgsfield-cinema scripts (stdlib only).

.env and key loading, a small JSON-over-HTTP client (a fresh connection per call, which is
what keeps long polls alive), the spend gate and ledger used by every paid step, ffmpeg
checks and aspect-ratio maths.
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path

VERSION = "2.0.0"
UA = f"higgsfield-cinema/{VERSION} (open-source skill) python-urllib/{sys.version_info[0]}.{sys.version_info[1]}"
PLACEHOLDER_PREFIX = "PASTE_"


# ---------------------------------------------------------------- console + env
def utf8_stdout() -> None:
    """Windows consoles default to a legacy code page that cannot print Arabic."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        except Exception:
            pass


def env(key: str, root: Path | None = None, default: str = "") -> str:
    """Environment variable first, then <root>/.env (root defaults to the cwd). Never printed."""
    if os.environ.get(key):
        return os.environ[key]
    envf = (root or Path.cwd()) / ".env"
    if envf.exists():
        for line in envf.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("export "):
                line = line[7:]
            if line.startswith(key + "="):
                return line.split("=", 1)[1].split(" #", 1)[0].strip().strip('"').strip("'")
    return default


def is_placeholder(v) -> bool:
    return v is None or (isinstance(v, str) and (not v.strip() or v.startswith(PLACEHOLDER_PREFIX)))


# ---------------------------------------------------------------- HTTP
class HttpError(RuntimeError):
    def __init__(self, status: int, body: str, headers: dict):
        super().__init__(f"HTTP {status}: {body[:400]}")
        self.status, self.body, self.headers = status, body, headers


def http(method: str, url: str, headers: dict | None = None, body=None, timeout: float = 60,
         raw: bool = False):
    """One request on a fresh connection. Returns parsed JSON (or bytes when raw=True).

    Raises HttpError on 4xx/5xx and urllib/OS errors on network failure.
    """
    data = None
    hdrs = {"User-Agent": UA, "Accept": "application/json", **(headers or {})}
    if body is not None and not isinstance(body, (bytes, bytearray)):
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    elif body is not None:
        data = bytes(body)
    req = urllib.request.Request(url, data=data, method=method, headers=hdrs)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            payload = r.read()
    except urllib.error.HTTPError as e:
        text = e.read().decode("utf-8", errors="replace") if e.fp else ""
        raise HttpError(e.code, text, dict(e.headers or {})) from None
    if raw:
        return payload
    if not payload:
        return {}
    try:
        return json.loads(payload.decode("utf-8"))
    except ValueError:
        return {"_text": payload.decode("utf-8", errors="replace")}


NET_ERRORS = (urllib.error.URLError, ConnectionError, TimeoutError, OSError)


def download(url: str, dest: Path, retries: int = 3, headers: dict | None = None) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    last: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
            with urllib.request.urlopen(req, timeout=300) as r, dest.open("wb") as fh:
                shutil.copyfileobj(r, fh, 1 << 16)
            return dest
        except NET_ERRORS as e:  # includes HTTPError
            last = e
            time.sleep(2.0 * (attempt + 1))
    raise RuntimeError(f"download failed after {retries} tries: {last}")


# ---------------------------------------------------------------- spend gate + ledger
def add_spend_args(ap) -> None:
    ap.add_argument("--dry-run", action="store_true", help="print the plan and exit (the default)")
    ap.add_argument("--run", action="store_true", help="actually call the paid API")
    ap.add_argument("--max-usd", type=float, default=None, help="spending cap for this run (USD)")
    ap.add_argument("--confirm-unknown-cost", action="store_true",
                    help="allow --run when no price is known for a step (agree a cap with the user first)")


def spend_gate(label: str, est_usd: float | None, units: str, args) -> bool:
    """Print the plan; return True only when spending was explicitly allowed.

    Default is a dry run. Spending needs --run plus --max-usd when the price is known, or
    --run --confirm-unknown-cost when it is not.
    """
    est = f"~USD {est_usd:.2f}" if est_usd is not None else "unknown"
    print(f"[plan] {label}: {units}; estimated cost {est}")
    if getattr(args, "dry_run", False) or not getattr(args, "run", False):
        print("[plan] dry run - nothing was sent. Add --run --max-usd N to spend.")
        return False
    cap = getattr(args, "max_usd", None)
    if est_usd is None:
        if not getattr(args, "confirm_unknown_cost", False):
            print("[stop] price unknown. Add prices (pricing_usd / --price-usd), use --estimate, "
                  "or pass --confirm-unknown-cost after agreeing a cap with the user.")
            return False
        return True
    if cap is None:
        print("[stop] --max-usd is required for paid runs (ask the user for a cap first).")
        return False
    if est_usd > cap:
        print(f"[stop] estimate USD {est_usd:.2f} is above the cap USD {cap:.2f}.")
        return False
    return True


def gate_exit(args) -> int:
    """Exit code after spend_gate refused: 0 for a plain dry run, 1 when --run was refused."""
    return 1 if getattr(args, "run", False) and not getattr(args, "dry_run", False) else 0


class Ledger:
    """Append-only JSONL of paid calls: estimates and outcomes, never secrets."""

    def __init__(self, path: Path):
        self.path = path

    def write(self, **event) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        event = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"), **event}
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(event, ensure_ascii=False) + "\n")

    def total_estimated(self) -> float:
        total = 0.0
        if self.path.exists():
            for line in self.path.read_text(encoding="utf-8").splitlines():
                try:
                    ev = json.loads(line)
                except ValueError:
                    continue
                if ev.get("event") == "submit" and isinstance(ev.get("est_usd"), (int, float)):
                    total += ev["est_usd"]
        return total


def stable_key(*parts) -> str:
    """Deterministic UUID-shaped key (used as Idempotency-Key)."""
    h = hashlib.sha256(json.dumps(parts, sort_keys=True, ensure_ascii=False).encode("utf-8")).digest()
    return str(uuid.UUID(bytes=h[:16], version=4))


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------- ffmpeg
def require_ffmpeg(need_libass: bool = False) -> str:
    exe = shutil.which("ffmpeg")
    if not exe:
        sys.exit("error: ffmpeg not found on PATH.\n"
                 "  Windows: winget install --id Gyan.FFmpeg -e\n"
                 "  macOS:   brew install ffmpeg-full   (plain 'ffmpeg' has no libass)\n"
                 "  Linux:   sudo apt install ffmpeg")
    if need_libass and not has_libass(exe):
        sys.exit("error: this ffmpeg has no libass ('subtitles' filter), so text cannot be "
                 "burned in. Install a full build (see references/08-assembly.md).")
    return exe


def has_libass(exe: str | None = None) -> bool:
    exe = exe or shutil.which("ffmpeg")
    if not exe:
        return False
    out = subprocess.run([exe, "-hide_banner", "-filters"], capture_output=True, text=True,
                         encoding="utf-8", errors="replace").stdout
    return " subtitles " in out


def probe_duration(path: Path) -> float:
    exe = shutil.which("ffprobe")
    if not exe:
        sys.exit("error: ffprobe not found on PATH (it ships with ffmpeg).")
    r = subprocess.run([exe, "-v", "error", "-show_entries", "format=duration", "-of",
                        "default=nw=1:nk=1", str(path)], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        sys.exit(f"error: could not read the duration of {path}")


def run_ffmpeg(cmd: list[str], cwd: Path | None = None) -> None:
    r = subprocess.run(cmd, cwd=str(cwd) if cwd else None, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if r.returncode != 0:
        tail = "\n".join(r.stderr.strip().splitlines()[-12:])
        sys.exit(f"error: ffmpeg failed ({r.returncode}):\n{tail}")


# ---------------------------------------------------------------- aspect maths
def dims_for_aspect(aspect: str, short_side: int = 1080) -> tuple[int, int]:
    """'9:16' -> (1080, 1920); '16:9' -> (1920, 1080); '1:1' -> (1080, 1080); '4:5' -> (1080, 1350)."""
    aw, ah = (int(x) for x in aspect.split(":"))
    if aw <= ah:
        w, h = short_side, round(short_side * ah / aw)
    else:
        w, h = round(short_side * aw / ah), short_side
    return w - w % 2, h - h % 2


def aspect_tag(aspect: str) -> str:
    return aspect.replace(":", "x")


def default_font_family() -> str:
    """A family libass can usually find per OS; Arabic falls back through the OS font system."""
    return {"Windows": "Segoe UI", "Darwin": "Arial"}.get(platform.system(), "DejaVu Sans")
