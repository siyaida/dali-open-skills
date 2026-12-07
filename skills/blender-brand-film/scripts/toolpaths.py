"""Find Blender, FFmpeg and ffprobe on Windows, macOS and Linux (stdlib only).

Order: the BLENDER / FFMPEG / FFPROBE environment variable, then PATH, then the usual install folders.
  python scripts/toolpaths.py     print what was found
"""
import glob, os, shutil, sys


def _first(paths):
    for p in paths:
        if p and os.path.isfile(p):
            return p
    return None


def _newest(pattern):
    hits = sorted(glob.glob(pattern))
    return hits[-1] if hits else None


def find_blender():
    env = os.environ.get("BLENDER")
    if env and os.path.isfile(env):
        return env
    on_path = shutil.which("blender")
    if on_path:
        return on_path
    if sys.platform.startswith("win"):
        roots = [os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("LOCALAPPDATA", "")]
        return _first([_newest(os.path.join(r, "Blender Foundation", "Blender *", "blender.exe")) for r in roots if r])
    if sys.platform == "darwin":
        return _first(["/Applications/Blender.app/Contents/MacOS/Blender",
                       os.path.expanduser("~/Applications/Blender.app/Contents/MacOS/Blender")])
    return _first(["/snap/bin/blender", "/opt/blender/blender", _newest("/opt/blender*/blender"),
                   "/var/lib/flatpak/exports/bin/org.blender.Blender"])


def find_ffmpeg(name="ffmpeg"):
    env = os.environ.get(name.upper())
    if env and os.path.isfile(env):
        return env
    return shutil.which(name)


def find_ffprobe():
    return find_ffmpeg("ffprobe")


def ffmpeg_major(path):
    """Major version of an FFmpeg binary, or 0 if it cannot be read (git builds print a date or hash)."""
    import re, subprocess
    try:
        out = subprocess.run([path, "-version"], capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.TimeoutExpired):
        return 0
    m = re.search(r"ffmpeg version n?(\d+)\.", out)
    return int(m.group(1)) if m else 0


def load_env(root):
    """Read KEY=VALUE lines from <project>/.env (keep it gitignored) without overriding the environment.
    Values are never printed."""
    path = os.path.join(root, ".env")
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip().removeprefix("export ").strip()
            os.environ.setdefault(k, v.strip().strip('"').strip("'"))


def need(path, what, hint):
    if not path:
        sys.exit("%s not found. %s" % (what, hint))
    return path


if __name__ == "__main__":
    if "-h" in sys.argv or "--help" in sys.argv:
        print(__doc__); sys.exit(0)
    for n, f in (("blender", find_blender), ("ffmpeg", find_ffmpeg), ("ffprobe", find_ffprobe)):
        print("%-8s %s" % (n, f() or "NOT FOUND"))
