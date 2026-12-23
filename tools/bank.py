"""Factory preset bank for Voltz (36 programs, including 6 Bent: ... programs).

    python tools/bank.py             writes src/vz_bank.h
    python tools/bank.py --level     applies loudness trims from tools/bank_levels.json
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import panel  # noqa: E402

ID = panel.ID

CW = {k: i for i, k in enumerate(panel.CWAVES)}
MM = {k: i for i, k in enumerate(panel.MMODES)}
MW = {k: i for i, k in enumerate(panel.MWAVES)}
FS = {k: i for i, k in enumerate(panel.FSTAGES)}
MR = {k: i for i, k in enumerate(panel.MRANGES)}
MS = {k: i for i, k in enumerate(panel.MSYNCS)}
LM = {k: i for i, k in enumerate(panel.LPGMODES)}
G1 = {k: i for i, k in enumerate(panel.G1SRCS)}
G2 = {k: i for i, k in enumerate(panel.G2SRCS)}
LE = {k: i for i, k in enumerate(panel.LPGENVS)}
VR = {k: i for i, k in enumerate(panel.VRESPS)}
CS = {k: i for i, k in enumerate(panel.CSRC)}
CD = {k: i for i, k in enumerate(panel.CDST)}
SL = {k: i for i, k in enumerate(panel.SLENS)}
SC = {k: i for i, k in enumerate(panel.SSCALES)}
SD = {k: i for i, k in enumerate(panel.SDIRS)}
ST = {k: i for i, k in enumerate(panel.STRIGS)}
DV = {k: i for i, k in enumerate(panel.SDIVS)}
AR = {k: i for i, k in enumerate(panel.ARPS)}
AP = {k: i for i, k in enumerate(panel.ARPRATES)}
PV = {k: i for i, k in enumerate(panel.PRESETVS)}
IV = {k: i for i, k in enumerate(panel.INVSRCS)}
PM = {k: i for i, k in enumerate(panel.PMODES)}
PS = {k: i for i, k in enumerate(panel.PSYNCS)}
EM = {k: i for i, k in enumerate(panel.EMODES)}
UM = {k: i for i, k in enumerate(panel.UMODES)}
UT = {k: i for i, k in enumerate(panel.UTRIGS)}
OT = {k: i for i, k in enumerate(panel.OTRIGS)}
DT = {k: i for i, k in enumerate(panel.DTIMES)}
VO = {k: i for i, k in enumerate(panel.VOICES)}
DR = {k: i for i, k in enumerate(panel.DRONES)}
OP = {k: i for i, k in enumerate(panel.OPTOS)}


def pins(*coords):
    """Build explicit 64-pin bool overrides so each preset has an exact banana-matrix topology."""
    d = {}
    s = set(coords)
    for r in range(8):
        for c in range(8):
            d["p%d%d" % (r, c)] = 1 if (r, c) in s else 0
    return d


# Row guide: 0=SEQ, 1=ENV, 2=PULSER, 3=UNCERT, 4=MOD OSC, 5=TOUCH, 6=INVERT, 7=ORBIT
# Col guide: 0=C.PITCH, 1=TIMBRE, 2=SYMM, 3=M.FREQ, 4=M.INDEX, 5=LPG 1, 6=LPG 2, 7=TIME

PROGRAMS = [
    # ---- 1-6: Classic West Coast Plucks, Bongos, Marimbas & Kotos ----
    ("West Coast Init", dict(
        timbre=38, symm=0, cwave=CW["Sine"], fstages=FS["5-Stage"],
        mpitch=12, mindex=22, mmode=MM["TZ FM"], mrange=MR["Ratio"],
        lpg1=74, lpg2=28, vdecay=46, vring=32, vstrike=42,
        g1mode=LM["Both"], g2mode=LM["Both"], g1env=LE["Env Gen"], g2env=LE["Pulser"],
        eatk=4, esus=45, edec=420, smix=24, sdecay=55, dmix=16,
        **pins((1, 1), (1, 5), (2, 6), (3, 2)),
    )),
    ("Berkeley Bongo", dict(
        timbre=28, symm=14, cwave=CW["Sine"], coct=0, fstages=FS["3-Stage"],
        mpitch=7, mindex=38, mmode=MM["TZ FM"], mrange=MR["Ratio"], mwave=MW["Sine"],
        lpg1=88, lpg2=35, vdecay=28, vring=68, vresp=VR["Bongo"], vstrike=78, vvel=72,
        g1mode=LM["Both"], g1env=LE["Strike"], g2env=LE["Strike"], g2src=G2["Mod Osc"],
        emode=EM["Transient"], eatk=1, esus=0, edec=190,
        smix=22, sdecay=48, sboing=52, dmix=18, dtime=DT["1/8 D"], voices=VO["4"],
        att_se=70, att_pu=40,
        **pins((1, 0), (1, 1), (1, 5), (3, 2)),
    )),
    ("Vactrol Marimba", dict(
        timbre=44, symm=-12, cwave=CW["Tri"], fstages=FS["5-Stage"], fwarp=18,
        mpitch=24, mindex=18, mmode=MM["TZ FM"], mrange=MR["Ratio"],
        lpg1=84, lpg2=42, vdecay=38, vring=54, vresp=VR["Fast Pluck"], vstrike=62,
        g1mode=LM["Both"], g1env=LE["Env Gen"], g2env=LE["Env Gen"], g2src=G2["Sub Pure"],
        emode=EM["Transient"], eatk=2, esus=0, edec=280,
        smix=26, sdecay=52, dmix=20, dtime=DT["1/8 D"], dfb=34, voices=VO["6"],
        **pins((1, 1), (1, 5), (5, 1), (3, 2)),
    )),
    ("Folded Koto", dict(
        timbre=64, symm=42, cwave=CW["Tri"], fstages=FS["5-Stage"], fwarp=28, fbright=25,
        mpitch=19, mindex=26, mmode=MM["Timb FM"], mrange=MR["Ratio"],
        lpg1=82, lpg2=30, vdecay=42, vring=46, vresp=VR["Fast Pluck"], vstrike=58,
        emode=EM["Transient"], eatk=1, esus=0, edec=360,
        smix=28, sdecay=60, sboing=36, dmix=24, dtime=DT["1/8 D"], dfb=42,
        att_se=60, att_mt=45,
        **pins((1, 1), (1, 2), (1, 5), (5, 4)),
    )),
    ("Woodblock Pulse", dict(
        timbre=32, symm=-28, cwave=CW["Sine"], fstages=FS["3-Stage"],
        mpitch=14.6, mindex=52, mmode=MM["TZ FM"], mrange=MR["Ratio"],
        lpg1=90, lpg2=48, vdecay=18, vring=82, vresp=VR["Bongo"], vstrike=85,
        g1env=LE["Strike"], g2env=LE["Strike"], g2src=G2["Noise"],
        emode=EM["Transient"], eatk=1, esus=0, edec=120,
        smix=32, sdecay=44, sboing=68, dmix=24, dtime=DT["1/16 D"], dfb=44,
        **pins((1, 1), (1, 5), (3, 3), (3, 2)),
    )),
    ("Rubber Harp", dict(
        timbre=52, symm=22, cwave=CW["Sine"], cmorph=26, fstages=FS["5-Stage"],
        mpitch=12, mindex=14, mmode=MM["TZ FM"], mrange=MR["Ratio"],
        lpg1=78, lpg2=44, vdecay=58, vring=36, vresp=VR["Stock VTL"], vstrike=48,
        g2src=G2["Sub Pure"], g2env=LE["Env Gen"], g1pan=-32, g2pan=32,
        emode=EM["Sustained"], eatk=3, esus=22, edec=540,
        smix=30, sdecay=64, dmix=22, dtime=DT["1/8 D"], voices=VO["6"],
        **pins((1, 1), (1, 5), (7, 2), (5, 1)),
    )),

    # ---- 7-12: 5-Step Sequencer & Pulser Generative Machines ----
    ("5-Step Cascade", dict(
        timbre=48, symm=15, cwave=CW["Sine"], fstages=FS["5-Stage"],
        mpitch=12, mindex=28, mmode=MM["TZ FM"], mrange=MR["Ratio"],
        lpg1=80, lpg2=48, vdecay=34, vring=46, vresp=VR["Fast Pluck"], vstrike=52,
        g1env=LE["Pulser"], g2env=LE["Pulser"], g2src=G2["Mod Osc"],
        pmode=PM["Self-Cyc"], psync=PS["1/16"], pshape=24,
        s1=0, s2=7, s3=12, s4=3, s5=10, slen=SL["5 Steps"], sscale=SC["Penta Min"],
        sdir=SD["Forward"], strig=ST["Pulser"], sslew=12, sroute=100,
        smix=26, sdecay=54, dmix=28, dtime=DT["1/8 D"], dfb=46, voices=VO["Mono"],
        att_se=65, att_pu=60,
        **pins((0, 1), (2, 5), (2, 6), (3, 2)),
    )),
    ("Pendulum Polyrhythm", dict(
        timbre=56, symm=-20, cwave=CW["M Wave"], fstages=FS["Deep Warp"], fwarp=44,
        mpitch=7, mindex=32, mmode=MM["Dual"], mrange=MR["Ratio"],
        lpg1=78, lpg2=58, vdecay=36, vring=40, vstrike=48,
        g1env=LE["Pulser"], g2env=LE["Env Gen"], g2src=G2["Mod Osc"], g1pan=-45, g2pan=45,
        pmode=PM["Self-Cyc"], psync=PS["1/8"], pshape=28,
        emode=EM["Self-Gen"], eatk=14, esus=0, edec=310,
        s1=0, s2=5, s3=10, s4=12, s5=7, slen=SL["5 Steps"], sscale=SC["Dorian"],
        sdir=SD["Pendulum"], strig=ST["Pulser"], sroute=100,
        smix=28, dmix=26, dtime=DT["1/8 D"], dfb=48, voices=VO["2"],
        att_se=60, att_pu=65, att_io=55,
        **pins((0, 1), (1, 6), (2, 5), (3, 7), (7, 2)),
    )),
    ("Hirajoshi Loom", dict(
        timbre=58, symm=24, cwave=CW["Tri"], fstages=FS["5-Stage"],
        mpitch=19, mindex=24, mmode=MM["TZ FM"], mrange=MR["Ratio"],
        lpg1=76, lpg2=46, vdecay=48, vring=38, vstrike=55,
        g1env=LE["Pulser"], g2env=LE["Strike"], g2src=G2["Sub Pure"],
        pmode=PM["Self-Cyc"], psync=PS["1/16"], pshape=18,
        s1=0, s2=2, s3=3, s4=7, s5=12, slen=SL["5 Steps"], sscale=SC["Hirajoshi"],
        sdir=SD["Forward"], strig=ST["Pulser"], sslew=6, sroute=100,
        smix=34, sdecay=68, sboing=38, dmix=30, dtime=DT["1/8 D"], dfb=50, voices=VO["2"],
        att_se=55, att_pu=55,
        **pins((0, 1), (0, 2), (2, 5), (3, 4)),
    )),
    ("Uncertain Clockwork", dict(
        timbre=46, symm=0, cwave=CW["Sine"], fstages=FS["5-Stage"], fwarp=35,
        mpitch=16, mindex=36, mmode=MM["TZ FM"], mrange=MR["Ratio"],
        lpg1=82, lpg2=52, vdecay=30, vring=58, vresp=VR["Bongo"], vstrike=68,
        g1env=LE["Pulser"], g2env=LE["Strike"], g2src=G2["Mod Osc"],
        pmode=PM["Self-Cyc"], pperiod=5.2, psync=PS["Free"], pshape=20,
        umode=UM["Quantized"], utrig=UT["Pulser"], uslew=15,
        s1=0, s2=12, s3=7, s4=15, s5=5, slen=SL["5 Steps"], sscale=SC["Penta Min"],
        sdir=SD["Random"], strig=ST["Pulser"], sroute=80,
        smix=30, sdecay=58, sboing=54, dmix=28, dtime=DT["1/8 D"], dfb=46,
        att_pu=75, att_se=55,
        **pins((2, 5), (3, 1), (3, 4), (3, 7), (6, 6)),
    )),
    ("Touchplate Arp", dict(
        timbre=54, symm=-18, cwave=CW["Sine"], cmorph=22, fstages=FS["5-Stage"],
        mpitch=12, mindex=20, mmode=MM["TZ FM"], mrange=MR["Ratio"],
        lpg1=80, lpg2=38, vdecay=36, vring=42, vresp=VR["Fast Pluck"], vstrike=50,
        arp=AR["Up-Down"], arprate=AP["1/16"], presetv=PV["Quartal"],
        emode=EM["Transient"], eatk=2, esus=0, edec=240,
        smix=24, sdecay=52, dmix=26, dtime=DT["1/8 D"], dfb=44, voices=VO["4"],
        **pins((1, 1), (1, 5), (7, 2), (3, 4)),
    )),
    ("Bouncing Pulser", dict(
        timbre=62, symm=32, cwave=CW["M Wave"], fstages=FS["Deep Warp"], fwarp=52,
        mpitch=5, mindex=30, mmode=MM["Timb FM"], mrange=MR["Ratio"],
        lpg1=82, lpg2=48, vdecay=32, vring=50, vstrike=62,
        g1env=LE["Pulser"], g2env=LE["Pulser"], g2src=G2["Complex"],
        pmode=PM["Self-Cyc"], pperiod=7.5, psync=PS["Free"], pshape=16,
        emode=EM["Sustained"], eatk=8, esus=65, edec=750,
        smix=26, sdecay=56, dmix=22, dtime=DT["1/8"], dfb=40, voices=VO["2"],
        att_se=78, att_pu=62,
        **pins((1, 7), (2, 1), (2, 5), (2, 6), (6, 2)),
    )),

    # ---- 13-18: West Coast Folded Basses & Leads ----
    ("Deep Fold Bass", dict(
        timbre=72, symm=18, cwave=CW["Sub+Sin"], coct=-1, csub=58, fstages=FS["5-Stage"],
        fover=36, fwarp=24, mpitch=0, mindex=16, mmode=MM["TZ FM"], mrange=MR["Ratio"],
        lpg1=86, lpg2=44, vdecay=36, vring=42, vresp=VR["Fast Pluck"], vstrike=54,
        g1src=G1["Fold+Sub"], g2src=G2["Sub Pure"], g1env=LE["Env Gen"], g2env=LE["Env Gen"],
        emode=EM["Sustained"], eatk=2, esus=38, edec=280,
        eqlow=4.0, eqmid=1.0, smix=8, dmix=0, voices=VO["Mono"], glide=35,
        att_se=75,
        **pins((1, 1), (1, 5), (1, 6), (5, 1)),
    )),
    ("Rubber Acid Folder", dict(
        timbre=78, symm=-45, cwave=CW["Tri"], coct=-1, csub=32, fstages=FS["Scream"],
        fover=48, fwarp=45, fbright=22, mpitch=-12, mindex=24, mmode=MM["Timb FM"], mrange=MR["Ratio"],
        lpg1=84, lpg2=22, vdecay=28, vring=74, vresp=VR["Bongo"], vstrike=62,
        g1mode=LM["Both"], g1env=LE["Env Gen"], emode=EM["Sustained"], eatk=2, esus=28, edec=240,
        eqlow=3.0, smix=14, dmix=20, dtime=DT["1/16 D"], dfb=42, voices=VO["Legato"], glide=58,
        att_se=85,
        **pins((1, 1), (1, 2), (1, 5), (5, 1)),
    )),
    ("Sub Vactrol Thump", dict(
        timbre=34, symm=8, cwave=CW["Sine"], coct=-1, csub=72, fstages=FS["3-Stage"],
        fover=28, mpitch=12, mindex=12, mmode=MM["TZ FM"], mrange=MR["Ratio"],
        lpg1=90, lpg2=55, vdecay=42, vring=58, vresp=VR["Bongo"], vstrike=74,
        g1src=G1["Fold+Sub"], g2src=G2["Sub Pure"], g1env=LE["Env Gen"], g2env=LE["Env Gen"],
        emode=EM["Transient"], eatk=1, esus=0, edec=320,
        eqlow=4.5, smix=10, dmix=0, voices=VO["Mono"], glide=25,
        att_se=68,
        **pins((1, 0), (1, 1), (1, 5), (1, 6)),
    )),
    ("Wavefold Brass", dict(
        timbre=68, symm=34, cwave=CW["Saw"], cmorph=35, fstages=FS["5-Stage"], fwarp=28,
        fover=24, mpitch=0, mindex=14, mmode=MM["TZ FM"], mrange=MR["Ratio"], mfine=8,
        lpg1=80, lpg2=36, vdecay=58, vring=26, vresp=VR["Stock VTL"], vstrike=22,
        g1mode=LM["Both"], g2src=G2["Mod Osc"], g2env=LE["Env Gen"],
        emode=EM["Sustained"], eatk=38, esus=72, edec=480,
        smix=24, sdecay=58, dmix=16, voices=VO["6"], glide=22,
        att_se=72, att_io=35,
        **pins((1, 1), (1, 5), (1, 6), (7, 2)),
    )),
    ("Through-Zero Lead", dict(
        timbre=60, symm=-12, cwave=CW["Sine"], fstages=FS["Deep Warp"], fwarp=38,
        mpitch=12, mindex=48, mmode=MM["TZ FM"], mrange=MR["Ratio"], mwave=MW["Sine"],
        lpg1=82, lpg2=30, vdecay=46, vring=32, vstrike=35,
        emode=EM["Sustained"], eatk=6, esus=76, edec=360,
        smix=22, dmix=26, dtime=DT["1/8 D"], dfb=44, voices=VO["Legato"], glide=65,
        c1src=CS["Mod Wheel"], c1dst=CD["Mod Index"], c1amt=62,
        att_se=58, att_mt=52,
        **pins((1, 1), (1, 5), (5, 4), (7, 2)),
    )),
    ("Vocal Formant Fold", dict(
        timbre=74, symm=58, cwave=CW["M Wave"], fstages=FS["5-Stage"], fwarp=56, fbright=30,
        mpitch=24, mindex=42, mmode=MM["Timb FM"], mrange=MR["Ratio"], mwave=MW["Tri"],
        lpg1=80, lpg2=24, vdecay=54, vring=46, vresp=VR["Stock VTL"],
        emode=EM["Sustained"], eatk=42, esus=68, edec=520,
        smix=28, sdecay=62, dmix=20, voices=VO["4"], glide=40,
        att_se=60, att_io=55,
        **pins((1, 1), (1, 5), (7, 2), (7, 4)),
    )),

    # ---- 19-24: Clangorous Bells, Metal FM & Glass Keys ----
    ("Folded Glass Bells", dict(
        timbre=48, symm=10, cwave=CW["Sine"], fstages=FS["Cheby"], fwarp=42, fbright=35,
        mpitch=19.4, mindex=56, mmode=MM["TZ FM"], mrange=MR["Ratio"], mwave=MW["Sine"],
        lpg1=76, lpg2=44, vdecay=72, vring=34, vresp=VR["Sluggish"], vstrike=58,
        g2src=G2["Mod Osc"], g2env=LE["Env Gen"], g1pan=-35, g2pan=35,
        emode=EM["Transient"], eatk=1, esus=0, edec=1450,
        smix=38, sdecay=72, sboing=34, dmix=26, dtime=DT["1/8 D"], dfb=44, voices=VO["6"],
        att_se=62, att_io=40,
        **pins((1, 1), (1, 4), (1, 5), (7, 2)),
    )),
    ("Clangorous Gong", dict(
        timbre=66, symm=-32, cwave=CW["Sine"], coct=-1, fstages=FS["Cheby"], fwarp=64,
        mpitch=16.7, mindex=74, mmode=MM["Dual"], mrange=MR["Ratio"], mwave=MW["Folded"],
        xfm=34, mfb=28, amdepth=42,
        lpg1=82, lpg2=52, vdecay=86, vring=48, vresp=VR["Sluggish"], vstrike=78,
        g1src=G1["Both Osc"], g2src=G2["Mod Osc"], g1env=LE["Env Gen"], g2env=LE["Env Gen"],
        emode=EM["Transient"], eatk=2, esus=0, edec=2400,
        smix=42, sdecay=78, sboing=58, dmix=24, dtime=DT["1/4 D"], voices=VO["4"],
        att_se=68, att_pu=40,
        **pins((1, 1), (1, 4), (1, 5), (3, 3), (7, 2)),
    )),
    ("Ring Mod Kalimba", dict(
        timbre=40, symm=16, cwave=CW["Tri"], fstages=FS["3-Stage"],
        mpitch=7, mindex=48, mmode=MM["AM Ring"], mrange=MR["Ratio"], mwave=MW["Sine"],
        lpg1=80, lpg2=38, vdecay=44, vring=52, vresp=VR["Fast Pluck"], vstrike=66,
        g1src=G1["Ring/AM"], g2src=G2["Sub Pure"], g1env=LE["Env Gen"], g2env=LE["Env Gen"],
        emode=EM["Transient"], eatk=1, esus=0, edec=420,
        smix=30, sdecay=60, sboing=45, dmix=22, dtime=DT["1/8 D"], voices=VO["6"],
        **pins((1, 1), (1, 5), (1, 6), (5, 4)),
    )),
    ("Metallic Tines", dict(
        timbre=42, symm=-8, cwave=CW["Sine"], cmorph=14, fstages=FS["Cheby"], fwarp=26, fbright=22,
        mpitch=24, mindex=32, mmode=MM["TZ FM"], mrange=MR["Ratio"],
        lpg1=78, lpg2=32, vdecay=62, vring=24, vresp=VR["Stock VTL"], vstrike=44,
        emode=EM["Sustained"], eatk=2, esus=28, edec=980,
        smix=32, sdecay=64, dmix=22, dtime=DT["1/8 D"], width=130, voices=VO["6"],
        att_se=55,
        **pins((1, 1), (1, 4), (1, 5), (5, 1)),
    )),
    ("Cross-FM Shards", dict(
        timbre=62, symm=26, cwave=CW["M Wave"], fstages=FS["Deep Warp"], fwarp=52,
        mpitch=11.3, mindex=64, mmode=MM["Exp FM"], mrange=MR["Ratio"], mwave=MW["Tri"],
        xfm=46, mfb=22, tfm=40,
        lpg1=78, lpg2=48, vdecay=40, vring=44, vresp=VR["Fast Pluck"], vstrike=60,
        g1pan=-42, g2pan=42, g2src=G2["Mod Osc"], g2env=LE["Env Gen"],
        emode=EM["Transient"], eatk=2, esus=0, edec=460,
        smix=34, sdecay=66, sboing=62, dmix=28, dtime=DT["1/16 D"], dfb=48, voices=VO["4"],
        att_se=65, att_pu=50,
        **pins((1, 1), (1, 4), (1, 5), (3, 3), (3, 2)),
    )),
    ("Spring Tank Pluck", dict(
        timbre=50, symm=-22, cwave=CW["Sine"], fstages=FS["5-Stage"],
        mpitch=12, mindex=22, mmode=MM["TZ FM"], mrange=MR["Ratio"],
        lpg1=84, lpg2=34, vdecay=26, vring=62, vresp=VR["Bongo"], vstrike=78,
        emode=EM["Transient"], eatk=1, esus=0, edec=180,
        smix=56, sdecay=78, sboing=82, stone=66, dmix=18, dtime=DT["1/8 D"], voices=VO["6"],
        **pins((1, 1), (1, 5), (3, 2), (5, 1)),
    )),

    # ---- 25-30: Lush West Coast Pads, Orbit Gravity & Experimental ----
    ("Orbit Gravity Pad", dict(
        timbre=46, symm=0, cwave=CW["Sine"], cmorph=28, fstages=FS["5-Stage"], fwarp=34,
        mpitch=12, mindex=18, mmode=MM["TZ FM"], mrange=MR["Ratio"], mfine=6,
        lpg1=74, lpg2=48, vdecay=84, vring=22, vresp=VR["Sluggish"], vstrike=0,
        g1pan=-36, g2pan=36, g2src=G2["Mod Osc"], g2env=LE["Env Gen"],
        emode=EM["Sustained"], eatk=620, esus=84, edec=1800,
        ograv=38, omass=46, odamp=12, otrig=OT["Free Run"],
        c1src=CS["Orbit X"], c1dst=CD["Timbre"], c1amt=48, c1slew=35,
        c2src=CS["Orbit Y"], c2dst=CD["Symmetry"], c2amt=56, c2slew=35,
        c3src=CS["Orbit X"], c3dst=CD["Pan Spread"], c3amt=52, c3slew=40,
        smix=42, sdecay=78, sboing=34, dmix=28, dtime=DT["1/4 D"], dfb=50, width=150, voices=VO["6"],
        att_io=65, att_se=45,
        **pins((1, 5), (1, 6), (7, 1), (7, 2), (7, 4)),
    )),
    ("Vactrol Choir", dict(
        timbre=56, symm=36, cwave=CW["M Wave"], cmorph=38, fstages=FS["5-Stage"], fwarp=48,
        mpitch=0, mindex=14, mmode=MM["Timb FM"], mrange=MR["Key Track"], mfine=12,
        lpg1=72, lpg2=46, vdecay=82, vring=34, vresp=VR["Sluggish"], vstrike=0,
        g1mode=LM["Both"], g2mode=LM["Both"], g2src=G2["Sub Pure"], g2env=LE["Env Gen"],
        emode=EM["Sustained"], eatk=780, esus=88, edec=2100,
        urate=0.45, umode=UM["Fluctuate"], uslew=75, utrig=UT["Internal"],
        smix=44, sdecay=80, sboing=28, dmix=26, dtime=DT["1/4"], dfb=46, width=145, voices=VO["6"],
        att_pu=48, att_io=45,
        **pins((1, 5), (1, 6), (3, 1), (3, 2), (7, 1)),
    )),
    ("Lo-Fi LFO Drift", dict(
        timbre=52, symm=-16, cwave=CW["Tri"], cdrift=58, fstages=FS["3-Stage"],
        mpitch=-14, mindex=26, mmode=MM["Exp FM"], mrange=MR["Lo LFO"], mwave=MW["Sine"],
        lpg1=76, lpg2=38, vdecay=74, vring=28, vresp=VR["Sluggish"], vstrike=10,
        g2src=G2["Sub Pure"], g2env=LE["Env Gen"],
        emode=EM["Sustained"], eatk=380, esus=82, edec=1450,
        urate=0.65, umode=UM["Fluctuate"], uslew=80, utrig=UT["Internal"],
        smix=38, sdecay=70, sboing=40, dmix=28, dtime=DT["1/8 D"], dfb=48, voices=VO["4"],
        att_pu=42, att_mt=38,
        **pins((1, 5), (1, 6), (3, 0), (4, 1), (7, 2)),
    )),
    ("Spiral Organ", dict(
        timbre=54, symm=20, cwave=CW["Sub+Sin"], fstages=FS["Cheby"], fwarp=30,
        mpitch=12, mindex=22, mmode=MM["TZ FM"], mrange=MR["Ratio"],
        lpg1=76, lpg2=44, vdecay=52, vring=20, vresp=VR["Stock VTL"], vstrike=18,
        g1mode=LM["Amp"], g2mode=LM["Lowpass"], g2src=G2["Mod Osc"], g2env=LE["Env Gen"],
        presetv=PV["Spiral"], emode=EM["Sustained"], eatk=12, esus=86, edec=420,
        smix=34, sdecay=68, sboing=42, dmix=20, width=135, voices=VO["6"],
        att_io=35,
        **pins((1, 5), (1, 6), (7, 2), (5, 1)),
    )),
    ("Self-Playing Tide", dict(
        timbre=48, symm=0, cwave=CW["Sine"], fstages=FS["5-Stage"], fwarp=32,
        mpitch=7, mindex=32, mmode=MM["TZ FM"], mrange=MR["Ratio"],
        lpg1=76, lpg2=50, vdecay=62, vring=46, vresp=VR["Stock VTL"], vstrike=44,
        g1env=LE["Pulser"], g2env=LE["Env Gen"], g2src=G2["Mod Osc"], g1pan=-48, g2pan=48,
        pmode=PM["Self-Cyc"], pperiod=2.8, psync=PS["Free"], pshape=42,
        emode=EM["Self-Gen"], eatk=90, esus=0, edec=680,
        s1=0, s2=7, s3=10, s4=14, s5=5, slen=SL["5 Steps"], sscale=SC["Penta Min"],
        sdir=SD["Pendulum"], strig=ST["Env End"], sslew=28, sroute=90,
        umode=UM["Fluctuate"], urate=0.9, utrig=UT["Internal"],
        ograv=52, omass=44, otrig=OT["Free Run"],
        smix=42, sdecay=78, sboing=48, dmix=32, dtime=DT["1/8 D"], dfb=54, voices=VO["4"],
        att_se=60, att_pu=62, att_io=58,
        **pins((0, 1), (1, 6), (2, 5), (3, 7), (7, 2), (7, 4)),
    )),
    ("Dual-LPG Serial", dict(
        timbre=70, symm=-28, cwave=CW["Saw"], fstages=FS["5-Stage"], fover=32,
        mpitch=12, mindex=24, mmode=MM["TZ FM"], mrange=MR["Ratio"],
        lpg1=84, lpg2=76, vdecay=48, vring=58, vresp=VR["Stock VTL"], vstrike=48,
        g1mode=LM["Lowpass"], g2mode=LM["Both"], g1env=LE["Env Gen"], g2env=LE["Pulser"],
        xfeed=92, g1pan=-15, g2pan=15,
        pmode=PM["Self-Cyc"], psync=PS["1/8"], pshape=34,
        emode=EM["Sustained"], eatk=8, esus=62, edec=540,
        smix=28, sdecay=60, dmix=24, dtime=DT["1/8 D"], voices=VO["4"],
        att_se=65, att_pu=65,
        **pins((1, 1), (1, 5), (2, 6), (3, 2)),
    )),

    # ---- 31-36: Circuit-Bent BENT Programs (REV GC-99, Bend = On) ----
    ("Bent: Aged Optos", dict(
        timbre=54, symm=16, cwave=CW["Sine"], fstages=FS["5-Stage"],
        mpitch=12, mindex=26, mmode=MM["TZ FM"], mrange=MR["Ratio"],
        lpg1=80, lpg2=44, vdecay=58, vring=46, vresp=VR["Sluggish"], vstrike=52,
        emode=EM["Transient"], eatk=2, esus=0, edec=480,
        smix=34, sdecay=66, sboing=52, dmix=24, dtime=DT["1/8 D"], voices=VO["4"],
        b_opto=78, b_sag=24, b_fold=20, b_xtalk=18, b_spring=22, b_drift=15,
        b_chip=OP["Aged CdS"], b_bend=1,
        **pins((1, 1), (1, 5), (2, 6), (3, 2)),
    )),
    ("Bent: Starved Rails", dict(
        timbre=68, symm=-24, cwave=CW["Tri"], coct=-1, csub=42, fstages=FS["Scream"], fover=38,
        mpitch=7, mindex=32, mmode=MM["TZ FM"], mrange=MR["Ratio"],
        lpg1=86, lpg2=38, vdecay=42, vring=54, vresp=VR["Bongo"], vstrike=74,
        emode=EM["Sustained"], eatk=2, esus=45, edec=360,
        smix=22, sdecay=52, dmix=18, voices=VO["Mono"], glide=30,
        b_opto=28, b_sag=86, b_fold=54, b_xtalk=25, b_spring=18, b_drift=22,
        b_chip=OP["Hot LED"], b_bend=1,
        att_se=72,
        **pins((1, 1), (1, 5), (5, 2)),
    )),
    ("Bent: Pin Crosstalk", dict(
        timbre=58, symm=22, cwave=CW["M Wave"], fstages=FS["Deep Warp"], fwarp=46,
        mpitch=15, mindex=44, mmode=MM["Dual"], mrange=MR["Ratio"],
        lpg1=78, lpg2=52, vdecay=38, vring=48, vstrike=58,
        g1env=LE["Pulser"], g2env=LE["Env Gen"], g2src=G2["Mod Osc"],
        pmode=PM["Self-Cyc"], psync=PS["1/16"],
        s1=0, s2=7, s3=12, s4=3, s5=10, slen=SL["5 Steps"], sroute=85,
        smix=32, sdecay=62, dmix=26, dtime=DT["1/8 D"], voices=VO["4"],
        b_opto=32, b_sag=30, b_fold=36, b_xtalk=88, b_spring=26, b_drift=44,
        b_chip=OP["Stock VTL"], b_bend=1,
        att_se=68, att_pu=68, att_mt=62,
        **pins((0, 1), (1, 5), (2, 6), (4, 2), (7, 4)),
    )),
    ("Bent: Spring Crash", dict(
        timbre=52, symm=-14, cwave=CW["Sine"], fstages=FS["5-Stage"],
        mpitch=19, mindex=48, mmode=MM["TZ FM"], mrange=MR["Ratio"],
        lpg1=86, lpg2=44, vdecay=32, vring=70, vresp=VR["Bongo"], vstrike=84,
        g1env=LE["Strike"], g2env=LE["Strike"], g2src=G2["Noise"],
        emode=EM["Transient"], eatk=1, esus=0, edec=240,
        smix=54, sdecay=76, sboing=85, stone=68, dmix=22, dtime=DT["1/8 D"], voices=VO["4"],
        b_opto=24, b_sag=36, b_fold=42, b_xtalk=28, b_spring=92, b_drift=18,
        b_chip=OP["Hot LED"], b_bend=1,
        **pins((1, 1), (1, 5), (3, 2), (3, 4)),
    )),
    ("Bent: Diode Melt", dict(
        timbre=84, symm=48, cwave=CW["Saw"], fstages=FS["Scream"], fover=62, fwarp=60,
        mpitch=0, mindex=38, mmode=MM["Timb FM"], mrange=MR["Ratio"], mfb=32,
        lpg1=82, lpg2=36, vdecay=44, vring=46, vstrike=50,
        emode=EM["Sustained"], eatk=4, esus=68, edec=420,
        smix=20, dmix=22, dtime=DT["1/16 D"], voices=VO["Legato"], glide=48,
        b_opto=36, b_sag=58, b_fold=94, b_xtalk=42, b_spring=30, b_drift=28,
        b_chip=OP["Hot LED"], b_bend=1,
        att_se=78,
        **pins((1, 1), (1, 2), (1, 5), (4, 1)),
    )),
    ("Bent: Drifting Patch", dict(
        timbre=50, symm=10, cwave=CW["Tri"], cdrift=48, fstages=FS["5-Stage"],
        mpitch=12, mindex=32, mmode=MM["TZ FM"], mrange=MR["Ratio"],
        lpg1=78, lpg2=48, vdecay=52, vring=44, vresp=VR["Aged CdS"] if "Aged CdS" in VR else VR["Sluggish"],
        vstrike=50, g1env=LE["Pulser"], g2env=LE["Env Gen"], g2src=G2["Mod Osc"],
        pmode=PM["Self-Cyc"], pperiod=4.2, psync=PS["Free"], pshape=30,
        s1=0, s2=5, s3=7, s4=12, s5=10, slen=SL["5 Steps"], sscale=SC["Minor"], sroute=95,
        smix=36, sdecay=72, sboing=56, dmix=28, dtime=DT["1/8 D"], dfb=48, voices=VO["4"],
        b_opto=56, b_sag=42, b_fold=34, b_xtalk=52, b_spring=40, b_drift=88,
        b_chip=OP["Aged CdS"], b_bend=1,
        att_se=62, att_pu=64, att_io=50,
        **pins((0, 1), (2, 5), (1, 6), (3, 7), (7, 2)),
    )),
]


def generate(apply_levels=False):
    trims = {}
    lvl_path = HERE / "bank_levels.json"
    if apply_levels and lvl_path.exists():
        trims = json.loads(lvl_path.read_text(encoding="utf-8"))

    lines = [
        "// Written by tools/bank.py: do not edit by hand.",
        "#pragma once",
        '#include "vz_params.h"',
        "namespace vz {",
        "struct ParamVal { int id; float value; };",
        "struct ProgramDef { const char* name; int count; const ParamVal* values; };",
    ]
    for idx, (name, raw) in enumerate(PROGRAMS):
        vals = dict(raw)
        if name in trims:
            vals["volume"] = round(float(trims[name]), 2)
        items = []
        for k, v in vals.items():
            assert k in ID, "Unknown param id '%s' in program '%s'" % (k, name)
            lo, hi = panel.params[ID[k]][3], panel.params[ID[k]][4]
            fv = float(v)
            assert lo <= fv <= hi, "Out of range %s=%s [%s..%s] in %s" % (k, fv, lo, hi, name)
            items.append("{k%s, %.4ff}" % (k, fv))
        lines.append("static constexpr ParamVal kProg%02d[] = { %s };" % (idx, ", ".join(items)))

    lines.append("static constexpr int kNumPrograms = %d;" % len(PROGRAMS))
    lines.append("static constexpr ProgramDef factoryBank[kNumPrograms] = {")
    for idx, (name, raw) in enumerate(PROGRAMS):
        n = len(raw) + (1 if (name in trims and "volume" not in raw) else 0)
        lines.append('    {"%s", %d, kProg%02d},' % (name, n, idx))
    lines += ["};", "} // namespace vz"]
    (ROOT / "src/vz_bank.h").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("bank: wrote %d programs to src/vz_bank.h%s" % (
        len(PROGRAMS), " (with loudness trims)" if trims else ""))


if __name__ == "__main__":
    generate("--level" in sys.argv)
