#!/usr/bin/env python3
"""Build logo lockups (mark + name + baseline) for every language, with the text converted to outlines.

  python make_lockups.py <brand_dir> [--font path/to/font.ttf] [--out DIR]

<brand_dir> holds:
  mark-paths.json   {"viewBox": [x, y, w, h], "paths": {id: d}}  (from trace_mark.py) or a flat {id: d}
  tokens.json       keys used here (example: examples/maison-nadi/01-brand/tokens.json):
    "name":     {"en": "MAISON NADI", "ar": "<the Arabic name>"}   a language without a name uses the first Latin name
    "baseline": {"en": "SCENT, AT HOME", "fr": "...", "ar": "..."}   one lockup set per baseline language
    "color":    {"ink": "#..", "ivory": "#..", "accent": "#..", "muted": "#.."}   (accent = rule + accent pieces,
                muted = baseline text; "gold" / "musk" are accepted as older names)
    "mark":     {"viewBox": [x, y, w, h], "accent_pieces": ["drop"]}   viewBox optional (else from mark-paths)
    "lockup":   {"font": "fonts/ReadexPro-VF.ttf", "axes": {"HEXP": 0}, "name_weight": 500,
                 "baseline_weight": 300, "latin_tracking": 0.30, "pair": ["en", "ar"]}

The font must cover every script you set (Readex Pro, SIL Open Font License, covers Latin + Arabic:
download the variable TTF from Google Fonts). It is read, never copied into the output.

Writes lockup-<lang>-horizontal-<ink|ivory>.svg and lockup-<lang>-stacked-..., and for the pair
lockup-bilingual-horizontal-... and lockup-bilingual-stacked-...
Text is shaped with HarfBuzz, so joined scripts (Arabic) are correct.
Why typeset and not AI-drawn: image models redraw the mark and misdraw letters; the name must be exact.

Needs: uharfbuzz, fonttools (pip install uharfbuzz fonttools). Offline; no API key.
"""
from __future__ import annotations

import argparse
import io
import json
import pathlib
import sys

RTL = {"ar", "fa", "ur", "he"}


def num(v: float) -> str:
    """Two decimals is far below a pixel at any lockup size; keeps the SVGs small and the numbers clean."""
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def load_deps():
    try:
        import uharfbuzz as hb
        from fontTools.ttLib import TTFont
        from fontTools.varLib.instancer import instantiateVariableFont
        from fontTools.pens.svgPathPen import SVGPathPen
        from fontTools.pens.transformPen import TransformPen
    except ImportError:
        sys.exit("make_lockups.py needs uharfbuzz and fonttools: pip install uharfbuzz fonttools")
    return hb, TTFont, instantiateVariableFont, SVGPathPen, TransformPen


class Lockups:
    def __init__(self, brand: pathlib.Path, font_file: pathlib.Path | None):
        self.hb, self.TTFont, self.instantiate, self.SVGPathPen, self.TransformPen = load_deps()
        T = json.loads((brand / "tokens.json").read_text(encoding="utf-8"))
        mp = json.loads((brand / "mark-paths.json").read_text(encoding="utf-8"))
        self.paths = mp.get("paths", mp)
        vb = T.get("mark", {}).get("viewBox") or mp.get("viewBox") or [0, 0, 1000, 1000]
        self.VB = [float(v) for v in (vb.split() if isinstance(vb, str) else vb)]
        self.accent_pieces = set(T.get("mark", {}).get("accent_pieces", []))
        C = T.get("color", {})
        self.INK, self.IVORY = C.get("ink", "#111111"), C.get("ivory", "#F5F0E6")
        self.ACCENT = C.get("accent", C.get("gold", "#C9918A"))
        self.MUTED = C.get("muted", C.get("musk", "#A89A8C"))
        L = T.get("lockup", {})
        self.font_file = font_file or (brand / L.get("font", "fonts/ReadexPro-VF.ttf"))
        if not self.font_file.exists():
            sys.exit(f"font not found: {self.font_file}\nDownload an OFL font that covers every script "
                     f"(Readex Pro covers Latin + Arabic) and pass --font or set tokens.lockup.font.")
        self.axes = L.get("axes", {})
        self.w_name, self.w_base = L.get("name_weight", 500), L.get("baseline_weight", 300)
        self.track = L.get("latin_tracking", 0.30)
        self.NAME = {k: v for k, v in T["name"].items() if isinstance(v, str)}
        self.BASE = {k: v for k, v in T["baseline"].items() if isinstance(v, str)}
        self.latin_default = next(k for k in self.NAME if k not in RTL)
        self.pair = L.get("pair") or [self.latin_default, next((k for k in self.NAME if k in RTL), self.latin_default)]
        self._fonts = {}

    # ------------------------------------------------------------------ text
    def font(self, weight):
        if weight not in self._fonts:
            vf = self.TTFont(self.font_file)
            if "fvar" in vf:
                tags = {ax.axisTag for ax in vf["fvar"].axes}
                vf = self.instantiate(vf, {k: v for k, v in {"wght": weight, **self.axes}.items() if k in tags})
            buf = io.BytesIO()
            vf.save(buf)
            data = buf.getvalue()
            self._fonts[weight] = (self.TTFont(io.BytesIO(data)), self.hb.Font(self.hb.Face(data)))
        return self._fonts[weight]

    def text_path(self, text, weight, size, tracking=0.0):
        """(svg path data with the baseline at y=0, advance width)."""
        tt, hbf = self.font(weight)
        s = size / tt["head"].unitsPerEm
        buf = self.hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        self.hb.shape(hbf, buf, {"kern": True, "liga": True})
        gs, order = tt.getGlyphSet(), tt.getGlyphOrder()
        x, d, n = 0.0, [], len(buf.glyph_infos)
        for i, (info, pos) in enumerate(zip(buf.glyph_infos, buf.glyph_positions)):
            pen = self.SVGPathPen(gs, ntos=num)
            gs[order[info.codepoint]].draw(self.TransformPen(pen, (s, 0, 0, -s, x + pos.x_offset * s, -pos.y_offset * s)))
            d.append(pen.getCommands())
            x += pos.x_advance * s + (tracking * size if tracking and i < n - 1 else 0)
        return "".join(d), x

    # ------------------------------------------------------------------ parts
    def mark(self, x, y, h, c_body):
        VB = self.VB
        k = h / VB[3]
        t = f"translate({x - VB[0] * k:.2f} {y - VB[1] * k:.2f}) scale({k:.5f})"
        body = "".join(f'<path fill="{self.ACCENT if pid in self.accent_pieces else c_body}" d="{d}"/>'
                       for pid, d in self.paths.items())
        return f'<g transform="{t}">{body}</g>', VB[2] * k

    def block(self, lang, c_text, size):
        """Name, a thin accent rule exactly as wide as the name, then the baseline."""
        rtl = lang in RTL
        name = self.NAME.get(lang, self.NAME[self.latin_default])
        rtl_name = rtl and lang in self.NAME
        n_size = size * (1.22 if rtl_name else 1.0)
        name_d, name_w = self.text_path(name, self.w_name, n_size, 0 if rtl_name else self.track)
        b_size = size * (0.52 if rtl else 0.37)
        base = self.BASE[lang]
        if rtl:
            base_d, base_w = self.text_path(base, self.w_base, b_size)
        else:  # justify the baseline to the width of the name by fitting its tracking
            _, natural = self.text_path(base, self.w_base, b_size)
            fit = max(0.04, (name_w - natural) / (max(1, len(base) - 1) * b_size))
            base_d, base_w = self.text_path(base, self.w_base, b_size, fit)
        asc, desc = (0.74 * n_size, 0.30 * n_size) if rtl_name else (0.70 * n_size, 0.0)
        b_asc, b_desc = (0.78 * b_size, 0.26 * b_size) if rtl else (0.70 * b_size, 0.0)
        gap, rule = size * 0.26, size * 0.022
        y_rule = asc + desc + gap
        y_base = y_rule + rule + gap + b_asc
        return dict(w=max(name_w, base_w), h=y_base + b_desc, name_d=name_d, name_w=name_w, base_d=base_d,
                    base_w=base_w, y_name=asc, y_rule=y_rule, rule=rule, y_base=y_base, c=c_text)

    def draw(self, b, x, y, align):
        off = lambda w: {"start": 0, "end": b["w"] - w, "center": (b["w"] - w) / 2}[align]
        nx, bx = x + off(b["name_w"]), x + off(b["base_w"])
        return (f'<path fill="{b["c"]}" transform="translate({nx:.2f} {y + b["y_name"]:.2f})" d="{b["name_d"]}"/>'
                f'<rect x="{nx:.2f}" y="{y + b["y_rule"]:.2f}" width="{b["name_w"]:.2f}" height="{b["rule"]:.2f}" fill="{self.ACCENT}"/>'
                f'<path fill="{self.MUTED}" transform="translate({bx:.2f} {y + b["y_base"]:.2f})" d="{b["base_d"]}"/>')

    @staticmethod
    def svg(w, h, body, label, pad=60):
        label = label.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;")
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-pad} {-pad} {w + 2 * pad:.1f} {h + 2 * pad:.1f}" '
                f'role="img" aria-label="{label}">{body}</svg>\n')

    # ------------------------------------------------------------------ layouts
    def label(self, lang):
        return f'{self.NAME.get(lang, self.NAME[self.latin_default])} — {self.BASE[lang]}'

    def horizontal(self, lang, c):
        H, gap = 420, 96
        b = self.block(lang, c, 132)
        m, mw = self.mark(0, 0, H, c)
        by = (H - b["h"]) / 2
        if lang in RTL:  # mark on the right of a right-to-left name
            body = self.draw(b, 0, by, "end") + self.mark(b["w"] + gap, 0, H, c)[0]
        else:
            body = m + self.draw(b, mw + gap, by, "start")
        return self.svg(mw + gap + b["w"], H, body, self.label(lang))

    def stacked(self, lang, c):
        H, gap = 460, 84
        b = self.block(lang, c, 112)
        mw = self.VB[2] * H / self.VB[3]
        W = max(mw, b["w"])
        body = self.mark((W - mw) / 2, 0, H, c)[0] + self.draw(b, (W - b["w"]) / 2, H + gap, "center")
        return self.svg(W, H + gap + b["h"], body, self.label(lang))

    def bilingual(self, c):
        H, gap = 420, 96
        a, z = self.block(self.pair[0], c, 118), self.block(self.pair[1], c, 118)
        mw = self.VB[2] * H / self.VB[3]
        xm = a["w"] + gap
        body = (self.draw(a, 0, (H - a["h"]) / 2, "end") + self.mark(xm, 0, H, c)[0]
                + self.draw(z, xm + mw + gap, (H - z["h"]) / 2, "start"))
        return self.svg(a["w"] + gap + mw + gap + z["w"], H, body, f'{self.NAME[self.pair[0]]} — {self.NAME[self.pair[1]]}')

    def bilingual_stacked(self, c):
        H, gap = 460, 80
        a, z = self.block(self.pair[0], c, 104), self.block(self.pair[1], c, 104)
        mw = self.VB[2] * H / self.VB[3]
        W = max(mw, a["w"], z["w"])
        y = H + gap
        body = self.mark((W - mw) / 2, 0, H, c)[0] + self.draw(z, (W - z["w"]) / 2, y, "center")
        y += z["h"] + gap * 0.8
        body += self.draw(a, (W - a["w"]) / 2, y, "center")
        return self.svg(W, y + a["h"], body, f'{self.NAME[self.pair[1]]} — {self.NAME[self.pair[0]]}')

    def build(self):
        out = {}
        for tone, c in (("ink", self.INK), ("ivory", self.IVORY)):
            for lang in self.BASE:
                out[f"lockup-{lang}-horizontal-{tone}"] = self.horizontal(lang, c)
                out[f"lockup-{lang}-stacked-{tone}"] = self.stacked(lang, c)
            if self.pair[0] != self.pair[1] and all(p in self.BASE for p in self.pair):
                out[f"lockup-bilingual-horizontal-{tone}"] = self.bilingual(c)
                out[f"lockup-bilingual-stacked-{tone}"] = self.bilingual_stacked(c)
        return out


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):   # a non-UTF-8 console must not crash on Arabic text
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("brand_dir", help="folder with tokens.json and mark-paths.json")
    ap.add_argument("--font", type=pathlib.Path, help="font file (overrides tokens.lockup.font)")
    ap.add_argument("--out", type=pathlib.Path, help="output folder (default: brand_dir)")
    a = ap.parse_args(argv)
    brand = pathlib.Path(a.brand_dir)
    for f in ("tokens.json", "mark-paths.json"):
        if not (brand / f).exists():
            sys.exit(f"missing {brand / f}")
    out_dir = a.out or brand
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, s in Lockups(brand, a.font).build().items():
        (out_dir / f"{name}.svg").write_text(s, encoding="utf-8")
        print(name)


if __name__ == "__main__":
    main()
