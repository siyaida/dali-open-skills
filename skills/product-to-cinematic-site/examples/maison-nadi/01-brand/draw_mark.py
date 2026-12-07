#!/usr/bin/env python3
"""Draw the Maison Nadi symbol as a flat black-on-white PNG, the way an image model would deliver it.

This is a stand-in for the AI logo step so the example can be rebuilt offline and for free. In a real run
the PNG comes from scripts/gen_image.py with a construction prompt (see prompts/). The rest of the chain is
the same: trace_mark.py turns the PNG into separate vector pieces, make_lockups.py adds name and baseline.

The construction: a dome (thick half ring opening down) over a bowl (thick half ring opening up, the
Arabic letter noon), with a dew drop between them where the noon's dot would be. Three separate pieces.

  python draw_mark.py mark-source.png
  python ../../../scripts/trace_mark.py mark-source.png . --names upper,drop,lower

Needs: Pillow (pip install pillow).
"""
import argparse
import math

from PIL import Image, ImageDraw

S = 2  # supersampling: draw at 2000 px, save at 1000 px


def half_ring(d, cx, cy, r_out, r_in, upper, legs=0):
    """A thick half ring; upper=True opens downward (a dome). Optional straight legs below the cut."""
    pts_out, pts_in = [], []
    for i in range(181):
        a = math.radians(180 + i) if upper else math.radians(i)
        pts_out.append((cx + r_out * math.cos(a), cy + r_out * math.sin(a)))
        pts_in.append((cx + r_in * math.cos(a), cy + r_in * math.sin(a)))
    poly = pts_out + pts_in[::-1]
    d.polygon([(x * S, y * S) for x, y in poly], fill=0)
    if legs:
        t = r_out - r_in
        for x0 in (cx - r_out, cx + r_in):
            d.rectangle([x0 * S, cy * S, (x0 + t) * S, (cy + legs) * S], fill=0)


def drop(d, cx, cy, r, tip):
    """A dew drop: a circle with a pointed top at height `tip` above its centre."""
    phi = math.degrees(math.acos(r / tip))  # angle between "up" and each tangent point, seen from the centre
    pts = [(cx, cy - tip)]
    start, end = -90 + phi, 270 - phi       # right tangent point, round the bottom, to the left one
    for i in range(241):
        ang = math.radians(start + (end - start) * i / 240)
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    d.polygon([(x * S, y * S) for x, y in pts], fill=0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", help="output PNG path")
    a = ap.parse_args()
    im = Image.new("L", (1000 * S, 1000 * S), 255)
    d = ImageDraw.Draw(im)
    half_ring(d, 500, 450, 290, 180, upper=True, legs=50)   # the dome
    half_ring(d, 500, 540, 330, 215, upper=False)            # the bowl (noon)
    drop(d, 500, 478, 58, 128)                               # the dew drop
    im.resize((1000, 1000), Image.LANCZOS).save(a.out)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
