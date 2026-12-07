"""Render the 2D end card as a PNG sequence with Playwright (renders/endcard_4k/e0000.png ...).

The flat logo (assets/logo_traced.svg, exactly the traced pieces) starts where the 3D logo sits in
the last 3D frame (assets/endcard_match.json, written by 03_build_scene.py) and settles to the centre
while the film dissolves; then an accent rule and the tagline from film.BRAND arrive.
The logo box is animated with left/top/width/height, not a CSS scale, so the SVG is re-rasterised
crisply on every frame instead of being a scaled bitmap.

  python scripts/06_endcard.py                 4K (3840x2160)
  python scripts/06_endcard.py --scale 0.5     960x540 preview for the animatic (renders/endcard_preview)
  python scripts/06_endcard.py --only 0,40,90  a few frames to check the layout
Needs: pip install playwright && playwright install chromium.
"""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = lambda *p: os.path.join(ROOT, *p)
DISSOLVE = 12                                   # card frames that overlap the 3D tail (08_assemble.py uses the same)
BRAND = dict(tagline="", ink="#11141B", paper="#F6F4EF", accent="#5B8CFF", font_regular="", font_bold="")
BRAND.update(getattr(film, "BRAND", {}))

HTML = """<!doctype html><html><head><meta charset="utf-8"><style>
@@FONTS@@
html, body { margin: 0; width: 1920px; height: 1080px; overflow: hidden; background: @@PAPER@@; }
#bg { position: absolute; inset: 0; background: radial-gradient(1300px 800px at 50% 44%, #FFFFFF55 0%, #00000000 60%, #0000000D 100%); }
#logo { position: absolute; display: block; }
#rule { position: absolute; left: 960px; top: 742px; height: 3px; width: 0; background: @@ACCENT@@; border-radius: 2px; }
#tag { position: absolute; left: 0; right: 0; top: 776px; text-align: center; font: 400 40px @@FAMILY@@; letter-spacing: 0.012em; color: @@INK@@; opacity: 0; }
</style></head><body><div id="bg"></div>
<img id="logo" src="../assets/logo_traced.svg"><div id="rule"></div><div id="tag">@@TAGLINE@@</div>
<script>
const clamp = x => Math.min(1, Math.max(0, x)), ease = t => { t = clamp(t); return t * t * (3 - 2 * t); };
const M = @@M@@, ASPECT = @@ASPECT@@;              // art width / height of the traced logo
// start: the 3D logo's screen rectangle (same aspect, centred in it); end: 900 px wide, centred at (960, 440)
const w0 = (M.x1 - M.x0) * 1920, h0 = w0 / ASPECT, c0 = [(M.x0 + M.x1) / 2 * 1920, (M.y0 + M.y1) / 2 * 1080];
const w1 = 900, h1 = w1 / ASPECT, c1 = [960, 440];
const logo = document.getElementById('logo'), rule = document.getElementById('rule'), tag = document.getElementById('tag');
window.setFrame = c => {
  const k = ease((c - 2) / 36), w = w0 + (w1 - w0) * k, h = h0 + (h1 - h0) * k;
  const x = c0[0] + (c1[0] - c0[0]) * k, y = c0[1] + (c1[1] - c0[1]) * k;
  Object.assign(logo.style, { left: (x - w / 2) + 'px', top: (y - h / 2) + 'px', width: w + 'px', height: h + 'px' });
  const r = ease((c - 40) / 18);
  rule.style.width = (72 * r) + 'px'; rule.style.marginLeft = (-36 * r) + 'px';
  const t = ease((c - 46) / 20);
  tag.style.opacity = t; tag.style.transform = `translateY(${10 * (1 - t)}px)`;
};
</script></body></html>"""


def font_css():
    """@font-face for the brand font if it is in assets/fonts, else a system font stack."""
    css, fam = [], "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif"
    for weight, key in ((400, "font_regular"), (700, "font_bold")):
        name = BRAND.get(key)
        if name and os.path.exists(A("assets", "fonts", name)):
            css.append('@font-face { font-family: "Brand"; font-weight: %d; src: url("../assets/fonts/%s"); }' % (weight, name))
    if css:
        fam = '"Brand", ' + fam
    return "\n".join(css), fam


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scale", type=float, default=2.0, help="device scale: 2 = 3840x2160 (default), 0.5 = 960x540")
    ap.add_argument("--only", help="comma-separated card frames to render")
    ap.add_argument("--out", help="output folder (default renders/endcard_4k, or renders/endcard_preview below scale 2)")
    a = ap.parse_args()
    for need in ("logo_traced.svg", "logo_traced.json"):
        if not os.path.exists(A("assets", need)):
            sys.exit("assets/%s is missing: run scripts/01_trace_logo.py first" % need)
    with open(A("assets", "logo_traced.json"), encoding="utf-8") as f:
        x0, y0, x1, y1 = json.load(f)["art_bbox"]
    try:
        with open(A("assets", "endcard_match.json"), encoding="utf-8") as f:
            m = json.load(f)
    except FileNotFoundError:
        print("note: assets/endcard_match.json not found (03_build_scene.py writes it); starting from a centred box")
        m = {"x0": 0.33, "x1": 0.67, "y0": 0.25, "y1": 0.60}
    fonts, fam = font_css()
    html = HTML
    for k, v in (("FONTS", fonts), ("FAMILY", fam), ("PAPER", BRAND["paper"]), ("ACCENT", BRAND["accent"]), ("INK", BRAND["ink"]),
                 ("TAGLINE", esc(BRAND.get("tagline", ""))), ("M", json.dumps(m)), ("ASPECT", "%.6f" % ((x1 - x0) / (y1 - y0)))):
        html = html.replace("@@%s@@" % k, v)
    os.makedirs(A("ui"), exist_ok=True)
    page_path = A("ui", "endcard.html")
    with open(page_path, "w", encoding="utf-8") as f:
        f.write(html)
    out = a.out or A("renders", "endcard_4k" if a.scale >= 2 else "endcard_preview")
    os.makedirs(out, exist_ok=True)
    n = film.TOTAL - film.CG_END + DISSOLVE
    frames = [int(x) for x in a.only.split(",")] if a.only else range(n)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=a.scale)
        page.goto("file:///" + page_path.replace("\\", "/"))
        page.evaluate("document.fonts.ready")
        page.wait_for_function("Array.from(document.images).every(i => i.complete)")
        for c in frames:
            page.evaluate("c => window.setFrame(c)", c)
            page.screenshot(path=os.path.join(out, "e%04d.png" % c))
        b.close()
    print("end card: %d frames -> %s (dissolve %d)" % (len(frames), out, DISSOLVE))


if __name__ == "__main__":
    main()
