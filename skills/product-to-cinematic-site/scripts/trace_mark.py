#!/usr/bin/env python3
"""Trace a flat black-on-white logo symbol into separate, smooth vector pieces.

Each connected black shape becomes its own closed cubic-Bezier path, so the pieces can be animated
apart on the site. With --negative, white space that the shapes enclose once their thin gaps are closed
(a drop between two hooks, the eye of a letter) is traced too, as its own piece.

Writes, in a 1000 x 1000 space centred on (500, 500):
  <out_dir>/mark-paths.json   {"viewBox": [x, y, w, h], "paths": {name: d}}
  <out_dir>/mark-preview.png  the pieces filled flat (negative pieces in blue), to look at

Pieces are named piece-1, piece-2 ... from top to bottom (negative-1 ... after them).
Give them meaningful names in the same order with --names, e.g. --names upper,drop,lower.

Needs: opencv-python, numpy (pip install opencv-python numpy). Offline; no API key.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

try:
    import cv2
    import numpy as np
except ImportError:  # pragma: no cover
    sys.exit("trace_mark.py needs opencv-python and numpy: pip install opencv-python numpy")


def resample(pts, n):
    closed = np.r_[pts, pts[:1]]
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(closed, axis=0), axis=1))]
    t = np.linspace(0, d[-1], n, endpoint=False)
    return np.c_[np.interp(t, d, closed[:, 0]), np.interp(t, d, closed[:, 1])]


def smooth(p, sigma):
    k = int(sigma * 4) | 1
    x = np.arange(-k, k + 1)
    g = np.exp(-x * x / (2 * sigma * sigma))
    g /= g.sum()
    out = np.empty_like(p)
    for a in range(2):
        out[:, a] = np.convolve(np.r_[p[-k:, a], p[:, a], p[:k, a]], g, "valid")
    return out


def bezier(p):
    """Catmull-Rom through the nodes, written as absolute cubic Beziers (M x y C ... Z)."""
    n = len(p)
    s = f"M{p[0, 0]:.1f} {p[0, 1]:.1f}"
    for i in range(n):
        p0, p1, p2, p3 = p[(i - 1) % n], p[i], p[(i + 1) % n], p[(i + 2) % n]
        c1, c2 = p1 + (p2 - p0) / 6, p2 - (p3 - p1) / 6
        s += f"C{c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} {p2[0]:.1f} {p2[1]:.1f}"
    return s + "Z"


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):   # a non-UTF-8 console must not crash on Arabic text
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("image", help="flat black-on-white PNG/JPG of the symbol (no text)")
    ap.add_argument("out_dir", help="folder for mark-paths.json and mark-preview.png")
    ap.add_argument("--negative", action="store_true", help="also trace enclosed white shapes (negative space)")
    ap.add_argument("--height", type=float, default=860.0, help="height of the mark in the 1000 space (default 860)")
    ap.add_argument("--nodes", type=int, default=180, help="nodes per piece outline (default 180)")
    ap.add_argument("--min-area", type=int, default=5000, help="ignore specks smaller than this (px, after 4x upscale)")
    ap.add_argument("--names", help="comma-separated names for the pieces, top to bottom (negatives last)")
    a = ap.parse_args(argv)

    src, out = pathlib.Path(a.image), pathlib.Path(a.out_dir)
    im = cv2.imread(str(src), cv2.IMREAD_GRAYSCALE)
    if im is None:
        sys.exit(f"cannot read image: {src}")
    out.mkdir(parents=True, exist_ok=True)

    big = cv2.GaussianBlur(cv2.resize(im, None, fx=4, fy=4, interpolation=cv2.INTER_LANCZOS4), (0, 0), 3)
    ink = ((big < 128) * 255).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(ink)
    comps = [i for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] > a.min_area]
    if not comps:
        sys.exit("no black shapes found: the symbol must be dark on a light background")
    keep = np.isin(lab, comps)
    ys, xs = np.where(keep)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    scale, cx, cy = a.height / (y1 - y0), (x0 + x1) / 2, (y0 + y1) / 2

    def norm(pts):
        p = pts.astype(np.float64)
        p[:, 0] = (p[:, 0] - cx) * scale + 500
        p[:, 1] = (p[:, 1] - cy) * scale + 500
        return p

    paths, polys = {}, {}
    for k, i in enumerate(sorted(comps, key=lambda i: stats[i, cv2.CC_STAT_TOP]), 1):
        m = ((lab == i) * 255).astype(np.uint8)
        c, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        c = max(c, key=cv2.contourArea)[:, 0, :]
        p = smooth(resample(norm(c), a.nodes * 4), 2.2)[::4]
        paths[f"piece-{k}"], polys[f"piece-{k}"] = bezier(p), p
    if a.negative:
        # close hairline gaps so a shape held BETWEEN pieces becomes an enclosed hole, then trace the holes
        closed = cv2.morphologyEx((keep * 255).astype(np.uint8), cv2.MORPH_CLOSE,
                                  cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (61, 61)))
        c, h = cv2.findContours(closed, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
        holes = [] if h is None else [cc for cc, hh in zip(c, h[0]) if hh[3] != -1 and cv2.contourArea(cc) > 3000]
        for k, hole in enumerate(sorted(holes, key=cv2.contourArea, reverse=True), 1):
            p = smooth(resample(norm(hole[:, 0, :]), a.nodes * 2), 1.2)[::4]
            paths[f"negative-{k}"], polys[f"negative-{k}"] = bezier(p), p

    if a.names:
        names = [s.strip() for s in a.names.split(",") if s.strip()]
        if len(names) != len(paths):
            sys.exit(f"--names gave {len(names)} names for {len(paths)} pieces ({', '.join(paths)})")
        paths = dict(zip(names, paths.values()))
        polys = dict(zip(names, polys.values()))

    allp = np.vstack(list(polys.values()))
    pad = 30
    lo, hi = allp.min(0) - pad, allp.max(0) + pad
    vb = [round(float(lo[0])), round(float(lo[1])), round(float(hi[0] - lo[0])), round(float(hi[1] - lo[1]))]
    (out / "mark-paths.json").write_text(json.dumps({"viewBox": vb, "paths": paths}, indent=1), encoding="utf-8")

    pv = np.full((1000, 1000, 3), (224, 236, 243), np.uint8)
    negatives = {k for k in paths if k.startswith("negative")} if not a.names else set()
    for name, p in polys.items():
        col = (65, 164, 217) if name in negatives else (14, 13, 18)
        cv2.fillPoly(pv, [p.round().astype(np.int32)], col, lineType=cv2.LINE_AA)
    cv2.imwrite(str(out / "mark-preview.png"), pv)
    print("pieces:", ", ".join(paths), "| viewBox", vb)


if __name__ == "__main__":
    main()
