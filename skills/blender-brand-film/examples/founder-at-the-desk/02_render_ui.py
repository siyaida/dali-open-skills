"""Render the sketch-pad page (a dot-grid sheet with Sami's pencil drawing) to one PNG per frame,
plus one still for the laptop screen (the logo on an artboard).

Deterministic: the page is a pure function of film.progress(frame), the same numbers that place the
3D pencil tip. Frames where nothing changes are copied, not re-rendered.

  python scripts/02_render_ui.py                 ui/page/page_0000.png ... and ui/screen_still.png
  python scripts/02_render_ui.py --only 200,300  spot-check a few frames
Needs: pip install playwright && playwright install chromium; assets/logo_traced.svg (01_trace_logo.py).
"""
import argparse, json, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "ui", "page")
W = 2048
H = round(W * film.PAD_D / film.PAD_W)
x0, y0 = film.PAD_C[0] - film.PAD_W / 2, film.PAD_C[1] - film.PAD_D / 2
px = lambda p: [(p[0] - x0) / film.PAD_W * W, (1 - (p[1] - y0) / film.PAD_D) * H]     # world metres -> page pixels

HTML = """<!doctype html><html><head><meta charset="utf-8"><style>
html, body { margin: 0; background: #F3EEE2; } canvas { display: block; }</style></head><body>
<canvas id="c" width="@W@" height="@H@"></canvas><script>
const S = @S@, W = @W@, H = @H@, DOT = @DOT@;
const c = document.getElementById('c'), g = c.getContext('2d');
// seeded jitter so the hand-drawn wobble is identical on every run
let seed = 7; const rnd = () => { seed = (seed * 1664525 + 1013904223) % 4294967296; return seed / 4294967296 - 0.5; };
const dense = S.map(pts => { const out = []; for (let i = 0; i + 1 < pts.length; i++) { const [a, b] = [pts[i], pts[i + 1]];
  const n = Math.max(2, Math.round(Math.hypot(b[0] - a[0], b[1] - a[1]) / 6));
  for (let k = 0; k < n; k++) { const t = k / n; out.push([a[0] + (b[0] - a[0]) * t + rnd() * 1.6, a[1] + (b[1] - a[1]) * t + rnd() * 1.6]); } }
  out.push(pts[pts.length - 1]); return out; });
window.draw = prog => {
  g.fillStyle = '#F3EEE2'; g.fillRect(0, 0, W, H);
  g.fillStyle = 'rgba(120,128,150,0.42)';
  for (let y = DOT / 2; y < H; y += DOT) for (let x = DOT / 2; x < W; x += DOT) { g.beginPath(); g.arc(x, y, 1.7, 0, 6.2832); g.fill(); }
  g.lineCap = 'round'; g.lineJoin = 'round';
  dense.forEach((pts, i) => { const n = Math.floor(prog[i] * (pts.length - 1)); if (n < 1) return;
    for (const [w, a] of [[9, 0.20], [5.5, 0.78]]) { g.strokeStyle = `rgba(52,54,62,${a})`; g.lineWidth = w; g.beginPath(); g.moveTo(pts[0][0], pts[0][1]);
      for (let k = 1; k <= n; k++) g.lineTo(pts[k][0], pts[k][1]); g.stroke(); } });
};
</script></body></html>"""

SCREEN = """<!doctype html><html><head><meta charset="utf-8"><style>
html, body { margin: 0; width: 1920px; height: 1200px; overflow: hidden; background: @INK@; }
#board { position: absolute; left: 310px; top: 230px; width: 1300px; height: 800px; background: @PAPER@; border-radius: 14px; }
#logo { position: absolute; left: 130px; top: 205px; width: 1040px; }
</style></head><body><div id="board"><img id="logo" src="../assets/logo_traced.svg"></div></body></html>"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", help="comma-separated frames to render (spot check)")
    a = ap.parse_args()
    if not os.path.exists(os.path.join(ROOT, "assets", "logo_traced.svg")):
        sys.exit("assets/logo_traced.svg is missing: run scripts/01_trace_logo.py first")
    from playwright.sync_api import sync_playwright
    os.makedirs(OUT, exist_ok=True)
    strokes = [[px(p) for p in pts] for _, _, pts in film.STROKES]
    html = HTML.replace("@W@", str(W)).replace("@H@", str(H)).replace("@S@", json.dumps(strokes)).replace("@DOT@", str(W / film.PAD_W * 0.01))
    page_path = os.path.join(ROOT, "ui", "page.html")
    with open(page_path, "w", encoding="utf-8") as f:
        f.write(html)
    screen_path = os.path.join(ROOT, "ui", "screen_still.html")
    with open(screen_path, "w", encoding="utf-8") as f:
        f.write(SCREEN.replace("@INK@", film.BRAND["ink"]).replace("@PAPER@", film.BRAND["paper"]))
    frames = [int(x) for x in a.only.split(",")] if a.only else range(film.CG_END)
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        page.goto("file:///" + page_path.replace("\\", "/"))
        prev, last = None, None
        for f in frames:
            path = os.path.join(OUT, "page_%04d.png" % f)
            pr = film.progress(f)
            if prev and pr == last and not a.only:
                shutil.copyfile(prev, path)
            else:
                page.evaluate("p => window.draw(p)", pr)
                page.locator("#c").screenshot(path=path)
            prev, last = path, pr
        page = b.new_page(viewport={"width": 1920, "height": 1200}, device_scale_factor=1)
        page.goto("file:///" + screen_path.replace("\\", "/"))
        page.wait_for_function("Array.from(document.images).every(i => i.complete)")
        page.screenshot(path=os.path.join(ROOT, "ui", "screen_still.png"))
        b.close()
    print("wrote", len(frames), "page frames", W, "x", H, "and ui/screen_still.png")


if __name__ == "__main__":
    main()
