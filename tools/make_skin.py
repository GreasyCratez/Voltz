"""Voltz skin composer: live controls, fold / gate scope & 64 illuminated banana-pin buttons over 3D Blender plates.

    python tools/make_skin.py build/params.json skins --preview docs/skin-preview
"""
import argparse
import json
import os
import sys
from pathlib import Path
from PIL import Image, ImageDraw

here = Path(__file__).resolve().parent
sdk = Path(os.getenv("MPC_SDK", here.parents[2]))
sys.path.insert(0, str(sdk / "tools"))
from gen_ui import (  # noqa: E402
    Obj, obj, entry, component_definition as comp, action,
    knob_filmstrip_data, overlay_component, knob_overlay_data, button_data, dump_json,
)
import art, gc_mark, panel, scope  # noqa: E402  # gc_mark prints the Greasy.wtf logo via panel_paint.py
import panel_geom as G  # noqa: E402
from knob_indent_line import indent_line_strip  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("params", type=Path)
ap.add_argument("out", type=Path)
ap.add_argument("--preview", type=Path, required=True)
args = ap.parse_args()
for path in (args.out, args.preview):
    path.mkdir(parents=True, exist_ok=True)
for old in args.out.glob("*"):
    old.unlink()

P = json.loads(args.params.read_text(encoding="utf-8"))["params"]
assert len(P) == len(panel.params) and all(p["name"] == q[1] for p, q in zip(P, panel.params)), \
    "panel.py and build/params.json disagree"

ID = panel.ID
CHASSIS = here / "chassis"
PTR = json.loads((CHASSIS / "pointer.json").read_text(encoding="utf-8"))

WARM = (250, 242, 224)
FOCUS = (218, 102, 34)
RED_TXT = (255, 118, 110)
KNOB_BOX = 72
POINTER_FRAMES = 101
VALUE_SIZE = 27

# Lively preview state for Page 1 scope meters
SHOW = {
    ID["live_lpg1"]: 0.82,
    ID["live_lpg2"]: 0.56,
    ID["live_step"]: 0.60,   # step 3 lit
    ID["live_wave"]: 0.65,   # richly folded wave
}


def handle(i): return "Parameter %d" % i
def rect(*v): return " ".join(str(int(round(x))) for x in v)
def argb(c): return "ff%02x%02x%02x" % tuple(c[:3])
def norm(i): return SHOW.get(i, P[i]["default"])


def blend_white(c, f=0.52):
    """Bright high-contrast readout tint for dark inset glass (>10:1 contrast)."""
    return tuple(int(c[k] * (1.0 - f) + 250 * f) for k in range(3))


assets = {}
defs = {"knob overlay": overlay_component("KnobOverlay", knob_overlay_data(False), "ff111418")}
tabs, links, touch = [], [], []
ACTS = [
    action("Mouse Down", "Q-Link", "Data", ""),
    action("Double Click", "Show Overlay", "Data", "knob overlay"),
    action("Enter Pressed", "Show Overlay", "Data", "knob overlay"),
]


def asset(name, make):
    if name not in assets:
        assets[name] = make()
    return name


def frame_of(name, frames, v):
    im = assets[name]
    h = im.height // frames
    f = min(frames - 1, max(0, int(round(v * (frames - 1)))))
    return im.crop((0, f * h, im.width, (f + 1) * h))


def value_label(col, size, just="left"):
    return obj(
        ("version", 1),
        ("textStyle", obj(
            ("version", 1),
            ("font", obj(("version", 1), ("name", "Titillium Web"), ("style", "SemiBold"), ("height", float(size)))),
            ("colour", argb(col)),
            ("justification", just + " verticallyCentred"),
            ("case", "Original"),
        )),
        ("type", "Value"),
        ("handleName", "Data"),
    )


def focus(w, h, col):
    return entry(
        "focus", "Focus",
        obj(("version", 1), ("backgroundColour", "18ffffff"), ("outlineColour", argb(col)),
            ("backgroundInset", 1.0), ("outlineThickness", 2.0)),
        rect(0, 0, w, h), "No", "Show", "WhenFocussed",
    )


def film(file, frames, animated=False):
    pairs = [("version", 2), ("imageType", "FilmStrip"), ("colour", "0"),
             ("image", file), ("numFrames", frames), ("handleName", "Data")]
    if animated:
        pairs.append(("animated", True))
    return Obj(pairs)


def picture(name, file, frames, i, x, y):
    im = assets[file]
    w, h = im.width, im.height // frames
    kids.append(entry(name, "Image", film(file, frames), rect(x, y, w, h), "No", "Show", "Always",
                      remap=[("Data", handle(i))]))
    fg.alpha_composite(frame_of(file, frames, norm(i)), (int(x), int(y)))


def loop(name, file, frames, x, y, tick=0):
    im = assets[file]
    w, h = im.width, im.height // frames
    kids.append(entry(name, "Image", film(file, frames, True), rect(x, y, w, h), "No", "Show", "Always",
                      remap=[("Data", handle(0))]))
    fg.alpha_composite(im.crop((0, (tick % frames) * h, w, (tick % frames + 1) * h)), (int(x), int(y)))


def still(name, file, x, y):
    im = assets[file]
    kids.append(entry(name, "Image", obj(("version", 2), ("imageType", "Regular"), ("colour", "0"), ("image", file)),
                      rect(x, y, im.width, im.height), "No", "Show", "Always"))
    fg.alpha_composite(im, (int(x), int(y)))


def pointer_strip():
    c = KNOB_BOX / 2.0
    return indent_line_strip(
        KNOB_BOX, POINTER_FRAMES, (c, c + PTR["dy"]), (PTR["rx"], 0), (0, -PTR["ry"]),
        sweep=G.SWEEP, rho=(0.16, 0.95), width=0.19, depth=1.0, paint=(250, 248, 244),
    )


def live_text(x, y, w, h, s, size, col):
    ImageDraw.Draw(fg).text((x, y + h / 2.0), s, font=art.font(int(round(size * 0.72)), "bold"), fill=col, anchor="lm")


def cell(i, q, accent_col):
    x0, y0, x1, y1 = q
    w, h = x1 - x0, y1 - y0
    p = G.parts(q)
    kx, ky = p["knob"]
    wx0, wy0, wx1, wy1 = p["window"]
    pid = panel.params[i][0]
    kind = G.ICONS.get(pid)
    txt_col = RED_TXT if pid == "b_bend" else (WARM if accent_col == G.COL_SLATE else blend_white(accent_col, 0.54))
    file = asset("pointer.png", pointer_strip)
    text_w = wx1 - wx0 - 14 - (44 if kind else 0)
    tag = "%02x%02x%02x" % txt_col
    key = "cell %d %d %d %s" % (w, h, text_w, tag)
    if key not in defs:
        defs[key] = comp(
            ACTS,
            [
                focus(w, h, FOCUS),
                entry("knob", "Knob", knob_filmstrip_data(file, POINTER_FRAMES),
                      rect(kx - x0 - KNOB_BOX / 2, ky - y0 - KNOB_BOX / 2, KNOB_BOX, KNOB_BOX),
                      "No", "Show", "Always"),
                entry("value", "Label", value_label(txt_col, VALUE_SIZE),
                      rect(wx0 - x0 + 9, wy0 - y0, text_w, wy1 - wy0),
                      "No", "Show", "Always"),
            ],
            "00000000",
        )
    kids.append(entry(P[i]["name"], key, obj(("version", 1), ("handleName", "Data")),
                      rect(x0, y0, w, h), "Yes", "Hide", "Always", remap=[("Data", handle(i))]))
    touch.append((len(tabs), P[i]["name"], x0, y0, w, h))
    live_text(wx0 + 9, wy0, text_w, wy1 - wy0, P[i]["display"], VALUE_SIZE, txt_col)
    fg.alpha_composite(frame_of(file, POINTER_FRAMES, norm(i)), (int(kx - KNOB_BOX / 2), int(ky - KNOB_BOX / 2)))
    if kind:
        n = len(panel.params[i][7])
        file2 = asset("icon_%s_%s.png" % (kind, tag), lambda: art.icons(kind, 38, txt_col))
        picture(P[i]["name"] + " icon", file2, n, i, wx1 - 42, wy0 + (wy1 - wy0 - 38) // 2)


def begin(name):
    global bg, fg, kids
    slug = name.lower().replace(" ", "_")
    bg = Image.open(CHASSIS / ("plate_%s.png" % slug)).convert("RGBA")
    assert bg.size == (G.W, G.H)
    fg = Image.new("RGBA", bg.size)
    kids = []


def qmap(groups):
    q = {13 + c - 4 * r: v for c, col in enumerate(groups) for r, v in enumerate(col)}
    return Obj(("Q-Link %d" % n, q.get(n, -1)) for n in range(1, 17))


def finish(name, groups, boxes):
    num = len(tabs)
    _, key, sub = panel.TABS[num]
    assert panel.TABS[num][0] == name
    file = "page_%d.png" % num
    assets[file] = bg.convert("RGB")
    tabs.append(obj(
        ("version", 1),
        ("tabName", name),
        ("fnKeyIndex", key),
        ("fnKeySubIndex", sub),
        ("componentDefinition", comp([], kids, "ff181c20", bg_image=file)),
        ("qlinkBoundsData", boxes),
    ))
    links.append(obj(("Tab", key + 1), ("SubTab", sub + 1), ("Bank Direction", "Column"), ("Q-Links", qmap(groups))))
    im = bg.copy()
    im.alpha_composite(fg)
    safe = name.replace(" ", "_")
    im.convert("RGB").save(args.preview / ("%d-%s.png" % (num + 1, safe)))
    d = ImageDraw.Draw(im)
    for b in boxes:
        x, y, w, h = map(int, b.split())
        d.rounded_rectangle((x, y, x + w, y + h), 6, outline=FOCUS, width=2)
    im.convert("RGB").save(args.preview / ("%d-%s (Q-Link frames).png" % (num + 1, safe)))


def voltz_scope():
    """Live Wavefolder + Dual Optical Vactrol Scope inside G.SCOPE_GLASS."""
    sx, sy = G.SCOPE_GLASS[0], G.SCOPE_GLASS[1]
    bg.alpha_composite(scope.field(), (sx, sy))

    w_im, wx, wy, wf = scope.wave_strip()
    picture("wavefolder", asset("scope_wave.png", lambda: w_im), wf, ID["live_wave"], sx + wx, sy + wy)

    sc_im, scx, scy, scf = scope.scan_loop()
    loop("scope scan", asset("scope_scan.png", lambda: sc_im), scf, sx + scx, sy + scy, 9)

    v1_im, v1x, v1y, v1f = scope.vactrol_strip(scope.CELL_L[0], scope.CELL_L[1], scope.ORANGE)
    picture("vactrol 1", asset("scope_vtl1.png", lambda: v1_im), v1f, ID["live_lpg1"], sx + v1x, sy + v1y)

    v2_im, v2x, v2y, v2f = scope.vactrol_strip(scope.CELL_R[0], scope.CELL_R[1], scope.BLUE)
    picture("vactrol 2", asset("scope_vtl2.png", lambda: v2_im), v2f, ID["live_lpg2"], sx + v2x, sy + v2y)

    st_im, stx, sty, stf = scope.step_strip()
    picture("seq steps", asset("scope_steps.png", lambda: st_im), stf, ID["live_step"], sx + stx, sy + sty)

    still("scope sheen", asset("scope_sheen.png", scope.glass_sheen), sx, sy)


def clear_button(pid, box):
    """Invisible tap target over a 3D Blender-baked momentary hardware key."""
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    fname = "clear_%dx%d.png" % (bw, bh)
    file = asset(fname, lambda: Image.new("RGBA", (bw, bh), (0, 0, 0, 0)))
    idx = ID[pid]
    pname = P[idx]["name"]
    data = button_data(file, file, 1, 1)
    kids.append(entry(pname, "Button", data, rect(x0, y0, bw, bh), "No", "Show", "Always",
                      remap=[("Data", handle(idx))]))
    touch.append((len(tabs), pname, x0, y0, bw, bh))


def patch_matrix():
    """Cut all 64 illuminated banana pins from plate_patch.png & plate_patch_on.png."""
    plate_off = Image.open(CHASSIS / "plate_patch.png").convert("RGB")
    plate_on = Image.open(CHASSIS / "plate_patch_on.png").convert("RGB")

    for r in range(8):
        for c in range(8):
            x0, y0, x1, y1 = G.pin_rect(r, c)
            bw, bh = x1 - x0, y1 - y0
            pid = "p%d%d" % (r, c)
            idx = ID[pid]
            pname = P[idx]["name"]
            off_f = asset("pin_%d_%d_off.png" % (r, c), lambda a=(x0, y0, x1, y1): plate_off.crop(a))
            on_f = asset("pin_%d_%d_on.png" % (r, c), lambda a=(x0, y0, x1, y1): plate_on.crop(a))
            kids.append(entry(pname, "Button", button_data(on_f, off_f, 1, 1),
                              rect(x0, y0, bw, bh), "No", "Show", "Always",
                              remap=[("Data", handle(idx))]))
            touch.append((len(tabs), pname, x0, y0, bw, bh))
            # Render default plugged pins in the offline preview!
            if (r, c) in panel.DEFAULT_PINS:
                fg.paste(assets[on_f].convert("RGBA"), (x0, y0))

    # 3 bottom hardware action keys (CLASSIC, REPATCH, CLEAR)
    for kpid, (kbox, _, _) in G.PATCH_KEYS.items():
        clear_button(kpid, kbox)


def build_page(name):
    begin(name)
    if name == "VOLTZ":
        voltz_scope()
        clear_button("spark", G.SPARK_KEY)
        cell(ID["sparkamt"], G.SPARK_CELL, G.COL_ORANGE)
    elif name == "PATCH":
        patch_matrix()

    groups, boxes = [], []
    for caption, (fx0, fy0, fx1, fy1), col in G.columns(name):
        acc = G.COL_ACCENT.get((name, caption), G.COL_SLATE)
        for i, q in col:
            cell(i, q, acc)
        groups.append([i for i, _ in col])
        boxes.append(rect(fx0 + 3, G.ROW0 - 3, fx1 - fx0 - 6, G.PITCH * (len(col) - 1) + G.CELL_H + 6))
    finish(name, groups, boxes)


for name in G.PAGES:
    build_page(name)
art.tile_art().save(args.params.parent / "tile_art.png")

# All 16 Program Mode Q-Links (vertical columns of 4)
PROGRAM_MODE = [
    ["timbre", "symm", "cwave", "coct"],
    ["mpitch", "mindex", "mmode", "mwave"],
    ["lpg1", "lpg2", "vdecay", "volume"],
    ["att_se", "att_pu", "smix", "dmix"],
]

# Overlap & completeness checks
for a in range(len(touch)):
    for b in range(a + 1, len(touch)):
        ta, na, ax, ay, aw, ah = touch[a]
        tb, nb, bx, by, bw, bh = touch[b]
        if ta == tb and ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah:
            sys.exit("touch areas overlap on page %d: %s / %s" % (ta + 1, na, nb))

placed = {n for _, n, *_ in touch}
live_ids = set(range(panel.LIVE_START, panel.LIVE_START + panel.LIVE))
missing = [p[1] for idx, p in enumerate(panel.params) if idx not in live_ids and p[1] not in placed]
assert not missing, "not on any page: %s" % missing
assert len(tabs) == len(panel.TABS)

total = 0
for name, im in assets.items():
    im.save(args.out / name, optimize=True)
    if not name.startswith("page_"):
        total += im.width * im.height * 4
print("skin: %d images, strips/pins unpack to %.1f MB (pages %.1f MB)" %
      (len(assets), total / 1e6, len(tabs) * 1280 * 628 * 4 / 1e6))

strings = [obj(("key", handle(p["index"])), ("value", p["choices"]))
           for p in P if p["choices"] and panel.params[p["index"]][6] == "choice"]
info = obj(("version", 1), ("type", "CompleteDescription"))
tui = obj(
    ("version", 1),
    ("componentDefinitions", obj(
        ("version", 2),
        ("importFiles", []),
        ("localComponentDefinitions", [obj(("key", k), ("value", v)) for k, v in defs.items()]),
    )),
    ("replacementStrings", strings),
    ("info", info),
    ("tabs", tabs),
)
q = obj(
    ("version", 4),
    ("info", info),
    ("Screen Mode Q-Links", obj(("version", 4), ("map", links))),
    ("Program Mode Q-Links", qmap([[ID[k] for k in col] for col in PROGRAM_MODE])),
)
for fn, data in (("TUI", obj(("pageData", tui))), ("Q-Links", q)):
    (args.out / (fn + ".json")).write_text(dump_json(data) + "\n", encoding="utf-8")
