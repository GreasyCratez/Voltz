"""One ordered contract for Voltz: the parameter list (order and ids are permanent once released), which page and
Q-Link column each parameter is on, and src/vz_params.h for the engine. tools/make_skin.py imports it to draw the skin.

    python tools/panel.py        writes src/vz_params.h and refreshes plugin.json
"""
import json
import pathlib

VERSION = "0.1.0"
UID = "Volz"
DESCRIPTION = (
    'West Coast modular-style polyphonic synthesizer: a complex oscillator with an anti-aliased five-stage parallel wavefolder, an audio/LFO modulation oscillator with through-zero FM, AM and timbre FM, two vactrol low-pass gates, an 8x8 illuminated banana-pin patch matrix with four live attenuverters, four slewed patch cables, a five-step voltage sequencer, pulser, envelope, random voltages, a two-pendulum gravity modulator, arpeggiator, spring reverb, stereo delay, a one-tap patch inventor and a circuit-bent BENT board. Six voices, 36 programs.'
)
root = pathlib.Path(__file__).resolve().parents[1]

CWAVES = ["Sine", "Tri", "Saw", "Pulse", "M Wave", "Sub+Sin"]
MMODES = ["TZ FM", "Exp FM", "AM Ring", "Timb FM", "Dual"]
MWAVES = ["Sine", "Tri", "Saw", "Square", "Folded"]
FSTAGES = ["3-Stage", "5-Stage", "Deep Warp", "Cheby", "Scream"]
MRANGES = ["Key Track", "Ratio", "Free Hz", "Lo LFO"]
MSYNCS = ["Off", "Soft", "Hard", "Sub"]

LPGMODES = ["Both", "Lowpass", "Amp"]
G1SRCS = ["Complex", "Fold+Sub", "Ring/AM", "Both Osc"]
G2SRCS = ["Mod Osc", "Sub Pure", "Complex", "Noise"]
LPGENVS = ["Env Gen", "Pulser", "Strike", "Drone"]
VRESPS = ["Stock VTL", "Fast Pluck", "Sluggish", "Bongo"]

PIN_ROWS = ["SEQ", "ENV", "PULSER", "UNCERT", "MOD OSC", "TOUCH", "INVERT", "ORBIT"]
PIN_COLS = ["C.PITCH", "TIMBRE", "SYMM", "M.FREQ", "M.INDEX", "LPG 1", "LPG 2", "TIME"]

CSRC = [
    "Off", "Seq 5", "Env Gen", "Pulser", "Uncert Stp", "Uncert Flc",
    "Mod Osc", "Touch/Vel", "Aftertouch", "Mod Wheel", "Inverter",
    "Orbit X", "Orbit Y", "LPG 1 Env",
]
CDST = [
    "Off", "C.Pitch", "Timbre", "Symmetry", "Wave Morph", "Mod Freq",
    "Mod Index", "Timbre FM", "LPG 1", "LPG 2", "Vactrol", "Pulser Spd",
    "Env Decay", "Pan Spread", "Spring Mix", "Orbit Grav",
]

SLENS = ["Off", "3 Steps", "4 Steps", "5 Steps"]
SSCALES = ["Raw CV", "Chromatic", "Penta Min", "Penta Maj", "Minor", "Dorian", "Hirajoshi", "Harmonic"]
SDIRS = ["Forward", "Reverse", "Pendulum", "Random"]
STRIGS = ["Pulser", "Key Note", "Song Sync", "Env End"]
SDIVS = ["1/1", "1/2", "1/4", "1/8", "1/8 D", "1/16", "1/16 T", "1/32"]
ARPS = ["Off", "Up", "Down", "Up-Down", "Random"]
ARPRATES = ["1/4", "1/8", "1/8 D", "1/8 T", "1/16", "1/16 T", "1/32"]
PRESETVS = ["Off", "+5th", "+Oct", "-Oct", "Quartal", "Spiral"]
INVSRCS = ["Env Gen", "Pulser", "Seq 5", "Uncert", "Touch", "Mod Osc"]

PMODES = ["Off", "Transient", "Sustained", "Self-Cyc"]
PSYNCS = ["Free", "1 Bar", "1/2", "1/4", "1/8", "1/8 D", "1/16", "1/16 T"]
EMODES = ["Transient", "Sustained", "Self-Gen"]
UMODES = ["Fluctuate", "Quantized", "Stored", "2n Chaos"]
UTRIGS = ["Internal", "Pulser", "Key Note", "Seq Step"]
OTRIGS = ["Free Run", "Key Kick", "Puls Kick"]

DTIMES = ["1/32", "1/16", "1/16 D", "1/8 T", "1/8", "1/8 D", "1/4", "1/4 D", "1/2"]
VOICES = ["Mono", "Legato", "2", "4", "6"]
DRONES = ["Off", "Latch", "Self-Play"]
OPTOS = ["Stock VTL", "Aged CdS", "Hot LED"]

# Default classic patch pins plugged in Program 0 (row, col):
# (1,1)=ENV->TIMBRE, (1,5)=ENV->LPG 1, (2,6)=PULSER->LPG 2, (3,2)=UNCERT->SYMM
DEFAULT_PINS = {(1, 1), (1, 5), (2, 6), (3, 2)}

pages = {}      # page -> list of columns, each (caption, [parameter indices])
params = []     # (id, name, default, lo, hi, unit, kind, choices, dec)


def page(label):
    global cols
    cols = pages.setdefault(label, [])


def col(caption):
    global slots
    slots = []
    cols.append((caption, slots))


def add(pid, name, val, lo=0, hi=100, unit="%", kind="float", choices=None, dec=1):
    slots.append(len(params))
    params.append((pid, name, val, lo, hi, unit, kind, choices, dec))


def choice(pid, name, opts, index=0):
    add(pid, name, index, 0, len(opts) - 1, "", "choice", opts, 0)


# ==============================================================================
# Page 1: VOLTZ (F1 sub 0) - Main Performance Front Panel
# Parameter 0 MUST be Volume (MPC host nudges param 0 on every load).
# ==============================================================================
page("VOLTZ")
col("DUAL LPG")
add("volume", "Volume", -6.0, -40.0, 6.0, "dB", "float", dec=1)
lpg_slots = slots

col("COMPLEX")
add("timbre", "Timbre", 38.0, 0.0, 100.0, "%", "float", dec=1)
add("symm", "Symmetry", 0.0, -100.0, 100.0, "%", "float", dec=1)
choice("cwave", "Wave", CWAVES, 0)
add("coct", "Octave", 0, -2, 2, "oct", "int", dec=0)

col("MOD OSC")
# Unit empty because formatValue displays mode-appropriate units (st / x / Hz)
add("mpitch", "Mod Freq", 12.0, -36.0, 36.0, "", "float", dec=1)
add("mindex", "Mod Index", 22.0, 0.0, 100.0, "%", "float", dec=1)
choice("mmode", "Mod Type", MMODES, 0)
choice("mwave", "Mod Wave", MWAVES, 0)

slots = lpg_slots
add("lpg1", "LPG 1", 72.0, 0.0, 100.0, "%", "float", dec=1)
add("lpg2", "LPG 2", 28.0, 0.0, 100.0, "%", "float", dec=1)
add("vdecay", "Vactrol", 46.0, 0.0, 100.0, "%", "float", dec=1)
# Reorder VOLTZ columns: COMPLEX, MOD OSC, DUAL LPG (with Volume at bottom of DUAL LPG)
pages["VOLTZ"] = [pages["VOLTZ"][1], pages["VOLTZ"][2], ("DUAL LPG", lpg_slots[1:] + lpg_slots[:1])]

# ==============================================================================
# Page 2: OSC (F2 sub 0) - Deep Complex & Modulation Oscillators
# ==============================================================================
page("OSC")
col("COMPLEX")
add("cmorph", "Wave Morph", 18.0, 0.0, 100.0, "%", "float", dec=1)
add("cfine", "Fine Tune", 0.0, -100.0, 100.0, "ct", "float", dec=1)
add("csub", "Sub Osc", 20.0, 0.0, 100.0, "%", "float", dec=1)
add("cdrift", "VCO Drift", 14.0, 0.0, 100.0, "%", "float", dec=1)

col("FOLDER")
choice("fstages", "Fold Stage", FSTAGES, 1)
add("fwarp", "Warp", 16.0, 0.0, 100.0, "%", "float", dec=1)
add("fover", "Overdrive", 12.0, 0.0, 100.0, "%", "float", dec=1)
add("fbright", "Tone Tilt", 0.0, -100.0, 100.0, "%", "float", dec=1)

col("MOD OSC")
choice("mrange", "Mod Range", MRANGES, 1)
add("mfine", "Mod Fine", 0.0, -100.0, 100.0, "ct", "float", dec=1)
choice("msync", "Hard Sync", MSYNCS, 0)
add("mfb", "Mod Self", 0.0, 0.0, 100.0, "%", "float", dec=1)

col("CROSS MOD")
add("xfm", "C->M FM", 0.0, 0.0, 100.0, "%", "float", dec=1)
add("amdepth", "AM Depth", 0.0, 0.0, 100.0, "%", "float", dec=1)
add("tfm", "Timbre FM", 14.0, 0.0, 100.0, "%", "float", dec=1)
add("veltimb", "Vel Timbre", 32.0, -100.0, 100.0, "%", "float", dec=1)

# ==============================================================================
# Page 3: LPG (F2 sub 1) - Dual Vactrol Low-Pass Gates & Stereo Mixer
# ==============================================================================
page("LPG")
col("GATE 1")
choice("g1mode", "LPG 1 Mode", LPGMODES, 0)
choice("g1src", "LPG 1 In", G1SRCS, 0)
choice("g1env", "LPG 1 Env", LPGENVS, 0)
add("g1pan", "LPG 1 Pan", -16.0, -100.0, 100.0, "%", "float", dec=0)

col("GATE 2")
choice("g2mode", "LPG 2 Mode", LPGMODES, 0)
choice("g2src", "LPG 2 In", G2SRCS, 0)
choice("g2env", "LPG 2 Env", LPGENVS, 1)
add("g2pan", "LPG 2 Pan", 16.0, -100.0, 100.0, "%", "float", dec=0)

col("VACTROL")
add("vring", "Strike Ring", 28.0, 0.0, 100.0, "%", "float", dec=1)
choice("vresp", "Opto Curve", VRESPS, 0)
add("vstrike", "Ping Force", 38.0, 0.0, 100.0, "%", "float", dec=1)
add("vvel", "Vel Gate", 52.0, 0.0, 100.0, "%", "float", dec=1)

col("MIXER")
add("g1cut", "LPG 1 Bias", 14.0, 0.0, 100.0, "%", "float", dec=1)
add("g2cut", "LPG 2 Bias", 8.0, 0.0, 100.0, "%", "float", dec=1)
add("xfeed", "Gate Cross", 0.0, 0.0, 100.0, "%", "float", dec=1)
add("outdrv", "Output Drive", 16.0, 0.0, 100.0, "%", "float", dec=1)

# ==============================================================================
# Page 4: PATCH (F3 sub 0) - 8x8 Banana Pin Matrix + 4 Live Q-Link Attenuverters
# ==============================================================================
page("PATCH")
col("ATTENUVERT")
add("att_se", "Seq / Env", 65.0, -100.0, 100.0, "%", "float", dec=1)
add("att_pu", "Puls / Rnd", 55.0, -100.0, 100.0, "%", "float", dec=1)
add("att_mt", "Mod / Tch", 50.0, -100.0, 100.0, "%", "float", dec=1)
add("att_io", "Inv / Orb", 60.0, -100.0, 100.0, "%", "float", dec=1)

# ==============================================================================
# Page 5: CABLES (F3 sub 1) - 4 Precision Slewed Bipolar Patch Cables
# ==============================================================================
page("CABLES")
cable_defaults = [
    (9, 2, 35.0, 10.0),   # Mod Wheel -> Timbre
    (8, 3, 25.0, 15.0),   # Aftertouch -> Symmetry
    (11, 13, 20.0, 25.0), # Orbit X -> Pan Spread
    (1, 14, 0.0, 10.0),   # Seq 5 -> Spring Mix
]
for n, (s, d, a, sl) in enumerate(cable_defaults, 1):
    col("CABLE %d" % n)
    choice("c%dsrc" % n, "C%d Source" % n, CSRC, s)
    choice("c%ddst" % n, "C%d Target" % n, CDST, d)
    add("c%damt" % n, "C%d Amount" % n, a, -100.0, 100.0, "%", "float", dec=1)
    add("c%dslew" % n, "C%d Slew" % n, sl, 0.0, 100.0, "%", "float", dec=1)

# ==============================================================================
# Page 6: SEQ (F4 sub 0) - 5-Step Sequential Voltage Source & Touchplate
# ==============================================================================
page("SEQ")
col("STEPS 1-4")
add("s1", "Step 1", 0.0, 0.0, 24.0, "st", "float", dec=1)
add("s2", "Step 2", 7.0, 0.0, 24.0, "st", "float", dec=1)
add("s3", "Step 3", 12.0, 0.0, 24.0, "st", "float", dec=1)
add("s4", "Step 4", 5.0, 0.0, 24.0, "st", "float", dec=1)

col("SEQ CTRL")
add("s5", "Step 5", 10.0, 0.0, 24.0, "st", "float", dec=1)
choice("slen", "Steps", SLENS, 3)
choice("sscale", "Quantize", SSCALES, 2)
choice("sdir", "Seq Dir", SDIRS, 0)

col("SEQ CLOCK")
choice("strig", "Seq Trig", STRIGS, 0)
choice("sdiv", "Seq Div", SDIVS, 3)
add("sslew", "Seq Glide", 8.0, 0.0, 100.0, "%", "float", dec=1)
add("sroute", "Seq->Pitch", 0.0, 0.0, 100.0, "%", "float", dec=1)

col("TOUCH")
choice("arp", "Touch Arp", ARPS, 0)
choice("arprate", "Arp Rate", ARPRATES, 4)
choice("presetv", "Preset V", PRESETVS, 0)
choice("invsrc", "Inverter", INVSRCS, 0)

# ==============================================================================
# Page 7: MOD (F4 sub 1) - Pulser, Envelope Gen, Source of Uncertainty, Orbit
# ==============================================================================
page("MOD")
col("PULSER")
choice("pmode", "Pulser", PMODES, 3)
add("pperiod", "Period", 3.50, 0.15, 25.0, "Hz", "log", dec=2)
choice("psync", "Puls Sync", PSYNCS, 0)
add("pshape", "Puls Shape", 32.0, 0.0, 100.0, "%", "float", dec=1)

col("ENVELOPE")
choice("emode", "Env Mode", EMODES, 1)
add("eatk", "Attack", 4.0, 1.0, 5000.0, "ms", "log", dec=0)
add("esus", "Sustain", 48.0, 0.0, 100.0, "%", "float", dec=1)
add("edec", "Decay", 420.0, 8.0, 8000.0, "ms", "log", dec=0)

col("UNCERTAINTY")
add("urate", "Rand Rate", 2.20, 0.05, 20.0, "Hz", "log", dec=2)
choice("umode", "Rand Type", UMODES, 0)
add("uslew", "Rand Smooth", 45.0, 0.0, 100.0, "%", "float", dec=1)
choice("utrig", "Rand Trig", UTRIGS, 1)

col("ORBIT GRAV")
add("ograv", "Gravity", 45.0, 0.0, 100.0, "%", "float", dec=1)
add("omass", "Chaos", 32.0, 0.0, 100.0, "%", "float", dec=1)
add("odamp", "Orbit Damp", 22.0, 0.0, 100.0, "%", "float", dec=1)
choice("otrig", "Orbit Kick", OTRIGS, 1)

# ==============================================================================
# Page 8: FX (F5 sub 0) - Spring Reverb Tank, Stereo Delay, Tone & Play
# ==============================================================================
page("FX")
col("SPRING TANK")
add("smix", "Spring Mix", 24.0, 0.0, 100.0, "%", "float", dec=1)
add("sdecay", "Spring Dec", 56.0, 0.0, 100.0, "%", "float", dec=1)
add("sboing", "Tank Boing", 42.0, 0.0, 100.0, "%", "float", dec=1)
add("stone", "Spring Tone", 58.0, 0.0, 100.0, "%", "float", dec=1)

col("DELAY")
add("dmix", "Delay Mix", 16.0, 0.0, 100.0, "%", "float", dec=1)
choice("dtime", "Delay Time", DTIMES, 5)
add("dfb", "Delay Fb", 36.0, 0.0, 92.0, "%", "float", dec=1)
add("dtone", "Delay Tone", 56.0, 0.0, 100.0, "%", "float", dec=1)

col("TONE")
add("eqlow", "Low", 1.5, -12.0, 12.0, "dB", "float", dec=1)
add("eqmid", "Mid", 0.0, -12.0, 12.0, "dB", "float", dec=1)
add("eqhigh", "High", 0.5, -12.0, 12.0, "dB", "float", dec=1)
add("width", "Width", 115.0, 0.0, 200.0, "%", "float", dec=0)

col("PLAY")
choice("voices", "Voices", VOICES, 3)
add("glide", "Portamento", 12.0, 0.0, 2000.0, "ms", "float", dec=0)
add("bend", "Bend Range", 2, 1, 24, "st", "int", dec=0)
choice("drone", "Hold Drone", DRONES, 0)

# ==============================================================================
# Extra: SPARK button & amount on VOLTZ, matrix action keys on PATCH
# ==============================================================================
page("EXTRA")
col("ACTIONS")
add("spark", "Spark", 0, 0, 1, "", "bool", dec=0)
add("sparkamt", "Spark Amt", 65.0, 0.0, 100.0, "%", "float", dec=0)
add("m_clear", "Clear Pins", 0, 0, 1, "", "bool", dec=0)
add("m_repatch", "Repatch", 0, 0, 1, "", "bool", dec=0)
add("m_classic", "Classic Patch", 0, 0, 1, "", "bool", dec=0)

# ==============================================================================
# 8x8 Illuminated Banana Pin Matrix (64 automatable bools: p00..p77)
# ==============================================================================
page("PINS")
col("PINS")
PIN_START = len(params)
for r in range(8):
    for c in range(8):
        pid = "p%d%d" % (r, c)
        pname = "Pin %s->%s" % (PIN_ROWS[r][:3], PIN_COLS[c][:4])
        add(pid, pname, 1 if (r, c) in DEFAULT_PINS else 0, 0, 1, "", "bool", dec=0)

# ==============================================================================
# Live display parameters (4 non-automatable meters for Page 1 scope)
# ==============================================================================
LIVE = 4
page("LIVE")
col("LIVE")
LIVE_START = len(params)
add("live_lpg1", "Live LPG1", 0.0, 0.0, 1.0, "", "float", dec=2)
add("live_lpg2", "Live LPG2", 0.0, 0.0, 1.0, "", "float", dec=2)
add("live_step", "Live Step", 0.0, 0.0, 1.0, "", "float", dec=2)
add("live_wave", "Live Wave", 0.0, 0.0, 1.0, "", "float", dec=2)

# ==============================================================================
# Page 9: BENT (F6 sub 0) - Last 8 user parameters (REV GC-99). Bend Off = stock.
# ==============================================================================
page("BENT")
BENT_START = len(params)
col("MOD A")
add("b_opto", "Vactrol Age", 0.0, 0.0, 100.0, "%", "float", dec=1)
add("b_sag", "Rail Sag", 0.0, 0.0, 100.0, "%", "float", dec=1)
add("b_fold", "Fold Bleed", 0.0, 0.0, 100.0, "%", "float", dec=1)
add("b_xtalk", "Pin X-Talk", 0.0, 0.0, 100.0, "%", "float", dec=1)

col("MOD B")
add("b_spring", "Spring Kick", 0.0, 0.0, 100.0, "%", "float", dec=1)
add("b_drift", "Clock Drift", 0.0, 0.0, 100.0, "%", "float", dec=1)
choice("b_chip", "Opto Type", OPTOS, 0)
add("b_bend", "Bend", 0, 0, 1, "", "bool", dec=0)

ID = {p[0]: i for i, p in enumerate(params)}

TABS = [
    ("VOLTZ", 0, 0),
    ("OSC", 1, 0), ("LPG", 1, 1),
    ("PATCH", 2, 0), ("CABLES", 2, 1),
    ("SEQ", 3, 0), ("MOD", 3, 1),
    ("FX", 4, 0),
    ("BENT", 5, 0),
]


def generate():
    p = json.loads((root / "plugin.json").read_text(encoding="utf-8"))
    p.update(
        name="Voltz",
        manufacturer="GreasyCratez",
        kind="instrument",
        version=VERSION,
        uid=UID,
        url="https://greasy.wtf/cratez",
        description=DESCRIPTION,
    )
    (root / "plugin.json").write_text(json.dumps(p, indent=2) + "\n", encoding="utf-8")

    enum_str = ", ".join("k" + a[0] for a in params)
    counts = (
        "constexpr int kPinStart = k%s, kPinRows = 8, kPinCols = 8, "
        "kLiveStart = k%s, kLive = %d, kBentStart = k%s, "
        "kCWaves = %d, kMModes = %d, kMWaves = %d, kFStages = %d, kMRanges = %d, kMSyncs = %d, "
        "kLpgModes = %d, kG1Srcs = %d, kG2Srcs = %d, kLpgEnvs = %d, kVResps = %d, "
        "kCSrcs = %d, kCDsts = %d, kSLens = %d, kSScales = %d, kSDirs = %d, kSTrigs = %d, "
        "kSDivs = %d, kArps = %d, kArpRates = %d, kPresetVs = %d, kInvSrcs = %d, "
        "kPModes = %d, kPSyncs = %d, kEModes = %d, kUModes = %d, kUTrigs = %d, kOTrigs = %d, "
        "kDTimes = %d, kVoices = %d, kDrones = %d, kOptos = %d;"
        % (params[PIN_START][0], params[LIVE_START][0], LIVE, params[BENT_START][0],
           len(CWAVES), len(MMODES), len(MWAVES), len(FSTAGES), len(MRANGES), len(MSYNCS),
           len(LPGMODES), len(G1SRCS), len(G2SRCS), len(LPGENVS), len(VRESPS),
           len(CSRC), len(CDST), len(SLENS), len(SSCALES), len(SDIRS), len(STRIGS),
           len(SDIVS), len(ARPS), len(ARPRATES), len(PRESETVS), len(INVSRCS),
           len(PMODES), len(PSYNCS), len(EMODES), len(UMODES), len(UTRIGS), len(OTRIGS),
           len(DTIMES), len(VOICES), len(DRONES), len(OPTOS))
    )
    src = [
        "// Written by tools/panel.py: do not edit. The order and the ids are permanent.",
        "#pragma once",
        '#include "mpc_plugin.h"',
        "namespace vz {",
        "enum Param { " + enum_str + ", Count };",
        counts,
        "inline mpc::Param descriptor(int i) {",
        "    switch (i) {",
    ]
    for i, (pid, name, v, lo, hi, u, k, c, dec) in enumerate(params):
        if k == "choice":
            a = "{" + ",".join(json.dumps(t) for t in c) + "}," + str(v)
            src.append('    case %d: return mpc::choiceParam("%s","%s",%s);' % (i, pid, name, a))
        elif k == "bool":
            src.append('    case %d: return mpc::boolParam("%s","%s",%s);' % (i, pid, name, "true" if v else "false"))
        elif k == "int":
            src.append('    case %d: return mpc::intParam("%s","%s",%d,%d,%d,"%s");' % (i, pid, name, int(lo), int(hi), int(v), u))
        elif k == "log":
            src.append('    case %d: return mpc::logParam("%s","%s",%.6ff,%.6ff,%.6ff,"%s",%d);' % (i, pid, name, float(lo), float(hi), float(v), u, dec))
        else:
            src.append('    case %d: return mpc::floatParam("%s","%s",%.6ff,%.6ff,%.6ff,"%s",%d);' % (i, pid, name, float(lo), float(hi), float(v), u, dec))
    src += ["    default: return {};", "    }", "}", "}"]
    (root / "src/vz_params.h").write_text("\n".join(src) + "\n", encoding="utf-8")
    print("panel: %d parameters (%d sound/pins/bent + %d display), %d tabs on 6 keys" % (
        len(params), len(params) - LIVE, LIVE, len(TABS)))


if __name__ == "__main__":
    generate()
