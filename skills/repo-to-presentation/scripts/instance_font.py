#!/usr/bin/env python3
"""Cut static TTFs out of a variable font, one per weight, with correct naming.

Why: Google Fonts serves ONE variable file for every weight (the wght@400 and
wght@700 URLs return the same bytes). Embedded as-is, every weight renders as the
file's default instance - sometimes Light. PowerPoint needs a real static file per
slot (regular, bold), named so it maps the bold slot to the bold file.

For each --weight this pins every axis (wght to the weight, the others to their
defaults), then fixes name IDs 1/2/4/6/16/17, OS/2.usWeightClass, OS/2.fsSelection
and head.macStyle, and verifies the result is static.

Usage:
  python instance_font.py "Inter[opsz,wght].ttf" --family Inter --weight 400 --weight 700 --out-dir fonts/

Requires: pip install fonttools. Exit codes: 0 written, 1 error.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

STYLE = {100: "Thin", 200: "ExtraLight", 300: "Light", 400: "Regular", 500: "Medium",
         600: "SemiBold", 700: "Bold", 800: "ExtraBold", 900: "Black"}


def make_instance(src: Path, family: str, weight: int, out_dir: Path) -> Path:
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer

    font = TTFont(str(src))
    if "fvar" not in font:
        raise ValueError(f"{src.name} is not a variable font")
    axes = {a.axisTag: a for a in font["fvar"].axes}
    if "wght" not in axes:
        raise ValueError(f"{src.name} has no wght axis")
    lo, hi = axes["wght"].minValue, axes["wght"].maxValue
    if not lo <= weight <= hi:
        raise ValueError(f"weight {weight} outside the font's range {lo:g}-{hi:g}")
    loc = {tag: (weight if tag == "wght" else a.defaultValue) for tag, a in axes.items()}
    inst = instancer.instantiateVariableFont(font, loc, updateFontNames=False)
    style = STYLE.get(weight, f"W{weight}")
    ribbi = weight in (400, 700)
    fam1 = family if ribbi else f"{family} {style}"
    sub2 = style if ribbi else "Regular"
    ps = f"{family.replace(' ', '')}-{style}"
    names = inst["name"]
    for rec in list(names.names):
        if rec.nameID in (1, 2, 3, 4, 6, 16, 17, 25):
            names.removeNames(nameID=rec.nameID)
    for nid, val in ((1, fam1), (2, sub2), (3, f"{ps};instance"), (4, f"{family} {style}"),
                     (6, ps), (16, family), (17, style)):
        names.setName(val, nid, 3, 1, 0x409)
        names.setName(val, nid, 1, 0, 0)
    os2 = inst["OS/2"]
    os2.usWeightClass = weight
    sel = os2.fsSelection & ~0b1100001  # clear italic(0), bold(5), regular(6)
    sel |= 0x20 if weight == 700 else (0x40 if weight == 400 else 0)
    os2.fsSelection = sel
    inst["head"].macStyle = (inst["head"].macStyle & ~0x1) | (0x1 if weight == 700 else 0)
    out = out_dir / f"{ps}.ttf"
    inst.save(str(out))
    check = TTFont(str(out))
    if "fvar" in check or check["OS/2"].usWeightClass != weight:
        raise ValueError(f"{out.name}: verification failed (still variable or wrong weight)")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("font", help="variable .ttf (decompress .woff2 first)")
    ap.add_argument("--family", required=True, help="family name to write, e.g. Inter")
    ap.add_argument("--weight", type=int, action="append", required=True, help="e.g. 400 (repeatable)")
    ap.add_argument("--out-dir", default=".", help="output folder")
    a = ap.parse_args(argv)
    try:
        import fontTools  # noqa: F401
    except ImportError:
        print("error: needs fontTools: pip install fonttools", file=sys.stderr)
        return 1
    out_dir = Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    try:
        for w in a.weight:
            p = make_instance(Path(a.font), a.family, w, out_dir)
            print(f"wrote {p} (static, usWeightClass {w})")
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
