#!/usr/bin/env python3
"""Turn a brand.json into drop-in design tokens and check colour contrast.

Writes into --out:
  brand.css            CSS custom properties (+ derived muted, surface, border, on-primary)
  tailwind.theme.css   Tailwind v4 `@theme` block (CSS-first config)
  tailwind.brand.cjs   Tailwind v3 `theme.extend` snippet
  head.html            font <link>s, theme-color, title / description / Open Graph meta
  contrast.md          WCAG 2.x contrast report

Usage:
  python brand_tokens.py brand.json --out brand-tokens/ [--check] [--title "..."] [--description "..."]

--check only prints the contrast report. Exit codes: 0 ok, 1 usage error,
2 body text fails WCAG AA (4.5:1) against the background. Python 3.10+, stdlib only.
"""
from __future__ import annotations

import argparse
import html
import json
import sys
import urllib.parse
from pathlib import Path

REQUIRED = ("background", "text", "primary", "accent")


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) != 6:
        raise ValueError(f"not a hex colour: #{h}")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def rgb_to_hex(rgb: tuple[float, float, float]) -> str:
    return "#" + "".join(f"{max(0, min(255, round(c))):02X}" for c in rgb)


def mix(a: str, b: str, t: float) -> str:
    """t=0 -> a, t=1 -> b (sRGB mix; fine for tints)."""
    ra, rb = hex_to_rgb(a), hex_to_rgb(b)
    return rgb_to_hex(tuple(x + (y - x) * t for x, y in zip(ra, rb)))


def luminance(h: str) -> float:
    def ch(c: int) -> float:
        s = c / 255
        return s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4
    r, g, b = hex_to_rgb(h)
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a: str, b: str) -> float:
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def tokens(brand: dict) -> dict[str, str]:
    c = brand["colors"]
    t = {f"--brand-{k}": c[k].upper() for k in REQUIRED}
    t["--brand-muted"] = mix(c["text"], c["background"], 0.38)
    t["--brand-surface"] = mix(c["background"], c["text"], 0.04)
    t["--brand-border"] = mix(c["background"], c["text"], 0.14)
    on = "#FFFFFF" if contrast("#FFFFFF", c["primary"]) >= contrast(c["text"], c["primary"]) else c["text"]
    t["--brand-on-primary"] = on.upper()
    # Link / small-text variant of primary: move toward the text colour until it reaches 4.5:1.
    strong = c["primary"]
    for i in range(21):
        strong = mix(c["primary"], c["text"], i / 20)
        if contrast(strong, c["background"]) >= 4.5:
            break
    t["--brand-primary-strong"] = strong.upper()
    return t


def font_stack(name: str | None, fallback: str) -> str:
    return f"'{name}', {fallback}" if name else fallback


def contrast_report(brand: dict, t: dict[str, str]) -> tuple[str, bool]:
    c = brand["colors"]
    pairs = [("text on background (body)", c["text"], c["background"], 4.5),
             ("muted on background", t["--brand-muted"], c["background"], 4.5),
             ("primary on background (links, small text)", c["primary"], c["background"], 4.5),
             ("primary on background (large text, icons, borders)", c["primary"], c["background"], 3.0),
             ("primary-strong on background (derived link colour)", t["--brand-primary-strong"],
              c["background"], 4.5),
             ("on-primary on primary (button label)", t["--brand-on-primary"], c["primary"], 4.5),
             ("accent on background (large text, icons)", c["accent"], c["background"], 3.0),
             ("text on accent (badge label)", c["text"], c["accent"], 4.5)]
    lines = ["| Pair | Ratio | Needs | Result |", "|---|---|---|---|"]
    body_ok = True
    for label, fg, bg, need in pairs:
        r = contrast(fg, bg)
        ok = r >= need
        if label.startswith("text on background"):
            body_ok = ok
        lines.append(f"| {label} `{fg}` / `{bg}` | {r:.2f}:1 | {need}:1 | {'pass' if ok else 'FAIL'} |")
    lines.append("")
    lines.append("A colour that fails for small text can still be used for large text (24 px, "
                 "or 18.66 px bold) when it reaches 3:1, and as a fill behind a label that passes. "
                 "Use --brand-primary-strong for links and small coloured text.")
    return "\n".join(lines), body_ok


def google_fonts_url(fonts: dict) -> str | None:
    fams = []
    for key in ("latin", "arabic", "mono"):
        f = fonts.get(key)
        if f and f not in [x[0] for x in fams]:
            fams.append((f, "wght@400;500;700" if key == "mono" else "wght@400;600;700"))
    if not fams:
        return None
    q = "&".join("family=" + urllib.parse.quote_plus(f) + ":" + w for f, w in fams)
    return f"https://fonts.googleapis.com/css2?{q}&display=swap"


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("brand", help="path to brand.json")
    ap.add_argument("--out", default="brand-tokens", help="output folder (default brand-tokens/)")
    ap.add_argument("--check", action="store_true", help="only print the contrast report")
    ap.add_argument("--title", help="page title for head.html (default: brand name)")
    ap.add_argument("--description", help="meta description for head.html (default: tagline)")
    a = ap.parse_args(argv)
    try:
        brand = json.loads(Path(a.brand).read_text(encoding="utf-8"))
        missing = [k for k in REQUIRED if k not in brand.get("colors", {})]
        if missing:
            raise ValueError(f"colors missing: {', '.join(missing)}")
        t = tokens(brand)
    except (OSError, ValueError, json.JSONDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    report, body_ok = contrast_report(brand, t)
    if a.check:
        print(report)
        return 0 if body_ok else 2
    fonts = brand.get("fonts", {})
    sans = font_stack(fonts.get("latin"), "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif")
    arabic = font_stack(fonts.get("arabic"), sans)
    mono = font_stack(fonts.get("mono"), "ui-monospace, 'Cascadia Code', Consolas, monospace")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    css = [":root {"] + [f"  {k}: {v};" for k, v in t.items()] + [
        f"  --font-sans: {sans};", f"  --font-arabic: {arabic};", f"  --font-mono: {mono};",
        f"  color-scheme: {'dark' if brand.get('theme') == 'dark' else 'light'};", "}",
        ":root[dir=\"rtl\"] body { font-family: var(--font-arabic); }",
        "/* Arabic is cursive: never letter-space it. */",
        ":root[dir=\"rtl\"] * { letter-spacing: 0 !important; }", ""]
    (out / "brand.css").write_text("\n".join(css), encoding="utf-8")
    tw4 = ["@theme {"] + [f"  --color-{k[2:]}: {v};" for k, v in t.items()] + [
        f"  --font-sans: {sans};", f"  --font-arabic: {arabic};", f"  --font-mono: {mono};", "}", ""]
    (out / "tailwind.theme.css").write_text("\n".join(tw4), encoding="utf-8")
    colors = {k[len("--brand-"):]: v for k, v in t.items()}
    tw3 = ("// Merge into tailwind.config.js (Tailwind v3): theme.extend\n"
           "module.exports = " + json.dumps({"theme": {"extend": {
               "colors": {"brand": colors},
               "fontFamily": {"sans": [s.strip().strip("'") for s in sans.split(",")],
                              "arabic": [s.strip().strip("'") for s in arabic.split(",")],
                              "mono": [s.strip().strip("'") for s in mono.split(",")]}}}},
               indent=2) + ";\n")
    (out / "tailwind.brand.cjs").write_text(tw3, encoding="utf-8")
    name = brand.get("product_name") or brand.get("name", "")
    tagline = brand.get("tagline", {})
    desc = a.description or (tagline.get("en") if isinstance(tagline, dict) else tagline) or ""
    title = a.title or name
    url = google_fonts_url(fonts)
    head = []
    if url:
        head += ['<link rel="preconnect" href="https://fonts.googleapis.com">',
                 '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>',
                 f'<link rel="stylesheet" href="{html.escape(url)}">']
    head += [f"<title>{html.escape(title)}</title>",
             f'<meta name="description" content="{html.escape(desc)}">',
             f'<meta name="theme-color" content="{t["--brand-background"]}">',
             f'<meta property="og:title" content="{html.escape(title)}">',
             f'<meta property="og:description" content="{html.escape(desc)}">',
             f'<meta property="og:site_name" content="{html.escape(brand.get("name", ""))}">',
             '<meta property="og:image" content="/og-image.png">',
             '<meta name="twitter:card" content="summary_large_image">',
             '<link rel="icon" href="/favicon.svg" type="image/svg+xml">', ""]
    (out / "head.html").write_text("\n".join(head), encoding="utf-8")
    (out / "contrast.md").write_text("# Contrast report\n\n" + report + "\n", encoding="utf-8")
    print(f"wrote {out}/brand.css, tailwind.theme.css, tailwind.brand.cjs, head.html, contrast.md")
    print(report)
    return 0 if body_ok else 2


if __name__ == "__main__":
    sys.exit(main())
