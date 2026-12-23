"""Voltz 3D hardware plate baker (Blender 5.x Cycles GPU).

    python tools/panel_paint.py
    blender -b -P tools/render_plates.py -- --all [--draft]
    blender -b -P tools/render_plates.py -- --page PATCH [--draft]

Renders Voltz as a physical West Coast inspired hardware synthesizer:
  - Satin brushed anodized silver-grey aluminum panel between oiled matte walnut cheeks
  - Fluted black Strataz knobs with satin aluminum collars (gold on MOD A / SPARK, crimson on BEND MASTER)
  - Dark recessed smoked readout glass under raised bezels
  - On VOLTZ: brushed steel fold / gate scope bezel + backlit orange SPARK hardware lamp key
  - On PATCH: dual-baked 8x8 illuminated banana-pin matrix (plate_patch.png = recessed dark banana sockets;
    plate_patch_on.png = glowing 3D color-coded banana pins plugged into all 64 sockets!) plus
    three 3D beveled action keys (CLASSIC, REPATCH, CLEAR).
"""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import panel  # noqa: E402
import panel_geom as G  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DRAFT = "--draft" in ARGS
RUN_ALL = "--all" in ARGS
PAGES_TO_RENDER = G.PAGES if RUN_ALL else [b for a, b in zip(ARGS, ARGS[1:]) if a == "--page"]
OUT = TOOLS / "chassis"
T = math.radians(G.TILT)
ST, CT = math.sin(T), math.cos(T)
Z = G.PANEL_Z


def wx(px):
    return (px - G.W / 2.0) / G.PPU


def wy(py, z):
    return ((G.H / 2.0 - py) / G.PPU - z * ST) / CT


def srgb(c):
    return tuple(((v / 255.0) / 12.92) if v / 255.0 <= 0.04045 else (((v / 255.0) + 0.055) / 1.055) ** 2.4 for v in c)


def setup_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 48 if DRAFT else 160
    scene.cycles.use_denoising = True
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX", "CUDA", "HIP", "METAL"):
        try:
            prefs.compute_device_type = backend
            prefs.refresh_devices()
            if any(dev.type == backend for dev in prefs.devices):
                for dev in prefs.devices:
                    dev.use = dev.type == backend
                scene.cycles.device = "GPU"
                break
        except (TypeError, RuntimeError):
            continue
    scene.render.resolution_x, scene.render.resolution_y = G.W, G.H
    scene.render.resolution_percentage = 100
    scene.render.image_settings.color_mode = "RGB"
    scene.world = bpy.data.worlds.new("Studio")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.18, 0.19, 0.21, 1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.55
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.38
    return scene


def material(name, color, metal=0.0, rough=0.4, coat=0.0, spec=None, emit_col=None, emit_str=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    if coat:
        p.inputs["Coat Weight"].default_value = coat
        p.inputs["Coat Roughness"].default_value = 0.12
    if spec is not None:
        p.inputs["Specular IOR Level"].default_value = spec
    if emit_col is not None and emit_str > 0.0:
        p.inputs["Emission Color"].default_value = (*emit_col, 1)
        p.inputs["Emission Strength"].default_value = emit_str
    return m


def grain(m, scale, strength):
    nt = m.node_tree
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = 0.008
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], nt.nodes["Principled BSDF"].inputs["Normal"])
    return m


def projected(m, picture, x0, y0, w, h, z, top_only=None, emit=0.0):
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (G.PPU / w, G.PPU * CT / h, 1)
    mp.inputs["Location"].default_value = ((G.W / 2.0 - x0) / w, 1.0 - (G.H / 2.0 - y0) / h + z * ST * G.PPU / h, 0)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(OUT / picture))
    tex.extension = "EXTEND"
    tex.interpolation = "Cubic"
    nt.links.new(geo.outputs["Position"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    out = tex.outputs["Color"]
    if top_only is not None:
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        top = nt.nodes.new("ShaderNodeMapRange")
        top.inputs["From Min"].default_value, top.inputs["From Max"].default_value = 0.55, 0.90
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs["A"].default_value = (*top_only, 1)
        nt.links.new(geo.outputs["Normal"], sep.inputs["Vector"])
        nt.links.new(sep.outputs["Z"], top.inputs["Value"])
        nt.links.new(top.outputs["Result"], mix.inputs["Factor"])
        nt.links.new(out, mix.inputs["B"])
        out = mix.outputs["Result"]
    nt.links.new(out, bsdf.inputs["Base Color"])
    if emit:
        nt.links.new(out, bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit
    return m


def walnut():
    """Matte oiled dark walnut cheeks (Strataz / hardware style)."""
    m = material("Walnut", (0.10, 0.06, 0.035), 0.0, 0.70, 0.0, 0.08)
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (5.2, 0.30, 5.0)
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "X"
    wave.inputs["Scale"].default_value = 1.7
    wave.inputs["Distortion"].default_value = 5.5
    wave.inputs["Detail"].default_value = 4.5
    wave.inputs["Detail Scale"].default_value = 1.4
    fine = nt.nodes.new("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value = 28.0
    fine.inputs["Detail"].default_value = 6.0
    add = nt.nodes.new("ShaderNodeMath")
    add.operation = "MULTIPLY_ADD"
    add.inputs[1].default_value = 0.35
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.16, (*srgb((42, 26, 18)), 1)
    e[1].position, e[1].color = 0.94, (*srgb((132, 88, 56)), 1)
    mid = ramp.color_ramp.elements.new(0.54)
    mid.color = (*srgb((86, 56, 36)), 1)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.06
    bump.inputs["Distance"].default_value = 0.01
    nt.links.new(geo.outputs["Position"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], fine.inputs["Vector"])
    nt.links.new(fine.outputs["Fac"], add.inputs[0])
    nt.links.new(wave.outputs["Fac"], add.inputs[2])
    nt.links.new(add.outputs["Value"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(fine.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def finish(o, name, mat, bevel=0.0, segments=4):
    o.name = name
    o.data.materials.append(mat)
    if bevel:
        mod = o.modifiers.new("Rolled edge", "BEVEL")
        mod.width, mod.segments = bevel, segments
        normal = o.modifiers.new("Machined normals", "WEIGHTED_NORMAL")
        normal.keep_sharp = True
    return o


def box(name, loc, dims, mat, bevel=0.03, segments=4):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, name, mat, bevel, segments)


def slab(name, x0, y0, x1, y1, z1, h, mat, bevel=0.03, segments=4):
    ya, yb = wy(y0, z1), wy(y1, z1)
    return box(name, (wx((x0 + x1) / 2.0), (ya + yb) / 2.0, z1 - h / 2.0),
               ((x1 - x0) / G.PPU, ya - yb, h), mat, bevel, segments)


def lathe(scene, name, x, y, z0, profile, mat, flutes=0, depth=0.0, seg=200):
    bm = bmesh.new()
    loops = []
    for zf, rf, kw in profile:
        loop = []
        for i in range(seg):
            a = i * math.tau / seg
            g = (0.5 - 0.5 * math.cos(flutes * a)) ** 1.6 if flutes else 0.0
            r = rf * (1.0 - depth * kw * g)
            loop.append(bm.verts.new((r * math.cos(a), r * math.sin(a), zf)))
        loops.append(loop)
    for la, lb in zip(loops, loops[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((la[i], la[j], lb[j], lb[i]))
    bm.faces.new(loops[-1])
    bm.faces.new(list(reversed(loops[0])))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for f in me.polygons:
        f.use_smooth = len(f.vertices) == 4
    o = bpy.data.objects.new(name, me)
    o.location = (x, y, z0)
    scene.collection.objects.link(o)
    me.materials.append(mat)
    return o


def render_page(page_name, pins_lit=False):
    scene = setup_scene()
    PANEL = srgb((214, 218, 222))
    black = material("Knob black", (0.013, 0.014, 0.016), 0.0, 0.36, 0.25)
    captop = material("Knob cap", (0.012, 0.013, 0.015), 0.0, 0.46, 0.0, 0.35)
    silver_col = material("Aluminum collar", (0.72, 0.75, 0.78), 1.0, 0.26)
    gold_col = material("Brass collar", (0.86, 0.62, 0.28), 1.0, 0.24)
    red_col = material("Crimson collar", (0.76, 0.12, 0.12), 0.85, 0.26)
    bezel_steel = material("Scope bezel", (0.58, 0.62, 0.66), 1.0, 0.28)
    rim = material("Window rim", (0.012, 0.013, 0.016), 0.0, 0.34, 0.3)
    slot = material("Slot", (0.002, 0.003, 0.004), 0.0, 0.8)
    glass = material("Readout glass", (0.006, 0.007, 0.009), 0.0, 0.42, 0.0, 0.12)
    lens = material("Scope glass", (0.003, 0.004, 0.006), 0.0, 0.35, 0.0, 0.06)
    steel = material("Screw", (0.64, 0.66, 0.68), 1.0, 0.30)
    base = material("Chassis", (0.010, 0.011, 0.014), 0.0, 0.6)
    socket_metal = material("Socket metal", (0.042, 0.046, 0.054), 0.18, 0.58, 0.0, 0.20)
    pin_tip = material("Banana tip", (0.88, 0.90, 0.94), 1.0, 0.16)

    R, KH = G.KNOB

    def knob(px, py, collar_mat):
        x, y = wx(px), wy(py, Z)
        h = KH
        lathe(scene, "Knob skirt", x, y, Z, [
            (0, 0.965 * R, 0), (0.03 * h, R, 0), (0.09 * h, R, 0),
            (0.13 * h, 0.95 * R, 0), (0.22 * h, 0.76 * R, 0), (0.24 * h, 0.70 * R, 0),
        ], black)
        lathe(scene, "Knob grip", x, y, Z, [
            (0.20 * h, 0.735 * R, 0), (0.25 * h, 0.735 * R, 1),
            (0.86 * h, 0.70 * R, 1), (0.90 * h, 0.695 * R, 0),
        ], black, flutes=40, depth=0.045, seg=360)
        lathe(scene, "Knob collar", x, y, Z, [
            (0.89 * h, 0.70 * R, 0), (0.95 * h, 0.70 * R, 0),
            (0.995 * h, 0.655 * R, 0), (1.0 * h, 0.60 * R, 0),
        ], collar_mat)
        lathe(scene, "Knob cap", x, y, Z, [
            (0.99 * h, 0.61 * R, 0), (1.012 * h, 0.585 * R, 0),
            (1.008 * h, 0.40 * R, 0), (1.004 * h, 0.02 * R, 0),
        ], captop)

    def window(q):
        x0, y0, x1, y1 = q
        slab("Well", x0 - 2, y0 - 2, x1 + 2, y1 + 2, Z + 0.004, 0.02, slot, 0)
        slab("Glass", x0, y0, x1, y1, Z + 0.012, 0.02, glass, 0)
        w = 4
        for a in ((x0 - w, y0 - w, x1 + w, y0), (x0 - w, y1, x1 + w, y1 + w),
                  (x0 - w, y0 - w, x0, y1 + w), (x1, y0 - w, x1 + w, y1 + w)):
            slab("Rim", *a, Z + 0.042, 0.055, rim, 0.012, 3)

    def scope_bezel():
        x0, y0, x1, y1 = G.SCOPE_GLASS
        slab("Scope well", x0 - 4, y0 - 4, x1 + 4, y1 + 4, Z + 0.005, 0.02, slot, 0)
        slab("Scope glass", x0, y0, x1, y1, Z + 0.016, 0.02, lens, 0)
        b = 7
        for a in ((x0 - b, y0 - b, x1 + b, y0), (x0 - b, y1, x1 + b, y1 + b),
                  (x0 - b, y0 - b, x0, y1 + b), (x1, y0 - b, x1 + b, y1 + b)):
            slab("Scope bezel", *a, Z + 0.082, 0.10, bezel_steel, 0.020, 4)

    def hw_key(x0, y0, x1, y1, tex_name, col_rgb, emit_v=0.22):
        c_lin = srgb(col_rgb)
        slab("Key well", x0 - 3, y0 - 3, x1 + 3, y1 + 3, Z + 0.005, 0.02, slot, 0)
        m = material("Key_" + tex_name, c_lin, 0.0, 0.50, 0.0, 0.18)
        projected(m, tex_name, x0, y0, x1 - x0, y1 - y0, Z + 0.11, top_only=c_lin, emit=emit_v)
        slab("Key cap", x0, y0, x1, y1, Z + 0.11, 0.13, m, 0.032, 5)

    def banana_matrix(lit):
        """Render all 64 3D banana jacks (unplugged sockets or plugged glowing color pins)."""
        row_ring_mats = []
        row_pin_mats = []
        for r, rgb in enumerate(G.ROW_COLORS):
            c_lin = srgb(rgb)
            # Subtle colored anodized collar ring on the socket
            row_ring_mats.append(material("Ring_%d" % r, c_lin, 0.25, 0.42, 0.0, 0.25))
            # Vibrant glowing molded banana pin cap when plugged
            row_pin_mats.append(material("Pin_%d" % r, c_lin, 0.0, 0.26, 0.30, 0.38,
                                         emit_col=c_lin, emit_str=0.88))

        for r in range(8):
            for c in range(8):
                x0, y0, x1, y1 = G.pin_rect(r, c)
                cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
                # Dark recessed jack pad plate
                slab("JackPad_%d_%d" % (r, c), x0 + 6, y0 + 3, x1 - 6, y1 - 3,
                     Z + 0.016, 0.024, socket_metal, 0.012, 2)
                x, y = wx(cx), wy(cy, Z + 0.016)
                # Outer colored banana bushing ring
                lathe(scene, "Bushing_%d_%d" % (r, c), x, y, Z + 0.016, [
                    (0.0, 0.165, 0), (0.045, 0.160, 0), (0.055, 0.132, 0), (0.035, 0.095, 0), (0.0, 0.095, 0),
                ], row_ring_mats[r], seg=48)
                if not lit:
                    # Deep dark banana socket bore (unplugged)
                    lathe(scene, "Bore_%d_%d" % (r, c), x, y, Z + 0.014, [
                        (0.0, 0.098, 0), (0.038, 0.096, 0), (0.038, 0.01, 0),
                    ], slot, seg=32)
                else:
                    # Plugged 3D glowing color-coded banana pin!
                    lathe(scene, "Plug_%d_%d" % (r, c), x, y, Z + 0.016, [
                        (0.0, 0.115, 0), (0.06, 0.145, 0), (0.14, 0.148, 0),
                        (0.18, 0.125, 0), (0.205, 0.075, 0), (0.21, 0.02, 0),
                    ], row_pin_mats[r], seg=48)
                    # Bright metallic center contact pin dot
                    lathe(scene, "Tip_%d_%d" % (r, c), x, y, Z + 0.212, [
                        (0.0, 0.048, 0), (0.018, 0.045, 0), (0.024, 0.01, 0),
                    ], pin_tip, seg=28)

        # 3 bottom action keys (CLASSIC, REPATCH, CLEAR)
        for kpid, ((kx0, ky0, kx1, ky1), _, col) in G.PATCH_KEYS.items():
            hw_key(kx0, ky0, kx1, ky1, "print_%s.png" % kpid, col, emit_v=0.14 if kpid != "m_clear" else 0.04)

    def screw(px, py, r=0.075):
        x, y = wx(px), wy(py, Z)
        lathe(scene, "Screw", x, y, Z, [
            (0, r, 0), (0.02, r, 0), (0.035, 0.8 * r, 0), (0.04, 0.5 * r, 0), (0.04, 0.01, 0),
        ], steel, seg=48)
        box("Screw slot", (x, y, Z + 0.04), (1.5 * r, 0.22 * r, 0.02), slot, 0)

    def area(name, loc, power, color, size, height, aim=(0, 0, 0.3)):
        bpy.ops.object.light_add(type="AREA", location=loc)
        o = bpy.context.object
        o.name = name
        o.rotation_euler = (Vector(aim) - o.location).to_track_quat("-Z", "Y").to_euler()
        o.data.energy, o.data.color = power, color
        o.data.shape = "RECTANGLE"
        o.data.size, o.data.size_y = size, height

    slug = page_name.lower().replace(" ", "_")
    slab("Chassis", -120, -120, G.W + 120, G.H + 160, 0.10, 0.4, base, 0)
    # Brushed anodized silver-grey aluminum panel (matte so zero glare, crisp dark print)
    panel_m = grain(
        projected(material("Anodized aluminum", PANEL, 0.12, 0.64, 0.0, 0.16),
                  "print_%s.png" % slug, 0, 0, G.W, G.H, Z, top_only=PANEL),
        260.0, 0.025,
    )
    slab("Panel", G.CHEEK - 2, -60, G.W - G.CHEEK + 2, G.H + 90, Z, 0.30, panel_m, 0.02, 3)
    wood = walnut()
    slab("Cheek L", -80, -90, G.CHEEK, G.H + 140, Z + 0.34, 0.9, wood, 0.06, 8)
    slab("Cheek R", G.W - G.CHEEK, -90, G.W + 80, G.H + 140, Z + 0.34, 0.9, wood, 0.06, 8)

    for idx, cell in G.cells(page_name):
        p = G.parts(cell)
        pid = panel.params[idx][0]
        cmat = red_col if pid == "b_bend" else (
            gold_col if (page_name == "BENT" or pid == "sparkamt") else silver_col
        )
        knob(*p["knob"], cmat)
        window(p["window"])

    if page_name == "VOLTZ":
        scope_bezel()
        sx0, sy0, sx1, sy1 = G.SPARK_KEY
        hw_key(sx0, sy0, sx1, sy1, "print_spark.png", G.COL_ORANGE, emit_v=0.34)
    elif page_name == "PATCH":
        banana_matrix(pins_lit)

    screw(50, G.HEADER_Y)
    screw(G.W - 50, G.HEADER_Y)

    # Balanced warm-neutral studio 4-point lighting (Strataz recipe tuned for silver aluminum)
    area("Key softbox", (-8, 6, 15), 1080, (1.0, 0.97, 0.93), 9, 6)
    area("Front fill", (2, -12, 9), 400, (0.98, 0.99, 1.0), 14, 4)
    area("Right edge", (12, 2, 7), 360, (0.86, 0.93, 1.0), 4, 8)
    area("Back strip", (0, 10, 7), 300, (1.0, 0.96, 0.90), 13, 1.2)

    bpy.ops.object.camera_add(location=(0, -ST * 40, CT * 40), rotation=(T, 0, 0))
    cam = bpy.context.object
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = G.W / G.PPU
    cam.data.clip_end = 500
    scene.camera = cam

    (OUT / "pointer.json").write_text(json.dumps(dict(
        dy=round(-KH * 1.008 * ST * G.PPU, 2),
        rx=round(R * G.CAP * G.PPU, 2),
        ry=round(R * G.CAP * CT * G.PPU, 2),
    ), indent=1) + "\n")
    suffix = "_on" if pins_lit else ""
    prefix = "draft_" if DRAFT else "plate_"
    scene.render.filepath = str(OUT / ("%s%s%s.png" % (prefix, slug, suffix)))
    bpy.ops.render.render(write_still=True)


for pname in PAGES_TO_RENDER:
    print("Rendering 3D plate:", pname, flush=True)
    render_page(pname, pins_lit=False)
    if pname == "PATCH":
        print("Rendering 3D lit-pins plate: PATCH (_on)", flush=True)
        render_page(pname, pins_lit=True)
