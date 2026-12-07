"""Render the laptop screen (ui/screen.html) to one PNG per film frame with Playwright.

The page has no clocks: every frame is a pure function of the frame number and the shared timeline
in film.py, so the screen text always matches the 3D key presses and the key-click audio. Frames
whose state is identical to the previous one are copied instead of re-screenshotted.

  python scripts/02_render_ui.py                  all frames -> ui/frames/screen_0000.png ...
  python scripts/02_render_ui.py --only 160,250,380   spot-check a few frames
Needs: pip install playwright && playwright install chromium; assets/logo_traced.svg (01_trace_logo.py).
"""
import argparse, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "ui", "frames")


def static(f):
    """True when frame f looks exactly like f-1."""
    return 0 < f < film.SCREEN_WAKE or f > film.LOGO_SETTLED + 4


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", help="comma-separated frames to render (spot check)")
    a = ap.parse_args()
    if not os.path.exists(os.path.join(ROOT, "assets", "logo_traced.svg")):
        sys.exit("assets/logo_traced.svg is missing: run scripts/01_trace_logo.py first")
    from playwright.sync_api import sync_playwright
    os.makedirs(OUT, exist_ok=True)
    consts = {k: getattr(film, k) for k in ("SCREEN_WAKE", "TYPE_START", "TYPE_END", "LOGO_ON_SCREEN", "LOGO_SETTLED")}
    consts["TYPING"] = film.TYPING
    frames = [int(x) for x in a.only.split(",")] if a.only else range(film.CG_END)
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(viewport={"width": 1920, "height": 1200}, device_scale_factor=1)
        page.goto("file:///" + os.path.join(ROOT, "ui", "screen.html").replace("\\", "/"))
        page.evaluate("f => window.init(f)", consts)
        page.evaluate("document.fonts.ready")
        page.wait_for_function("Array.from(document.images).every(i => i.complete)")
        prev = None
        for f in frames:
            path = os.path.join(OUT, "screen_%04d.png" % f)
            if prev and static(f) and not a.only:
                shutil.copyfile(prev, path)
            else:
                page.evaluate("f => window.setFrame(f)", f)
                page.screenshot(path=path)
            prev = path
        b.close()
    print("wrote", len(frames), "frames to", OUT)


if __name__ == "__main__":
    main()
