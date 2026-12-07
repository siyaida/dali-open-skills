"""Check this machine before a film: tools, Python packages, keys (presence only), disk.

  python scripts/preflight.py           local pipeline (look-dev, preview, audio mix, assembly)
  python scripts/preflight.py --farm    also the render-farm tools (runpodctl, ssh, scp)
Never prints a key, only whether it is set. Exits 1 if something required is missing.
"""
import argparse, importlib.util, os, re, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from toolpaths import find_blender, find_ffmpeg, find_ffprobe, load_env

ROOT = os.path.dirname(HERE)


def version(cmd, pattern):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    m = re.search(pattern, r.stdout + r.stderr)
    return m.group(1) if m else "unknown"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--farm", action="store_true", help="also check runpodctl, ssh and scp")
    a = ap.parse_args()
    load_env(ROOT)
    bad = []

    def row(name, ok, note, required=True):
        print("%-4s %-22s %s" % ("ok" if ok else ("MISS" if required else "warn"), name, note))
        if required and not ok:
            bad.append(name)

    row("python >= 3.10", sys.version_info >= (3, 10), sys.version.split()[0])
    b = find_blender()
    bv = version([b, "--version"], r"Blender (\d+\.\d+(?:\.\d+)?)") if b else None
    row("blender", bool(b), "%s (%s)  tested on 5.3; 4.2 LTS or newer should work" % (bv, b) if b else
        "not found: install from blender.org or set BLENDER=/path/to/blender")
    f = find_ffmpeg()
    fv = version([f, "-version"], r"ffmpeg version n?(\d+(?:\.\d+)*)") if f else None
    major = int(fv.split(".")[0]) if fv and fv[0].isdigit() else None
    row("ffmpeg", bool(f), ("%s (%s)%s" % (fv, f, "  6.x works; 7 or newer recommended" if major and major < 7 else "")) if f else "not found")
    row("ffprobe", bool(find_ffprobe()), find_ffprobe() or "not found (ships with FFmpeg)")
    for mod, pip, req, why in (("playwright", "playwright", True, "screens, pages, end card (then: playwright install chromium)"),
                               ("PIL", "Pillow", True, "contact sheets and motion strips"),
                               ("cv2", "opencv-python", False, "only for tracing a PNG logo"),
                               ("numpy", "numpy", False, "only for tracing a PNG logo")):
        row(pip, importlib.util.find_spec(mod) is not None, why if importlib.util.find_spec(mod) else "pip install %s  (%s)" % (pip, why), req)
    row("ELEVENLABS_API_KEY", bool(os.environ.get("ELEVENLABS_API_KEY")), "set" if os.environ.get("ELEVENLABS_API_KEY") else
        "not set (needed only for 05_audio_generate.py)", False)
    free = shutil.disk_usage(ROOT).free / 1e9
    row("free disk", free > 20, "%.0f GB at %s (a 4K film needs about 10-20 GB locally)" % (free, ROOT), False)
    if a.farm:
        rp = shutil.which("runpodctl") or shutil.which(os.path.expanduser("~/.local/bin/runpodctl"))
        rv = version([rp, "version"], r"(\d+\.\d+\.\d+)") if rp else None
        row("runpodctl 3.x", bool(rp) and (rv or "").startswith("3"), ("%s (%s)" % (rv, rp)) if rp else
            "not found: github.com/runpod/runpodctl/releases")
        row("RUNPOD_API_KEY", bool(os.environ.get("RUNPOD_API_KEY")), "set" if os.environ.get("RUNPOD_API_KEY") else
            "not set (or configure runpodctl with its own login)", False)
        for t in ("ssh", "scp"):
            row(t, bool(shutil.which(t)), shutil.which(t) or "not found (OpenSSH client)")
        key = os.environ.get("RUNPOD_SSH_KEY", os.path.expanduser("~/.ssh/id_ed25519"))
        row("ssh key", os.path.exists(key), key if os.path.exists(key) else
            "%s missing: ssh-keygen -t ed25519, then runpodctl ssh add-key --key-file %s.pub" % (key, key))
    print("\n%s" % ("READY" if not bad else "missing: " + ", ".join(bad)))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
