"""scope.py - Live Wavefolder + Dual Optical Vactrol Scope for Voltz Page 1 (390 x 310 glass).

Layers composited back-to-front inside G.SCOPE_GLASS:
  1. Static dark optical glass graticule, Wavefolder readout frame, Dual Vactrol optical cell housings,
     and 5-Step Cobalt-Blue Sequential Voltage LED bar.
  2. 25-frame live Wavefolder Oscilloscope strip (bound to live_wave: morphs from pure sine to deep 5-stage folds!)
  3. 24-frame subtle animated oscilloscope trace scan pulse (animated=True)
  4. Dual 17-frame glowing amber/orange CdS optical Vactrol cells (bound to live_lpg1 & live_lpg2!)
  5. 6-frame Cobalt-Blue 5-Step Sequencer LED chaser (bound to live_step!)
  6. Curved glass reflection sheen overlay
"""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
W, H = 390, 310

RED    = (244, 92, 86)
AMBER  = (255, 186, 78)
ORANGE = (255, 134, 52)
BLUE   = (86, 162, 255)
GREEN  = (78, 226, 152)
SOFT   = (146, 162, 178)

WAVE_BOX = (14, 30, W - 14, 156)     # 362 x 126 wavefolder oscilloscope window
CELL_Y = 204                         # center y of dual optical vactrol cells
CELL_L = (106, CELL_Y)               # LPG 1 CdS optocoupler center
CELL_R = (284, CELL_Y)               # LPG 2 CdS optocoupler center
CELL_R_PX = 36
STEP_Y = 280                         # 5-step sequential voltage LED strip

WAVE_FRAMES = 25
METER_FRAMES = 17
STEP_FRAMES = 6
SCAN_FRAMES = 24


def _font(size, bold=True):
    name = "BarlowSemiCondensed-SemiBold.ttf" if bold else "BarlowSemiCondensed-Medium.ttf"
    return ImageFont.truetype(str(HERE / "fonts" / name), size)


def field():
    """Static recessed scope glass grid, dual vactrol optocoupler wells, and 5-step LED sockets."""
    im = Image.new("RGBA", (W, H), (10, 13, 18, 248))
    d = ImageDraw.Draw(im)

    # Oscilloscope graticule
    wx0, wy0, wx1, wy1 = WAVE_BOX
    for x in range(wx0 + 26, wx1, 32):
        d.line([(x, wy0), (x, wy1)], fill=(54, 72, 92, 52), width=1)
    for y in range(wy0 + 21, wy1, 21):
        d.line([(wx0, y), (wx1, y)], fill=(54, 72, 92, 52), width=1)
    ym = (wy0 + wy1) // 2
    d.line([(wx0, ym), (wx1, ym)], fill=(96, 120, 148, 86), width=1)
    d.rounded_rectangle([wx0, wy0, wx1, wy1], radius=4, outline=(74, 96, 118, 135), width=1)

    fs = _font(12, True)
    d.text((16, 12), "WAVEFOLDER", font=fs, fill=AMBER + (225,), anchor="lt")
    d.text((W - 16, 12), "ADAA 5-STAGE", font=fs, fill=SOFT + (205,), anchor="rt")

    # Dual Physical Vactrol Cell Housings (CdS serpentine pattern inside glass well)
    for cx, cy, lbl, col in ((CELL_L[0], CELL_L[1], "LPG 1  VTL", ORANGE),
                             (CELL_R[0], CELL_R[1], "LPG 2  VTL", BLUE)):
        r = CELL_R_PX
        d.ellipse([cx - r - 3, cy - r - 3, cx + r + 3, cy + r + 3],
                  fill=(6, 8, 12, 255), outline=(72, 86, 102, 165), width=2)
        d.ellipse([cx - r + 2, cy - r + 2, cx + r - 2, cy + r - 2],
                  fill=(16, 14, 14, 255), outline=(48, 42, 38, 140), width=1)
        # Resting dark CdS serpentine grid lines
        for row in range(-2, 3):
            yy = cy + row * 10
            dx = int(math.sqrt(max(0, (r - 9) ** 2 - (row * 10) ** 2)))
            if dx > 4:
                d.line([(cx - dx, yy), (cx + dx, yy)], fill=(56, 46, 36, 145), width=2)
        d.text((cx, cy + r + 13), lbl, font=_font(12, True), fill=col + (220,), anchor="mm")

    # Center badge between the two vactrols
    d.text((W // 2, CELL_Y - 8), "DUAL", font=_font(16, True), fill=SOFT + (185,), anchor="mm")
    d.text((W // 2, CELL_Y + 9), "OPTO", font=_font(11, True), fill=SOFT + (155,), anchor="mm")

    # Bottom 5-Step Sequential Voltage LED strip
    d.line([(16, 260), (W - 16, 260)], fill=(54, 72, 92, 115), width=1)
    d.text((18, STEP_Y), "5-STEP", font=_font(12, True), fill=BLUE + (225,), anchor="lm")
    for k in range(5):
        sx = 94 + k * 58
        d.rounded_rectangle([sx - 20, STEP_Y - 10, sx + 20, STEP_Y + 10], radius=5,
                            fill=(12, 18, 28, 240), outline=(58, 86, 124, 155), width=1)
        d.text((sx, STEP_Y), "%d" % (k + 1), font=_font(12, True), fill=(76, 106, 148, 195), anchor="mm")
    return im


def _west_fold(x, timbre):
    """Smooth mirror of the 5-stage parallel wavefolder for oscilloscope visualization."""
    gain = 0.55 + timbre * 2.85
    u = x * gain
    th = (0.12, 0.30, 0.52, 0.76, 1.04)
    wg = (-1.85, 2.35, -2.50, 2.35, -2.10)
    y = u * 1.15
    for tk, wk in zip(th, wg):
        ax = abs(u)
        if ax > tk:
            y += wk * (ax - tk if u > 0 else -(ax - tk))
    folded = math.tanh(y * 0.68)
    mix = min(1.0, timbre * 1.45)
    return x * (1.0 - mix) + folded * mix


def wave_strip():
    """25-frame live Wavefolder oscilloscope strip (pure sine -> deep 5-stage harmonic folds)."""
    wx0, wy0, wx1, wy1 = WAVE_BOX
    bw, bh = wx1 - wx0, wy1 - wy0
    strip = Image.new("RGBA", (bw, bh * WAVE_FRAMES), (0, 0, 0, 0))
    for fi in range(WAVE_FRAMES):
        t = fi / float(WAVE_FRAMES - 1)
        glow = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        core = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        dg, dc = ImageDraw.Draw(glow), ImageDraw.Draw(core)
        pts = []
        for ix in range(8, bw - 8, 2):
            ph = (ix - 8) / float(bw - 16) * 2.0
            s = math.sin(2.0 * math.pi * ph)
            val = _west_fold(s, t)
            y = bh * 0.5 - val * (bh * 0.39)
            pts.append((ix, y))
        # Shift color smoothly from emerald-amber (low fold) to hot orange-crimson (deep fold)
        r = int(96 + 159 * min(1.0, t * 1.35))
        g = int(- 110 * t)
        b = int(144 - 84 * t)
        dg.line(pts, fill=(r, g, b, 195), width=5)
        dc.line(pts, fill=(255, 244, 224, 245), width=2)
        glow = glow.filter(ImageFilter.GaussianBlur(2.6))
        glow.alpha_composite(core)
        strip.paste(glow, (0, fi * bh))
    return strip, wx0, wy0, WAVE_FRAMES


def vactrol_strip(cx, cy, base_col):
    """17-frame glowing physical CdS optocoupler cell strip (dark -> warm radiant glow)."""
    r = CELL_R_PX + 8
    size = r * 2
    strip = Image.new("RGBA", (size, size * METER_FRAMES), (0, 0, 0, 0))
    for fi in range(METER_FRAMES):
        t = fi / float(METER_FRAMES - 1)
        if t < 0.03:
            continue
        frame = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        glow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        dg = ImageDraw.Draw(glow)
        rad = int((CELL_R_PX - 4) * (0.35 + 0.65 * t))
        dg.ellipse([r - rad, r - rad, r + rad, r + rad],
                   fill=base_col + (int(70 + 180 * t),))
        glow = glow.filter(ImageFilter.GaussianBlur(5.5))
        frame.alpha_composite(glow)
        d = ImageDraw.Draw(frame)
        # Bright heated CdS serpentine lines inside cell
        for row in range(-2, 3):
            yy = r + row * 10
            dx = int(math.sqrt(max(0, (CELL_R_PX - 9) ** 2 - (row * 10) ** 2)))
            if dx > 4:
                hot = (min(255, int(base_col[0] + 65 * t)),
                       min(255, int(base_col[1] + 95 * t)),
                       min(255, int(base_col[2] + 95 * t)), int(90 + 165 * t))
                d.line([(r - dx, yy), (r + dx, yy)], fill=hot, width=2)
        # Central LED hot spot
        cr = int(5 + 9 * t)
        d.ellipse([r - cr, r - cr, r + cr, r + cr], fill=(255, 246, 224, int(130 * t)))
        strip.paste(frame, (0, fi * size))
    return strip, cx - r, cy - r, METER_FRAMES


def step_strip():
    """6-frame Cobalt-Blue 5-Step Sequencer LED bar (frame 0 = off, frames 1..5 = step 1..5 lit)."""
    x0, y0, bw, bh = 68, STEP_Y - 14, 290, 28
    strip = Image.new("RGBA", (bw, bh * STEP_FRAMES), (0, 0, 0, 0))
    for fi in range(STEP_FRAMES):
        if fi == 0:
            continue
        frame = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        glow = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        k = fi - 1
        sx = (94 + k * 58) - x0
        cy = bh // 2
        dg = ImageDraw.Draw(glow)
        dg.rounded_rectangle([sx - 21, cy - 11, sx + 21, cy + 11], radius=5, fill=BLUE + (230,))
        glow = glow.filter(ImageFilter.GaussianBlur(3.2))
        frame.alpha_composite(glow)
        d = ImageDraw.Draw(frame)
        d.rounded_rectangle([sx - 19, cy - 9, sx + 19, cy + 9], radius=4, fill=(116, 186, 255, 245))
        d.text((sx, cy), "%d" % fi, font=_font(12, True), fill=(12, 20, 34, 255), anchor="mm")
        strip.paste(frame, (0, fi * bh))
    return strip, x0, y0, STEP_FRAMES


def scan_loop():
    """Subtle animated oscilloscope sweep cursor (24 frames, animated=True)."""
    wx0, wy0, wx1, wy1 = WAVE_BOX
    bw, bh = wx1 - wx0, wy1 - wy0
    strip = Image.new("RGBA", (bw, bh * SCAN_FRAMES), (0, 0, 0, 0))
    for fi in range(SCAN_FRAMES):
        frame = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        d = ImageDraw.Draw(frame)
        cx = int(12 + (bw - 24) * (fi / float(SCAN_FRAMES)))
        for dx, al in ((-10, 8), (-6, 16), (-3, 28), (0, 48), (2, 18)):
            xx = cx + dx
            if 4 <= xx < bw - 4:
                d.line([(xx, 4), (xx, bh - 4)], fill=AMBER + (al,), width=2)
        strip.paste(frame, (0, fi * bh))
    return strip, wx0, wy0, SCAN_FRAMES


def glass_sheen():
    """Subtle angled studio glass sheen over the dark optical scope."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for y in range(0, 62):
        al = int(20 * (1.0 - y / 62.0) ** 1.6)
        d.line([(6, y + 2), (W - 6, y + 2)], fill=(235, 244, 255, al))
    return im
