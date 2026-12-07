"""Single source of truth for "Founder at the desk": shots, the pencil strokes, story beats.

Imported by the Blender scene builder, the sketch-page renderer and the audio mixer, so the pencil
tip in 3D, the graphite line on the page and the scratch of the pencil share one clock.
Pure standard library (Blender's Python imports it as-is). Run it to print the shot list.
The founder is Sami, a fictional character (see docs/FICTIONAL-BRANDS.md in the repository).
"""
import math

FPS = 24
RES = (3840, 2160)
BRAND = dict(name="Lumora", tagline="Ideas, built in light.",
             ink="#11141B", paper="#F6F4EF", accent="#5B8CFF", warm="#F2B84B",
             font_regular="Inter-Regular.ttf", font_bold="Inter-Bold.ttf")
VIEW_TRANSFORM = "AgX"

SHOTS = [
    ("S01_page",     0,    96,   "Golden hour. Sami studies a blank page; the companion rolls a pencil to Sami's feet."),
    ("S02_idea",     96,   156,  "Close-up. Sami looks down at the pencil, then up: the idea arrives."),
    ("S03_draw",     156,  228,  "Sami draws the plan, the pencil carried like a staff."),
    ("S03b_tip",     228,  276,  "Macro on the graphite tip laying down a line."),
    ("S04_plan",     276,  324,  "Top view of the finished plan. Sami walks round to the front."),
    ("S05_rise",     324,  444,  "One strike of the staff on the page. Three pillars rise out of the drawing."),
    ("S06_crane",    444,  588,  "The desk lamp becomes a crane and carries the logo across, the companion riding it."),
    ("S07_seat",     588,  660,  "Macro. The logo seats on the pillars; the camera drifts up its face."),
    ("S08_night",    660,  768,  "Dusk to night. The lamp clicks on and washes the gate; Sami stands before it."),
    ("S09_sunrise",  768,  900,  "Sunrise, low and wide. Sami walks out through the gate, the companion behind."),
    ("S10_proud",    900,  1008, "Hero. Sami looks up at it, turns to us, smiles and waves."),
    ("S11_endcard",  1008, 1116, "2D end card: exact logo + tagline."),
]
SHOT = {n: (a, b) for n, a, b, _ in SHOTS}
CG_END = SHOT["S11_endcard"][0]
TOTAL = SHOTS[-1][2]
LAST_CAM = "S10_proud"

# ---- layout shared by geometry, drawing and cameras (metres, desk top z = 0) ---------------
PAD_C = (-0.04, -0.03)
PAD_W, PAD_D, PAD_T = 0.40, 0.27, 0.008
GATE_Y = PAD_C[1] + 0.045
PILLAR_X = [PAD_C[0] - 0.11, PAD_C[0], PAD_C[0] + 0.11]
PILLAR_NAMES = ["RESEARCH", "DESIGN", "BUILD"]      # engraved up each shaft; short words read best
SQ = 0.017                                          # half-size of a pillar footprint on the plan


def _square(cx):
    y = GATE_Y
    return [(cx - SQ, y - SQ), (cx + SQ, y - SQ), (cx + SQ, y + SQ), (cx - SQ, y + SQ), (cx - SQ, y - SQ)]


def _arc(cx, cy, r, n=10):
    """Half circle from left to right, bulging toward the gate (+Y): the logo's arch, drawn."""
    return [(cx + r * math.cos(math.pi * (1 - k / n)), cy + r * math.sin(math.pi * (1 - k / n))) for k in range(n + 1)]


SIGN_C = (PAD_C[0], GATE_Y - 0.094)                 # where the little sign of the logo is drawn, in front of the gate
# (first frame, last frame, polyline in world x/y on the page)
STROKES = [
    (160, 200, [(PAD_C[0] - 0.145, GATE_Y), (PAD_C[0] + 0.145, GATE_Y)]),          # ground line
    (206, 228, _square(PILLAR_X[2])),            # the ground line ends on the right, so the squares go right to left
    (234, 256, _square(PILLAR_X[1])),
    (262, 284, _square(PILLAR_X[0])),
    (289, 297, _arc(SIGN_C[0], SIGN_C[1], 0.026)),                                  # the arch...
    (299, 302, [(SIGN_C[0], SIGN_C[1] + 0.004), (SIGN_C[0], SIGN_C[1] + 0.015)]),  # ...and the spark inside it
]
DRAW_START, DRAW_END = STROKES[0][0], STROKES[-1][1]


def _smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def _length(pts):
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


def point_at(pts, s):
    """Point at arc length s along a polyline."""
    for a, b in zip(pts, pts[1:]):
        d = math.dist(a, b)
        if s <= d:
            k = s / d if d else 0
            return (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
        s -= d
    return pts[-1]


def progress(frame):
    """Fraction drawn of every stroke at this frame (the page renderer draws exactly this)."""
    return [_smooth((frame - a) / (b - a)) for a, b, _ in STROKES]


def tip(frame):
    """Pencil tip at this frame: (x, y, lift above the page, pen_down)."""
    if frame <= STROKES[0][0]:
        x, y = STROKES[0][2][0]
        return x, y, 0.004, False
    for i, (a, b, pts) in enumerate(STROKES):
        if a <= frame <= b:
            x, y = point_at(pts, _smooth((frame - a) / (b - a)) * _length(pts))
            return x, y, 0.0, True
        nxt = STROKES[i + 1] if i + 1 < len(STROKES) else None
        if nxt and b < frame < nxt[0]:
            u = (frame - b) / (nxt[0] - b)
            p, q = pts[-1], nxt[2][0]
            k = _smooth(u)
            return p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k, 0.006 * math.sin(math.pi * u), False
    x, y = STROKES[-1][2][-1]
    return x, y, 0.004, False


# keyboard layout of the laptop prop (scene_build reads it)
ROWS = ["`1234567890-=", "qwertyuiop[]\\", "asdfghjkl;'", "zxcvbnm,./"]
ROW_OFFSET = [0.0, 1.5, 1.8, 2.3]

# ---- story beats (frames) ------------------------------------------------------------------
ROLL0, ROLL1 = 8, 64               # the companion rolls the pencil in
TAP = 334                          # the staff strikes the page
RISE = [340, 364, 388]             # pillars rise, left to right
RISE_LEN = 24
HOOK = 472                         # the crane hook reaches the logo slab
LIFT0, LIFT1 = 476, 500
SWING0, SWING1 = 500, 556
SEAT = 600                         # slab lands on the pillars
RELEASE = 608
LAMP_ON = 716

# ---- light clock: 0 golden hour, 1 dusk, 2 night, 3 sunrise --------------------------------
TIME_KEYS = [(0, 0.0), (588, 0.25), (672, 0.5), (700, 1.0), (726, 2.0), (768, 2.0), (769, 3.0), (CG_END, 3.25)]

if __name__ == "__main__":
    for n, a, b, d in SHOTS:
        print(f"{n:13s} {a:5d}-{b:5d}  {(b - a) / FPS:4.1f}s  {d}")
    print("total %.1fs (%d frames, %d in 3D), drawing %d-%d" % (TOTAL / FPS, TOTAL, CG_END, DRAW_START, DRAW_END))
