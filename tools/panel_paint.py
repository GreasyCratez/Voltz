"""panel_paint.py - high-res 3x print plates for Voltz's brushed anodized aluminum chassis.

    python tools/panel_paint.py

Draws crisp dark ink on satin brushed silver-grey anodized aluminum (Strataz / aesthetic),
color-coded module header tabs, the Greasy.wtf mark (via gc_mark.stamp, never text), the 8x8
banana-pin matrix legends, hardware key cap legends, and the exposed 1973 phenolic amber PCB on BENT.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gc_mark  # noqa: E402
import panel  # noqa: E402
import panel_geom as G  # noqa: E402

S = 3
ALUM = (214, 218, 222)
INK = (26, 30, 36)
SOFT = (74, 82, 92)
RULE = (138, 146, 156)
TAB_TXT = (248, 249, 251)
OUT = os.path.join(HERE, "chassis")
os.makedirs(OUT, exist_ok=True)


def font(size, kind="semi"):
    name = {
        "semi": "BarlowSemiCondensed-SemiBold.ttf",
        "medium": "BarlowSemiCondensed-Medium.ttf",
        "black": "TitilliumWeb-Black.ttf",
        "bold": "TitilliumWeb-Bold.ttf",
    }[kind]
    return ImageFont.truetype(os.path.join(HERE, "fonts", name), int(round(size * S)))


def text(d, x, y, s, size, fill=INK, anchor="lm", track=0.0, kind="semi"):
    f = font(size, kind)
    if not track:
        d.text((x * S, y * S), s, font=f, fill=fill, anchor=anchor)
        return f.getlength(s) / S
    w = sum(f.getlength(c) for c in s) / S + track * (len(s) - 1)
    cx = x - w / 2.0 if anchor[0] == "m" else x - w if anchor[0] == "r" else x
    for c in s:
        d.text((cx * S, y * S), c, font=f, fill=fill, anchor="l" + anchor[1])
        cx += f.getlength(c) / S + track
    return w


def brushed_aluminum():
    """Satin brushed anodized silver-grey aluminum panel with subtle horizontal micro-brushing."""
    rng = np.random.default_rng(208)
    h, w = G.H * S, G.W * S
    # Fine horizontal brushed lines
    row_noise = rng.normal(0.0, 2.2, (h, 1)).astype(np.float32)
    fine = rng.normal(0.0, 1.3, (h // 2, w // 4)).astype(np.float32)
    fine_img = Image.fromarray(np.clip(128 + fine * 14, 0, 255).astype(np.uint8)).resize((w, h), Image.BILINEAR)
    fine_arr = (np.asarray(fine_img, np.float32) - 128.0) / 14.0
    # Very gentle satin metallic vertical gradient
    yy = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    grad = -3.0 * yy
    base = np.array(ALUM, np.float32)[None, None, :] + (row_noise + fine_arr + grad)[..., None] * np.array([1.0, 1.0, 1.02], np.float32)
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB")


def frame(d, box, title, tab_col=INK):
    x0, y0, x1, y1 = box
    d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=9 * S, outline=SOFT, width=int(1.4 * S))
    f = font(19)
    w = sum(f.getlength(c) for c in title) / S + 1.8 * (len(title) - 1)
    d.rounded_rectangle([x0 * S, y0 * S, (x0 + w + 30) * S, (y0 + G.TAB_H) * S], radius=9 * S, fill=tab_col)
    d.rectangle([x0 * S, (y0 + 12) * S, (x0 + 12) * S, (y0 + G.TAB_H) * S], fill=tab_col)
    d.rectangle([(x0 + w + 18) * S, y0 * S, (x0 + w + 30) * S, (y0 + 12) * S], fill=tab_col)
    text(d, x0 + 15, y0 + G.TAB_H / 2.0 - 0.5, title, 19, TAB_TXT, "lm", 1.8)


def scale(d, x, y, bipolar, steps=0):
    r = G.KNOB[0] * G.PPU
    n = steps if 2 <= steps <= 12 else 11
    for i in range(n):
        a = math.radians(-G.SWEEP / 2.0 + G.SWEEP * i / (n - 1))
        major = i in (0, n - 1) or (n % 2 == 1 and i == n // 2) or 2 <= steps <= 12
        centre = bipolar and n % 2 == 1 and i == n // 2
        p = [(x + q * math.sin(a), y - q * math.cos(a)) for q in (r + 5, r + (13 if centre else 12 if major else 9.5))]
        d.line([(p[0][0] * S, p[0][1] * S), (p[1][0] * S, p[1][1] * S)],
               fill=G.COL_RED if centre else (INK if major else SOFT),
               width=int((3.2 if centre else 2.2 if major else 1.5) * S))


def header(im, d, page):
    # Greasy.wtf mark (always via gc_mark.stamp, never text)
    gc_mark.stamp(im, 64 * S, int((G.HEADER_Y - 100 / gc_mark.ASPECT / 2) * S), 100 * S, INK)
    x = 182 + text(d, 182, G.HEADER_Y - 1, "VOLTZ", 31, INK, "lm", 5.5, "black") + 18
    d.line([x * S, (G.HEADER_Y - 14) * S, x * S, (G.HEADER_Y + 14) * S], fill=SOFT, width=int(1.4 * S))
    text(d, x + 18, G.HEADER_Y, G.SUBTITLE[page], 21, SOFT, "lm", 0.3, "medium")

    w = text(d, G.W - 74, G.HEADER_Y, page, 22, INK, "rm", 3.2)
    # 6 banana-jack color dots beside page name
    dots = [G.COL_RED, G.COL_GREEN, G.COL_BLUE, G.COL_ORANGE, G.COL_GOLD, G.COL_PURPLE]
    dx1 = G.W - 74 - w - 16
    for k, col in enumerate(reversed(dots)):
        cx = dx1 - k * 14 - 5
        d.ellipse([(cx - 4.5) * S, (G.HEADER_Y - 4.5) * S, (cx + 4.5) * S, (G.HEADER_Y + 4.5) * S],
                  fill=col, outline=INK, width=int(0.8 * S))
    d.line([44 * S, 57 * S, (G.W - 44) * S, 57 * S], fill=RULE, width=int(1.3 * S))


def paint_patch_matrix(im, d):
    """Draw the 8x8 Program Card Banana Matrix legends, traces, and bottom hint."""
    frame(d, G.MATRIX_FRAME, "PROGRAM CARD MATRIX", G.COL_BLUE)

    # Subtle column header labels with dark input-jack ring icon (measured width so zero collision)
    f_col = font(16, "semi")
    for c, cname in enumerate(panel.PIN_COLS):
        x0, _, x1, _ = G.pin_rect(0, c)
        cx = (x0 + x1) / 2.0
        # Subtle vertical bus guide line behind jacks
        d.line([cx * S, 124 * S, cx * S, 558 * S], fill=(182, 188, 196), width=int(1.5 * S))
        tw = sum(f_col.getlength(ch) for ch in cname) / S + 0.7 * (len(cname) - 1)
        tot_w = 12 + tw
        lx = cx - tot_w / 2.0
        d.ellipse([(lx) * S, 102 * S, (lx + 9) * S, 111 * S], fill=(32, 36, 42), outline=INK, width=S)
        text(d, lx + 13, 107, cname, 16, INK, "lm", 0.7, "semi")

    # 8 Color-coded Source Row labels + horizontal bus tracks
    for r, rname in enumerate(panel.PIN_ROWS):
        _, y0, _, y1 = G.pin_rect(r, 0)
        cy = (y0 + y1) / 2.0
        col = G.ROW_COLORS[r]
        # Subtle tinted row bus track
        tint = tuple(int(ALUM[k] * 0.86 + col[k] * 0.14) for k in range(3))
        d.rounded_rectangle([54 * S, (y0 + 2) * S, 926 * S, (y1 - 2) * S], radius=6 * S, fill=tint)
        # Horizontal circuit line starts cleanly at the jack field (clear of row labels!)
        d.line([158 * S, cy * S, 916 * S, cy * S], fill=tuple(int(ALUM[k] * 0.55 + col[k] * 0.45) for k in range(3)), width=int(2.2 * S))
        # Color-coded banana ring icon
        d.ellipse([58 * S, (cy - 9) * S, 76 * S, (cy + 9) * S], fill=col, outline=INK, width=int(1.2 * S))
        d.ellipse([64 * S, (cy - 3.5) * S, 70 * S, (cy + 3.5) * S], fill=(22, 24, 28))
        text(d, 82, cy, rname, 16.5, INK, "lm", 0.7, "semi")

    # Bottom right hint next to CLEAR key
    text(d, 700, 579, "TAP JACKS TO PLUG / UNPLUG", 15, SOFT, "lm", 0.6, "semi")
    text(d, 700, 598, "KNOBS ON RIGHT SCALE & INVERT", 15, SOFT, "lm", 0.6, "medium")

    # Row-pair color indicator pills beside the 4 ATTENUVERT cell labels on the right column
    pair_cols = [
        (G.ROW_COLORS[0], G.ROW_COLORS[1]),
        (G.ROW_COLORS[2], G.ROW_COLORS[3]),
        (G.ROW_COLORS[4], G.ROW_COLORS[5]),
        (G.ROW_COLORS[6], G.ROW_COLORS[7]),
    ]
    for r, (ca, cb) in enumerate(pair_cols):
        cell = G.cell_rect("PATCH", 0, r)
        nx, ny = G.parts(cell)["name"]
        rx = cell[2] - 14
        d.ellipse([(rx - 22) * S, (ny - 6) * S, (rx - 10) * S, (ny + 6) * S], fill=ca, outline=INK, width=S)
        d.ellipse([(rx - 6) * S, (ny - 6) * S, (rx + 6) * S, (ny + 6) * S], fill=cb, outline=INK, width=S)


def paint_bent_pcb(im, d):
    """Exposed 1973 phenolic amber-brown circuit board (REV GC-99) with Banana-Lightning mascot."""
    x0, y0, x1, y1 = G.PCB_BOX
    # Warm 1973 translucent amber-brown phenolic fiberglass board
    PCB_BG = (96, 48, 22)
    PCB_EDGE = (62, 30, 14)
    COPPER = (132, 74, 34)
    GOLD = (224, 182, 92)
    SILK = (244, 236, 218)
    WIRE_RED = (218, 66, 56)
    WIRE_BLU = (72, 148, 236)
    WIRE_GRN = (78, 198, 134)

    d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=10 * S, fill=PCB_BG, outline=GOLD, width=int(2.2 * S))
    # Subtle fiberglass weave texture
    for gx in range(x0 + 18, x1 - 14, 24):
        d.line([gx * S, (y0 + 10) * S, gx * S, (y1 - 10) * S], fill=(104, 54, 26), width=S)
    for gy in range(y0 + 18, y1 - 14, 24):
        d.line([(x0 + 10) * S, gy * S, (x1 - 10) * S, gy * S], fill=(104, 54, 26), width=S)

    # Gold perimeter via stitching
    for vx in range(x0 + 16, x1 - 12, 22):
        for vy in (y0 + 12, y1 - 12):
            d.ellipse([(vx - 3.5) * S, (vy - 3.5) * S, (vx + 3.5) * S, (vy + 3.5) * S], fill=GOLD)
            d.ellipse([(vx - 1.5) * S, (vy - 1.5) * S, (vx + 1.5) * S, (vy + 1.5) * S], fill=PCB_EDGE)

    # Tone-on-tone hidden copper mascot: Dual Banana-Plug Lightning Crest
    cx, cy = (x0 + x1) / 2.0, 316.0
    d.ellipse([(cx - 72) * S, (cy - 72) * S, (cx + 72) * S, (cy + 72) * S],
              fill=(110, 58, 28), outline=COPPER, width=int(2.2 * S))
    # Lightning wavefold bolt inside crest
    bolt = [
        (cx + 8, cy - 52), (cx - 26, cy + 4), (cx - 2, cy + 4),
        (cx - 14, cy + 52), (cx + 28, cy - 6), (cx + 2, cy - 6),
    ]
    d.polygon([(px * S, py * S) for px, py in bolt], fill=COPPER, outline=(168, 108, 52), width=int(1.6 * S))
    # Two stylized banana plug tips flanking the crest
    for sign in (-1, 1):
        bx = cx + sign * 48
        d.rounded_rectangle([(bx - 7) * S, (cy - 22) * S, (bx + 7) * S, (cy + 22) * S],
                            radius=4 * S, fill=COPPER, outline=(168, 108, 52), width=int(1.2 * S))

    # Authentic vintage DIP chips & components
    def chip(bx0, by0, bx1, by1, top_lbl, bot_lbl):
        d.rounded_rectangle([bx0 * S, by0 * S, bx1 * S, by1 * S], radius=4 * S,
                            fill=(34, 32, 34), outline=(146, 138, 124), width=int(1.5 * S))
        # Gold IC pins top & bottom
        for px in range(bx0 + 12, bx1 - 10, 14):
            d.rectangle([(px - 3) * S, (by0 - 7) * S, (px + 3) * S, by0 * S], fill=GOLD)
            d.rectangle([(px - 3) * S, by1 * S, (px + 3) * S, (by1 + 7) * S], fill=GOLD)
        text(d, (bx0 + bx1) / 2.0, (by0 + by1) / 2.0 - 9, top_lbl, 15, SILK, "mm", 1.2, "bold")
        text(d, (bx0 + bx1) / 2.0, (by0 + by1) / 2.0 + 10, bot_lbl, 13, GOLD, "mm", 0.8, "semi")

    chip(392, 108, 586, 166, "U1  WAVEFOLDER", "5-STAGE OP-AMP ARRAY")
    chip(694, 108, 888, 166, "U2  OPTO CELL", "DUAL CDS LOW-PASS GATE")
    # Vintage timing crystal / RC can
    d.rounded_rectangle([558 * S, 434 * S, 722 * S, 474 * S], radius=12 * S,
                        fill=(182, 186, 190), outline=(92, 96, 102), width=int(1.6 * S))
    text(d, 640, 454, "Y1  PULSER RC", 14, INK, "mm", 0.8, "bold")

    # Hand-routed bodge wires & gold traces routed cleanly in channels AROUND all silkscreen notes
    # Left 4 traces (MOD A): enter at y=162, 291, 420, 549 -> route along center vertical corridor (x=548..572)
    d.line([(356 * S, 162 * S), (376 * S, 162 * S), (392 * S, 137 * S)], fill=WIRE_RED, width=int(2.8 * S))
    d.line([(356 * S, 244 * S), (534 * S, 244 * S), (552 * S, 174 * S)], fill=GOLD, width=int(2.2 * S))
    d.line([(356 * S, 428 * S), (538 * S, 428 * S), (558 * S, 452 * S)], fill=WIRE_BLU, width=int(2.4 * S))
    d.line([(356 * S, 514 * S), (536 * S, 514 * S), (566 * S, 474 * S)], fill=GOLD, width=int(2.2 * S))
    # Right 4 traces (MOD B): enter along right corridor (x=722..742)
    d.line([(924 * S, 162 * S), (904 * S, 162 * S), (888 * S, 137 * S)], fill=WIRE_RED, width=int(2.8 * S))
    d.line([(924 * S, 244 * S), (746 * S, 244 * S), (728 * S, 174 * S)], fill=WIRE_GRN, width=int(2.4 * S))
    d.line([(924 * S, 428 * S), (742 * S, 428 * S), (722 * S, 452 * S)], fill=GOLD, width=int(2.2 * S))
    d.line([(924 * S, 514 * S), (744 * S, 514 * S), (714 * S, 474 * S)], fill=WIRE_RED, width=int(2.4 * S))

    # Plain-English silkscreen bend callout notes (completely clear of all traces)
    notes_l = [
        (372, 200, "VACTROL AGE:", "sluggish aged CdS cells"),
        (372, 266, "RAIL SAG:", "+/-15V droop on LPG hits"),
        (372, 326, "FOLD BLEED:", "untrimmed op-amp grit"),
        (372, 384, "PIN X-TALK:", "banana-row bleed"),
    ]
    for nx, ny, head, desc in notes_l:
        text(d, nx, ny, head, 14, GOLD, "lm", 0.6, "bold")
        text(d, nx, ny + 18, desc, 13, SILK, "lm", 0.2, "medium")

    notes_r = [
        (752, 200, "SPRING KICK:", "piezo tank crash"),
        (752, 266, "CLOCK DRIFT:", "unstable pulser RC"),
        (752, 326, "OPTO TYPE:", "VTL / Aged / Hot LED"),
        (752, 384, "BEND OFF:", "100% bit-identical"),
    ]
    for nx, ny, head, desc in notes_r:
        text(d, nx, ny, head, 14, GOLD, "lm", 0.6, "bold")
        text(d, nx, ny + 18, desc, 13, SILK, "lm", 0.2, "medium")

    # WARRANTY VOID IF BENT crimson sticker (cleanly placed clear of traces)
    d.rounded_rectangle([372 * S, 454 * S, 540 * S, 492 * S], radius=5 * S, fill=G.COL_RED, outline=SILK, width=int(1.2 * S))
    text(d, 456, 473, "WARRANTY VOID IF BENT", 13.5, SILK, "mm", 0.6, "bold")

    # Legend with Greasy.wtf mark (completely clear of all traces!)
    gc_mark.stamp(im, 488 * S, 532 * S, 96 * S, SILK)
    text(d, 598, 550, "VOLTZ   REV GC-99  + mods", 16, SILK, "lm", 1.2, "bold")
    text(d, 640, 592, "(c) GreasyCratez  *  HAND-WIRED IN THE CRATES", 13, GOLD, "mm", 0.8, "semi")


def paint_key_cap(filename, w, h, bg_col, txt, sub_glyph=None):
    """Paint a 3x resolution key cap texture for Blender projection."""
    im = Image.new("RGB", (w * S, h * S), bg_col)
    d = ImageDraw.Draw(im)
    fg = (250, 250, 250) if sum(bg_col) < 420 else INK
    if sub_glyph == "spark":
        cx = w * 0.5
        # Crisp wavefolded lightning glyph above SPARK label
        pts = [(cx - 34, 34), (cx - 18, 20), (cx - 4, 42), (cx + 10, 16), (cx + 24, 42), (cx + 36, 26)]
        d.line([(px * S, py * S) for px, py in pts], fill=fg, width=int(4.2 * S), joint="curve")
        text(d, cx, h * 0.69, txt, 24, fg, "mm", 2.2, "black")
    else:
        text(d, w * 0.5, h * 0.5, txt, 18, fg, "mm", 1.5, "black")
    im.save(os.path.join(OUT, filename))


def paint(page, ground):
    im = ground.copy()
    d = ImageDraw.Draw(im)
    header(im, d, page)

    for caption, box, _ in G.columns(page):
        tab_col = G.COL_ACCENT.get((page, caption), G.COL_SLATE)
        frame(d, box, caption, tab_col)

    if page == "VOLTZ":
        frame(d, G.SCOPE_FRAME, "FOLD / GATE SCOPE", G.COL_RED)
        frame(d, G.SPARK_FRAME, "NEW PATCH", G.COL_ORANGE)
    elif page == "PATCH":
        paint_patch_matrix(im, d)
    elif page == "BENT":
        paint_bent_pcb(im, d)

    for idx, cell in G.cells(page):
        p = G.parts(cell)
        kx, ky = p["knob"]
        nx, ny = p["name"]
        scale(d, kx, ky, G.is_bipolar(idx), G.steps_of(idx))
        pid = panel.params[idx][0]
        lbl_col = G.COL_RED if pid == "b_bend" else INK
        text(d, nx, ny, G.short(idx), 20, lbl_col, "lm", 1.2, "semi")

    slug = page.lower().replace(" ", "_")
    im.save(os.path.join(OUT, "print_%s.png" % slug))
    print("painted print_%s.png" % slug)


def main():
    ground = brushed_aluminum()
    for page in G.PAGES:
        paint(page, ground)

    # Paint 3D hardware key cap prints
    sx0, sy0, sx1, sy1 = G.SPARK_KEY
    paint_key_cap("print_spark.png", sx1 - sx0, sy1 - sy0, G.COL_ORANGE, "SPARK", "spark")
    for kpid, ((kx0, ky0, kx1, ky1), lbl, col) in G.PATCH_KEYS.items():
        paint_key_cap("print_%s.png" % kpid, kx1 - kx0, ky1 - ky0, col, lbl)
    print("All Voltz print layers written to tools/chassis/")


if __name__ == "__main__":
    main()
