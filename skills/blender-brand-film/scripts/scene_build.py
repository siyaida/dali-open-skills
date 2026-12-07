"""Geometry, materials and lights of the shared studio set (run inside Blender 4.2+ / 5.x).

Everything is built procedurally from Python so the scene is reproducible. Units are metres at
real scale; the desk top is z = 0, the camera side of the room is -Y.
build() returns a context dict (objects + key positions) that a story's story_anim.py animates.

Brand inputs come from two places, so a new brand needs no code change here:
  assets/logo_traced.json   written by 01_trace_logo.py: pieces, material groups, colours, finishes
  film.BRAND                optional dict in film.py: accent / ink colours and font file names
Fonts are read from assets/fonts/; when a file is missing, Blender's built-in font is used.
"""
import bpy, bmesh, json, math, os
from math import radians, sin, cos, tan, pi
from mathutils import Vector, Matrix, Euler
import film

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = lambda *p: os.path.join(ROOT, *p)
BRAND = dict(accent="#5B8CFF", ink="#11141B", paper="#F6F4EF", warm="#F2B84B",
             font_regular="Inter-Regular.ttf", font_bold="Inter-Bold.ttf")
BRAND.update(getattr(film, "BRAND", {}))


# ------------------------------------------------------------------------------------------
# small helpers
# ------------------------------------------------------------------------------------------
def lin(hexstr, a=1.0):
    h = hexstr.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (a,)


def rgb_hex(rgb):
    return "#%02x%02x%02x" % tuple(int(v) for v in rgb)


def load_font(kind="regular"):
    """Font from assets/fonts (film.BRAND names it), or None = Blender's built-in font."""
    p = A("assets", "fonts", BRAND["font_bold" if kind == "bold" else "font_regular"])
    if os.path.exists(p):
        return bpy.data.fonts.load(p, check_existing=True)
    print("font not found, using the built-in font:", p)
    return None


def load_logo():
    with open(A("assets", "logo_traced.json"), encoding="utf-8") as f:
        return json.load(f)


def link(obj, parent=None, coll=None):
    (coll or bpy.context.scene.collection).objects.link(obj)
    if parent:
        obj.parent = parent
    return obj


def empty(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None)
    o.empty_display_size = 0.02
    o.location, o.rotation_euler = loc, rot
    return link(o, parent)


def shade(me, angle=40):
    """Smooth shading with sharp edges above `angle` degrees, done in bmesh on the mesh data.
    (Mesh.set_sharp_from_angle(angle=) does the same in 4.1+; bmesh keeps it version-independent.)"""
    bm = bmesh.new(); bm.from_mesh(me)
    lim = radians(angle)
    for e in bm.edges:
        e.smooth = not (len(e.link_faces) == 2 and e.calc_face_angle(0) > lim)
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(me); bm.free()


def mesh_obj(name, bm, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, smooth=40):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    if smooth:
        shade(me, smooth)
    o = bpy.data.objects.new(name, me)
    o.location, o.rotation_euler = loc, rot
    if mat:
        me.materials.append(mat)
    return link(o, parent)


def box(name, size, mat=None, bevel=0.0, segs=3, **kw):
    """Axis-aligned box centred on its origin, optionally with rounded edges."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=segs, profile=0.5, affect='EDGES')
    return mesh_obj(name, bm, mat, **kw)


def lathe(name, profile, mat=None, steps=64, **kw):
    """Revolve a list of (radius, z) points around Z."""
    bm = bmesh.new()
    vs = [bm.verts.new((r, 0, z)) for r, z in profile]
    es = [bm.edges.new((a, b)) for a, b in zip(vs, vs[1:])]
    bmesh.ops.spin(bm, geom=vs + es, cent=(0, 0, 0), axis=(0, 0, 1), angle=2 * pi, steps=steps, use_duplicate=False)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, mat, **kw)


def cylinder(name, r, h, mat=None, segs=48, r2=None, **kw):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r if r2 is None else r2, depth=h)
    return mesh_obj(name, bm, mat, **kw)


def plane_yz_facing(name, w, h, mat, **kw):
    """Vertical quad in the XZ plane facing -Y, UV 0..1, bottom edge at z=0."""
    bm = bmesh.new()
    v = [bm.verts.new(p) for p in ((-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, h), (-w / 2, 0, h))]
    f = bm.faces.new(v)
    uv = bm.loops.layers.uv.new("UVMap")
    for l, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        l[uv].uv = c
    return mesh_obj(name, bm, mat, smooth=0, **kw)


# ------------------------------------------------------------------------------------------
# materials
# ------------------------------------------------------------------------------------------
def node_tree_of(idb, shader="ShaderNodeBsdfPrincipled", name="Principled BSDF"):
    """Node tree with `name` wired to the output. Materials and worlds always have nodes in Blender 5;
    in 4.x use_nodes must be switched on. Works on both."""
    try:
        if not idb.use_nodes:
            idb.use_nodes = True
    except AttributeError:
        pass
    nt = idb.node_tree
    if name not in nt.nodes:
        nt.nodes.clear()
        n = nt.nodes.new(shader); n.name = name
        out = nt.nodes.new("ShaderNodeOutputWorld" if isinstance(idb, bpy.types.World) else "ShaderNodeOutputMaterial")
        nt.links.new(n.outputs[0], out.inputs[0])
    return nt


def pbr(name, color, rough=0.5, metal=0.0, coat=0.0, coat_rough=0.05, sss=0.0, emit=None, emit_strength=0.0, **extra):
    m = bpy.data.materials.new(name)
    b = node_tree_of(m).nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(color) if isinstance(color, str) else color
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = coat_rough
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
        b.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
        b.inputs["Subsurface Scale"].default_value = 0.004
    if emit:
        b.inputs["Emission Color"].default_value = lin(emit) if isinstance(emit, str) else emit
        b.inputs["Emission Strength"].default_value = emit_strength
    for k, v in extra.items():
        b.inputs[k].default_value = v
    return m


def nodes_of(m):
    nt = m.node_tree
    return nt, nt.nodes, nt.links, nt.nodes["Principled BSDF"]


def add_noise_bump(m, scale=80.0, strength=0.08, detail=6.0, coords="Object", stretch=(1, 1, 1), rough_var=0.0):
    """Fine procedural surface breakup: bump (and optional roughness variation)."""
    nt, N, L, b = nodes_of(m)
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); nz = N.new("ShaderNodeTexNoise"); bp = N.new("ShaderNodeBump")
    mp.inputs["Scale"].default_value = stretch
    nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = detail
    bp.inputs["Strength"].default_value = strength; bp.inputs["Distance"].default_value = 0.001
    L.new(tc.outputs[coords], mp.inputs["Vector"]); L.new(mp.outputs["Vector"], nz.inputs["Vector"])
    L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    if rough_var:
        mr = N.new("ShaderNodeMapRange")
        base = b.inputs["Roughness"].default_value
        mr.inputs["To Min"].default_value = max(0.02, base - rough_var); mr.inputs["To Max"].default_value = min(1.0, base + rough_var)
        L.new(nz.outputs["Fac"], mr.inputs["Value"]); L.new(mr.outputs["Result"], b.inputs["Roughness"])
    return nz


def two_tone(m, c1, c2, scale, stretch, lo=0.35, hi=0.7, detail=8.0, distortion=1.2, bump=0.05):
    """Banded two-colour procedural (wood grain, stone veining) driving colour + bump."""
    nt, N, L, b = nodes_of(m)
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); nz = N.new("ShaderNodeTexNoise")
    ramp = N.new("ShaderNodeValToRGB"); bp = N.new("ShaderNodeBump")
    mp.inputs["Scale"].default_value = stretch
    nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = detail; nz.inputs["Distortion"].default_value = distortion
    ramp.color_ramp.elements[0].position = lo; ramp.color_ramp.elements[0].color = lin(c1)
    ramp.color_ramp.elements[1].position = hi; ramp.color_ramp.elements[1].color = lin(c2)
    bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.001
    L.new(tc.outputs["Object"], mp.inputs["Vector"]); L.new(mp.outputs["Vector"], nz.inputs["Vector"])
    L.new(nz.outputs["Fac"], ramp.inputs["Fac"]); L.new(ramp.outputs["Color"], b.inputs["Base Color"])
    L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])


# finish of a logo material group (from data-finish in the SVG, or --finish in 01_trace_logo.py)
FINISH = {"lacquer": dict(rough=0.30, coat=0.9, coat_rough=0.06),
          "metal": dict(rough=0.30, metal=0.9),
          "satin": dict(rough=0.55, coat=0.25, coat_rough=0.3)}


def logo_materials(M, J):
    """One material per logo group, in the artwork's own colours. M['label'] = the darkest of them."""
    dark = None
    for grp, rgb in J["colors"].items():
        fin = J.get("finish", {}).get(grp, "lacquer")
        m = pbr("Logo_" + grp, rgb_hex(rgb), **FINISH.get(fin, FINISH["lacquer"]))
        if fin == "metal":
            add_noise_bump(m, scale=900, strength=0.03, stretch=(1, 1, 0.02))       # faint brushed grain
        M["logo_" + grp] = m
        lum = 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]
        if dark is None or lum < dark[0]:
            dark = (lum, m)
    M["label"] = dark[1]


def screen_material(M):
    """Laptop screen: an image sequence (ui/frames/screen_0000.png ...), a still (ui/screen_still.png),
    or a dark glow when the story has neither."""
    M["screen"] = pbr("ScreenImage", "#000000", rough=0.1)
    nt, N, L, b = nodes_of(M["screen"])
    seq, still = A("ui", "frames", "screen_0000.png"), A("ui", "screen_still.png")
    if os.path.exists(seq) or os.path.exists(still):
        img = bpy.data.images.load(seq if os.path.exists(seq) else still)
        tex = N.new("ShaderNodeTexImage"); tex.image = img; tex.name = "ScreenSeq"
        if os.path.exists(seq):
            img.source = 'SEQUENCE'
            tex.image_user.frame_duration = film.CG_END + 10
            tex.image_user.frame_start = 0           # with frame_offset -1, file number == scene frame
            tex.image_user.frame_offset = -1
            tex.image_user.use_auto_refresh = True
        L.new(tex.outputs["Color"], b.inputs["Emission Color"])
    else:
        b.inputs["Emission Color"].default_value = lin(BRAND["ink"])
    b.inputs["Emission Strength"].default_value = 3.0


def make_materials(J):
    M = {}
    M["wood"] = pbr("Walnut", "#5a3a22", rough=0.42, coat=0.15, coat_rough=0.3)
    two_tone(M["wood"], "#3a2415", "#7a5030", scale=2.2, stretch=(0.5, 14, 14), bump=0.06)
    M["plaster"] = pbr("Plaster", "#E4D9C6", rough=0.92)
    add_noise_bump(M["plaster"], scale=45, strength=0.18)
    M["floor"] = pbr("Floor", "#6f5d4a", rough=0.6)
    add_noise_bump(M["floor"], scale=8, strength=0.05)
    M["stone"] = pbr("Travertine", "#D8CCB6", rough=0.62)
    two_tone(M["stone"], "#CDBFA6", "#E3D9C6", scale=7, stretch=(1, 1, 22), lo=0.3, hi=0.75, bump=0.12)
    M["basalt"] = pbr("Basalt", "#3a3530", rough=0.5)
    add_noise_bump(M["basalt"], scale=220, strength=0.12, rough_var=0.08)
    logo_materials(M, J)
    M["alu"] = pbr("Aluminium", (0.80, 0.81, 0.83, 1), rough=0.36, metal=1.0)
    add_noise_bump(M["alu"], scale=1500, strength=0.015)
    M["keywell"] = pbr("KeyWell", "#0d0e10", rough=0.55)
    M["keycap"] = pbr("Keycap", "#1b1c20", rough=0.42)
    add_noise_bump(M["keycap"], scale=2500, strength=0.02)
    M["legend"] = pbr("KeyLegend", "#dfe6ee", rough=0.5, emit="#dfe9f5", emit_strength=1.6)
    M["glass"] = pbr("ScreenBezel", "#020203", rough=0.08)
    M["claude"] = pbr("CompanionCoral", "#D97757", rough=0.58, sss=0.25)
    add_noise_bump(M["claude"], scale=1400, strength=0.05)
    M["eye"] = pbr("CompanionEye", "#0b0706", rough=0.06, coat=1.0)
    M["cloth"] = pbr("PolishCloth", "#efeae0", rough=0.95, **{"Sheen Weight": 0.6})
    M["brass"] = pbr("Brass", (0.83, 0.60, 0.27, 1), rough=0.24, metal=1.0)
    add_noise_bump(M["brass"], scale=600, strength=0.02, rough_var=0.05)
    M["ceramic"] = pbr("Ceramic", "#efe9dd", rough=0.18, coat=0.5)
    M["coffee"] = pbr("Coffee", "#6b4a1e", rough=0.05)
    M["dates"] = pbr("Dates", "#3b1d0e", rough=0.22, coat=0.6, coat_rough=0.2, sss=0.2)
    M["lampblack"] = pbr("LampBody", "#16171a", rough=0.5)
    M["lattice"] = pbr("LatticeWood", "#4a3020", rough=0.55)
    two_tone(M["lattice"], "#3a2416", "#5a3c26", scale=6, stretch=(1, 1, 12), bump=0.05)
    M["paper"] = pbr("Paper", "#efe8d8", rough=0.85)
    M["cover"] = pbr("NotebookCover", BRAND.get("cover", BRAND["ink"]), rough=0.75)         # brand-dressed props
    add_noise_bump(M["cover"], scale=1800, strength=0.08)
    M["pencilwood"] = pbr("PencilWood", "#d9b98a", rough=0.6)
    M["pencilpaint"] = pbr("PencilPaint", BRAND.get("pencil", BRAND["accent"]), rough=0.3, coat=0.6)
    M["graphite"] = pbr("PencilLead", "#232326", rough=0.35, metal=0.4)
    M["eraser"] = pbr("Eraser", "#f1efe9", rough=0.8, sss=0.15)
    # emissive helpers (strengths are animated by the light clock in lib_anim)
    for n in ("skyA", "skyB", "bulb"):
        m = bpy.data.materials.new("Emit_" + n)
        node_tree_of(m, "ShaderNodeEmission", "Emission")
        M[n] = m
    screen_material(M)
    return M


# ------------------------------------------------------------------------------------------
# room
# ------------------------------------------------------------------------------------------
DESK = dict(w=1.9, d=0.86, t=0.045)
FLOOR_Z = -0.74
BACK_Y = 0.62
LEFT_X, RIGHT_X = -1.35, 1.55
WIN_A = dict(y0=-1.25, y1=0.25, z0=0.06, z1=1.3)     # left wall (golden hour sun)
WIN_B = dict(y0=-1.5, y1=-0.15, z0=0.0, z1=1.25)     # right wall (sunrise sun)


def lattice_panel(name, width, height, mat, pitch=0.062, bar=0.015, depth=0.014):
    """Diagonal turned-wood lattice (mashrabiya style) in the local XZ plane."""
    bm = bmesh.new()
    diag = math.hypot(width, height)
    n = int(diag / pitch) + 2
    for sgn in (1, -1):
        rot = Matrix.Rotation(radians(45 * sgn), 4, 'Y')
        for i in range(-n, n + 1):
            r = bmesh.ops.create_cube(bm, size=1.0)
            bmesh.ops.scale(bm, vec=(bar, depth * (1.0 if sgn > 0 else 0.8), diag * 1.5), verts=r["verts"])
            bmesh.ops.translate(bm, vec=(i * pitch, 0, 0), verts=r["verts"])
            bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=rot, verts=r["verts"])
    for co, no in (((-width / 2, 0, 0), (-1, 0, 0)), ((width / 2, 0, 0), (1, 0, 0)), ((0, 0, -height / 2), (0, 0, -1)), ((0, 0, height / 2), (0, 0, 1))):
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no, clear_outer=True)
    return mesh_obj(name, bm, mat, smooth=0)


def wall_with_window(name, x, win, mat, lattice_mat, sky_mat, facing, pitch=0.062, bar=0.015):
    """Side wall (YZ plane at `x`) built from four slabs around a window, with frame, lattice and sky card."""
    th = 0.22
    y_lo, y_hi, z_lo, z_hi = -2.6, BACK_Y + 0.3, FLOOR_Z, 2.2
    cx = x - facing * th / 2          # wall body sits behind the room-facing surface

    def slab(n, y0, y1, z0, z1):
        box(f"{name}_{n}", (th, y1 - y0, z1 - z0), mat, loc=(cx, (y0 + y1) / 2, (z0 + z1) / 2))
    slab("front", y_lo, win["y0"], z_lo, z_hi); slab("back", win["y1"], y_hi, z_lo, z_hi)
    slab("sill", win["y0"], win["y1"], z_lo, win["z0"]); slab("head", win["y0"], win["y1"], win["z1"], z_hi)
    w, h = win["y1"] - win["y0"], win["z1"] - win["z0"]
    cy, cz = (win["y0"] + win["y1"]) / 2, (win["z0"] + win["z1"]) / 2
    fr = 0.045
    for n, sy, sz, oy, oz in (("fl", fr, h, -w / 2 + fr / 2, 0), ("fr", fr, h, w / 2 - fr / 2, 0), ("ft", w, fr, 0, h / 2 - fr / 2),
                              ("fb", w, fr, 0, -h / 2 + fr / 2), ("fm", fr * 0.8, h, 0, 0)):
        box(f"{name}_{n}", (0.06, sy, sz), lattice_mat, loc=(x - facing * 0.05, cy + oy, cz + oz), bevel=0.004)
    lat = lattice_panel(f"{name}_lattice", w, h, lattice_mat, pitch=pitch, bar=bar)
    lat.location = (x - facing * 0.05, cy, cz); lat.rotation_euler = (0, 0, radians(90))
    # sky card far outside the window (camera-visible glow; the sun lamp does the lighting)
    bm = bmesh.new()
    s = 3.0
    vs = [bm.verts.new(p) for p in ((0, -s, -s), (0, s, -s), (0, s, s), (0, -s, s))]
    bm.faces.new(vs if facing > 0 else vs[::-1])
    sky = mesh_obj(f"{name}_sky", bm, sky_mat, loc=(x - facing * 1.2, cy, cz), smooth=0)
    sky.visible_shadow = False
    return sky


def arch_cutter(w, h_straight, depth):
    """Pointed arch prism used to cut the wall niche. Origin at bottom centre, front face at y=0."""
    pts = [(-w / 2, 0), (w / 2, 0), (w / 2, h_straight)]
    R = w * 0.78                                   # two arcs whose centres sit inside the opening -> pointed apex
    cxr = w / 2 - R
    a_end = math.acos((0 - cxr) / R)
    for i in range(1, 17):
        a = a_end * i / 16
        pts.append((cxr + R * cos(a), h_straight + R * sin(a)))
    for i in range(15, -1, -1):
        a = a_end * i / 16
        pts.append((-(cxr + R * cos(a)), h_straight + R * sin(a)))
    bm = bmesh.new()
    vs = [bm.verts.new((x, 0, z)) for x, z in pts]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=(0, depth, 0), verts=[v for v in r["geom"] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("ArchCutter"); bm.to_mesh(me); bm.free()
    return me


def build_room(M):
    box("Floor", (8, 8, 0.1), M["floor"], loc=(0, 0, FLOOR_Z - 0.05))
    # back wall with an arched niche (boolean), applied to a real mesh
    wall = box("BackWall", (LEFT_X * -1 + RIGHT_X + 1.0, 0.3, 3.0), M["plaster"], loc=((LEFT_X + RIGHT_X) / 2, BACK_Y + 0.15, FLOOR_Z + 1.5))
    cut = bpy.data.objects.new("ArchCutter", arch_cutter(0.46, 0.40, 0.19))
    link(cut); cut.location = (-0.72, BACK_Y - 0.01, 0.24)
    mod = wall.modifiers.new("Niche", 'BOOLEAN'); mod.operation = 'DIFFERENCE'; mod.object = cut
    try:
        mod.solver = 'EXACT'
    except Exception:
        pass
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    me = bpy.data.meshes.new_from_object(wall.evaluated_get(dg))
    wall.modifiers.clear(); old = wall.data; wall.data = me; bpy.data.meshes.remove(old)
    me.materials.clear(); me.materials.append(M["plaster"]); shade(me, 30)
    bpy.data.objects.remove(cut)
    # niche shelf with a coffee pot and two cups
    niche = empty("NicheRoot", loc=(-0.72, BACK_Y + 0.09, 0.24))
    box("NicheSill", (0.50, 0.24, 0.018), M["wood"], loc=(0, -0.015, -0.009), parent=niche, bevel=0.003)
    build_dallah(M, parent=niche, loc=(-0.04, 0.0, 0.0), scale=1.0)
    for i, x in enumerate((0.10, 0.145)):
        finjan(M, f"NicheCup{i}", parent=niche, loc=(x, -0.03 - 0.02 * i, 0.0), coffee=False)
    # side walls with lattice windows
    skyA = wall_with_window("WallL", LEFT_X, WIN_A, M["plaster"], M["lattice"], M["skyA"], facing=+1)
    skyB = wall_with_window("WallR", RIGHT_X, WIN_B, M["plaster"], M["lattice"], M["skyB"], facing=-1, pitch=0.21, bar=0.028)
    d = DESK
    box("DeskTop", (d["w"], d["d"], d["t"]), M["wood"], loc=(0, 0, -d["t"] / 2), bevel=0.004)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(f"DeskLeg{sx}{sy}", (0.05, 0.05, -FLOOR_Z - d["t"]), M["lampblack"],
                loc=(sx * (d["w"] / 2 - 0.08), sy * (d["d"] / 2 - 0.08), (FLOOR_Z - d["t"]) / 2))
    return dict(skyA=skyA, skyB=skyB)


# ------------------------------------------------------------------------------------------
# props
# ------------------------------------------------------------------------------------------
def build_dallah(M, parent, loc, scale=1.0):
    """Long-spouted coffee pot: lathed body and lid, beak spout, looped handle."""
    root = empty("CoffeePot", loc=loc, parent=parent); root.scale = (scale,) * 3
    prof = [(0.0, 0.0), (0.052, 0.0), (0.060, 0.008), (0.066, 0.03), (0.060, 0.065), (0.040, 0.105), (0.031, 0.135),
            (0.034, 0.16), (0.045, 0.185), (0.047, 0.19), (0.0, 0.19)]
    lathe("PotBody", prof, M["brass"], parent=root)
    lid = [(0.0, 0.19), (0.046, 0.19), (0.040, 0.205), (0.022, 0.228), (0.010, 0.24), (0.006, 0.252), (0.011, 0.262), (0.006, 0.272), (0.0, 0.275)]
    lathe("PotLid", lid, M["brass"], parent=root)
    cylinder("PotSpout", 0.016, 0.085, M["brass"], r2=0.004, parent=root, loc=(0.062, 0, 0.165), rot=(0, radians(62), 0))
    bm = bmesh.new()
    R, r, seg = 0.05, 0.0045, 28
    ring = []
    for j in range(10):
        a = 2 * pi * j / 10
        ring.append(bm.verts.new((R + r * cos(a), r * sin(a), 0)))
    es = [bm.edges.new((ring[j], ring[(j + 1) % 10])) for j in range(10)]
    bmesh.ops.spin(bm, geom=ring + es, cent=(0, 0, 0), axis=(0, 1, 0), angle=radians(200), steps=seg)
    mesh_obj("PotHandle", bm, M["brass"], parent=root, loc=(-0.05, 0, 0.11), rot=(0, radians(80), 0))
    return root


def finjan(M, name, parent=None, loc=(0, 0, 0), coffee=True):
    """Small handle-less coffee cup."""
    root = empty(name, loc=loc, parent=parent)
    prof = [(0.0, 0.0), (0.013, 0.0), (0.016, 0.004), (0.022, 0.03), (0.0245, 0.046), (0.0228, 0.046), (0.0205, 0.03), (0.0145, 0.006), (0.0, 0.006)]
    lathe(name + "_cup", prof, M["ceramic"], parent=root)
    lathe(name + "_band", [(0.0247, 0.040), (0.0250, 0.042), (0.0247, 0.044)], M["brass"], parent=root)
    if coffee:
        lathe(name + "_coffee", [(0.0, 0.034), (0.0212, 0.034)], M["coffee"], parent=root)
    return root


def build_props(M):
    P = {}
    lathe("Saucer", [(0, 0), (0.045, 0.0), (0.052, 0.004), (0.050, 0.0055), (0.043, 0.003), (0, 0.003)], M["brass"], loc=(-0.66, -0.16, 0))
    finjan(M, "DeskCup", loc=(-0.66, -0.16, 0.003))
    bowl = empty("DateBowl", loc=(-0.70, 0.17, 0))
    lathe("Bowl", [(0, 0), (0.035, 0), (0.04, 0.004), (0.07, 0.03), (0.078, 0.045), (0.075, 0.045), (0.066, 0.03), (0.036, 0.007), (0, 0.007)], M["ceramic"], parent=bowl)
    import random
    rnd = random.Random(7)
    for i in range(11):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=0.011)
        a, r = rnd.uniform(0, 2 * pi), rnd.uniform(0, 0.04)
        o = mesh_obj(f"Date{i}", bm, M["dates"], parent=bowl, loc=(r * cos(a), r * sin(a), 0.02 + 0.012 * (i % 3) * (1 - r / 0.05)),
                     rot=(rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4), rnd.uniform(0, pi)))
        o.scale = (1.0, 1.9, 0.9)
    # notebook (bottom right) - the pencil and eraser of the seesaw live near it
    nb = empty("Notebook", loc=(0.70, -0.22, 0), rot=(0, 0, radians(-14)))
    box("NotebookPages", (0.145, 0.205, 0.012), M["paper"], parent=nb, loc=(0, 0, 0.0075), bevel=0.0008)
    box("NotebookCover", (0.150, 0.210, 0.003), M["cover"], parent=nb, loc=(0, 0, 0.015), bevel=0.001)
    box("NotebookBack", (0.150, 0.210, 0.002), M["cover"], parent=nb, loc=(0, 0, 0.001), bevel=0.0008)
    box("NotebookBand", (0.008, 0.211, 0.0034), M["brass"], parent=nb, loc=(0.045, 0, 0.0152))
    # eraser (fulcrum) and pencil (lever)
    P["eraser"] = box("Eraser", (0.022, 0.040, 0.012), M["eraser"], loc=(0.30, -0.105, 0.006), bevel=0.002)
    piv = empty("PencilPivot", loc=(0.30, -0.105, 0.012 + 0.0036))
    L = 0.175
    body = cylinder("PencilBody", 0.0036, L - 0.022, M["pencilpaint"], segs=6, parent=piv, loc=(-0.0275 + 0.011, 0, 0), rot=(0, radians(90), 0), smooth=0)
    body.location = (-0.115 + (L - 0.022) / 2, 0, 0)     # local x from -0.115 (blunt end) to +0.060 (tip)
    cylinder("PencilCone", 0.0036, 0.016, M["pencilwood"], segs=6, r2=0.0012, parent=piv, loc=(0.060 - 0.022 + 0.008, 0, 0), rot=(0, radians(90), 0), smooth=0)
    cylinder("PencilLead", 0.0012, 0.006, M["graphite"], segs=12, r2=0.0002, parent=piv, loc=(0.060 - 0.003, 0, 0), rot=(0, radians(90), 0))
    cylinder("PencilFerrule", 0.0039, 0.008, M["brass"], segs=24, parent=piv, loc=(-0.115 + 0.004, 0, 0), rot=(0, radians(90), 0))
    P["pencil_pivot"] = piv
    P["pencil_low_angle"] = math.asin(0.0156 / 0.060)        # tip resting on the desk
    P["pencil_high_angle"] = -math.asin(0.0156 / 0.115)      # blunt end on the desk (after the stomp)
    # desk lamp: base right of the plinth, head reaching over the front of the stone and aimed at its face
    base = Vector((0.71, 0.11, 0)); top = Vector((0.71, 0.11, 0.60)); headp = Vector((0.50, 0.02, 0.57))
    aim = Vector((LOGO["pos"][0] - 0.02, LOGO["pos"][1], 0.11))
    lamp = empty("DeskLamp", loc=base)
    lathe("LampBase", [(0, 0), (0.075, 0), (0.078, 0.004), (0.074, 0.014), (0.012, 0.02), (0, 0.02)], M["lampblack"], parent=lamp)
    cylinder("LampStem", 0.006, 0.59, M["brass"], parent=lamp, loc=(0, 0, 0.305))
    neck = cylinder("LampNeck", 0.005, (headp - top).length + 0.02, M["brass"], loc=(top + headp) / 2)
    neck.rotation_mode = 'QUATERNION'; neck.rotation_quaternion = (headp - top).to_track_quat('Z', 'Y')
    head = empty("LampHead", loc=headp)
    head.rotation_mode = 'QUATERNION'; head.rotation_quaternion = (aim - headp).to_track_quat('-Z', 'Y')
    lathe("LampShade", [(0.02, 0.05), (0.03, 0.045), (0.07, -0.03), (0.072, -0.03), (0.032, 0.048), (0.02, 0.053)], M["lampblack"], parent=head)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=0.012)
    mesh_obj("LampBulb", bm, M["bulb"], parent=head, loc=(0, 0, 0.020))
    # the spot sits just outside the emissive bulb mesh: a light inside its own bulb lights nothing
    ld = bpy.data.lights.new("LampSpot", 'SPOT'); ld.spot_size = radians(95); ld.spot_blend = 0.6; ld.shadow_soft_size = 0.025
    ld.color = (1.0, 0.72, 0.42); ld.energy = 0.0
    lo = bpy.data.objects.new("LampSpot", ld); link(lo, head); lo.location = (0, 0, -0.002)
    P["lamp_light"] = ld
    return P


# ------------------------------------------------------------------------------------------
# laptop
# ------------------------------------------------------------------------------------------
LAPTOP = dict(pos=(-0.30, 0.03), yaw=radians(14), w=0.32, d=0.22, t=0.012, pitch=0.0185, key=0.0162, key_h=0.0022,
              rows_y=[0.078, 0.0595, 0.041, 0.0225, 0.004], lid_tilt=radians(-17), travel=0.0012)


def build_laptop(M):
    Lp = LAPTOP
    root = empty("Laptop", loc=(Lp["pos"][0], Lp["pos"][1], 0), rot=(0, 0, Lp["yaw"]))
    box("LaptopBase", (Lp["w"], Lp["d"], Lp["t"]), M["alu"], parent=root, loc=(0, 0, Lp["t"] / 2), bevel=0.003, segs=4)
    top = Lp["t"]
    field_w = 14.5 * Lp["pitch"]
    box("KeyWell", (field_w + 0.004, 0.094 + 0.004, 0.0006), M["keywell"], parent=root, loc=(0, 0.041, top + 0.0001))
    box("Trackpad", (0.115, 0.068, 0.0004), M["alu"], parent=root, loc=(0, -0.062, top + 0.0001), bevel=0.0001)
    font = load_font("regular")
    keys = {}
    left = -field_w / 2

    def key(name, cx_pitches, row, width_pitches=1.0, legend=None):
        w = width_pitches * Lp["pitch"] - (Lp["pitch"] - Lp["key"])
        o = box("Key_" + name, (w, Lp["key"], Lp["key_h"]), M["keycap"], parent=root,
                loc=(left + cx_pitches * Lp["pitch"], Lp["rows_y"][row], top + 0.0004 + Lp["key_h"] / 2), bevel=0.0006, segs=3)
        if legend:
            cu = bpy.data.curves.new("Legend_" + name, 'FONT')
            cu.body = legend; cu.size = 0.0062; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
            if font:
                cu.font = font
            cu.materials.append(M["legend"])
            t = bpy.data.objects.new("Legend_" + name, cu); link(t, o); t.location = (0, 0, Lp["key_h"] / 2 + 0.00003)
        keys[name] = o
        return o

    for r, row in enumerate(film.ROWS):
        for i, ch in enumerate(row):
            key(ch, film.ROW_OFFSET[r] + i + 0.5, r, legend=ch.upper())
    key("backspace", 13.75, 0, 1.5); key("tab", 0.75, 1, 1.5); key("caps", 0.9, 2, 1.8); key("enter", 13.65, 2, 1.7)
    key("lshift", 1.15, 3, 2.3); key("rshift", 13.4, 3, 2.2)
    for i in range(3):
        key(f"modL{i}", 0.625 + 1.25 * i, 4, 1.25); key(f"modR{i}", 11.375 + 1.25 * i, 4, 1.25)
    key("space", 7.25, 4, 7.0)
    hinge = empty("LidHinge", loc=(0, Lp["d"] / 2 - 0.004, top), rot=(Lp["lid_tilt"], 0, 0), parent=root)
    lid_h = 0.208
    box("Lid", (Lp["w"], 0.006, lid_h), M["alu"], parent=hinge, loc=(0, 0.003, lid_h / 2), bevel=0.002, segs=3)
    plane_yz_facing("Bezel", 0.314, 0.201, M["glass"], parent=hinge, loc=(0, -0.0002, 0.0035))
    scr = plane_yz_facing("Screen", 0.300, 0.1875, M["screen"], parent=hinge, loc=(0, -0.0004, 0.0105))
    cylinder("HingeBar", 0.005, 0.24, M["alu"], parent=root, loc=(0, Lp["d"] / 2 - 0.004, top - 0.001), rot=(0, radians(90), 0))
    return dict(root=root, keys=keys, hinge=hinge, screen=scr)


# ------------------------------------------------------------------------------------------
# logo sculpture: stone slab on a basalt plinth, one extruded piece per traced logo piece
# ------------------------------------------------------------------------------------------
LOGO = dict(pos=(0.36, 0.17), yaw=radians(-7), width=0.33, thick=0.012, bevel=0.0009,
            plinth=(0.47, 0.135, 0.02), slab_t=0.032, margin_x=0.036, margin_z=0.024)


def logo_piece_mesh(name, polys, s, cx, cy, W, H, thick, bevel):
    """Extruded, bevelled mesh for one logo piece. Local frame: X right, Z up, front face toward -Y.
    Returns (mesh, centre) where centre is the bbox centre in logo coordinates (x, z).
    A 2D curve with fill_mode BOTH fills holes by nesting, so outlines and holes go in together."""
    cu = bpy.data.curves.new(name + "_cu", 'CURVE')
    cu.dimensions = '2D'; cu.fill_mode = 'BOTH'
    cu.extrude = thick / 2 - bevel; cu.bevel_depth = bevel; cu.bevel_resolution = 3; cu.resolution_u = 6
    for q in polys:
        pts = [((x - cx) * s, (cy - y) * s) for x, y in q["pts"]]
        n = len(pts)
        sp = cu.splines.new('BEZIER'); sp.bezier_points.add(n - 1); sp.use_cyclic_u = True
        for i, (x, y) in enumerate(pts):
            a = Vector(pts[i]) - Vector(pts[i - 1]); b = Vector(pts[(i + 1) % n]) - Vector(pts[i])
            ang = a.angle(b) if a.length > 0 and b.length > 0 else 0
            corner = ang > radians(33) or a.length > 0.012 and b.length > 0.012
            bp = sp.bezier_points[i]
            bp.co = (x, y, 0)
            bp.handle_left_type = bp.handle_right_type = 'VECTOR' if corner else 'AUTO'
            if not corner:                      # a smooth point next to a long straight run keeps that run straight
                if a.length > 0.012:
                    bp.handle_left_type = 'VECTOR'
                if b.length > 0.012:
                    bp.handle_right_type = 'VECTOR'
    tmp = bpy.data.objects.new(name + "_tmp", cu); link(tmp)
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bpy.data.objects.remove(tmp); bpy.data.curves.remove(cu)
    me.name = name
    xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]
    ctr = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)
    uv = me.uv_layers.new(name="UVMap") if not me.uv_layers else me.uv_layers[0]
    for l in me.loops:                          # UVs in artwork space, for an optional texture later
        v = me.vertices[l.vertex_index].co
        uv.data[l.index].uv = ((v.x / s + cx) / W, 1 - (cy - v.y / s) / H)
    for v in me.vertices:                       # curve space (x, y, extrude z) -> (x, -z, y), centred, back face at y=0
        x, y, z = v.co
        v.co = (x - ctr[0], -z - thick / 2, y - ctr[1])
    me.update()
    shade(me, 32)
    return me, ctr


def build_logo(M, J=None):
    J = J or load_logo()
    Lg = LOGO
    x0, y0, x1, y1 = J["art_bbox"]
    s = Lg["width"] / (x1 - x0)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    art_h = (y1 - y0) * s
    pw, pd, ph = Lg["plinth"]
    slab_w, slab_h = Lg["width"] + 2 * Lg["margin_x"], art_h + 2 * Lg["margin_z"]
    slab_y = pd / 2 - Lg["slab_t"] / 2 - 0.012            # slab sits at the back of the plinth
    face_y = slab_y - Lg["slab_t"] / 2                     # slab front face (local y)
    root = empty("LogoRoot", loc=(Lg["pos"][0], Lg["pos"][1], 0), rot=(0, 0, Lg["yaw"]))
    box("Plinth", (pw, pd, ph), M["basalt"], parent=root, loc=(0, 0, ph / 2), bevel=0.0015)
    slab = box("Slab", (slab_w, Lg["slab_t"], slab_h), M["stone"], parent=root, loc=(0, slab_y, ph + slab_h / 2), bevel=0.0012)
    zc = ph + slab_h / 2                                   # art centre height
    pieces = {}
    for name, p in J["parts"].items():
        me, ctr = logo_piece_mesh("Logo_" + name, p["polys"], s, cx, cy, J["width"], J["height"], Lg["thick"], Lg["bevel"])
        me.materials.append(M["logo_" + p["group"]])
        o = bpy.data.objects.new("Logo_" + name, me); link(o, root)
        home = Vector((ctr[0], face_y + 0.0006, zc + ctr[1]))          # seated: back face 0.6 mm inside the stone
        o.location = home
        pieces[name] = dict(obj=o, home=home, hidden=home + Vector((0, Lg["thick"] + 0.0004, 0)),
                            size=(max(v.co.x for v in me.vertices) * 2, max(v.co.z for v in me.vertices) * 2))
    return dict(root=root, pieces=pieces, face_y=face_y, plinth=Lg["plinth"], slab=slab, slab_top=ph + slab_h, zc=zc,
                art_h=art_h, scale=s)


# ------------------------------------------------------------------------------------------
# the companion: a small coral character (original toy design: rounded block body, two eyes, stub limbs)
# ------------------------------------------------------------------------------------------
CL = dict(bw=0.024, bd=0.018, bh=0.018, leg_h=0.005, scale=1.3)


def build_claude(M):
    c = CL
    root = empty("Companion")                           # feet-contact point, yaw
    root.scale = (c["scale"],) * 3
    body = box("CompanionBody", (c["bw"], c["bd"], c["bh"]), M["claude"], parent=root, loc=(0, 0, c["leg_h"] + c["bh"] / 2), bevel=0.0042, segs=6)
    eyes = []
    for sx in (-1, 1):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=1.0)
        e = mesh_obj("CompanionEye" + "LR"[sx > 0], bm, M["eye"], parent=body, loc=(sx * 0.0052, -c["bd"] / 2 + 0.0002, 0.0016))
        e.scale = (0.0019, 0.0014, 0.0033)
        eyes.append(e)
    arms = []
    for sx in (-1, 1):
        piv = empty("CompanionArmPivot" + "LR"[sx > 0], loc=(sx * (c["bw"] / 2 + 0.0008), 0, 0.001), parent=body)
        box("CompanionArm" + "LR"[sx > 0], (0.0042, 0.0052, 0.0085), M["claude"], parent=piv, loc=(sx * 0.0012, 0, -0.0032), bevel=0.0017, segs=4)
        arms.append(piv)
    legs = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            l = box(f"CompanionLeg{sx}{sy}", (0.0046, 0.0046, c["leg_h"] + 0.003), M["claude"], parent=root,
                    loc=(sx * 0.0052, sy * 0.0046, (c["leg_h"] + 0.003) / 2), bevel=0.0016, segs=4)
            legs.append(l)
    cloth = box("PolishCloth", (0.011, 0.002, 0.011), M["cloth"], parent=arms[1], loc=(0.002, -0.004, -0.007), bevel=0.0008)
    cloth.scale = (0, 0, 0)
    return dict(root=root, body=body, eyes=eyes, arms=arms, legs=legs, cloth=cloth, body_z=c["leg_h"] + c["bh"] / 2)


# ------------------------------------------------------------------------------------------
# lights + world
# ------------------------------------------------------------------------------------------
def build_lights():
    Ls = {}
    for n in ("SunGold", "SunRise", "Moon"):
        d = bpy.data.lights.new(n, 'SUN'); d.angle = radians(0.45); d.energy = 0
        o = bpy.data.objects.new(n, d); link(o); o.rotation_mode = 'QUATERNION'
        Ls[n] = o
    Ls["Moon"].data.angle = radians(1.5)
    d = bpy.data.lights.new("NicheGlow", 'AREA'); d.size = 0.3; d.energy = 2.0; d.color = (1.0, 0.7, 0.42)
    o = bpy.data.objects.new("NicheGlow", d); link(o); o.location = (-0.72, BACK_Y + 0.04, 0.92); o.rotation_euler = (radians(20), 0, 0)
    Ls["Niche"] = o
    d = bpy.data.lights.new("Fill", 'AREA'); d.size = 2.5; d.energy = 0.0; d.color = (0.8, 0.86, 1.0)
    o = bpy.data.objects.new("Fill", d); link(o); o.location = (0.3, -2.2, 1.4)
    o.rotation_euler = (Vector((0.1, 0, 0.1)) - Vector(o.location)).to_track_quat('-Z', 'Y').to_euler()
    o.visible_glossy = False
    Ls["Fill"] = o
    w = bpy.data.worlds.new("World"); bpy.context.scene.world = w
    Ls["world_bg"] = node_tree_of(w, "ShaderNodeBackground", "Background").nodes["Background"]
    return Ls


def build():
    J = load_logo()
    M = make_materials(J)
    C = dict(M=M)
    C["room"] = build_room(M)
    C["props"] = build_props(M)
    C["laptop"] = build_laptop(M)
    C["logo"] = build_logo(M, J)
    C["claude"] = build_claude(M)
    C["lights"] = build_lights()
    return C
