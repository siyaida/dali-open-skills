# make-og.py — the Open Graph image (1200×630): the mark on night between the Latin and Arabic lockups, set in the
# real fonts and rendered by headless Chromium (Playwright) from an HTML file.
#   python scripts/make-og.py            (after `npm install`; needs: pip install playwright pillow, then
#                                         python -m playwright install chromium)
# Writes _work/og.html (the composition, to open and adjust; never deployed), public/assets/og.jpg,
# and the marker public/assets/.og-composed so scripts/sync-assets.mjs keeps this image instead of its fallback.
import json, pathlib
from playwright.sync_api import sync_playwright

SITE = pathlib.Path(__file__).resolve().parent.parent
ROOT = SITE.parent
mark_file = json.loads((ROOT / '01-brand' / 'mark-paths.json').read_text(encoding='utf8'))
paths = mark_file.get('paths', mark_file)
tokens = json.loads((ROOT / '01-brand' / 'tokens.json').read_text(encoding='utf8'))
vb = tokens.get('mark', {}).get('viewBox') or mark_file.get('viewBox') or [0, 0, 1000, 1000]
VIEWBOX = ' '.join(str(v) for v in vb) if isinstance(vb, list) else str(vb)
name_en = tokens['name']['en']
nm = SITE / 'node_modules'
font = lambda rel: (nm / rel).as_uri()

html = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>{name_en} · Open Graph</title>
<style>
@font-face{{font-family:'Readex Pro';font-weight:160 700;src:url('{font("@fontsource-variable/readex-pro/files/readex-pro-latin-wght-normal.woff2")}') format('woff2-variations');unicode-range:U+0000-00FF,U+2000-206F}}
@font-face{{font-family:'Readex Pro';font-weight:160 700;src:url('{font("@fontsource-variable/readex-pro/files/readex-pro-arabic-wght-normal.woff2")}') format('woff2-variations');unicode-range:U+0600-06FF,U+FB50-FDFF,U+FE70-FEFC}}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:1200px;height:630px;overflow:hidden;background:#140E0B}}
body{{position:relative;font-family:'Readex Pro',sans-serif;color:#F4ECDF;-webkit-font-smoothing:antialiased}}
.glow{{position:absolute;inset:0;background:
  radial-gradient(34% 58% at 50% 50%,rgba(74,52,38,.95) 0%,rgba(74,52,38,.35) 55%,rgba(20,14,11,0) 100%),
  radial-gradient(14% 20% at 50% 58%,rgba(201,145,138,.10) 0%,rgba(201,145,138,0) 100%)}}
.thread{{position:absolute;left:600px;top:0;width:1px;height:630px;background:linear-gradient(180deg,rgba(201,145,138,0) 0%,rgba(201,145,138,.55) 22%,rgba(201,145,138,0) 40%,rgba(201,145,138,0) 66%,rgba(201,145,138,.5) 80%,rgba(201,145,138,0) 100%)}}
.row{{position:absolute;inset:0;display:grid;grid-template-columns:1fr auto 1fr;align-items:center;column-gap:54px;padding-inline:56px}}
.mark{{height:350px;width:auto;display:block;filter:drop-shadow(0 18px 36px rgba(0,0,0,.55))}}
.mark .h{{fill:#F4ECDF}} .mark .d{{fill:#C9918A}}
.lk{{display:flex;flex-direction:column;white-space:nowrap;width:max-content}}
.lat{{justify-self:end;align-items:stretch}}
.ar{{justify-self:start;direction:rtl;align-items:stretch}}
.name{{font-weight:500;line-height:1}}
.lat .name{{font-size:30px;letter-spacing:.32em;margin-right:-.32em}}
.ar .name{{font-size:42px;line-height:1.2}}
.rule{{height:1px;background:#C9918A;margin:15px 0 13px}}
.ar .rule{{margin:10px 0 9px}}
.base{{font-weight:300;color:#A9968C;white-space:nowrap}}
.lat .base{{font-size:12.6px;letter-spacing:.5em}}
.ar .base{{font-size:19px;color:#BFAE98;line-height:1.3}}
</style></head>
<body>
<div class="glow"></div><div class="thread"></div>
<div class="row">
  <div class="lk lat"><span class="name">{tokens["name"]["en"]}</span><span class="rule"></span><span class="base" id="lb">{tokens["baseline"]["en"]}</span></div>
  <svg class="mark" viewBox="{VIEWBOX}" aria-label="{name_en}"><path class="h" d="{paths["upper"]}"/><path class="h" d="{paths["lower"]}"/><path class="d" d="{paths["drop"]}"/></svg>
  <div class="lk ar" lang="ar"><span class="name">{tokens["name"]["ar"]}</span><span class="rule"></span><span class="base">{tokens["baseline"]["ar"]}</span></div>
</div>
<script>
// the Latin baseline is tracked out to the width of the name, as in the outlined lockups
document.fonts.ready.then(() => {{
  const n = document.querySelector('.lat .name'), b = document.getElementById('lb');
  const fs = parseFloat(getComputedStyle(n).fontSize);
  b.style.letterSpacing = '0px'; b.style.display = 'inline-block'; b.style.alignSelf = 'flex-start';
  const target = n.getBoundingClientRect().width - fs * 0.32, natural = b.getBoundingClientRect().width;
  const ls = Math.max(0, (target - natural) / (b.textContent.length - 1));
  b.style.letterSpacing = ls + 'px'; b.style.marginRight = (-ls) + 'px';
  document.body.dataset.ready = '1';
}});
</script>
</body></html>'''

out_html = ROOT / '_work' / 'og.html'
out_html.parent.mkdir(parents=True, exist_ok=True)
out_html.write_text(html, encoding='utf8')
png = SITE / 'public' / 'assets' / '_og.png'
with sync_playwright() as pw:
    b = pw.chromium.launch()
    p = b.new_page(viewport={'width': 1200, 'height': 630}, device_scale_factor=2)
    p.goto(out_html.as_uri())
    p.wait_for_selector('body[data-ready="1"]')
    p.wait_for_timeout(200)
    p.screenshot(path=str(png))
    b.close()

from PIL import Image
im = Image.open(png).convert('RGB').resize((1200, 630), Image.LANCZOS)
im.save(SITE / 'public' / 'assets' / 'og.jpg', quality=90, optimize=True, progressive=True)
png.unlink()
(SITE / 'public' / 'assets' / '.og-composed').write_text('scripts/make-og.py', encoding='utf8')
print('og.jpg written', (SITE / 'public' / 'assets' / 'og.jpg').stat().st_size, 'bytes')
