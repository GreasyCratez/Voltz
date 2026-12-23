"""panel_geom.py - where everything sits on Voltz's nine pages, in final screen pixels (1280 x 628).

The print painter (panel_paint.py), the Blender bake (render_plates.py) and the skin (make_skin.py) all read this one
file, so the art, the hardware and the touch areas cannot drift apart. It needs only panel.py.
"""
import math
import panel

W, H = 1280, 628
PPU = 100.0
TILT = 15.0
CT = math.cos(math.radians(TILT))
PANEL_Z = 0.42
CHEEK = 36
KNOB = (0.33, 0.37)
CAP = 0.56
SWEEP = 270.0

HEADER_Y = 32
COL_TOP, COL_BOT = 64, 620
TAB_H = 26
ROW0, PITCH, CELL_H = 98, 129, 124
WIN_H = 42

# Iconic banana-jack & module color palette (RGB)
COL_RED    = (196, 46, 52)     # Complex Osc / Wavefolder / Touch
COL_GREEN  = (34, 152, 94)     # Mod Osc / Cross Mod
COL_BLUE   = (42, 102, 210)    # 5-Step Sequencer / Classic Patch
COL_ORANGE = (218, 102, 34)    # Envelope Gen / LPG 1 / Spark
COL_GOLD   = (206, 154, 24)    # Pulser / Vactrol
COL_PURPLE = (138, 70, 206)    # Source of Uncertainty
COL_TEAL   = (26, 146, 166)    # Inverter / Cables / Delay
COL_ROSE   = (202, 68, 134)    # Orbit Gravity Modulator
COL_SLATE  = (46, 52, 60)      # Dual LPG / Spring / FX / Play

# 8 Patch Matrix Row Colors (classic color-coded banana jacks!)
ROW_COLORS = [
    COL_BLUE,    # 0: SEQ
    COL_ORANGE,  # 1: ENV
    COL_GOLD,    # 2: PULSER
    COL_PURPLE,  # 3: UNCERT
    COL_GREEN,   # 4: MOD OSC
    COL_RED,     # 5: TOUCH
    COL_TEAL,    # 6: INVERT
    COL_ROSE,    # 7: ORBIT
]

# Tab header color per (page, column caption)
COL_ACCENT = {
    ("VOLTZ", "COMPLEX"): COL_RED,
    ("VOLTZ", "MOD OSC"): COL_GREEN,
    ("VOLTZ", "DUAL LPG"): COL_SLATE,
    ("OSC", "COMPLEX"): COL_RED,
    ("OSC", "FOLDER"): COL_ORANGE,
    ("OSC", "MOD OSC"): COL_GREEN,
    ("OSC", "CROSS MOD"): COL_TEAL,
    ("LPG", "GATE 1"): COL_ORANGE,
    ("LPG", "GATE 2"): COL_BLUE,
    ("LPG", "VACTROL"): COL_GOLD,
    ("LPG", "MIXER"): COL_SLATE,
    ("PATCH", "ATTENUVERT"): COL_SLATE,
    ("CABLES", "CABLE 1"): COL_BLUE,
    ("CABLES", "CABLE 2"): COL_ORANGE,
    ("CABLES", "CABLE 3"): COL_GREEN,
    ("CABLES", "CABLE 4"): COL_PURPLE,
    ("SEQ", "STEPS 1-4"): COL_BLUE,
    ("SEQ", "SEQ CTRL"): COL_BLUE,
    ("SEQ", "SEQ CLOCK"): COL_GOLD,
    ("SEQ", "TOUCH"): COL_RED,
    ("MOD", "PULSER"): COL_GOLD,
    ("MOD", "ENVELOPE"): COL_ORANGE,
    ("MOD", "UNCERTAINTY"): COL_PURPLE,
    ("MOD", "ORBIT GRAV"): COL_ROSE,
    ("FX", "SPRING TANK"): COL_ORANGE,
    ("FX", "DELAY"): COL_TEAL,
    ("FX", "TONE"): COL_SLATE,
    ("FX", "PLAY"): COL_BLUE,
    ("BENT", "MOD A"): COL_GOLD,
    ("BENT", "MOD B"): COL_RED,
}


def columns_x(page):
    """(x of the first column, column width, gap)."""
    if page == "VOLTZ":
        return (470, 250, 8)
    if page == "PATCH":
        return (944, 292, 8)
    if page == "BENT":
        return (44, 292, 608)   # Left MOD A + exposed 1973 phenolic amber PCB + Right MOD B
    return (44, 292, 8)


def cell_rect(page, c, r):
    x0, w, gap = columns_x(page)
    x = x0 + (w + gap) * c
    return (x + 5, ROW0 + PITCH * r, x + w - 5, ROW0 + PITCH * r + CELL_H)


def parts(cell):
    x0, y0, x1, y1 = cell
    return dict(
        knob=(x0 + 50, y0 + 66),
        name=(x0 + 104, y0 + 36),
        window=(x0 + 100, y0 + 56, x1 - 5, y0 + 56 + WIN_H),
    )


# ---- VOLTZ page left centerpiece (Wavefolder + Dual Vactrol Scope + SPARK key) -----------------------
SCOPE_FRAME = (44, COL_TOP, 462, 422)
SCOPE_GLASS = (58, 98, 448, 408)          # 390 x 310 dark recessed scope glass
SPARK_FRAME = (44, 430, 462, COL_BOT)
SPARK_KEY   = (60, 484, 212, 594)         # backlit amber/orange hardware key
SPARK_CELL  = (222, 474, 457, 474 + CELL_H)

# ---- PATCH page 8x8 Illuminated Banana Pin Matrix -------------------------------------------------
MATRIX_FRAME = (44, COL_TOP, 936, COL_BOT)
PIN_X0, PIN_Y0 = 158, 126
PIN_DX, PIN_DY = 96, 54
PIN_W, PIN_H = 88, 48                     # 88x48 touch targets (>= 48 px min), 8px x-gap, 6px y-gap

# 3 hardware action keys along bottom of PATCH matrix frame (y 564..612, h=48)
PATCH_KEYS = {
    "m_classic": ((158, 564, 338, 612), "CLASSIC", COL_BLUE),
    "m_repatch": ((350, 564, 530, 612), "REPATCH",     COL_ORANGE),
    "m_clear":   ((542, 564, 682, 612), "CLEAR",       COL_SLATE),
}


def pin_rect(r, c):
    x0 = PIN_X0 + c * PIN_DX
    y0 = PIN_Y0 + r * PIN_DY
    return (x0, y0, x0 + PIN_W, y0 + PIN_H)


# ---- BENT page center exposed 1973 phenolic amber PCB bay ------------------------------------------------
PCB_BOX = (350, COL_TOP, 930, COL_BOT)

PAGES = [t[0] for t in panel.TABS]

SUBTITLE = {
    "VOLTZ":  "west coast complex oscillator, wavefolder & dual vactrol LPG",
    "OSC":    "complex wavefolder, audio/LFO modulation oscillator & cross-FM",
    "LPG":    "dual physical vactrol low-pass gates, strike ping & stereo mixer",
    "PATCH":  "8x8 illuminated banana-pin program card & live row attenuverters",
    "CABLES": "four precision bipolar patch cables with per-cable voltage slew",
    "SEQ":    "5-step sequential voltage source, quantizer & touchplate arp",
    "MOD":    "pulser, ASD envelope generator, source of uncertainty & orbit gravity",
    "FX":     "physical spring reverb tank, stereo delay, 3-band EQ & voicing",
    "BENT":   "exposed 1973 phenolic mod board (REV GC-99) - Bend Off = stock",
}

PREFIX = (
    "C1 ", "C2 ", "C3 ", "C4 ",
    "LPG 1 ", "LPG 2 ",
    "Delay ", "Spring ", "Mod ", "Rand ", "Orbit ", "Puls ", "Seq ", "Env ",
)

ICONS = {
    "cwave": "cwave",
    "mwave": "mwave",
    "fstages": "fstages",
    "g1mode": "lpgmode",
    "g2mode": "lpgmode",
    "sdir": "sdir",
}


def short(i):
    pid = panel.params[i][0]
    name = panel.params[i][1]
    special = {
        "volume": "VOLUME",
        "timbre": "TIMBRE",
        "symm": "SYMMETRY",
        "cwave": "WAVE",
        "coct": "OCTAVE",
        "mpitch": "MOD FREQ",
        "mindex": "MOD INDEX",
        "mmode": "MOD TYPE",
        "mwave": "MOD WAVE",
        "lpg1": "LPG 1",
        "lpg2": "LPG 2",
        "vdecay": "VACTROL",
        "att_se": "SEQ / ENV",
        "att_pu": "PULS / RND",
        "att_mt": "MOD / TCH",
        "att_io": "INV / ORB",
        "sparkamt": "SPARK AMT",
        "g1cut": "LPG 1 BIAS",
        "g2cut": "LPG 2 BIAS",
        "b_spring": "SPRING KICK",
        "b_bend": "BEND MASTER",
    }
    if pid in special:
        return special[pid]
    for pre in PREFIX:
        if name.startswith(pre) and len(name) > len(pre):
            return name[len(pre):].upper()
    return name.upper()


def is_bipolar(i):
    pid, _, default, lo, hi, _, kind, _, _ = panel.params[i]
    if pid == "volume":
        return False
    return kind in ("float", "int") and lo < 0 < hi


def steps_of(i):
    _, _, _, lo, hi, _, kind, choices, _ = panel.params[i]
    if kind == "choice":
        return len(choices)
    if kind == "bool":
        return 2
    if kind == "int" and (hi - lo + 1) <= 12:
        return int(hi - lo + 1)
    return 0


def columns(page):
    """Yield (caption, frame_box, [(param_index, cell_box), ...]) for every Q-Link column on page."""
    x0, w, gap = columns_x(page)
    out = []
    for c, (caption, slots) in enumerate(panel.pages[page]):
        fx0 = x0 + (w + gap) * c
        fx1 = fx0 + w
        cells = [(pid, cell_rect(page, c, r)) for r, pid in enumerate(slots)]
        out.append((caption, (fx0, COL_TOP, fx1, COL_BOT), cells))
    return out


def cells(page):
    """Yield every (param_index, cell_box) drawn with a knob + glass readout on page."""
    out = []
    for _, _, col in columns(page):
        out.extend(col)
    if page == "VOLTZ":
        out.append((panel.ID["sparkamt"], SPARK_CELL))
    return out
