"""Turn a brand logo into clean vector pieces for the 3D sculpture, the screens and the end card.

  python scripts/01_trace_logo.py                          # first .svg in assets/logo_src, else first .png
  python scripts/01_trace_logo.py --svg assets/logo_src/lumora-mark.svg
  python scripts/01_trace_logo.py --png assets/logo_src/logo.png --min-stroke 8

SVG (preferred). Every filled <path>, <polygon>, <rect>, <circle> or <ellipse> becomes one piece:
  id -> piece name, data-group -> material group (default: its fill colour),
  data-finish -> lacquer | metal | satin (default lacquer). Path commands M L H V C S Q T A Z
  (absolute and relative) and transforms on elements and groups are supported. Strokes, masks,
  clip paths and text are not: convert them to filled paths in your vector editor first.
PNG (fallback). A crisp, large raster (1500 px or more, transparent or flat background). Each
  connected region becomes a piece, pieces are grouped by colour, and fine line art thinner than
  --min-stroke pixels is dropped and listed, so you can decide with the user whether it is sculpted
  or only shown flat on the end card.

Writes  assets/logo_traced.json   pieces (outlines + holes), groups, colours, finishes, art bounds
        assets/logo_traced.svg    flat vector of exactly the traced pieces (screens, end card)
        renders/qc/logo_trace_compare.png   PNG mode: source vs trace overlay (IoU printed)
        renders/qc/logo_trace_preview.png   flat colour preview of the trace
SVG mode needs only the Python standard library; PNG mode and the QC images need opencv-python + numpy.
"""
import argparse, glob, json, math, os, re, sys
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FINISHES = ("lacquer", "metal", "satin")
ARC_STEP = math.radians(6)        # flattening: at most 6 degrees of arc per segment
CURVE_TOL = 0.25                  # flattening tolerance for Bezier curves, in SVG user units


# ------------------------------------------------------------------------------------------
# colour helpers
# ------------------------------------------------------------------------------------------
NAMED = {"black": "#000000", "white": "#ffffff", "red": "#ff0000", "green": "#008000", "blue": "#0000ff",
         "gray": "#808080", "grey": "#808080", "navy": "#000080", "orange": "#ffa500", "gold": "#ffd700"}


def parse_color(s):
    s = (s or "").strip().lower()
    s = NAMED.get(s, s)
    if re.fullmatch(r"#[0-9a-f]{3}", s):
        return [int(c * 2, 16) for c in s[1:]]
    if re.fullmatch(r"#[0-9a-f]{6}", s):
        return [int(s[i:i + 2], 16) for i in (1, 3, 5)]
    m = re.fullmatch(r"rgba?\(([^)]*)\)", s)
    if m:
        p = [x.strip() for x in m.group(1).split(",")][:3]
        return [round(float(x[:-1]) * 2.55) if x.endswith("%") else int(float(x)) for x in p]
    return None


def hexc(c):
    return "#%02x%02x%02x" % tuple(int(v) for v in c)


# ------------------------------------------------------------------------------------------
# geometry helpers
# ------------------------------------------------------------------------------------------
def area(pts):
    return 0.5 * sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]))


def inside(pt, poly):
    x, y = pt
    c = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            c = not c
    return c


def clean(pts, eps=1e-6):
    """Drop duplicate and collinear points; return None when nothing area-like is left."""
    out = []
    for p in pts:
        if not out or math.dist(p, out[-1]) > eps:
            out.append(p)
    if len(out) > 1 and math.dist(out[0], out[-1]) <= eps:
        out.pop()
    changed = True
    while changed and len(out) > 3:
        changed = False
        for i in range(len(out)):
            a, b, c = out[i - 1], out[i], out[(i + 1) % len(out)]
            cross = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
            if abs(cross) < 1e-9 * max(1.0, math.dist(a, c) ** 2):
                out.pop(i); changed = True
                break
    return out if len(out) >= 3 and abs(area(out)) > 1e-9 else None


def mark_holes(polys):
    """Even-odd: a ring inside an odd number of other rings of the same piece is a hole."""
    res = []
    for i, p in enumerate(polys):
        depth = sum(1 for j, q in enumerate(polys) if j != i and inside(p[0], q))
        res.append({"hole": depth % 2 == 1, "pts": [[round(x, 3), round(y, 3)] for x, y in p]})
    return res


# ------------------------------------------------------------------------------------------
# SVG
# ------------------------------------------------------------------------------------------
def mat_mul(m, n):
    a, b, c, d, e, f = m
    a2, b2, c2, d2, e2, f2 = n
    return (a * a2 + c * b2, b * a2 + d * b2, a * c2 + c * d2, b * c2 + d * d2, a * e2 + c * f2 + e, b * e2 + d * f2 + f)


def parse_transform(s):
    m = (1, 0, 0, 1, 0, 0)
    for name, args in re.findall(r"(matrix|translate|scale|rotate|skewX|skewY)\s*\(([^)]*)\)", s or ""):
        v = [float(x) for x in re.split(r"[\s,]+", args.strip()) if x]
        if name == "matrix":
            t = tuple(v[:6])
        elif name == "translate":
            t = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0)
        elif name == "scale":
            t = (v[0], 0, 0, v[1] if len(v) > 1 else v[0], 0, 0)
        elif name == "rotate":
            r = math.radians(v[0]); cs, sn = math.cos(r), math.sin(r)
            t = (cs, sn, -sn, cs, 0, 0)
            if len(v) == 3:
                t = mat_mul(mat_mul((1, 0, 0, 1, v[1], v[2]), t), (1, 0, 0, 1, -v[1], -v[2]))
        elif name == "skewX":
            t = (1, 0, math.tan(math.radians(v[0])), 1, 0, 0)
        else:
            t = (1, math.tan(math.radians(v[0])), 0, 1, 0, 0)
        m = mat_mul(m, t)
    return m


def apply(m, p):
    a, b, c, d, e, f = m
    return (a * p[0] + c * p[1] + e, b * p[0] + d * p[1] + f)


TOKEN = re.compile(r"[MmLlHhVvCcSsQqTtAaZz]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")


def _bezier(pts_out, p0, ctrl, p3):
    """Append a flattened quadratic (one control) or cubic (two controls) Bezier, excluding p0."""
    poly = [p0] + ctrl + [p3]
    n = max(2, min(64, int(math.ceil(math.sqrt(sum(math.dist(a, b) for a, b in zip(poly, poly[1:])) / CURVE_TOL)))))
    for i in range(1, n + 1):
        t = i / n
        if len(ctrl) == 1:
            q = ctrl[0]
            pts_out.append(tuple((1 - t) ** 2 * p0[k] + 2 * (1 - t) * t * q[k] + t * t * p3[k] for k in (0, 1)))
        else:
            q, r = ctrl
            pts_out.append(tuple((1 - t) ** 3 * p0[k] + 3 * (1 - t) ** 2 * t * q[k] + 3 * (1 - t) * t * t * r[k] + t ** 3 * p3[k] for k in (0, 1)))


def _arc(pts_out, p0, rx, ry, phi, large, sweep, p1):
    """SVG elliptical arc (spec F.6.5 endpoint-to-centre conversion), flattened, excluding p0."""
    if math.dist(p0, p1) < 1e-12:
        return
    rx, ry = abs(rx), abs(ry)
    if rx < 1e-12 or ry < 1e-12:
        pts_out.append(p1); return
    cp, sp = math.cos(phi), math.sin(phi)
    dx, dy = (p0[0] - p1[0]) / 2, (p0[1] - p1[1]) / 2
    x1, y1 = cp * dx + sp * dy, -sp * dx + cp * dy
    lam = x1 * x1 / (rx * rx) + y1 * y1 / (ry * ry)
    if lam > 1:
        rx, ry = rx * math.sqrt(lam), ry * math.sqrt(lam)
    num = rx * rx * ry * ry - rx * rx * y1 * y1 - ry * ry * x1 * x1
    den = rx * rx * y1 * y1 + ry * ry * x1 * x1
    k = math.sqrt(max(0.0, num / den)) * (-1 if large == sweep else 1)
    cx1, cy1 = k * rx * y1 / ry, -k * ry * x1 / rx
    cx, cy = cp * cx1 - sp * cy1 + (p0[0] + p1[0]) / 2, sp * cx1 + cp * cy1 + (p0[1] + p1[1]) / 2
    ang = lambda ux, uy: math.atan2(uy, ux)
    t0 = ang((x1 - cx1) / rx, (y1 - cy1) / ry)
    dt = ang((-x1 - cx1) / rx, (-y1 - cy1) / ry) - t0
    if sweep and dt < 0:
        dt += 2 * math.pi
    elif not sweep and dt > 0:
        dt -= 2 * math.pi
    n = max(2, int(math.ceil(abs(dt) / ARC_STEP)))
    for i in range(1, n + 1):
        t = t0 + dt * i / n
        x, y = rx * math.cos(t), ry * math.sin(t)
        pts_out.append((cp * x - sp * y + cx, sp * x + cp * y + cy))


def path_to_polys(d):
    toks = TOKEN.findall(d or "")
    polys, cur, i = [], [], 0
    pos = start = (0.0, 0.0)
    last_ctrl, cmd, prev = None, None, None

    def num():
        nonlocal i
        v = float(toks[i]); i += 1
        return v

    def flag():
        # arc flags may be packed without separators ("a5 5 0 011 10 10")
        nonlocal i
        t = toks[i]
        if t in ("0", "1"):
            i += 1
            return int(t)
        toks[i] = t[1:]
        return int(t[0])

    while i < len(toks):
        if re.fullmatch(r"[A-Za-z]", toks[i]):
            cmd = toks[i]; i += 1
        elif cmd is None:
            raise ValueError("path data does not start with a command")
        rel = cmd.islower()
        c = cmd.upper()
        ox, oy = pos if rel else (0.0, 0.0)
        if c == "Z":
            if cur:
                polys.append(cur)
            cur, pos, last_ctrl = [], start, None
            prev = "Z"
            continue
        if c == "M":
            if cur:
                polys.append(cur)
            pos = (ox + num(), oy + num()); start = pos; cur = [pos]
            cmd = "l" if rel else "L"          # implicit lineto after the first pair
            last_ctrl = None
        elif c == "L":
            pos = (ox + num(), oy + num()); cur.append(pos); last_ctrl = None
        elif c == "H":
            pos = ((pos[0] if rel else 0) + num(), pos[1]); cur.append(pos); last_ctrl = None
        elif c == "V":
            pos = (pos[0], (pos[1] if rel else 0) + num()); cur.append(pos); last_ctrl = None
        elif c in "CS":
            if c == "C":
                c1 = (ox + num(), oy + num())
            else:
                c1 = (2 * pos[0] - last_ctrl[0], 2 * pos[1] - last_ctrl[1]) if prev in "CS" and last_ctrl else pos
            c2 = (ox + num(), oy + num()); p = (ox + num(), oy + num())
            _bezier(cur, pos, [c1, c2], p); pos, last_ctrl = p, c2
        elif c in "QT":
            if c == "Q":
                q = (ox + num(), oy + num())
            else:
                q = (2 * pos[0] - last_ctrl[0], 2 * pos[1] - last_ctrl[1]) if prev in "QT" and last_ctrl else pos
            p = (ox + num(), oy + num())
            _bezier(cur, pos, [q], p); pos, last_ctrl = p, q
        elif c == "A":
            rx, ry, rot = num(), num(), num()
            large, sweep = flag(), flag()
            p = (ox + num(), oy + num())
            _arc(cur, pos, rx, ry, math.radians(rot), large, sweep, p); pos, last_ctrl = p, None
        prev = c
    if cur:
        polys.append(cur)
    return polys


def ellipse_poly(cx, cy, rx, ry):
    n = max(24, int(math.ceil(2 * math.pi / ARC_STEP)))
    return [(cx + rx * math.cos(2 * math.pi * k / n), cy + ry * math.sin(2 * math.pi * k / n)) for k in range(n)]


def shape_polys(tag, el):
    f = lambda k, d=0.0: float(re.sub(r"[a-z%]+$", "", el.get(k, str(d))) or d)
    if tag == "path":
        return path_to_polys(el.get("d"))
    if tag == "polygon":
        v = [float(x) for x in re.split(r"[\s,]+", (el.get("points") or "").strip()) if x]
        return [list(zip(v[0::2], v[1::2]))]
    if tag == "circle":
        return [ellipse_poly(f("cx"), f("cy"), f("r"), f("r"))]
    if tag == "ellipse":
        return [ellipse_poly(f("cx"), f("cy"), f("rx"), f("ry"))]
    if tag == "rect":
        x, y, w, h = f("x"), f("y"), f("width"), f("height")
        rx = f("rx", f("ry", 0)); ry = f("ry", rx)
        rx, ry = min(rx, w / 2), min(ry, h / 2)
        if rx <= 0:
            return [[(x, y), (x + w, y), (x + w, y + h), (x, y + h)]]
        d = (f"M{x + rx},{y} H{x + w - rx} A{rx},{ry} 0 0 1 {x + w},{y + ry} V{y + h - ry} A{rx},{ry} 0 0 1 {x + w - rx},{y + h} "
             f"H{x + rx} A{rx},{ry} 0 0 1 {x},{y + h - ry} V{y + ry} A{rx},{ry} 0 0 1 {x + rx},{y} Z")
        return path_to_polys(d)
    return []


def style_of(el):
    st = dict(el.attrib)
    for kv in (el.get("style") or "").split(";"):
        if ":" in kv:
            k, v = kv.split(":", 1)
            st[k.strip()] = v.strip()
    return st


def trace_svg(path):
    tree = ET.parse(path)
    root = tree.getroot()
    strip = lambda t: t.split("}")[-1]
    vb = [float(x) for x in re.split(r"[\s,]+", (root.get("viewBox") or "").strip()) if x]
    if len(vb) != 4:
        w = float(re.sub(r"[a-z%]+$", "", root.get("width", "1000"))); h = float(re.sub(r"[a-z%]+$", "", root.get("height", "1000")))
        vb = [0, 0, w, h]
    grads = {}
    for el in root.iter():
        if strip(el.tag) in ("linearGradient", "radialGradient") and el.get("id"):
            cs = [parse_color(style_of(s).get("stop-color")) for s in el if strip(s.tag) == "stop"]
            cs = [c for c in cs if c]
            if cs:
                grads[el.get("id")] = [round(sum(c[k] for c in cs) / len(cs)) for k in range(3)]
    parts, warns, used = {}, [], set()
    skip = {"defs", "clipPath", "mask", "symbol", "title", "desc", "metadata", "style", "pattern", "marker"}

    def walk(el, m, inh):
        tag = strip(el.tag)
        if tag in skip:
            return
        st = style_of(el)
        if st.get("display") == "none" or st.get("visibility") == "hidden":
            return
        m = mat_mul(m, parse_transform(el.get("transform")))
        inh = dict(inh)
        for k in ("fill", "fill-rule", "data-group", "data-finish", "opacity", "fill-opacity"):
            if k in st:
                inh[k] = st[k]
        if tag in ("text", "use", "image", "line", "polyline"):
            warns.append(f"<{tag}> skipped (convert to a filled path)")
        if tag in ("path", "polygon", "rect", "circle", "ellipse"):
            fill = inh.get("fill", "#000000")
            if fill == "none":
                warns.append(f"<{tag} id={el.get('id')}> has no fill (stroke only?) - skipped")
                return
            g = re.fullmatch(r"url\(#([^)]+)\)", fill)
            col = grads.get(g.group(1)) if g else parse_color(fill)
            if g:
                warns.append(f"{el.get('id') or tag}: gradient fill flattened to its average colour")
            if col is None:
                warns.append(f"{el.get('id') or tag}: unreadable fill {fill!r}, using black"); col = [0, 0, 0]
            polys = [clean([apply(m, p) for p in poly]) for poly in shape_polys(tag, el)]
            polys = [[(x - vb[0], y - vb[1]) for x, y in p] for p in polys if p]
            if not polys:
                return
            name = re.sub(r"[^A-Za-z0-9_]+", "_", el.get("id") or f"{tag}{len(parts) + 1}")
            while name in used:
                name += "_b"
            used.add(name)
            finish = inh.get("data-finish", "lacquer")
            if finish not in FINISHES:
                warns.append(f"{name}: unknown finish {finish!r}, using lacquer"); finish = "lacquer"
            parts[name] = {"group": inh.get("data-group") or hexc(col).lstrip("#"), "rgb": col, "finish": finish,
                           "polys": mark_holes(polys)}
        for ch in el:
            walk(ch, m, inh)

    walk(root, (1, 0, 0, 1, 0, 0), {})
    if not parts:
        sys.exit("no filled shapes found in " + path)
    return parts, vb[2], vb[3], warns, None


# ------------------------------------------------------------------------------------------
# PNG
# ------------------------------------------------------------------------------------------
def trace_png(path, min_stroke, merge, min_area_frac, bg_tol):
    import cv2, numpy as np
    img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if img is None:
        sys.exit("cannot read " + path)
    if img.ndim == 2:
        img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    H, W = img.shape[:2]
    warns = []
    if max(W, H) < 1000:
        warns.append(f"small raster ({W}x{H}): edges will be soft. Look for a vector first (SVG, or a PDF: PyMuPDF page.get_drawings()).")
    rgb = img[..., :3]
    if img.shape[2] == 4 and img[..., 3].min() < 250:
        mask = (img[..., 3] > 128).astype(np.uint8)
    else:
        border = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]])
        bg = np.median(border, axis=0)
        mask = (np.linalg.norm(rgb.astype(float) - bg, axis=2) > bg_tol).astype(np.uint8)
    n, lab, st, cen = cv2.connectedComponentsWithStats(mask, 8)
    dt = cv2.distanceTransform(mask, cv2.DIST_L2, 5)
    lab_img = cv2.cvtColor(rgb, cv2.COLOR_BGR2LAB).astype(float)
    comps, dropped = [], []
    for i in range(1, n):
        x, y, w, h, a = st[i]
        comp = (lab == i).astype(np.uint8)
        width = 2 * float(dt[comp > 0].max())
        if a < min_area_frac * W * H:
            dropped.append(f"speck at {x},{y} ({a} px)"); continue
        if width < min_stroke:
            dropped.append(f"fine line art at {x},{y} {w}x{h} (stroke {width:.1f} px)"); continue
        core = cv2.erode(comp, np.ones((5, 5), np.uint8))
        if core.sum() < 20:
            core = comp
        b, g, r = np.median(rgb[core > 0], axis=0)
        comps.append(dict(mask=comp, rgb=[int(r), int(g), int(b)], lab=np.median(lab_img[core > 0], axis=0), x=x, y=y, area=a))
    if not comps:
        sys.exit("nothing left to trace: lower --min-stroke or check the background")
    groups = []                                           # [(lab, [comp...])]
    for c in sorted(comps, key=lambda c: -c["area"]):
        for g in groups:
            if np.linalg.norm(g[0] - c["lab"]) < merge:
                g[1].append(c); break
        else:
            groups.append((c["lab"], [c]))
    for gi, (_, members) in enumerate(groups, 1):
        for c in members:
            c["group"] = f"color{gi}"
    UP, EPS = 4, 3.0

    def trace(m):
        big = cv2.resize(m * 255, (W * UP, H * UP), interpolation=cv2.INTER_CUBIC)
        big = (cv2.GaussianBlur(big, (0, 0), UP * 0.9) > 127).astype(np.uint8)
        cnts, hier = cv2.findContours(big, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
        out = []
        for c, hh in zip(cnts, hier[0]):
            if cv2.contourArea(c) < 40 * UP * UP:
                continue
            c = cv2.approxPolyDP(c, EPS, True).reshape(-1, 2).astype(float) / UP
            out.append({"hole": bool(hh[3] != -1), "pts": c.round(2).tolist()})
        return out

    parts = {}
    for k, c in enumerate(sorted(comps, key=lambda c: (c["x"], c["y"])), 1):
        parts[f"p{k:02d}"] = {"group": c["group"], "rgb": c["rgb"], "finish": "lacquer", "polys": trace(c["mask"])}
    if dropped:
        warns.append("dropped (decide with the user whether these are sculpted or shown flat only):\n    " + "\n    ".join(dropped))
    src = np.zeros((H, W), np.uint8)
    for c in comps:
        src |= c["mask"]
    return parts, W, H, warns, src


# ------------------------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--svg", help="vector logo (preferred)")
    ap.add_argument("--png", help="raster logo (fallback)")
    ap.add_argument("--min-stroke", type=float, default=6.0, help="PNG: drop line art thinner than this many px (default 6)")
    ap.add_argument("--merge", type=float, default=18.0, help="PNG: merge colours closer than this Lab distance (default 18)")
    ap.add_argument("--min-area", type=float, default=0.0002, help="PNG: drop specks smaller than this fraction of the image")
    ap.add_argument("--bg-tolerance", type=float, default=40.0, help="PNG without alpha: colour distance from the background")
    ap.add_argument("--finish", action="append", default=[], metavar="GROUP=FINISH",
                    help="override a group's finish, e.g. --finish warm=metal (lacquer|metal|satin)")
    a = ap.parse_args()
    P = lambda p: p if os.path.isabs(p) else os.path.join(ROOT, p)
    src_dir = os.path.join(ROOT, "assets", "logo_src")
    if not a.svg and not a.png:
        svgs = sorted(glob.glob(os.path.join(src_dir, "*.svg"))); pngs = sorted(glob.glob(os.path.join(src_dir, "*.png")))
        if svgs:
            a.svg = svgs[0]
        elif pngs:
            a.png = pngs[0]
        else:
            sys.exit("put the logo (SVG preferred, else a large PNG) in assets/logo_src/ or pass --svg/--png")
    if a.svg:
        parts, W, H, warns, src = trace_svg(P(a.svg)); source = a.svg
    else:
        parts, W, H, warns, src = trace_png(P(a.png), a.min_stroke, a.merge, a.min_area, a.bg_tolerance); source = a.png
    for kv in a.finish:
        g, f = kv.split("=", 1)
        if f not in FINISHES:
            sys.exit(f"finish must be one of {FINISHES}")
        for p in parts.values():
            if p["group"] == g:
                p["finish"] = f
    colors, finish = {}, {}
    for p in parts.values():
        colors.setdefault(p["group"], p["rgb"]); finish.setdefault(p["group"], p["finish"])
    pts = [pt for p in parts.values() for q in p["polys"] for pt in q["pts"]]
    x0 = min(x for x, _ in pts); x1 = max(x for x, _ in pts); y0 = min(y for _, y in pts); y1 = max(y for _, y in pts)
    for p in parts.values():
        px = [pt for q in p["polys"] for pt in q["pts"]]
        bx0, by0 = min(x for x, _ in px), min(y for _, y in px)
        p["bbox"] = [round(bx0, 2), round(by0, 2), round(max(x for x, _ in px) - bx0, 2), round(max(y for _, y in px) - by0, 2)]
    out = {"source": os.path.basename(source), "width": W, "height": H, "art_bbox": [x0, y0, x1, y1],
           "colors": colors, "finish": finish, "parts": parts}
    os.makedirs(os.path.join(ROOT, "assets"), exist_ok=True)
    with open(os.path.join(ROOT, "assets", "logo_traced.json"), "w", encoding="utf-8") as f:
        json.dump(out, f)
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0:.2f} {y0:.2f} {x1 - x0:.2f} {y1 - y0:.2f}" '
           f'width="{x1 - x0:.2f}" height="{y1 - y0:.2f}">']
    for name, p in parts.items():
        d = " ".join("M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in q["pts"]) + "Z" for q in p["polys"])
        svg.append(f'<path id="{name}" data-group="{p["group"]}" fill="{hexc(p["rgb"])}" fill-rule="evenodd" d="{d}"/>')
    svg.append("</svg>")
    with open(os.path.join(ROOT, "assets", "logo_traced.svg"), "w", encoding="utf-8") as f:
        f.write("\n".join(svg))

    print("source:", source)
    print("pieces (%d):" % len(parts), ", ".join(f"{n}[{p['group']}]" for n, p in parts.items()))
    print("groups:", ", ".join(f"{g} {hexc(c)} {finish[g]}" for g, c in colors.items()))
    nv = sum(len(q["pts"]) for p in parts.values() for q in p["polys"])
    print("vertices: %d   holes: %d   art %.1f x %.1f (aspect %.2f:1)" % (
        nv, sum(q["hole"] for p in parts.values() for q in p["polys"]), x1 - x0, y1 - y0, (x1 - x0) / max(1e-9, y1 - y0)))
    for w in warns:
        print("NOTE:", w)
    try:
        import cv2, numpy as np
    except ImportError:
        print("(opencv-python + numpy not installed: QC images skipped)")
        return
    S = 2 if max(W, H) < 3000 else 1
    qc = os.path.join(ROOT, "renders", "qc"); os.makedirs(qc, exist_ok=True)
    ras = np.zeros((int(H * S) + 1, int(W * S) + 1), np.uint8)
    prev = np.full(ras.shape + (3,), 255, np.uint8)
    for p in parts.values():
        piece = np.zeros_like(ras)
        for q in p["polys"]:
            ring = np.zeros_like(ras)
            cv2.fillPoly(ring, [np.round(np.array(q["pts"]) * S).astype(np.int32)], 255)
            piece ^= ring                                              # even-odd
        ras |= piece
        prev[piece > 0] = p["rgb"][::-1]
    cv2.imwrite(os.path.join(qc, "logo_trace_preview.png"), prev)
    if src is not None:
        src2 = cv2.resize(src * 255, (ras.shape[1], ras.shape[0]), interpolation=cv2.INTER_NEAREST)
        inter = ((ras > 0) & (src2 > 0)).sum(); union = ((ras > 0) | (src2 > 0)).sum()
        vis = np.full(ras.shape + (3,), 255, np.uint8)
        vis[(src2 > 0) & (ras > 0)] = (120, 120, 120)
        vis[(src2 > 0) & (ras == 0)] = (0, 0, 255)                   # red: in the source, missing from the trace
        vis[(src2 == 0) & (ras > 0)] = (255, 140, 0)                 # blue: in the trace, not in the source
        cv2.imwrite(os.path.join(qc, "logo_trace_compare.png"), vis)
        print("silhouette IoU: %.4f  (aim for 0.98 or better; look at renders/qc/logo_trace_compare.png)" % (inter / union))
    print("wrote assets/logo_traced.json, assets/logo_traced.svg, renders/qc/")


if __name__ == "__main__":
    main()
