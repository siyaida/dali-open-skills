"""Story geometry for "Founder at the desk", on top of the shared studio set (run inside Blender).

Adds to scene_build: Sami (a fictional founder: short dark hair, glasses, navy overshirt), the sketch
pad with its drawn page, the pencil-staff, three engraved pillars, and the desk lamp rebuilt as a
slewing crane. To put a real person in the film instead, build the figure from what is visible in a
photo and what the user tells you, and only with that person's permission (references/story-recipe.md).
"""
import bpy, bmesh, math, os
from math import radians, sin, cos, pi
from mathutils import Vector, Matrix
import film
import scene_build as SB
from scene_build import lin, link, empty, mesh_obj, box, lathe, cylinder, pbr, add_noise_bump, nodes_of, shade, A

Z0 = film.PAD_T                                    # paper surface height
PILLAR = dict(w=0.026, h=0.20, base=0.008, cap=0.008)
PILLAR_TOP = Z0 + PILLAR["base"] + PILLAR["h"] + PILLAR["cap"]
GATE_C = Vector((film.PAD_C[0], film.GATE_Y, 0))

# the shared set, re-dressed for this story (must happen before scene_build builds anything)
SB.LAPTOP.update(pos=(-0.52, 0.19), yaw=radians(28))
SB.LOGO.update(pos=(0.40, 0.19), yaw=radians(-10), width=0.215, thick=0.009, bevel=0.0007, plinth=(0.33, 0.11, 0.02),
               slab_t=0.03, margin_x=0.028, margin_z=0.02)
SLAB_Y = SB.LOGO["plinth"][1] / 2 - SB.LOGO["slab_t"] / 2 - 0.012       # slab centre in LogoRoot space (see build_logo)
SLAB_C0 = Vector((SB.LOGO["pos"][0], SB.LOGO["pos"][1], 0)) + Matrix.Rotation(SB.LOGO["yaw"], 3, 'Z') @ Vector((0, SLAB_Y, 0))
# crane mast: equidistant from where the slab starts and where it must land, in front of both
_mid = (SLAB_C0 + GATE_C) / 2
_d = (SLAB_C0 - GATE_C).normalized()
MAST_OFFSET = 0.30                                  # how far in front of the slab-to-gate line the mast stands (keeps it out of the hero frame)
STEM = _mid + Vector((_d.y, -_d.x, 0)) * MAST_OFFSET
if STEM.y > _mid.y:
    STEM = _mid - Vector((_d.y, -_d.x, 0)) * MAST_OFFSET
REACH = (SLAB_C0 - STEM).length
ARM_Z = 0.62
HEAD_Z = ARM_Z - 0.055
ang = lambda p: math.atan2(p.y - STEM.y, p.x - STEM.x)
TH_SLAB, TH_GATE, TH_NIGHT, TH_PARK = ang(SLAB_C0), ang(GATE_C), radians(180), radians(0)
if TH_GATE < TH_SLAB:
    TH_GATE += 2 * pi                               # swing the long way round the back, never across the front


def head_at(theta):
    return Vector((STEM.x + REACH * cos(theta), STEM.y + REACH * sin(theta), HEAD_Z))


# ------------------------------------------------------------------------------------------
def story_materials(M):
    M["skin"] = pbr("Skin", "#c99a78", rough=0.5, sss=0.35)
    M["overshirt"] = pbr("OvershirtNavy", "#1F2D4D", rough=0.72, **{"Sheen Weight": 0.35})
    add_noise_bump(M["overshirt"], scale=2600, strength=0.06)
    M["trousers"] = pbr("Trousers", "#6E6B66", rough=0.8)
    M["shoe"] = pbr("Shoe", "#ECEBE6", rough=0.6)
    M["hair"] = pbr("Hair", "#1B1612", rough=0.55, **{"Sheen Weight": 0.2})
    add_noise_bump(M["hair"], scale=4200, strength=0.25, stretch=(1, 1, 0.15))       # strands run front to back
    M["frames"] = pbr("GlassesFrames", "#16161A", rough=0.25, coat=0.5)
    M["feature"] = pbr("FaceFeature", "#24130e", rough=0.45)
    M["mouth"] = pbr("Mouth", "#5b2a24", rough=0.5)
    M["string"] = pbr("CraneLine", "#d9c9a0", rough=0.7)
    M["board"] = pbr("PadBoard", "#2a2622", rough=0.8)
    # the sketch page: image sequence rendered from film.STROKES by 02_render_ui.py
    M["page"] = pbr("Page", "#F3EEE2", rough=0.88)
    nt, N, L, b = nodes_of(M["page"])
    img = bpy.data.images.load(A("ui", "page", "page_0000.png")); img.source = 'SEQUENCE'
    tex = N.new("ShaderNodeTexImage"); tex.image = img; tex.name = "PageSeq"
    tex.image_user.frame_duration = film.CG_END + 10; tex.image_user.frame_start = 0; tex.image_user.frame_offset = -1
    tex.image_user.use_auto_refresh = True
    L.new(tex.outputs["Color"], b.inputs["Base Color"])
    add_noise_bump(M["page"], scale=1800, strength=0.05, coords="Object")


# ------------------------------------------------------------------------------------------
def build_pad(M):
    w, d, t = film.PAD_W, film.PAD_D, film.PAD_T
    root = empty("SketchPad", loc=(film.PAD_C[0], film.PAD_C[1], 0))
    box("PadBlock", (w, d, t - 0.0004), M["paper"], parent=root, loc=(0, 0, (t - 0.0004) / 2), bevel=0.0006)
    box("PadBack", (w + 0.004, d + 0.004, 0.0015), M["board"], parent=root, loc=(0, 0, 0.00075))
    box("PadBinding", (w + 0.004, 0.016, t + 0.0012), M["board"], parent=root, loc=(0, d / 2 - 0.006, (t + 0.0012) / 2), bevel=0.001)
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in ((-w / 2, -d / 2, t), (w / 2, -d / 2, t), (w / 2, d / 2, t), (-w / 2, d / 2, t))]
    f = bm.faces.new(vs); uv = bm.loops.layers.uv.new("UVMap")
    for l, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        l[uv].uv = c
    mesh_obj("PadPage", bm, M["page"], parent=root, smooth=0)
    return root


def build_pencil(M):
    """Origin at the graphite tip, body along local +Z, so 'tip position + direction' places it."""
    root = empty("Pencil"); root.rotation_mode = 'QUATERNION'
    L = 0.170
    cylinder("PencilLead", 0.0001, 0.006, M["graphite"], segs=12, r2=0.0012, parent=root, loc=(0, 0, 0.003))
    cylinder("PencilCone", 0.0012, 0.016, M["pencilwood"], segs=6, r2=0.0036, parent=root, loc=(0, 0, 0.014), smooth=0)
    cylinder("PencilBody", 0.0036, L - 0.030, M["pencilpaint"], segs=6, parent=root, loc=(0, 0, 0.022 + (L - 0.030) / 2), smooth=0)
    cylinder("PencilFerrule", 0.0039, 0.008, M["brass"], segs=24, parent=root, loc=(0, 0, L - 0.004))
    return root


def build_pillars(M):
    P = PILLAR
    font = SB.load_font("bold")
    out = []
    total = P["base"] + P["h"] + P["cap"]
    for i, (x, name) in enumerate(zip(film.PILLAR_X, film.PILLAR_NAMES)):
        root = empty(f"Pillar{i}", loc=(x, film.GATE_Y, Z0))
        box(f"Pillar{i}_base", (P["w"] + 0.008, P["w"] + 0.008, P["base"]), M["basalt"], parent=root, loc=(0, 0, P["base"] / 2), bevel=0.001)
        box(f"Pillar{i}_shaft", (P["w"], P["w"], P["h"]), M["stone"], parent=root, loc=(0, 0, P["base"] + P["h"] / 2), bevel=0.0012)
        box(f"Pillar{i}_cap", (P["w"] + 0.010, P["w"] + 0.010, P["cap"]), M["basalt"], parent=root, loc=(0, 0, P["base"] + P["h"] + P["cap"] / 2), bevel=0.001)
        box(f"Pillar{i}_band", (P["w"] + 0.0016, P["w"] + 0.0016, 0.0022), M["brass"], parent=root, loc=(0, 0, P["base"] + P["h"] - 0.006))
        cu = bpy.data.curves.new(f"PillarLabel{i}", 'FONT')
        cu.body = name; cu.size = 0.0098; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.extrude = 0.00025
        if font:
            cu.font = font
        cu.space_character = 1.12
        cu.materials.append(M["label"])                 # the darkest logo colour: brass on pale stone disappears
        t = bpy.data.objects.new(f"PillarLabel{i}", cu); link(t, root)
        # reading direction runs up the shaft, glyph tops point left, face toward the camera side (-Y)
        t.matrix_local = Matrix(((0, -1, 0, 0), (0, 0, -1, -P["w"] / 2 - 0.0002), (1, 0, 0, P["base"] + P["h"] / 2 - 0.004), (0, 0, 0, 1)))
        out.append(dict(root=root, up=Vector((x, film.GATE_Y, Z0)), down=Vector((x, film.GATE_Y, Z0 - total - 0.002))))
    return out


def build_crane(M):
    """The desk lamp as a slewing crane: mast, rotating arm, hanging head with the practical light, line and hook."""
    lathe("LampBase", [(0, 0), (0.075, 0), (0.078, 0.004), (0.074, 0.014), (0.014, 0.022), (0, 0.022)], M["lampblack"], loc=(STEM.x, STEM.y, 0))
    cylinder("LampMast", 0.007, ARM_Z + 0.01, M["brass"], loc=(STEM.x, STEM.y, (ARM_Z + 0.01) / 2))
    piv = empty("CraneArmPivot", loc=(STEM.x, STEM.y, ARM_Z))
    cylinder("CraneArm", 0.0055, REACH + 0.07, M["brass"], parent=piv, loc=(REACH / 2 - 0.02, 0, 0), rot=(0, radians(90), 0))
    cylinder("CraneCounter", 0.016, 0.03, M["lampblack"], parent=piv, loc=(-0.05, 0, 0), rot=(0, radians(90), 0))
    cylinder("CraneCollar", 0.011, 0.02, M["lampblack"], parent=piv, loc=(0, 0, 0))
    head = empty("LampHead", loc=head_at(TH_SLAB)); head.rotation_mode = 'QUATERNION'
    lathe("LampShade", [(0.02, 0.05), (0.03, 0.045), (0.07, -0.03), (0.072, -0.03), (0.032, 0.048), (0.02, 0.053)], M["lampblack"], parent=head)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=0.012)
    mesh_obj("LampBulb", bm, M["bulb"], parent=head, loc=(0, 0, 0.020))
    ld = bpy.data.lights.new("LampSpot", 'SPOT'); ld.spot_size = radians(100); ld.spot_blend = 0.6; ld.shadow_soft_size = 0.025
    ld.color = (1.0, 0.72, 0.42); ld.energy = 0.0
    lo = bpy.data.objects.new("LampSpot", ld); link(lo, head); lo.location = (0, 0, -0.002)
    bm = bmesh.new()
    r = bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.0007, radius2=0.0007, depth=1.0)
    bmesh.ops.translate(bm, vec=(0, 0, -0.5), verts=r["verts"])
    line = mesh_obj("CraneLine", bm, M["string"])
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=0.0035)
    hook = mesh_obj("CraneHook", bm, M["brass"])
    return dict(pivot=piv, head=head, light=ld, line=line, hook=hook)


def ring(name, R, r, mat, parent, loc):
    """Thin torus around the local Y axis (a glasses rim facing -Y)."""
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, segments=10, radius=r)
    bmesh.ops.translate(bm, vec=(R, 0, 0), verts=bm.verts)
    bmesh.ops.spin(bm, geom=bm.verts[:] + bm.edges[:], cent=(0, 0, 0), axis=(0, 1, 0), angle=2 * pi, steps=36)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    return mesh_obj(name, bm, mat, parent=parent, loc=loc)


def rod(name, p0, p1, r, mat, parent):
    """Cylinder from p0 to p1 (in the parent's space)."""
    p0, p1 = Vector(p0), Vector(p1)
    o = cylinder(name, r, (p1 - p0).length, mat, parent=parent, loc=(p0 + p1) / 2, segs=10)
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (p1 - p0).to_track_quat('Z', 'Y')
    return o


def build_founder(M):
    """Sami, a stylized 9.5 cm figure. Front = local -Y. Rig: root (feet, yaw) > body (lean, bob) > head pivot,
    arm pivots. The long overshirt hides the legs, so walking is a glide with a waddle, which reads as a designer toy."""
    root = empty("Founder")
    body = empty("FounderBody", parent=root)
    prof = [(0, 0.011), (0.0168, 0.011), (0.0174, 0.013), (0.0166, 0.020), (0.0151, 0.030), (0.0143, 0.048), (0.0150, 0.056),
            (0.0157, 0.0608), (0.0138, 0.0655), (0.0085, 0.0686), (0.0064, 0.0706), (0, 0.0706)]
    lathe("FounderOvershirt", prof, M["overshirt"], parent=body, steps=72).scale = (1.0, 0.80, 1.0)
    for side, sx in (("R", -1), ("L", 1)):                     # trouser legs and shoes under the hem
        cylinder("FounderTrouser" + side, 0.0050, 0.0105, M["trousers"], parent=body, loc=(sx * 0.0062, 0, 0.00725), segs=24)
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=1.0)
        mesh_obj("FounderShoe" + side, bm, M["shoe"], parent=root, loc=(sx * 0.0062, -0.0032, 0.0018)).scale = (0.0042, 0.0066, 0.0022)
    bm = bmesh.new()                                           # collar: a soft ring at the neckline
    bmesh.ops.create_circle(bm, segments=40, radius=0.0012)
    bmesh.ops.translate(bm, vec=(0.0068, 0, 0), verts=bm.verts)
    bmesh.ops.rotate(bm, cent=(0.0068, 0, 0), matrix=Matrix.Rotation(radians(90), 3, 'X'), verts=bm.verts)
    bmesh.ops.spin(bm, geom=bm.verts[:] + bm.edges[:], cent=(0, 0, 0), axis=(0, 0, 1), angle=2 * pi, steps=40)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    mesh_obj("FounderCollar", bm, M["overshirt"], parent=body, loc=(0, 0, 0.0706)).scale = (1.0, 0.88, 1.0)
    box("FounderPlacket", (0.0024, 0.0008, 0.021), M["overshirt"], parent=body, loc=(0, -0.01185, 0.058), rot=(radians(-3), 0, 0), bevel=0.0003)
    for z in (0.066, 0.0605, 0.055):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=8, radius=0.00062)
        mesh_obj("FounderButton", bm, M["feature"], parent=body, loc=(0, -0.0122 + (0.066 - z) * 0.05, z))
    cylinder("FounderNeck", 0.0046, 0.007, M["skin"], parent=body, loc=(0, 0, 0.0725), segs=24)
    # arms: one rigid sleeve + hand per side, pivoting at the shoulder. The character's right is -X.
    arms = {}
    for side, sx in (("R", -1), ("L", 1)):
        piv = empty("FounderArm" + side, loc=(sx * 0.0166, 0, 0.0602), parent=body)
        cylinder("FounderSleeve" + side, 0.0036, 0.029, M["overshirt"], r2=0.0043, parent=piv, loc=(sx * 0.0012, 0, -0.0150), rot=(0, radians(-sx * 5), 0), segs=24)
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=12, radius=0.0042)
        mesh_obj("FounderHand" + side, bm, M["skin"], parent=piv, loc=(sx * 0.0026, 0, -0.0318))
        arms[side] = piv
    # head
    hp = empty("FounderHead", loc=(0, 0, 0.0735), parent=body)
    hc = 0.0100                                                    # head centre above the neck pivot
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=28, radius=1.0)
    head = mesh_obj("FounderFace", bm, M["skin"], parent=hp, loc=(0, 0, hc)); head.scale = (0.0112, 0.0118, 0.0128)
    eyes, brows = [], []
    for sx in (-1, 1):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=1.0)
        e = mesh_obj("FounderEye" + "RL"[sx > 0], bm, M["eye"], parent=hp, loc=(sx * 0.0040, -0.0107, hc + 0.0016)); e.scale = (0.0016, 0.0010, 0.0023)
        eyes.append(e)
        br = cylinder("FounderBrow" + "RL"[sx > 0], 0.00042, 0.0036, M["hair"], parent=hp, loc=(sx * 0.0041, -0.0110, hc + 0.0049),
                      rot=(0, radians(90 + sx * 9), 0), segs=10)
        brows.append(br)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=12, radius=1.0)
    mesh_obj("FounderNose", bm, M["skin"], parent=hp, loc=(0, -0.0119, hc - 0.0012)).scale = (0.0014, 0.0017, 0.0019)
    bm = bmesh.new()                                               # smile: an arc of a thin torus on the lower face
    bmesh.ops.create_circle(bm, segments=10, radius=0.00034)
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(radians(90), 3, 'Y'), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0, 0, -0.0046), verts=bm.verts)
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(radians(-52), 3, 'Y'), verts=bm.verts)
    bmesh.ops.spin(bm, geom=bm.verts[:] + bm.edges[:], cent=(0, 0, 0), axis=(0, 1, 0), angle=radians(104), steps=18)
    smile = mesh_obj("FounderSmile", bm, M["mouth"], parent=hp, loc=(0, -0.0113, hc - 0.0008))
    # short dark hair: a shell over the head, cut by a tilted plane (high at the brow, low at the nape)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=1.0)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0.12), plane_no=(0, -0.42, -1), clear_outer=True)
    hair = mesh_obj("FounderHair", bm, M["hair"], parent=hp, loc=(0, 0.0003, hc + 0.0003))
    hair.scale = (0.0119, 0.0125, 0.0137)
    sol = hair.modifiers.new("Thick", 'SOLIDIFY'); sol.thickness = 0.06; sol.offset = -1.0     # in unscaled units: closes the gap to the scalp
    # glasses: two rims, a bridge and two temples back along the sides of the head
    z = hc + 0.0016
    for sx in (-1, 1):
        ring("GlassesRim" + "RL"[sx > 0], 0.0027, 0.00028, M["frames"], hp, (sx * 0.0040, -0.0124, z))
        rod("GlassesTemple" + "RL"[sx > 0], (sx * 0.0067, -0.0124, z + 0.0004), (sx * 0.0122, -0.0008, z + 0.0004), 0.00022, M["frames"], hp)
    rod("GlassesBridge", (-0.0013, -0.0125, z + 0.0006), (0.0013, -0.0125, z + 0.0006), 0.00024, M["frames"], hp)
    return dict(root=root, body=body, head=hp, arms=arms, eyes=eyes, brows=brows, smile=smile, head_c=0.0735 + hc)


# ------------------------------------------------------------------------------------------
def build():
    J = SB.load_logo()
    M = SB.make_materials(J)
    story_materials(M)
    C = dict(M=M)
    C["room"] = SB.build_room(M)
    SB.build_props(M)
    for o in list(bpy.data.objects):                     # props of film one that this story replaces
        if o.name.startswith(("Notebook", "Eraser", "Pencil", "DeskLamp", "Lamp")):
            bpy.data.objects.remove(o)
    C["laptop"] = SB.build_laptop(M)
    C["logo"] = SB.build_logo(M, J)
    plinth = bpy.data.objects["Plinth"]                  # the plinth stays behind when the crane takes the slab
    mw = C["logo"]["root"].matrix_basis @ plinth.matrix_basis
    plinth.parent = None; plinth.matrix_basis = mw
    C["claude"] = SB.build_claude(M)
    C["lights"] = SB.build_lights()
    C["pad"] = build_pad(M)
    C["pencil"] = build_pencil(M)
    C["pillars"] = build_pillars(M)
    C["crane"] = build_crane(M)
    C["founder"] = build_founder(M)
    C["props"] = dict(lamp_light=C["crane"]["light"])
    return C
