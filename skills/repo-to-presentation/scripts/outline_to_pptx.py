#!/usr/bin/env python3
"""Render a slide outline (JSON) into an EDITABLE PowerPoint deck.

Every slide is built from native shapes, text boxes, tables and connectors - never a
picture of a slide - so every word can be edited in PowerPoint, Keynote or Google
Slides. Layout is by archetype (cover, section, bullets, stats, table, code, diagram,
closing) on a 1280x720 px grid; at 96 dpi a 16:9 slide (13.333 x 7.5 in) is exactly
9525 EMU per px, so pixel coordinates convert losslessly.

Handles: text-fit estimation (no PowerPoint autofit), Arabic / RTL paragraphs
(rtl attribute, right alignment, complex-script font, no letter-spacing), shadows
off, speaker notes, glued diagram connectors with arrowheads.

Usage:
  python outline_to_pptx.py outline.json -o deck.pptx [--theme theme.json] [--logo logo.png] [--strict]

theme.json uses the brand-file shape:
  {"colors": {"background", "text", "primary", "accent"}, "fonts": {"latin", "arabic", "mono"},
   "cover_dark": true}

Requires: pip install python-pptx (tested with 1.0.2). Exit codes: 0 written,
1 usage error, 2 written but --strict found TODOs or text that does not fit.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

PX = 9525  # EMU per px on a 1280x720 grid
W, H, M = 1280, 720, 72  # slide width, height, side margin (px)
ARABIC = re.compile(r"[؀-ۿݐ-ݿࢠ-ࣿﭐ-﷿ﹰ-﻿]")
DEFAULT_THEME = {"colors": {"background": "#FFFFFF", "text": "#1F2328", "primary": "#2F6FEB",
                            "accent": "#F2B84B"},
                 "fonts": {"latin": "Arial", "arabic": "Arial", "mono": "Consolas"},
                 "cover_dark": True}

try:
    from lxml import etree
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
    from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
    from pptx.oxml.ns import qn
    from pptx.util import Emu, Pt
except ImportError:  # handled in main() so --help still works
    Presentation = None  # type: ignore[assignment]


def e(px: float) -> "Emu":
    return Emu(int(round(px * PX)))


def rgb(h: str) -> "RGBColor":
    return RGBColor.from_string(h.strip().lstrip("#").upper())


def mix(a: str, b: str, t: float) -> str:
    ca = [int(a.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    cb = [int(b.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(ca, cb))


class Deck:
    def __init__(self, theme: dict, logo: str | None):
        c = {**DEFAULT_THEME["colors"], **theme.get("colors", {})}
        f = {**DEFAULT_THEME["fonts"], **theme.get("fonts", {})}
        self.c = {**c, "muted": mix(c["text"], c["background"], 0.38),
                  "surface": mix(c["background"], c["text"], 0.05),
                  "code_bg": mix(c["text"], "#000000", 0.35), "code_fg": "#E8EDF2"}
        self.f = f
        self.cover_dark = theme.get("cover_dark", True)
        self.logo = logo
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = e(W), e(H)
        self.blank = self.prs.slide_layouts[6]
        self.warnings: list[str] = []
        self.shapes = 0

    # ---- primitives -------------------------------------------------------
    def rect(self, slide, x, y, w, h, fill, shape=MSO_SHAPE.RECTANGLE, line=None):
        s = slide.shapes.add_shape(shape, e(x), e(y), e(w), e(h))
        s.fill.solid()
        s.fill.fore_color.rgb = rgb(fill)
        if line:
            s.line.color.rgb = rgb(line)
            s.line.width = Pt(1.5)
        else:
            s.line.fill.background()
        s.shadow.inherit = False  # otherwise PowerPoint's default shadow appears on every shape
        if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
            s.adjustments[0] = 0.12
        self.shapes += 1
        return s

    def fit(self, paras: list[str], w: float, h: float, start: int, minimum: int,
            mono: bool = False, gap_pt: float = 0) -> int:
        """Largest point size whose estimated wrapped height fits the box."""
        for size in range(start, minimum - 1, -1):
            px = size / 0.75
            per_line = max(1, int((w - 20) / (px * (0.6 if mono else 0.53))))
            lines = sum(max(1, math.ceil(len(p) / per_line)) for p in paras)
            if lines * px * 1.25 + len(paras) * gap_pt / 0.75 <= h - 10:
                return size
        return -minimum  # negative = does not fit even at the minimum size

    def text(self, slide, x, y, w, h, paras, size, color, bold=False, mono=False,
             align=None, anchor=MSO_ANCHOR.TOP, bullets=False, gap_pt=0, minimum=None, where=""):
        items = [p if isinstance(p, dict) else {"text": str(p)} for p in paras]
        if minimum:
            got = self.fit([i["text"] for i in items], w, h, size, minimum, mono, gap_pt)
            if got < 0:
                self.warnings.append(f"{where}: text may overflow even at {-got} pt - shorten it")
            size = abs(got)
        tb = slide.shapes.add_textbox(e(x), e(y), e(w), e(h))
        self.shapes += 1
        tf = tb.text_frame
        tf.word_wrap = True
        tf.auto_size = MSO_AUTO_SIZE.NONE
        tf.vertical_anchor = anchor
        tf.margin_left = tf.margin_right = e(4)
        tf.margin_top = tf.margin_bottom = e(2)
        for i, item in enumerate(items):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            t = item["text"]
            rtl = bool(ARABIC.search(t))
            if gap_pt and i:
                p.space_before = Pt(gap_pt)
            if align is not None:
                p.alignment = align
            if rtl:
                p.alignment = PP_ALIGN.RIGHT
            pPr = p._p.get_or_add_pPr()
            if bullets:
                level = int(item.get("level", 0))
                pPr.set("marL", str(int(e(26 + 28 * level))))
                pPr.set("indent", str(int(-e(22))))
                bu_clr = etree.SubElement(pPr, qn("a:buClr"))
                etree.SubElement(bu_clr, qn("a:srgbClr")).set("val", self.c["primary"].lstrip("#").upper())
                etree.SubElement(pPr, qn("a:buChar")).set("char", "•")
            if rtl:
                pPr.set("rtl", "1")
            r = p.add_run()
            r.text = t
            fnt = r.font
            fnt.size = Pt(size)
            fnt.bold = bold
            fnt.color.rgb = rgb(color)
            fnt.name = self.f["arabic"] if rtl else (self.f["mono"] if mono else self.f["latin"])
            rPr = r._r.get_or_add_rPr()
            # Complex-script face as well, or Arabic falls back to a default font.
            etree.SubElement(rPr, qn("a:cs")).set("typeface", self.f["arabic"])
            if rtl:
                rPr.set("lang", "ar-SA")  # never set spc (letter-spacing) on Arabic runs
        return tb

    def notes(self, slide, s: dict):
        parts = []
        if s.get("todo"):
            parts.append("TODO: " + s["todo"])
        if s.get("notes"):
            parts.append(s["notes"])
        if parts:
            slide.notes_slide.notes_text_frame.text = "\n".join(parts)

    def chrome(self, slide, title: str, idx: int, total: int, deck_title: str):
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = rgb(self.c["background"])
        # RTL slides mirror horizontally: x -> W - x - w
        self.rect(slide, W - M - 48 if ARABIC.search(title) else M, 52, 48, 6, self.c["accent"])
        self.text(slide, M, 66, W - 2 * M, 70, [title], 30, self.c["text"], bold=True,
                  minimum=22, where=f"slide {idx} title")
        self.text(slide, M, H - 40, 800, 24, [deck_title], 10, self.c["muted"])
        self.text(slide, W - M - 120, H - 40, 120, 24, [f"{idx} / {total}"], 10, self.c["muted"],
                  align=PP_ALIGN.RIGHT)

    # ---- archetypes -------------------------------------------------------
    def cover(self, slide, s, idx, total, deck_title, closing=False):
        bg = self.c["text"] if self.cover_dark else self.c["background"]
        fg = self.c["background"] if self.cover_dark else self.c["text"]
        sub = mix(fg, bg, 0.25)
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = rgb(bg)
        self.rect(slide, W - M - 64 if ARABIC.search(s.get("title", "")) else M, 236, 64, 8,
                  self.c["accent"])
        self.text(slide, M, 260, W - 2 * M, 150, [s.get("title", "")], 46 if not closing else 40,
                  fg, bold=True, anchor=MSO_ANCHOR.TOP, minimum=28, where=f"slide {idx} title")
        if s.get("subtitle"):
            self.text(slide, M, 420, W - 2 * M - 120, 110, [s["subtitle"]], 22, sub,
                      minimum=14, where=f"slide {idx} subtitle")
        if s.get("meta"):
            self.text(slide, M, H - 84, W - 2 * M, 30, [s["meta"]], 12, sub)
        if self.logo and not closing:
            pic = slide.shapes.add_picture(self.logo, e(M), e(72), height=e(48))
            self.shapes += 1
            pic.shadow.inherit = False

    def bullets(self, slide, s, idx, total, deck_title):
        self.chrome(slide, s.get("title", ""), idx, total, deck_title)
        self.text(slide, M, 164, W - 2 * M, 480, s.get("bullets", []), 22, self.c["text"],
                  bullets=True, gap_pt=12, minimum=14, where=f"slide {idx} bullets")

    def stats(self, slide, s, idx, total, deck_title):
        self.chrome(slide, s.get("title", ""), idx, total, deck_title)
        items = s.get("stats", [])[:4] or [{"value": "-", "label": ""}]
        gap = 24
        cw = (W - 2 * M - gap * (len(items) - 1)) / len(items)
        for i, st in enumerate(items):
            x = M + i * (cw + gap)
            self.rect(slide, x, 230, cw, 230, self.c["surface"], MSO_SHAPE.ROUNDED_RECTANGLE)
            self.text(slide, x + 20, 262, cw - 40, 100, [str(st.get("value", ""))], 44,
                      self.c["primary"], bold=True, minimum=20, where=f"slide {idx} stat")
            self.text(slide, x + 20, 370, cw - 40, 70, [str(st.get("label", ""))], 16,
                      self.c["muted"], minimum=11, where=f"slide {idx} stat label")

    def table(self, slide, s, idx, total, deck_title):
        self.chrome(slide, s.get("title", ""), idx, total, deck_title)
        cols = s.get("columns") or []
        rows = s.get("rows") or []
        if not cols and rows:
            cols = [""] * len(rows[0])
        if not cols:
            return
        n_rows = len(rows) + 1
        tw = W - 2 * M
        widths = [max(len(str(c)), *(len(str(r[i])) for r in rows if i < len(r))) for i, c in enumerate(cols)]
        total_w = sum(min(x, 60) + 8 for x in widths)
        col_px = [tw * (min(x, 60) + 8) / total_w for x in widths]
        row_px = []
        for r in [cols] + rows:
            lines = max(max(1, math.ceil(len(str(v)) / max(1, int((col_px[i] - 24) / 9.5))))
                        for i, v in enumerate(r[:len(cols)]))
            row_px.append(18 + lines * 24)
        scale = min(1.0, 470 / sum(row_px))
        if scale < 1:
            self.warnings.append(f"slide {idx}: table is tall; split it or trim rows")
        gf = slide.shapes.add_table(n_rows, len(cols), e(M), e(164), e(tw), e(sum(row_px) * scale))
        self.shapes += 1
        tbl = gf.table
        for i, wpx in enumerate(col_px):
            tbl.columns[i].width = e(wpx)
        for ri, hpx in enumerate(row_px):
            tbl.rows[ri].height = e(hpx * scale)
        for ri, r in enumerate([cols] + rows):
            for ci in range(len(cols)):
                cell = tbl.cell(ri, ci)
                cell.fill.solid()
                cell.fill.fore_color.rgb = rgb(self.c["text"] if ri == 0 else
                                               (self.c["surface"] if ri % 2 else self.c["background"]))
                tf = cell.text_frame
                tf.word_wrap = True
                p = tf.paragraphs[0]
                val = str(r[ci]) if ci < len(r) else ""
                run = p.add_run()
                run.text = val
                run.font.size = Pt(15 if ri else 14)
                run.font.bold = ri == 0
                run.font.name = self.f["arabic"] if ARABIC.search(val) else self.f["latin"]
                run.font.color.rgb = rgb(self.c["background"] if ri == 0 else self.c["text"])
                if ARABIC.search(val):
                    p.alignment = PP_ALIGN.RIGHT
                    p._p.get_or_add_pPr().set("rtl", "1")

    def code(self, slide, s, idx, total, deck_title):
        self.chrome(slide, s.get("title", ""), idx, total, deck_title)
        lines = (s.get("code") or "").splitlines()[:22] or [""]
        self.rect(slide, M, 156, W - 2 * M, 490, self.c["code_bg"], MSO_SHAPE.ROUNDED_RECTANGLE)
        if s.get("language"):
            self.text(slide, W - M - 220, 166, 200, 24, [s["language"]], 11,
                      mix(self.c["code_fg"], self.c["code_bg"], 0.4), align=PP_ALIGN.RIGHT)
        self.text(slide, M + 28, 186, W - 2 * M - 56, 440, lines, 18, self.c["code_fg"], mono=True,
                  minimum=10, where=f"slide {idx} code")

    def diagram(self, slide, s, idx, total, deck_title):
        self.chrome(slide, s.get("title", ""), idx, total, deck_title)
        nodes = [str(n) for n in s.get("nodes", [])][:6]
        if not nodes:
            return
        gap = 56
        bw = min(220, (W - 2 * M - gap * (len(nodes) - 1)) / len(nodes))
        x0 = (W - (bw * len(nodes) + gap * (len(nodes) - 1))) / 2
        boxes = []
        for i, n in enumerate(nodes):
            b = self.rect(slide, x0 + i * (bw + gap), 300, bw, 110, self.c["surface"],
                          MSO_SHAPE.ROUNDED_RECTANGLE, line=self.c["primary"])
            tf = b.text_frame
            tf.word_wrap = True
            tf.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER
            r = p.add_run()
            r.text = n
            r.font.size = Pt(16 if len(n) < 18 else 13)
            r.font.bold = True
            r.font.name = self.f["arabic"] if ARABIC.search(n) else self.f["latin"]
            r.font.color.rgb = rgb(self.c["text"])
            boxes.append(b)
        for a, b in zip(boxes, boxes[1:]):
            cn = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, 0, 0, 0, 0)
            cn.begin_connect(a, 3)  # right side of a
            cn.end_connect(b, 1)    # left side of b: glued, so boxes can be moved in PowerPoint
            cn.line.color.rgb = rgb(self.c["primary"])
            cn.line.width = Pt(2)
            etree.SubElement(cn.line._get_or_add_ln(), qn("a:tailEnd")).set("type", "triangle")
            self.shapes += 1
        if s.get("caption"):
            self.text(slide, M, 470, W - 2 * M, 60, [s["caption"]], 16, self.c["muted"],
                      align=PP_ALIGN.CENTER)

    def section(self, slide, s, idx, total, deck_title):
        self.cover(slide, {"title": s.get("title", ""), "subtitle": s.get("subtitle", "")},
                   idx, total, deck_title, closing=True)

    # ---- driver -----------------------------------------------------------
    def build(self, outline: dict) -> list[str]:
        slides = outline.get("slides", [])
        deck_title = outline.get("meta", {}).get("title", "")
        todos = []
        for i, s in enumerate(slides, 1):
            kind = s.get("type", "bullets")
            slide = self.prs.slides.add_slide(self.blank)
            if kind == "cover":
                self.cover(slide, s, i, len(slides), deck_title)
            elif kind == "closing":
                self.cover(slide, s, i, len(slides), deck_title, closing=True)
            else:
                getattr(self, kind if kind in {"bullets", "stats", "table", "code", "diagram",
                                               "section"} else "bullets")(slide, s, i, len(slides), deck_title)
            self.notes(slide, s)
            blob = json.dumps(s, ensure_ascii=False)
            if s.get("todo") or re.search(r'"\((?:key|roadmap|open|state)[^"]*\)"', blob):
                todos.append(f"slide {i} ({s.get('title', kind)}): {s.get('todo') or 'placeholder text'}")
        return todos


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("outline", help="outline JSON (from repo_outline.py or hand-written)")
    ap.add_argument("-o", "--out", required=True, help="output .pptx")
    ap.add_argument("--theme", help="theme / brand JSON (colors, fonts, cover_dark)")
    ap.add_argument("--logo", help="PNG or JPG logo for the cover (SVG is not supported by python-pptx)")
    ap.add_argument("--strict", action="store_true", help="exit 2 if TODOs or overflow warnings remain")
    a = ap.parse_args(argv)
    if Presentation is None:
        print("error: needs python-pptx: pip install python-pptx", file=sys.stderr)
        return 1
    try:
        outline = json.loads(Path(a.outline).read_text(encoding="utf-8"))
        theme = json.loads(Path(a.theme).read_text(encoding="utf-8")) if a.theme else {}
    except (OSError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if a.logo and Path(a.logo).suffix.lower() not in {".png", ".jpg", ".jpeg"}:
        print("error: --logo must be PNG or JPG", file=sys.stderr)
        return 1
    deck = Deck(theme, a.logo)
    todos = deck.build(outline)
    deck.prs.save(a.out)
    n = len(deck.prs.slides)
    print(f"wrote {a.out}: {n} slides, {deck.shapes} native shapes, "
          f"{1 if a.logo else 0} picture(s) (logo only)")
    for w in deck.warnings:
        print("warning:", w)
    for t in todos:
        print("todo:", t)
    print("next: python check_pptx_editable.py", a.out)
    return 2 if a.strict and (todos or deck.warnings) else 0


if __name__ == "__main__":
    sys.exit(main())
