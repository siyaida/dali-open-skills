"""Choreography, props and cameras for "Claude builds the logo" (run inside Blender).

Everything is evaluated as a pure function of the film frame and baked to linear keyframes, so the
result is deterministic and every channel shares the timeline in film.py.
"""
import bpy, math
from math import radians, sin, cos, pi, exp
from mathutils import Vector, Matrix
import film
import scene_build as SB
from lib_anim import Bake, smooth, ease_out, linear, track, face, frame_of, bake_lights, bake_cameras, hold_at_cuts

S = film.SHOT
V = Vector

LAP = frame_of(SB.LAPTOP["pos"], SB.LAPTOP["yaw"])
LOG = frame_of(SB.LOGO["pos"], SB.LOGO["yaw"])
lap = lambda x, y, z=0.0: LAP @ Vector((x, y, z))
logo = lambda x, y, z=0.0: LOG @ Vector((x, y, z))
KEY_TOP = SB.LAPTOP["t"] + 0.0004 + SB.LAPTOP["key_h"]


def key_local(name):
    Lp = SB.LAPTOP
    left = -14.5 * Lp["pitch"] / 2
    if name == "space":
        return Vector((left + 7.25 * Lp["pitch"], Lp["rows_y"][4], KEY_TOP))
    for r, row in enumerate(film.ROWS):
        if name in row:
            return Vector((left + (film.ROW_OFFSET[r] + row.index(name) + 0.5) * Lp["pitch"], Lp["rows_y"][r], KEY_TOP))
    raise KeyError(name)


def key_world(name):
    return LAP @ key_local(name)


def lamp_energy(f):
    d = f - film.LAMP_ON
    if d < 0 or f >= S["S10_sunrise"][0]:
        return 0.0
    return {0: 16.0, 1: 4.0, 2: 22.0}.get(d, 26.0)          # the bulb stutters on


# ------------------------------------------------------------------------------------------
# keyboard
# ------------------------------------------------------------------------------------------
PRESS = {-1: 0.45, 0: 1.0, 1: 0.9, 2: 0.8, 3: 0.3}


def key_press(name, f):
    p = 0.0
    for fr, ch in film.TYPING:
        if film.key_for_char(ch) == name:
            p = max(p, PRESS.get(f - fr, 0.0))
    return p


def bake_keys(B, C, frames):
    used = {film.key_for_char(ch) for _, ch in film.TYPING}
    for name in used:
        o = C["laptop"]["keys"][name]
        rest = o.location.copy()
        for f in frames:
            if film.TYPE_START - 3 <= f <= film.TYPE_END + 6:
                B.set(o, "location", f, (rest.x, rest.y, rest.z - SB.LAPTOP["travel"] * key_press(name, f)))


# ------------------------------------------------------------------------------------------
# logo pieces, pencil seesaw
# ------------------------------------------------------------------------------------------
EMERGE, EMERGE_LEN = film.EMERGE, film.EMERGE_LEN
FALL0, FALL1, STOMP, SEAT = film.FALL0, film.FALL1, film.STOMP, film.SEAT
REST_W = Vector((0.380, -0.103, 0.0045))        # where the fallen piece lies, on the pencil tip
PROP = radians(9)


def rest_local():
    return LOG.inverted() @ REST_W


def struggle_lift(f):
    """Tilt (radians) of the fallen piece while the companion strains under it."""
    if 598 <= f <= 628:
        t = (f - 598) / 26
        if t <= 1:
            return -radians(9) * smooth(t) * (1 + 0.08 * sin(f * 2.4))
        return -radians(9) * max(0.0, 1 - (f - 624) / 2.5)
    return 0.0


def bake_logo(B, C, frames):
    pcs = C["logo"]["pieces"]
    missing = [n for n in list(EMERGE) if n not in pcs]
    if missing:
        raise SystemExit("film.EMERGE names pieces the traced logo does not have: %s (pieces: %s)" % (missing, list(pcs)))
    for name, p in pcs.items():
        o = p["obj"]
        f0 = EMERGE.get(name, EMERGE[film.LETTERS[-1]])
        for f in frames:
            if name == film.FALLER:
                continue
            t = (f - f0) / EMERGE_LEN
            k = smooth(t) + 0.035 * sin(pi * min(1, max(0, t))) * (1 if t < 1 else 0)
            B.set(o, "location", f, p["hidden"].lerp(p["home"], min(k, 1.03)))
    # the faller: emerge -> overshoot -> fall -> rest on the pencil tip -> (struggle) -> launch -> seat
    a = pcs[film.FALLER]; o = a["obj"]
    home, hid = a["home"], a["hidden"]
    rest = rest_local()
    out = home + Vector((0, -0.016, 0))                     # pushed too far out of the stone
    for f in frames:
        rot = Vector((0, 0, 0))
        if f < FALL0:
            t = (f - EMERGE[film.FALLER]) / (FALL0 - EMERGE[film.FALLER])
            loc = hid.lerp(out, smooth(t) ** 0.8 if t > 0 else 0)
        elif f <= FALL1:
            t = (f - FALL0) / (FALL1 - FALL0)
            loc = out.lerp(rest, t)
            loc.z = out.z + (rest.z - out.z) * t * t                 # gravity
            rot = Vector((radians(-90 - 360) * t, PROP * t + radians(10) * sin(pi * t), 0))
        elif f < STOMP:
            d = f - FALL1                                              # small settle bounce
            bounce = 0.004 * abs(sin(d * 1.3)) * exp(-d * 0.9)
            loc = rest + Vector((0, 0, bounce))
            lift = struggle_lift(f)
            rot = Vector((radians(-90) + lift, PROP, radians(-4)))
            loc = loc + Vector((0, 0, abs(lift) * 0.022))
        elif f <= SEAT:
            t = (f - STOMP) / (SEAT - STOMP)
            k = ease_out(t)
            loc = rest.lerp(home, k) + Vector((0, -0.05 * sin(pi * t) ** 0.8, 0.045 * sin(pi * t)))
            rot = Vector((radians(-90 - 360) * (1 - k), PROP * (1 - k), radians(-4) * (1 - k)))
        else:
            d = f - SEAT
            loc = home + Vector((0, -0.0012 * exp(-d * 0.7) * cos(d * 2.2), 0))
        if FALL0 <= f <= FALL1:
            rot.z = radians(-4) * ((f - FALL0) / (FALL1 - FALL0))
        B.set(o, "location", f, loc); B.set(o, "rotation_euler", f, rot)
    # pencil seesaw; tidied away on the sunrise cut so it is not a stray bar in the hero shots
    piv = C["props"]["pencil_pivot"]
    lo, hi = C["props"]["pencil_low_angle"], C["props"]["pencil_high_angle"]
    TIDY = S["S10_sunrise"][0]
    home_p, home_e = piv.location.copy(), C["props"]["eraser"].location.copy()
    for f in frames:
        tidy = f >= TIDY
        B.set(piv, "location", f, (0.722, -0.215, 0.0165 + 0.0036) if tidy else home_p)
        B.set(C["props"]["eraser"], "location", f, (0.585, -0.285, 0.006) if tidy else home_e)
        if tidy:
            B.set(piv, "rotation_euler", f, (0, 0, radians(76)))
            continue
        if f < STOMP:
            ang = lo + (radians(1.2) * exp(-(f - FALL1) * 0.6) * sin((f - FALL1) * 2.0) if f >= FALL1 else 0)
        else:
            d = f - STOMP
            ang = hi + (lo - hi) * max(0.0, 1 - d / 2.0) + radians(2.5) * exp(-d * 0.5) * abs(sin(d * 1.1)) * (1 if d >= 2 else 0)
        B.set(piv, "rotation_euler", f, (0, ang, 0))


# ------------------------------------------------------------------------------------------
# the companion
# ------------------------------------------------------------------------------------------
def claude_script():
    """Returns (moves, tracks, extras). moves: (f0, f1, kind, p0, p1, hop_height)."""
    PALM = lap(0.090, -0.072, SB.LAPTOP["t"])
    FRONT = lap(0.090, -0.150, 0.0)
    P0 = Vector((-0.045, -0.185, 0.0))
    mv = []
    mv.append((110, 138, "walk", P0, FRONT, 0))
    mv.append((141, 150, "hop", FRONT, PALM, 0.022))
    prev = PALM                                                     # typing hops
    for i, (f, ch) in enumerate(film.TYPING):
        tgt = key_world(film.key_for_char(ch))
        slow = i < film.SLOW_CHARS
        f0 = f - (6 if i == 0 else 5 if slow else film.FAST_STEP)
        d = (tgt - prev).length
        mv.append((f0, f, "hop", prev, tgt, (0.007 + 0.25 * d) if slow else 0.0035))
        prev = tgt
    mv.append((313, 320, "hop", prev, key_world("space"), 0.012))
    mv.append((323, 331, "hop", key_world("space"), PALM, 0.012))
    mv.append((398, 405, "hop", PALM, PALM, 0.010))
    mv.append((407, 413, "hop", PALM, PALM, 0.007))
    # S06: on the desk, trot to the stone
    D1 = lap(0.20, -0.13, 0.0); WATCH = Vector((0.135, -0.045, 0.0))
    mv.append((432, 433, "walk", D1, D1, 0))
    mv.append((434, 468, "walk", D1, WATCH, 0))
    mv.append((486, 492, "hop", WATCH, WATCH, 0.008))
    BACK = WATCH + Vector((-0.012, -0.02, 0))
    mv.append((571, 576, "hop", WATCH, BACK, 0.012))
    # S07: the struggle (between the plinth and the fallen spark, facing camera)
    PUSH = Vector((REST_W.x + 0.002, REST_W.y + 0.036, 0.0))
    mv.append((576, 577, "walk", PUSH + Vector((-0.03, 0.01, 0)), PUSH + Vector((-0.03, 0.01, 0)), 0))
    mv.append((580, 594, "walk", PUSH + Vector((-0.03, 0.01, 0)), PUSH, 0))
    IDEA = PUSH + Vector((-0.012, 0.012, 0))
    mv.append((627, 631, "hop", PUSH, IDEA, 0.004))
    mv.append((652, 656, "hop", IDEA, IDEA, 0.009))
    RUNUP = Vector((0.215, -0.062, 0.0))
    mv.append((656, 667, "walk", IDEA, RUNUP, 0))
    END_HI = Vector((0.30 - 0.108, -0.105, 0.0156 + 0.108 * sin(math.asin(0.0156 / 0.060)) + 0.0036))
    END_LO = Vector((0.30 - 0.108, -0.105, 0.0072))
    mv.append((670, STOMP, "hop", RUNUP, END_HI, 0.045))
    mv.append((STOMP, STOMP + 2, "drop", END_HI, END_LO, 0))
    CHEER = Vector((0.20, -0.070, 0.0))
    mv.append((684, 690, "hop", END_LO, CHEER, 0.012))
    mv.append((696, 702, "hop", CHEER, CHEER, 0.012))
    mv.append((704, 710, "hop", CHEER, CHEER, 0.009))
    # S09: polishing on the plinth ledge, in front of a letter
    ph = SB.LOGO["plinth"][2]
    POL = logo(-0.052, -0.012, ph)
    mv.append((720, 721, "walk", POL, POL, 0))
    NAP = logo(-0.105, -0.028, ph)
    mv.append((893, 902, "walk", POL, NAP, 0))
    # S11: down to the desk, stand proud beside the sculpture
    DOWN = logo(-0.15, -0.115, 0.0); PROUD = logo(-0.165, -0.125, 0.0)
    mv.append((1058, 1066, "hop", NAP, DOWN, 0.012))
    mv.append((1068, 1086, "walk", DOWN, PROUD, 0))

    slab_c = logo(0, 0.02, 0.12)
    scr_c = lap(0, 0.135, 0.11)
    yaw_lap = SB.LAPTOP["yaw"] + pi                       # facing the screen
    yaw_log = SB.LOGO["yaw"]
    yaw_type = yaw_lap - radians(62)                      # typing: three-quarters toward the macro camera
    T = {}
    T["yaw"] = [(0, radians(25)), (78, radians(25)), (92, face(P0, scr_c)), (108, face(P0, FRONT)), (150, face(FRONT, PALM)), (158, yaw_lap), (176, yaw_lap), (186, yaw_type),
                (308, yaw_type), (316, yaw_lap + radians(150)), (324, yaw_lap + radians(170)), (336, yaw_lap + 2 * pi),
                (416, yaw_lap + 2 * pi), (429, yaw_lap + 2 * pi + radians(-95)),
                (431, face(D1, WATCH)), (460, face(D1, WATCH)), (470, face(WATCH, slab_c)), (576, face(WATCH, slab_c)),
                (577, radians(-60)), (590, radians(-60)), (596, radians(0)), (640, radians(0)), (650, radians(55)),
                (656, face(IDEA, RUNUP)), (667, face(RUNUP, END_HI)), (680, face(RUNUP, END_HI)), (692, face(CHEER, slab_c)),
                (719, face(CHEER, slab_c)), (720, yaw_log + pi), (890, yaw_log + pi), (902, yaw_log + radians(8)),
                (1044, yaw_log + radians(8)), (1054, yaw_log + radians(-35)), (1066, face(DOWN, PROUD)), (1084, face(DOWN, PROUD)),
                (1096, yaw_log + radians(22))]
    # pitch: + looks up
    T["pitch"] = [(0, -6), (80, -6), (94, 10), (108, 0), (150, 0), (156, 18), (166, 18), (176, 4), (300, 4), (336, 4), (352, 24), (416, 24), (430, 6),
                  (464, 0), (474, 20), (568, 20), (573, -4), (590, -4), (598, -16), (624, -16), (628, 0), (640, -8), (650, 8), (658, 0), (680, 0),
                  (692, 28), (719, 28), (720, 16), (888, 16), (896, 30), (904, 0), (1010, 0), (1040, 0), (1054, 26), (1058, 0), (1088, 0), (1098, 14),
                  (1112, 14), (1124, 4)]
    T["sit"] = [(0, 1), (92, 1), (104, 0), (626, 0), (630, 0.7), (642, 0.7), (648, 0), (900, 0), (910, 1), (1034, 1), (1044, 0), (1116, 0), (1130, 1)]
    T["arm_fwd"] = [(0, 0), (592, 0), (598, 70), (624, 70), (628, 0), (719, 0), (720, 115), (888, 115), (894, 0), (1090, 0)]
    T["arm_out"] = [(0, 0), (396, 0), (400, 55), (412, 55), (418, 0), (484, 0), (488, 50), (494, 0), (690, 0), (696, 70), (712, 70), (719, 0),
                    (1088, 0), (1098, 38), (1112, 38), (1122, 6)]
    T["squint"] = [(0, 1), (1126, 1), (1136, 0.5)]
    T["cloth"] = [(0, 0), (719, 0), (720, 1), (892, 1), (893, 0)]
    T["stretch"] = [(0, 0), (1090, 0), (1100, 0.10), (1112, 0.10), (1122, 0)]
    T["lean"] = [(0, 0), (1118, 0), (1132, 7)]
    X = dict(closed=[(0, 60), (902, 1008)],
             blinks=[70, 100, 132, 168, 262, 346, 380, 426, 452, 500, 540, 588, 646, 651, 700, 716, 760, 846, 880, 1016, 1022, 1070, 1104, 1142],
             strain=[(598, 626)], pant=[(630, 644)], wipe=[(842, 888)], yawn=[(896, 904)])
    return mv, T, X


def claude_pose(f, mv, T, X):
    cur = None
    for m in mv:
        if m[0] <= f:
            cur = m
    if cur is None:
        cur = (0, 0, "hold", mv[0][3], mv[0][3], 0)
    f0, f1, kind, p0, p1, h = cur
    t = 1.0 if f >= f1 else (f - f0) / max(1, f1 - f0)
    pos = Vector(p1) if t >= 1 else None
    air, phase, since_land = 0.0, 0.0, 99
    if t < 1:
        if kind == "walk":
            k = smooth(t)
            pos = Vector(p0).lerp(p1, k)
            phase = (Vector(p1) - Vector(p0)).length * k / 0.011
        elif kind == "hop":
            pos = Vector(p0).lerp(p1, t)
            pos.z += 4 * h * t * (1 - t)
            air = sin(pi * t)
        else:
            pos = Vector(p0).lerp(p1, t)
    elif kind in ("hop", "drop"):
        since_land = f - f1
    nxt = next((m for m in mv if m[0] > f and m[2] == "hop"), None)          # anticipation before the next hop
    crouch = 0.14 * (1 - (nxt[0] - f - 1) / 2) if nxt and nxt[0] - f <= 2 and t >= 1 else 0.0
    if film.TYPE_START <= f <= film.TYPE_END + 3 and t >= 1:                   # the key under the feet dips
        last = None
        for fr, ch in film.TYPING:
            if fr <= f:
                last = ch
        if last:
            pos.z -= SB.LAPTOP["travel"] * key_press(film.key_for_char(last), f)
    sz = 1.0 + 0.16 * air - crouch
    if since_land < 5:
        sz -= 0.22 * (1 - since_land / 5) ** 2
    pitch = track(T["pitch"], f); sit = track(T["sit"], f)
    bob = 0.0007 * abs(sin(pi * phase)) if phase else 0.0
    roll = radians(4) * sin(pi * phase) if phase else 0.0
    dx = 0.0
    arm_f, arm_o = track(T["arm_fwd"], f), track(T["arm_out"], f)
    for a, b in X["strain"]:
        if a <= f <= b:
            dx += 0.00035 * sin(f * 2.6); pitch += 2.0 * sin(f * 1.9)
    for a, b in X["pant"]:
        if a <= f <= b:
            sz *= 1 + 0.05 * sin((f - a) * 1.5)
    wipe_arm = 0.0
    for a, b in X["wipe"]:
        if a <= f <= b:
            w = sin((f - a) * 0.75)
            dx += 0.0035 * w; roll += radians(5) * w; wipe_arm = 14 * sin((f - a) * 1.5)
    for a, b in X["yawn"]:
        if a <= f <= b:
            sz *= 1 + 0.10 * sin(pi * (f - a) / (b - a))
    sz *= 1 + track(T["stretch"], f)
    sxy = 1 / math.sqrt(max(0.3, sz))
    eye = track(T["squint"], f)
    for a, b in X["closed"] + X["yawn"]:
        if a <= f <= b:
            eye = 0.08
    for bf in X["blinks"]:
        if 0 <= f - bf <= 1:
            eye = 0.08
    return dict(pos=pos, yaw=track(T["yaw"], f), sz=sz, sxy=sxy, pitch=pitch, roll=roll + radians(track(T["lean"], f)), sit=sit, bob=bob, dx=dx,
                air=air, phase=phase, eye=eye, arm_f=arm_f + wipe_arm, arm_o=arm_o, cloth=track(T["cloth"], f, ease=linear))


def bake_claude(B, C, frames):
    cl = C["claude"]
    mv, T, X = claude_script()
    c = SB.CL
    C["claude_pos"] = {}
    focus = C.setdefault("focus", {}).setdefault("claude", {})
    for f in frames:
        p = claude_pose(f, mv, T, X)
        C["claude_pos"][f] = p["pos"].copy()
        focus[f] = p["pos"] + Vector((0, 0, 0.012))
        B.set(cl["root"], "location", f, p["pos"])
        B.set(cl["root"], "rotation_euler", f, (0, 0, p["yaw"]))
        drop = c["leg_h"] * 0.92 * p["sit"]
        bz = c["leg_h"] + (c["bh"] / 2) * p["sz"] - drop + p["bob"]
        B.set(cl["body"], "location", f, (p["dx"], 0, bz))
        B.set(cl["body"], "scale", f, (p["sxy"], p["sxy"], p["sz"]))
        B.set(cl["body"], "rotation_euler", f, (-radians(p["pitch"]), p["roll"], 0))
        for i, leg in enumerate(cl["legs"]):
            pair = (i in (0, 3))
            lift = 0.0022 * max(0.0, sin(pi * p["phase"] + (0 if pair else pi))) if p["phase"] else 0.0
            lift += 0.0018 * p["air"]
            base = leg.get("rest_z")
            if base is None:
                base = leg.location.z; leg["rest_z"] = base
            B.set(leg, "location", f, (leg.location.x, leg.location.y, base + lift - drop * 0.35))
        for i, arm in enumerate(cl["arms"]):
            sx = -1 if i == 0 else 1
            fwd = p["arm_f"] if i == 1 or p["arm_f"] < 100 else p["arm_f"] * 0.15     # only the right arm polishes
            B.set(arm, "rotation_euler", f, (-radians(fwd), -sx * radians(p["arm_o"]), 0))
        for e in cl["eyes"]:
            B.set(e, "scale", f, (0.0019, 0.0014, 0.0033 * p["eye"]))
        s = p["cloth"]
        B.set(cl["cloth"], "scale", f, (s, s, s))


# ------------------------------------------------------------------------------------------
# cameras: shot -> [(frame, position, target, lens_mm, fstop, focus)]; focus None = target distance
# Framing is tuned per logo in the look-dev loop (contact sheets), not by guesswork.
# ------------------------------------------------------------------------------------------
def cam_keys(C):
    K = {}
    a, b = S["S01_discover"]; K["S01_discover"] = [(a, V((0.12, -0.98, 0.27)), V((-0.02, 0.0, 0.085)), 40, 4.0, "claude"),
                                                   (b, V((0.05, -0.74, 0.20)), V((-0.04, 0.0, 0.080)), 40, 4.0, "claude")]
    a, b = S["S02_climb"];    K["S02_climb"] = [(a, V((0.06, -0.56, 0.085)), V((-0.10, -0.12, 0.035)), 55, 3.2, "claude"),
                                                (b, V((0.02, -0.50, 0.080)), V((-0.17, -0.06, 0.045)), 55, 3.2, "claude")]
    a, b = S["S03_keys"];     K["S03_keys"] = [(a, lap(0.30, 0.005, 0.075), lap(-0.02, 0.045, 0.022), 65, 9.0, "claude"),
                                               (b, lap(0.28, 0.030, 0.070), lap(-0.02, 0.050, 0.022), 65, 9.0, "claude")]
    a, b = S["S04_screen"];   K["S04_screen"] = [(a, lap(0.030, -0.330, 0.150), lap(-0.012, 0.135, 0.118), 50, 4.0, None),
                                                 (b, lap(0.010, -0.290, 0.142), lap(-0.012, 0.135, 0.118), 50, 4.0, None)]
    a, b = S["S05_design"];   K["S05_design"] = [(a, lap(0.175, -0.300, 0.062), lap(0.025, 0.135, 0.090), 50, 5.6, None),
                                                 (b, lap(0.165, -0.270, 0.060), lap(0.025, 0.135, 0.090), 50, 5.6, None)]
    a, b = S["S06_construct"]; K["S06_construct"] = [(a, V((0.13, -0.60, 0.14)), V((0.33, 0.10, 0.085)), 40, 4.0, None),
                                                     (b, V((0.19, -0.50, 0.12)), V((0.33, 0.10, 0.085)), 40, 4.0, None)]
    a, b = S["S07_struggle"]; K["S07_struggle"] = [(a, V((0.40, -0.36, 0.075)), V((0.375, -0.085, 0.020)), 55, 5.6, "claude"),
                                                   (640, V((0.39, -0.37, 0.078)), V((0.370, -0.085, 0.020)), 55, 5.6, "claude"),
                                                   (668, V((0.30, -0.54, 0.090)), V((0.285, -0.090, 0.030)), 55, 5.6, "claude"),
                                                   (STOMP, V((0.30, -0.55, 0.090)), V((0.285, -0.090, 0.032)), 55, 5.6, "claude"),
                                                   (SEAT, V((0.27, -0.66, 0.080)), V((0.295, 0.03, 0.098)), 47, 5.6, None),
                                                   (b, V((0.27, -0.63, 0.082)), V((0.295, 0.03, 0.098)), 47, 5.6, None)]
    a, b = S["S08_macro"];    K["S08_macro"] = [(a, logo(-0.225, -0.105, 0.122), logo(-0.115, 0.012, 0.114), 70, 6.3, None),
                                                (b, logo(-0.030, -0.115, 0.150), logo(0.045, 0.012, 0.140), 70, 6.3, None)]
    a, b = S["S09_night"];    K["S09_night"] = [(a, logo(-0.215, -0.215, 0.060), logo(-0.040, 0.0, 0.052), 50, 3.5, "claude"),
                                                (b, logo(-0.200, -0.195, 0.062), logo(-0.045, 0.0, 0.054), 50, 3.5, "claude")]
    a, b = S["S10_sunrise"];  K["S10_sunrise"] = [(a, logo(-0.215, -0.205, 0.007), logo(0.0, 0.0, 0.135), 18, 8.0, None),
                                                  (b, logo(-0.150, -0.225, 0.020), logo(0.0, 0.0, 0.128), 18, 8.0, None)]
    a, b = S["S11_proud"];    K["S11_proud"] = [(a, logo(-0.10, -0.80, 0.070), logo(-0.050, 0.0, 0.092), 42, 5.6, None),
                                                (b, logo(-0.10, -0.72, 0.078), logo(-0.050, 0.0, 0.094), 42, 5.6, None)]
    return K


def ecu_keys(C, f):
    """S03b: extreme close-up that tracks the companion's feet across the keys (target averaged over +/-5 frames)."""
    ps = [C["claude_pos"][g] for g in range(f - 5, f + 6) if g in C["claude_pos"]]
    c = sum(ps, Vector()) / len(ps)
    tgt = Vector((c.x, c.y, c.z + 0.016))
    off = Matrix.Rotation(SB.LAPTOP["yaw"], 3, 'Z') @ Vector((0.170, -0.085, 0.048))
    return tgt + off, tgt


def animate(C, frames=None):
    bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    frames = set(frames) if frames is not None else set(range(film.CG_END))
    order = sorted(frames)
    B = Bake()
    bake_lights(B, C, order, lamp_energy)
    bake_keys(B, C, order)
    bake_logo(B, C, order)
    bake_claude(B, C, order)
    K = cam_keys(C)
    a, b = S["S03b_ecu"]
    K["S03b_ecu"] = [(f,) + ecu_keys(C, f) + (90, 9.0, None) for f in range(a, b) if f in frames]
    bake_cameras(B, C, frames, K)
    n = B.flush()
    hold_at_cuts()                            # keys before a cut hold, so motion blur never smears across it
    return n
