"""Reusable animation engine for the toy-scale brand films (run inside Blender 4.2+ / 5.x).

Everything is a pure function of the film frame, baked to linear keyframes:
  Bake            collects values per (datablock, property, frame); writes only keys that change
  track()         piecewise interpolation through [(frame, value)]
  light clock     golden hour -> dusk -> night -> sunrise from film.TIME_KEYS and the LOOK table
  actor moves     walk / hop / drop / path segments for small characters
  companion       pose + bake for the coral character built by scene_build.build_claude
  cameras         one camera per shot, bound to timeline markers, with baked look-at, lens and focus
"""
import bpy, math
from math import radians, sin, cos, pi
from mathutils import Vector, Matrix
import film
import scene_build as SB

V = Vector


class Bake:
    def __init__(self):
        self.tr = {}

    def set(self, holder, attr, frame, value):
        v = tuple(value) if hasattr(value, "__len__") else float(value)
        self.tr.setdefault((holder, attr), {})[frame] = v

    @staticmethod
    def _same(a, b):
        if isinstance(a, tuple):
            return all(abs(x - y) < 1e-7 for x, y in zip(a, b))
        return abs(a - b) < 1e-7

    def flush(self):
        n = 0
        for (holder, attr), d in self.tr.items():
            fr = sorted(d)
            for i, f in enumerate(fr):
                v = d[f]
                if i == 0 or i == len(fr) - 1 or not self._same(v, d[fr[i - 1]]) or not self._same(v, d[fr[i + 1]]):
                    setattr(holder, attr, v)
                    holder.keyframe_insert(attr, frame=f)
                    n += 1
        return n


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def ease_out(t):
    t = min(1.0, max(0.0, t))
    return 1 - (1 - t) ** 3


def linear(t):
    return min(1.0, max(0.0, t))


def track(keys, f, ease=smooth):
    if f <= keys[0][0]:
        return keys[0][1]
    for (f0, v0), (f1, v1) in zip(keys, keys[1:]):
        if f <= f1:
            t = ease((f - f0) / (f1 - f0)) if f1 > f0 else 1.0
            return v0 + (v1 - v0) * t
    return keys[-1][1]


def unwrap(keys):
    """Shift each angle by whole turns so consecutive keys take the short way round."""
    out = [keys[0]]
    for f, a in keys[1:]:
        ref = out[-1][1]
        out.append((f, a - 2 * pi * round((a - ref) / (2 * pi))))
    return out


def nearest_turn(a, ref):
    return a - 2 * pi * round((a - ref) / (2 * pi))


def all_fcurves():
    """Every F-curve in the file. Blender 4.4+ stores them in layered actions (the legacy
    Action.fcurves was removed in 5.0); older files fall back to Action.fcurves."""
    for act in bpy.data.actions:
        seen = False
        for layer in getattr(act, "layers", []):
            for strip in layer.strips:
                for bag in getattr(strip, "channelbags", []):
                    seen = True
                    yield from bag.fcurves
        if not seen:
            yield from getattr(act, "fcurves", [])


def hold_at_cuts():
    """Characters and props jump between shots. With motion blur, a linear key across a cut smears the
    last frame of the outgoing shot, so every key on the frame before a cut holds its value instead."""
    cuts = {a for _, a, _, _ in film.SHOTS if a > 0}
    n = 0
    for fc in all_fcurves():
        for kp in fc.keyframe_points:
            if int(round(kp.co.x)) + 1 in cuts:
                kp.interpolation = 'CONSTANT'; n += 1
    return n


def frame_of(pos, yaw):
    return Matrix.Translation((pos[0], pos[1], 0)) @ Matrix.Rotation(yaw, 4, 'Z')


def face(a, b):
    """Yaw that makes a character (front = local -Y) at `a` look toward `b`."""
    d = Vector(b) - Vector(a)
    return math.atan2(d.x, -d.y)


def rz(yaw, v):
    return Matrix.Rotation(yaw, 3, 'Z') @ Vector(v)


# ------------------------------------------------------------------------------------------
# light clock
# ------------------------------------------------------------------------------------------
TOD_KNOTS = [0.0, 0.25, 1.0, 2.0, 3.0, 3.25]
LOOK = {
    "gold_E":  [5.0, 4.2, 0.12, 0.0, 0.0, 0.0],
    "gold_C":  [V((1, .60, .30)), V((1, .47, .21)), V((1, .40, .30)), V((1, .4, .3)), V((1, .4, .3)), V((1, .4, .3))],
    "gold_el": [15.0, 9.0, 4.0, 4.0, 4.0, 4.0],
    "rise_E":  [0.0, 0.0, 0.0, 0.0, 0.5, 5.5],
    "rise_C":  [V((1, .62, .42))] * 5 + [V((1, .76, .56))],
    "rise_el": [3.0, 3.0, 3.0, 3.0, 3.5, 11.0],
    "moon_E":  [0.0, 0.0, 0.08, 0.30, 0.05, 0.0],
    "world":   [V((.50, .36, .26)) * .22, V((.48, .30, .22)) * .18, V((.20, .24, .45)) * .32, V((.07, .10, .22)) * .18,
                V((.42, .33, .42)) * .10, V((.70, .56, .50)) * .30],
    "skyA":    [V((1, .62, .30)) * 6, V((1, .45, .20)) * 5, V((.30, .35, .70)) * 1.0, V((.05, .09, .25)) * .35,
                V((.25, .30, .50)) * .6, V((.60, .65, .80)) * 1.5],
    "skyB":    [V((.5, .5, .7)) * 1.0, V((.45, .4, .6)) * .8, V((.25, .3, .6)) * .7, V((.05, .09, .25)) * .35,
                V((1, .60, .40)) * 2.0, V((1, .75, .50)) * 7.0],
    "fill":    [40.0, 34.0, 18.0, 5.0, 22.0, 55.0],
    "screen":  [1.5, 1.5, 1.3, 1.1, 1.1, 1.3],
    "niche":   [2.0, 2.0, 2.6, 3.0, 2.0, 1.5],
}


def tod(f):
    return track(film.TIME_KEYS, f, ease=linear)


def look(name, t):
    return track(list(zip(TOD_KNOTS, LOOK[name])), t, ease=linear)


def sun_quat(el_deg, az_deg, from_left=True):
    el, az = radians(el_deg), radians(az_deg)
    d = Vector((cos(el) * cos(az) * (1 if from_left else -1), cos(el) * sin(az), -sin(el)))
    return d.to_track_quat('-Z', 'Y')


def bake_lights(B, C, frames, lamp_energy):
    """lamp_energy(frame) -> watts of the practical lamp."""
    Ls, M, P = C["lights"], C["M"], C["props"]
    emA = M["skyA"].node_tree.nodes["Emission"]; emB = M["skyB"].node_tree.nodes["Emission"]; emBulb = M["bulb"].node_tree.nodes["Emission"]
    emBulb.inputs["Color"].default_value = (1.0, 0.72, 0.42, 1)
    scr = M["screen"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    bg = Ls["world_bg"]
    for f in frames:
        t = tod(f)
        g, r, m = Ls["SunGold"], Ls["SunRise"], Ls["Moon"]
        B.set(g.data, "energy", f, look("gold_E", t)); B.set(g.data, "color", f, look("gold_C", t))
        B.set(g, "rotation_quaternion", f, sun_quat(look("gold_el", t), 25.0))
        B.set(r.data, "energy", f, look("rise_E", t)); B.set(r.data, "color", f, look("rise_C", t))
        B.set(r, "rotation_quaternion", f, sun_quat(look("rise_el", t), 35.0, from_left=False))
        B.set(m.data, "energy", f, look("moon_E", t))
        w = look("world", t)
        B.set(bg.inputs["Color"], "default_value", f, (w.x, w.y, w.z, 1.0))
        for em, nm in ((emA, "skyA"), (emB, "skyB")):
            c = look(nm, t); s = max(c.x, c.y, c.z, 1e-6)
            B.set(em.inputs["Color"], "default_value", f, (c.x / s, c.y / s, c.z / s, 1.0))
            B.set(em.inputs["Strength"], "default_value", f, s)
        B.set(Ls["Fill"].data, "energy", f, look("fill", t))
        B.set(Ls["Niche"].data, "energy", f, look("niche", t))
        B.set(scr, "default_value", f, look("screen", t))
        e = lamp_energy(f)
        B.set(P["lamp_light"], "energy", f, e)
        B.set(emBulb.inputs["Strength"], "default_value", f, e * 2.5)
    Ls["Moon"].data.color = (0.55, 0.68, 1.0)
    Ls["Moon"].rotation_quaternion = sun_quat(32.0, 25.0)


# ------------------------------------------------------------------------------------------
# actor moves: (f0, f1, kind, p0, p1, hop_height) ; kind = walk | hop | drop | path (p0 = fn(frame) -> Vector)
# ------------------------------------------------------------------------------------------
def actor_move(f, mv, step=0.011):
    cur = None
    for m in mv:
        if m[0] <= f:
            cur = m
    if cur is None:
        cur = (0, 0, "hold", mv[0][3], mv[0][3], 0)
    f0, f1, kind, p0, p1, h = cur
    if kind == "path":
        return dict(pos=Vector(p0(f)), phase=0.0, air=0.0, since_land=99, done=True, crouch=0.0)
    t = 1.0 if f >= f1 else (f - f0) / max(1, f1 - f0)
    pos = Vector(p1)
    air, phase, since_land = 0.0, 0.0, 99
    if t < 1:
        if kind == "walk":
            k = smooth(t)
            pos = Vector(p0).lerp(p1, k)
            phase = (Vector(p1) - Vector(p0)).length * k / step
        elif kind == "hop":
            pos = Vector(p0).lerp(p1, t)
            pos.z += 4 * h * t * (1 - t)
            air = sin(pi * t)
        else:
            pos = Vector(p0).lerp(p1, t)
    elif kind in ("hop", "drop"):
        since_land = f - f1
    nxt = next((m for m in mv if m[0] > f and m[2] == "hop"), None)
    crouch = 0.14 * (1 - (nxt[0] - f - 1) / 2) if nxt and nxt[0] - f <= 2 and t >= 1 else 0.0
    return dict(pos=pos, phase=phase, air=air, since_land=since_land, done=t >= 1, crouch=crouch)


# ------------------------------------------------------------------------------------------
# the coral companion (scene_build.build_claude); a story may override these with richer versions
# ------------------------------------------------------------------------------------------
def claude_pose(f, mv, T, X):
    a = actor_move(f, mv)
    sz = 1.0 + 0.16 * a["air"] - a["crouch"]
    if a["since_land"] < 5:
        sz -= 0.22 * (1 - a["since_land"] / 5) ** 2
    g = lambda k, d=0.0: track(T[k], f) if k in T else d
    pitch, sit = g("pitch"), g("sit")
    ph = a["phase"]
    bob = 0.0007 * abs(sin(pi * ph)) if ph else 0.0
    roll = radians(4) * sin(pi * ph) if ph else 0.0
    dx = 0.0
    for s0, s1 in X.get("strain", []):
        if s0 <= f <= s1:
            dx += 0.00035 * sin(f * 2.6); pitch += 2.0 * sin(f * 1.9)
    sz *= 1 + g("stretch")
    eye = g("squint", 1.0)
    for s0, s1 in X.get("closed", []):
        if s0 <= f <= s1:
            eye = 0.08
    for bf in X.get("blinks", []):
        if 0 <= f - bf <= 1:
            eye = 0.08
    return dict(pos=a["pos"], yaw=g("yaw"), sz=sz, sxy=1 / math.sqrt(max(0.3, sz)), pitch=pitch, roll=roll + radians(g("lean")), sit=sit, bob=bob,
                dx=dx, air=a["air"], phase=ph, eye=eye, arm_f=g("arm_fwd"), arm_o=g("arm_out"))


def bake_claude(B, C, frames, script):
    cl = C["claude"]; c = SB.CL
    mv, T, X = script
    pos = C.setdefault("focus", {}).setdefault("claude", {})
    C["claude_pos"] = {}
    for f in frames:
        p = claude_pose(f, mv, T, X)
        C["claude_pos"][f] = p["pos"].copy()
        pos[f] = p["pos"] + Vector((0, 0, 0.014))
        B.set(cl["root"], "location", f, p["pos"])
        B.set(cl["root"], "rotation_euler", f, (0, 0, p["yaw"]))
        drop = c["leg_h"] * 0.92 * p["sit"]
        B.set(cl["body"], "location", f, (p["dx"], 0, c["leg_h"] + (c["bh"] / 2) * p["sz"] - drop + p["bob"]))
        B.set(cl["body"], "scale", f, (p["sxy"], p["sxy"], p["sz"]))
        B.set(cl["body"], "rotation_euler", f, (-radians(p["pitch"]), p["roll"], 0))
        for i, leg in enumerate(cl["legs"]):
            lift = 0.0022 * max(0.0, sin(pi * p["phase"] + (0 if i in (0, 3) else pi))) if p["phase"] else 0.0
            lift += 0.0018 * p["air"]
            base = leg.get("rest_z")
            if base is None:
                base = leg.location.z; leg["rest_z"] = base
            B.set(leg, "location", f, (leg.location.x, leg.location.y, base + lift - drop * 0.35))
        for i, arm in enumerate(cl["arms"]):
            sx = -1 if i == 0 else 1
            B.set(arm, "rotation_euler", f, (-radians(p["arm_f"]), -sx * radians(p["arm_o"]), 0))
        for e in cl["eyes"]:
            B.set(e, "scale", f, (0.0019, 0.0014, 0.0033 * p["eye"]))


# ------------------------------------------------------------------------------------------
# cameras: K[shot] = [(frame, position, target, lens_mm, fstop, focus)], focus = None (target distance)
#          or a name in C["focus"] (dict frame -> world point to hold sharp)
# ------------------------------------------------------------------------------------------
def bake_cameras(B, C, frames, K):
    sc = bpy.context.scene
    for name, keys in K.items():
        a, b = film.SHOT[name]
        cam = bpy.data.cameras.new(name)               # Blender's default 36 mm full-frame back, so lens = real focal length
        cam.clip_start, cam.clip_end = 0.005, 50
        cam.dof.use_dof = True
        cam.dof.aperture_blades = 9
        co = bpy.data.objects.new("Cam_" + name, cam); sc.collection.objects.link(co)
        co.rotation_mode = 'QUATERNION'
        mk = sc.timeline_markers.new(name, frame=a); mk.camera = co
        prevq = None
        for f in range(a, b):
            if f not in frames:
                continue
            pos = track([(k[0], k[1]) for k in keys], f)
            tgt = track([(k[0], k[2]) for k in keys], f)
            mode = next((k[5] for k in reversed(keys) if k[0] <= f), keys[0][5])
            q = (tgt - pos).to_track_quat('-Z', 'Y')
            if prevq is not None and q.dot(prevq) < 0:
                q.negate()
            prevq = q.copy()
            foc = (C["focus"][mode][f] - pos).length if mode else (tgt - pos).length
            B.set(co, "location", f, pos); B.set(co, "rotation_quaternion", f, q)
            B.set(cam, "lens", f, track([(k[0], float(k[3])) for k in keys], f))
            B.set(cam.dof, "focus_distance", f, foc)
            B.set(cam.dof, "aperture_fstop", f, track([(k[0], float(k[4])) for k in keys], f))
    sc.camera = bpy.data.objects["Cam_" + film.SHOTS[0][0]]
