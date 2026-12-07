"""Choreography, crane, pencil and cameras for "Founder at the desk" (run inside Blender).

Everything is a pure function of the film frame (film.py), baked to linear keyframes by lib_anim.Bake.
"""
import bpy, math
from math import radians, sin, cos, pi, exp
from mathutils import Vector, Matrix
import film
import scene_build as SB
import story_build as ST
from lib_anim import Bake, smooth, ease_out, linear, track, face, rz, actor_move, bake_lights, bake_claude, bake_cameras, unwrap, nearest_turn, hold_at_cuts

V = Vector
S = film.SHOT
Z0 = ST.Z0
GATE = V((film.PAD_C[0], film.GATE_Y, Z0))
PH = SB.LOGO["plinth"][2]

# places (on the page unless noted)
F0 = V((-0.04, 0.078, Z0))
P_WATCH = V((-0.165, -0.100, Z0))
P_DIR = V((-0.150, -0.112, Z0))
P_NIGHT = V((-0.03, -0.105, Z0))
B_START = V((0.015, 0.085, Z0))
P_OUT = V((0.015, -0.085, Z0))
P_HERO = V((0.02, -0.10, Z0))
C_SIT = V((0.135, -0.125, Z0))
PEN_R = 0.0036


# ------------------------------------------------------------------------------------------
# crane + slab
# ------------------------------------------------------------------------------------------
def theta(f):
    return track([(0, ST.TH_SLAB), (film.SWING0, ST.TH_SLAB), (film.SWING1, ST.TH_GATE), (636, ST.TH_GATE), (690, ST.TH_NIGHT),
                  (S["S09_sunrise"][0] - 1, ST.TH_NIGHT), (S["S09_sunrise"][0], ST.TH_PARK + 2 * pi)], f)


def slab_state(f, slab_h):
    """-> (centre xy as Vector, bottom z, yaw)."""
    yaw0 = SB.LOGO["yaw"]
    if f < film.LIFT0:
        return ST.SLAB_C0.copy(), PH, yaw0
    hi = ST.PILLAR_TOP + 0.036
    if f <= film.LIFT1:
        return ST.SLAB_C0.copy(), PH + (hi - PH) * smooth((f - film.LIFT0) / (film.LIFT1 - film.LIFT0)), yaw0 + radians(1.5) * sin((f - film.LIFT0) * 0.5)
    if f <= film.SWING1:
        t = (f - film.SWING0) / (film.SWING1 - film.SWING0)
        c = ST.head_at(theta(f)); c.z = 0
        sway = radians(5) * sin((f - film.SWING0) * 0.33) * (1 - 0.6 * t)
        return c, hi, yaw0 * (1 - smooth(t)) + sway
    c = V((GATE.x, GATE.y, 0))
    if f < film.SEAT:
        z = track([(film.SWING1, hi), (S["S07_seat"][0], ST.PILLAR_TOP + 0.010), (film.SEAT, ST.PILLAR_TOP)], f, ease=linear)
        return c, z, radians(1.2) * sin((f - film.SWING1) * 0.3) * (1 - (f - film.SWING1) / (film.SEAT - film.SWING1))
    d = f - film.SEAT
    return c, ST.PILLAR_TOP + 0.0007 * exp(-d * 0.9) * abs(sin(d * 1.4)), 0.0


def line_len(f, slab_h):
    """Length of the crane line below the lamp head."""
    top = ST.HEAD_Z - 0.03
    _, bottom, _ = slab_state(f, slab_h)
    reach = top - (bottom + slab_h)
    rest = 0.045
    if f < 450:
        return rest
    if f < film.HOOK:
        return rest + (reach - rest) * smooth((f - 450) / (film.HOOK - 450))
    if f <= film.RELEASE:
        return reach
    return reach + (rest - reach) * smooth((f - film.RELEASE) / 18)


def lamp_energy(f):
    d = f - film.LAMP_ON
    if d < 0 or f >= S["S09_sunrise"][0]:
        return 0.0
    return {0: 12.0, 1: 3.0, 2: 16.0}.get(d, 20.0)


def bake_crane(B, C, frames):
    cr, lg = C["crane"], C["logo"]
    slab_h = lg["slab_top"] - PH
    focus = C.setdefault("focus", {}).setdefault("slab", {})
    for f in frames:
        th = theta(f)
        head = ST.head_at(th)
        B.set(cr["pivot"], "rotation_euler", f, (0, 0, th))
        B.set(cr["head"], "location", f, head)
        lit = film.LAMP_ON - 26 <= f < S["S09_sunrise"][0]
        aim = (V((GATE.x, GATE.y - 0.02, ST.PILLAR_TOP + slab_h * 0.45)) - head) if lit else V((0, 0, -1))
        k = smooth((f - (film.LAMP_ON - 26)) / 20) if lit else 0.0
        d = V((0, 0, -1)).lerp(aim.normalized(), k).normalized()
        B.set(cr["head"], "rotation_quaternion", f, d.to_track_quat('-Z', 'Y'))
        L = line_len(f, slab_h)
        top = head + V((0, 0, -0.03))
        B.set(cr["line"], "location", f, top); B.set(cr["line"], "scale", f, (1, 1, L))
        B.set(cr["hook"], "location", f, top + V((0, 0, -L)))
        c, bottom, yaw = slab_state(f, slab_h)
        root_xy = c - rz(yaw, (0, ST.SLAB_Y, 0))
        B.set(lg["root"], "location", f, (root_xy.x, root_xy.y, bottom - PH))
        B.set(lg["root"], "rotation_euler", f, (0, 0, yaw))
        focus[f] = V((c.x, c.y - 0.02, bottom + slab_h / 2))


def bake_pillars(B, C, frames):
    for p, f0 in zip(C["pillars"], film.RISE):
        for f in frames:
            t = (f - f0) / film.RISE_LEN
            k = smooth(t) + (0.03 * sin(pi * t) if 0 < t < 1 else 0)
            B.set(p["root"], "location", f, p["down"].lerp(p["up"], min(k, 1.02)))


# ------------------------------------------------------------------------------------------
# the founder (Sami)
# ------------------------------------------------------------------------------------------
def draw_body(f):
    """While drawing, Sami glides behind the pencil tip, facing the camera (target averaged over +/-9 frames)."""
    n, acc = 0, V((0, 0, 0))
    for g in range(f - 9, f + 10):
        x, y, _, _ = film.tip(g)
        acc += V((x, y, 0)); n += 1
    c = acc / n
    return V((c.x + 0.010, c.y + 0.037, Z0))


DRAW_A, DRAW_B = S["S03_draw"][0], 304
F_MOVES = [(0, 1, "walk", F0, F0, 0), (DRAW_B, 322, "walk", draw_body(DRAW_B), P_WATCH, 0), (S["S06_crane"][0], S["S06_crane"][0] + 1, "walk", P_DIR, P_DIR, 0),
           (S["S08_night"][0], S["S08_night"][0] + 1, "walk", P_NIGHT, P_NIGHT, 0), (S["S09_sunrise"][0], S["S09_sunrise"][0] + 1, "walk", B_START, B_START, 0),
           (786, 846, "walk", B_START, P_OUT, 0), (S["S10_proud"][0], S["S10_proud"][0] + 1, "walk", P_HERO, P_HERO, 0)]


def founder_pose(f, slab_h):
    if DRAW_A <= f < DRAW_B:
        pos, phase = draw_body(f), (f - DRAW_A) * 0.35
        x, y, _, _ = film.tip(f)
        yaw = max(-0.6, min(0.6, face(pos, V((x, y, Z0)))))
    else:
        a = actor_move(f, F_MOVES, step=0.009)
        pos, phase = a["pos"], a["phase"]
        slab_c, _, _ = slab_state(f, slab_h)
        yaw = track(unwrap([(0, 0.0), (155, 0.0), (DRAW_B, 0.0), (306, face(draw_body(DRAW_B), P_WATCH)), (318, face(draw_body(DRAW_B), P_WATCH)),
                     (328, face(P_WATCH, GATE)), (408, face(P_WATCH, GATE)), (426, face(P_WATCH, ST.SLAB_C0)), (443, face(P_WATCH, ST.SLAB_C0)),
                     (444, face(P_DIR, ST.SLAB_C0)), (film.SWING0, face(P_DIR, ST.SLAB_C0)), (film.SWING1, face(P_DIR, GATE) + 2 * pi * 0),
                     (659, face(P_DIR, GATE)), (660, face(P_NIGHT, GATE)), (767, face(P_NIGHT, GATE)), (768, 0.0), (850, 0.0), (872, radians(-24)),
                     (899, radians(-24)), (900, pi), (926, pi), (948, radians(8)), (1008, radians(8))]), f)
        if film.SWING0 < f < film.SWING1:                      # follow the load with the whole body
            yaw = face(P_DIR, slab_c)
    walking = phase and not (DRAW_A <= f < DRAW_B)
    g = lambda keys: track(keys, f)
    head_pitch = g([(0, -22), (60, -22), (72, -34), (96, -34), (112, -34), (128, 6), (155, 6), (156, -30), (300, -30), (310, 0), (328, 4), (340, 10),
                    (392, 30), (408, 30), (424, 8), (443, 8), (444, 12), (476, 12), (500, 30), (556, 34), (588, 26), (659, 26), (660, 30), (740, 30),
                    (756, 22), (767, 22), (768, 0), (846, 0), (866, 20), (899, 20), (900, 34), (924, 34), (946, 2), (976, 2), (984, -8), (992, 2), (1008, 2)])
    head_yaw = g([(0, -16), (30, 14), (60, -4), (70, 22), (112, 22), (128, 0), (155, 0), (444, 0), (1008, 0)])
    armR_f = g([(0, -22), (155, -22), (156, 60), (323, 60), (327, 62), (332, 84), (334, 58), (443, 58), (444, 0), (476, 0), (500, 55), (556, 62),
                (588, 20), (659, 20), (660, -22), (767, -22), (768, 0), (1008, 0)])
    armL_f = g([(0, -22), (155, -22), (156, -10), (408, -10), (424, 86), (443, 86), (470, 86), (478, 20), (500, 55), (556, 62), (588, 20), (659, 20),
                (660, -22), (767, -22), (768, 0), (1008, 0)])
    armR_o = g([(0, 0), (500, 0), (520, 26), (556, 30), (588, 8), (659, 8), (660, 0), (948, 0), (958, 128), (990, 128), (1000, 10), (1008, 10)])
    armL_o = g([(0, 0), (500, 0), (520, 26), (556, 30), (588, 8), (659, 8), (660, 0), (1008, 0)])
    if 958 <= f <= 990:
        armR_o += 13 * sin((f - 958) * 0.8)                    # a small wave
    if walking:
        armR_f += 16 * sin(pi * phase); armL_f -= 16 * sin(pi * phase)
    lean = g([(0, 4), (155, 4), (156, 9), (300, 9), (310, 0), (327, 0), (332, -5), (334, 6), (340, 0), (1008, 0)])
    roll = radians(3.5) * sin(pi * phase) if phase else 0.0
    bob = 0.0006 * abs(sin(pi * phase)) if phase else 0.0
    smile = g([(0, 0.85), (120, 0.85), (134, 1.25), (155, 1.25), (156, 1.0), (392, 1.0), (404, 1.2), (600, 1.2), (846, 1.1), (868, 1.3), (1008, 1.3)])
    brow = g([(0, 0), (120, 0), (130, 0.0007), (150, 0.0004), (156, 0), (388, 0), (400, 0.0006), (440, 0), (1008, 0)])
    eye = 1.0
    for bf in (20, 66, 112, 148, 196, 262, 312, 352, 420, 466, 532, 596, 688, 722, 800, 852, 930, 962, 996):
        if 0 <= f - bf <= 1:
            eye = 0.1
    if 868 <= f <= 899 or f >= 964:
        eye = min(eye, 0.72)                                   # smiling eyes
    return dict(pos=pos, yaw=yaw, lean=lean, roll=roll, bob=bob, head_pitch=head_pitch, head_yaw=head_yaw, armR_f=armR_f, armL_f=armL_f,
                armR_o=armR_o, armL_o=armL_o, smile=smile, brow=brow, eye=eye)


def bake_founder(B, C, frames):
    fo = C["founder"]
    slab_h = C["logo"]["slab_top"] - PH
    focus = C.setdefault("focus", {}).setdefault("founder", {})
    C["founder_pose"] = {}
    brow_z = [b.location.z for b in fo["brows"]]
    prev = None
    for f in frames:
        p = founder_pose(f, slab_h)
        if prev is not None:
            p["yaw"] = nearest_turn(p["yaw"], prev)
        prev = p["yaw"]
        C["founder_pose"][f] = p
        focus[f] = p["pos"] + V((0, 0, fo["head_c"]))
        B.set(fo["root"], "location", f, p["pos"])
        B.set(fo["root"], "rotation_euler", f, (0, 0, p["yaw"]))
        B.set(fo["body"], "location", f, (0, 0, p["bob"]))
        B.set(fo["body"], "rotation_euler", f, (radians(p["lean"]), p["roll"], 0))
        B.set(fo["head"], "rotation_euler", f, (-radians(p["head_pitch"]) * 0.8, 0, radians(p["head_yaw"])))
        B.set(fo["arms"]["R"], "rotation_euler", f, (-radians(p["armR_f"]), radians(p["armR_o"]), 0))
        B.set(fo["arms"]["L"], "rotation_euler", f, (-radians(p["armL_f"]), -radians(p["armL_o"]), 0))
        for e in fo["eyes"]:
            B.set(e, "scale", f, (0.0016, 0.0010, 0.0023 * p["eye"]))
        for b, z in zip(fo["brows"], brow_z):
            B.set(b, "location", f, (b.location.x, b.location.y, z + p["brow"]))
        B.set(fo["smile"], "scale", f, (p["smile"], 1, 0.75 + 0.35 * p["smile"]))


# ------------------------------------------------------------------------------------------
# the pencil
# ------------------------------------------------------------------------------------------
ROLL_X0, ROLL_X1, ROLL_YC = 0.150, F0.x + 0.0165 + PEN_R + 0.0008, 0.020


def roll_x(f):
    if f <= film.ROLL0:
        return ROLL_X0
    if f <= film.ROLL1:
        return ROLL_X0 + (ROLL_X1 - ROLL_X0) * ease_out((f - film.ROLL0) / (film.ROLL1 - film.ROLL0)) ** 0.9
    d = f - film.ROLL1
    return ROLL_X1 + 0.004 * (1 - exp(-d * 0.35))             # a small roll back off the hem


def bake_pencil(B, C, frames):
    pen = C["pencil"]
    focus = C.setdefault("focus", {}).setdefault("tip", {})
    for f in frames:
        spin = 0.0
        if f < DRAW_A:
            x = roll_x(f)
            tip = V((x, ROLL_YC - 0.085, Z0 + PEN_R)); d = V((0, 1, 0)); spin = -(x - ROLL_X0) / PEN_R
        elif f < S["S06_crane"][0]:
            p = C["founder_pose"][f]
            hand = p["pos"] + rz(p["yaw"], (-0.0186, -0.027, 0.045))
            if f < DRAW_B:
                x, y, lift, _ = film.tip(f)
                tip = V((x, y, Z0 + lift))
            else:
                up = track([(DRAW_B, 0.006), (323, 0.006), (327, 0.006), (332, 0.016), (film.TAP, 0.0), (film.TAP + 2, 0.0025), (film.TAP + 4, 0.0), (443, 0.0)], f, ease=linear)
                tip = p["pos"] + rz(p["yaw"], (-0.0186, -0.0215, 0)) + V((0, 0, up))
            d = (hand - tip).normalized()
        else:
            tip = V((film.PAD_C[0] - 0.165, film.PAD_C[1] + film.PAD_D / 2 - 0.036, Z0 + PEN_R)); d = V((1, 0, 0))
        q = d.to_track_quat('Z', 'Y') @ Matrix.Rotation(spin, 3, 'Z').to_quaternion()
        B.set(pen, "location", f, tip); B.set(pen, "rotation_quaternion", f, q)
        focus[f] = tip


# ------------------------------------------------------------------------------------------
# the companion
# ------------------------------------------------------------------------------------------
def claude_script(C):
    y_push = 0.045
    cx = lambda f: V((roll_x(f) + PEN_R + 0.017, y_push, Z0))
    back = V((ROLL_X1 + 0.052, y_push - 0.01, Z0))
    ride = lambda f: ST.head_at(theta(f)) + V((0, 0, 0.0535))
    c0 = V((0.055, 0.105, Z0)); c1 = V((0.058, 0.035, Z0)); c2 = V((0.062, -0.030, Z0)); c3 = V((0.072, -0.092, Z0))
    mv = [(0, film.ROLL1 + 1, "path", cx, None, 0), (film.ROLL1 + 4, film.ROLL1 + 10, "hop", cx(film.ROLL1), back, 0.008),
          (S["S03_draw"][0], S["S03_draw"][0] + 1, "walk", C_SIT, C_SIT, 0),
          (350, 356, "hop", C_SIT, C_SIT, 0.012), (374, 380, "hop", C_SIT, C_SIT, 0.012), (398, 404, "hop", C_SIT, C_SIT, 0.016),
          (S["S06_crane"][0], S["S09_sunrise"][0], "path", ride, None, 0),
          (S["S09_sunrise"][0], S["S09_sunrise"][0] + 1, "walk", c0, c0, 0),
          (804, 812, "hop", c0, c1, 0.014), (820, 828, "hop", c1, c2, 0.014), (836, 844, "hop", c2, c3, 0.014),
          (952, 958, "hop", c3, c3, 0.014), (960, 965, "hop", c3, c3, 0.008)]
    T = {}
    T["yaw"] = [(0, radians(-90)), (film.ROLL1 + 2, radians(-90)), (film.ROLL1 + 12, radians(-70)), (155, radians(-70)),
                (156, face(C_SIT, GATE)), (443, face(C_SIT, GATE)), (444, radians(20)), (767, radians(20)), (768, 0.0), (899, 0.0),
                (900, face(c3, GATE)), (940, face(c3, GATE)), (952, radians(-6)), (1008, radians(-6))]
    T["pitch"] = [(0, -8), (film.ROLL1, -8), (film.ROLL1 + 12, 30), (155, 30), (156, 8), (336, 8), (344, 26), (443, 26), (444, -18), (767, -18),
                  (768, 4), (860, 4), (872, 22), (940, 22), (952, 6), (1008, 6)]
    T["sit"] = [(0, 0), (156, 0), (160, 1), (340, 1), (346, 0), (443, 0), (444, 1), (700, 1), (704, 0), (718, 0), (722, 1), (767, 1), (768, 0),
                (984, 0), (996, 1)]
    T["arm_out"] = [(0, 0), (348, 0), (352, 55), (404, 55), (410, 0), (950, 0), (954, 60), (966, 60), (972, 0)]
    T["arm_fwd"] = [(0, 62), (film.ROLL1, 62), (film.ROLL1 + 6, 0), (1008, 0)]
    T["squint"] = [(0, 1), (990, 1), (1000, 0.5)]
    X = dict(blinks=[30, 78, 120, 200, 290, 360, 410, 470, 540, 640, 714, 790, 850, 920, 970], strain=[(film.ROLL0, film.ROLL1)])
    return mv, T, X


def claude_stomp(f):
    """The companion hops on the lamp to switch it on."""
    d = f - (film.LAMP_ON - 8)
    return 0.012 * sin(pi * d / 8) if 0 < d < 8 else 0.0


# ------------------------------------------------------------------------------------------
# cameras
# ------------------------------------------------------------------------------------------
def cam_keys(C):
    K = {}
    hd = lambda p: p + V((0, 0, C["founder"]["head_c"]))
    a, b = S["S01_page"];   K["S01_page"] = [(a, V((-0.24, -0.76, 0.30)), V((0.0, 0.02, 0.055)), 40, 4.0, "founder"),
                                             (b, V((-0.17, -0.58, 0.21)), V((-0.01, 0.03, 0.055)), 40, 4.0, "founder")]
    a, b = S["S02_idea"];   K["S02_idea"] = [(a, V((0.020, -0.225, 0.074)), hd(F0) + V((0.004, 0, -0.016)), 85, 4.0, "founder"),
                                             (b, V((0.008, -0.195, 0.082)), hd(F0) + V((0.002, 0, -0.012)), 85, 4.0, "founder")]
    a, b = S["S03_draw"];   K["S03_draw"] = [(a, V((0.02, -0.42, 0.20)), V((-0.15, 0.03, 0.035)), 50, 5.6, "founder"),
                                             (200, V((0.20, -0.38, 0.18)), V((0.07, 0.03, 0.035)), 50, 5.6, "founder"),
                                             (b, V((0.19, -0.35, 0.17)), V((0.06, 0.03, 0.035)), 50, 5.6, "founder")]
    a, b = S["S04_plan"];   K["S04_plan"] = [(a, V((-0.04, -0.20, 0.62)), V((-0.04, -0.012, 0.0)), 50, 8.0, None),
                                             (b, V((-0.04, -0.23, 0.56)), V((-0.04, -0.015, 0.0)), 50, 8.0, None)]
    a, b = S["S05_rise"];   K["S05_rise"] = [(a, V((0.17, -0.66, 0.075)), V((-0.045, 0.0, 0.100)), 38, 5.6, None),
                                             (b, V((0.13, -0.60, 0.100)), V((-0.045, 0.0, 0.120)), 38, 5.6, None)]
    a, b = S["S06_crane"];  K["S06_crane"] = [(a, V((-0.40, -0.78, 0.17)), V((0.13, 0.08, 0.19)), 35, 5.6, "slab"),
                                              (film.SWING0, V((-0.38, -0.76, 0.17)), V((0.13, 0.08, 0.20)), 35, 5.6, "slab"),
                                              (b, V((-0.30, -0.72, 0.16)), V((0.02, 0.03, 0.20)), 35, 5.6, "slab")]
    a, b = S["S07_seat"];   K["S07_seat"] = [(a, V((0.21, -0.17, 0.238)), V((0.085, 0.0, 0.228)), 85, 5.6, None),
                                             (612, V((0.20, -0.17, 0.240)), V((0.080, 0.0, 0.232)), 85, 5.6, None),
                                             (b, V((0.10, -0.20, 0.300)), V((-0.02, 0.0, 0.300)), 85, 5.6, None)]
    a, b = S["S08_night"];  K["S08_night"] = [(a, V((0.04, -0.62, 0.060)), V((-0.04, 0.0, 0.175)), 32, 4.0, "slab"),
                                              (b, V((0.01, -0.55, 0.070)), V((-0.04, 0.0, 0.180)), 32, 4.0, "slab")]
    a, b = S["S09_sunrise"]; K["S09_sunrise"] = [(a, V((-0.21, -0.43, 0.012)), V((-0.050, 0.0, 0.190)), 21, 8.0, None),
                                                 (b, V((-0.15, -0.47, 0.028)), V((-0.045, 0.0, 0.180)), 21, 8.0, None)]
    a, b = S["S10_proud"];  K["S10_proud"] = [(a, V((-0.07, -1.04, 0.130)), V((-0.070, 0.0, 0.180)), 50, 5.6, "slab"),
                                              (b, V((-0.07, -0.98, 0.138)), V((-0.070, 0.0, 0.182)), 50, 5.6, "slab")]
    return K


def tip_cam(C, f):
    """S03b: macro that travels with the graphite tip."""
    ps = [C["focus"]["tip"][g] for g in range(f - 6, f + 7) if g in C["focus"]["tip"]]
    c = sum(ps, V((0, 0, 0))) / len(ps)
    tgt = V((c.x, c.y, Z0 + 0.008))
    return tgt + V((0.075, -0.115, 0.034)), tgt


def animate(C, frames=None):
    bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    frames = set(frames) if frames is not None else set(range(film.CG_END))
    order = sorted(frames)
    B = Bake()
    bake_lights(B, C, order, lamp_energy)
    bake_crane(B, C, order)
    bake_pillars(B, C, order)
    bake_founder(B, C, order)
    bake_pencil(B, C, order)
    mv, T, X = claude_script(C)
    bake_claude(B, C, order, (mv, T, X))
    for f in order:                                            # the lamp-switch stomp
        s = claude_stomp(f)
        if s:
            B.set(C["claude"]["root"], "location", f, ST.head_at(theta(f)) + V((0, 0, 0.0535 + s)))
    K = cam_keys(C)
    a, b = S["S03b_tip"]
    K["S03b_tip"] = [(f,) + tip_cam(C, f) + (90, 6.3, "tip") for f in range(a, b) if f in frames]
    bake_cameras(B, C, frames, K)
    n = B.flush()
    hold_at_cuts()
    return n
