"""Voltz artwork: crisp choice icons (waves, folders, LPG modes, seq directions) and Sounds mode tile art."""
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent


@lru_cache(None)
def font(size, kind="semi"):
    name = {
        "semi": "BarlowSemiCondensed-SemiBold.ttf",
        "medium": "BarlowSemiCondensed-Medium.ttf",
        "black": "TitilliumWeb-Black.ttf",
        "bold": "TitilliumWeb-Bold.ttf",
    }[kind]
    return ImageFont.truetype(str(HERE / "fonts" / name), size)


def strip(frames):
    w, h = frames[0].size
    im = Image.new("RGBA", (w, h * len(frames)))
    for i, f in enumerate(frames):
        im.paste(f, (0, i * h))
    return im


def _tile(size):
    s = 4
    im = Image.new("RGBA", (size * s, size * s))
    return im, ImageDraw.Draw(im), s


def curve_icon(ys, size, colour, steps=False):
    im, d, s = _tile(size)
    n = len(ys)
    lo, hi = min(min(ys), -1.0 if min(ys) < 0 else 0.0), max(max(ys), 1e-6)
    pad = 7 * s
    pts = [
        (pad + i * (size * s - 2 * pad) / max(1, n - 1),
         size * s - pad - (y - lo) / (hi - lo) * (size * s - 2 * pad))
        for i, y in enumerate(ys)
    ]
    if steps:
        pts = [q for a, b in zip(pts, pts[1:]) for q in (a, (b[0], a[1]))] + [pts[-1]]
    d.line(pts, fill=colour + (255,), width=int(2.2 * s), joint="curve")
    return im.resize((size, size), Image.Resampling.LANCZOS)


def _fold_sample(x, stages=5):
    v = x * (2.6 if stages >= 5 else 1.8)
    for _ in range(3):
        if v > 1.0:
            v = 2.0 - v
        elif v < -1.0:
            v = -2.0 - v
    return v


def icons(kind, size, colour):
    m = 48
    tri = lambda p: 4 * p if p < 0.25 else (2 - 4 * p if p < 0.75 else 4 * p - 4)
    if kind == "cwave":
        # Sine, Tri, Saw, Pulse, M, Sub+Sin
        return strip([
            curve_icon([math.sin(2 * math.pi * i / m) for i in range(m + 1)], size, colour),
            curve_icon([tri(i / m) for i in range(m + 1)], size, colour),
            curve_icon([2 * (i / m) - 1 for i in range(m + 1)], size, colour),
            curve_icon([1.0 if (i / m) < 0.5 else -1.0 for i in range(m + 1)], size, colour, steps=True),
            curve_icon([0.62 * math.sin(2 * math.pi * i / m) + 0.38 * math.sin(4 * math.pi * i / m + 1.57) * math.sin(2 * math.pi * i / m) for i in range(m + 1)], size, colour),
            curve_icon([0.65 * math.sin(4 * math.pi * i / m) + 0.45 * math.sin(2 * math.pi * i / m) for i in range(m + 1)], size, colour),
        ])
    if kind == "mwave":
        # Sine, Tri, Saw, Square, Folded
        return strip([
            curve_icon([math.sin(2 * math.pi * i / m) for i in range(m + 1)], size, colour),
            curve_icon([tri(i / m) for i in range(m + 1)], size, colour),
            curve_icon([2 * (i / m) - 1 for i in range(m + 1)], size, colour),
            curve_icon([1.0 if (i / m) < 0.5 else -1.0 for i in range(m + 1)], size, colour, steps=True),
            curve_icon([0.65 * math.sin(2 * math.pi * i / m) + 0.35 * math.sin(6 * math.pi * i / m) for i in range(m + 1)], size, colour),
        ])
    if kind == "fstages":
        # 3-Stage, 5-Stage, Warp, Cheby, Scream
        return strip([
            curve_icon([_fold_sample(math.sin(2 * math.pi * i / m), 3) for i in range(m + 1)], size, colour),
            curve_icon([_fold_sample(math.sin(2 * math.pi * i / m), 5) for i in range(m + 1)], size, colour),
            curve_icon([_fold_sample(math.sin(2 * math.pi * i / m) + 0.28, 5) for i in range(m + 1)], size, colour),
            curve_icon([math.sin(3.4 * math.sin(2 * math.pi * i / m)) for i in range(m + 1)], size, colour),
            curve_icon([math.tanh(2.5 * _fold_sample(math.sin(2 * math.pi * i / m) * 1.35, 5)) for i in range(m + 1)], size, colour),
        ])
    if kind == "lpgmode":
        # Both (curve + amp), Lowpass (slope), Amp (envelope)
        lp = lambda u: 1.0 / math.sqrt(1.0 + (u / 0.52) ** 4)
        return strip([
            curve_icon([lp(i / m) * (0.3 + 0.7 * (1 - i / m)) for i in range(m + 1)], size, colour),
            curve_icon([lp(i / m) for i in range(m + 1)], size, colour),
            curve_icon([math.exp(-3.4 * i / m) if i > 4 else i / 4.0 for i in range(m + 1)], size, colour),
        ])
    if kind == "sdir":
        # Forward, Reverse, Pendulum, Random
        return strip([
            curve_icon([i / 8.0 for i in range(9)], size, colour),
            curve_icon([1.0 - i / 8.0 for i in range(9)], size, colour),
            curve_icon([i / 4.0 if i <= 4 else (8 - i) / 4.0 for i in range(9)], size, colour),
            curve_icon([0.2, 0.85, 0.4, 0.95, 0.15, 0.7, 0.5], size, colour, steps=True),
        ])
    return strip([curve_icon([0.0, 0.0], size, colour)])


def tile_art(w=810, h=330):
    """West Coast wavefolded crest + banana-color spectrum artwork for MPC Sounds mode tile."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = xx / float(w), yy / float(h)
    # Rich anodized cobalt-navy & crimson-amber gradient
    c0 = np.array((18, 28, 52), np.float32)
    c1 = np.array((32, 40, 56), np.float32)
    c_red = np.array((214, 58, 54), np.float32)
    c_amb = np.array((236, 152, 42), np.float32)
    c_blu = np.array((58, 128, 236), np.float32)
    rgb = c0 * (1 - u)[:, :, None] + c1 * u[:, :, None]
    g1 = np.exp(-((u - 0.30) ** 2 * 4.2 + (v - 0.50) ** 2 * 3.8))
    g2 = np.exp(-((u - 0.72) ** 2 * 4.5 + (v - 0.48) ** 2 * 4.2))
    g3 = np.exp(-((u - 0.52) ** 2 * 6.0 + (v - 0.78) ** 2 * 5.0))
    rgb += c_red * g1[:, :, None] * 0.72 + c_blu * g2[:, :, None] * 0.62 + c_amb * g3[:, :, None] * 0.45
    im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB").convert("RGBA")

    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Subtle banana-jack dot matrix in background
    colors = [(58, 134, 240), (236, 122, 46), (232, 184, 38), (164, 92, 236), (52, 188, 118), (228, 66, 68)]
    for row in range(6):
        cy = 48 + row * 46
        col = colors[row]
        for gx in range(54, w - 40, 62):
            lit = ((gx // 62 + row * 3) % 5 == 0)
            d.ellipse([gx - 11, cy - 11, gx + 11, cy + 11],
                      fill=col + (70 if lit else 18,), outline=col + (115 if lit else 36,), width=2)

    # Sweeping glowing folded wave curve across tile
    pts = []
    for ix in range(0, w, 4):
        ph = ix / float(w) * 3.2
        env = math.sin(math.pi * ix / float(w))
        raw = math.sin(2 * math.pi * ph) * (1.0 + 2.6 * env)
        val = math.sin(raw * 1.45) * (0.45 + 0.55 * env)
        y = h * 0.52 - val * (h * 0.34)
        pts.append((ix, y))
    for wid, al in ((16, 26), (8, 88), (3, 230)):
        d.line(pts, fill=(255, 204, 118, al), width=wid)

    im.alpha_composite(ov)
    return im.convert("RGB")
