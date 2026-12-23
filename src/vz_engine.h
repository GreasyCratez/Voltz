// GreasyCratez Voltz - West Coast Style Modular Synthesizer DSP Engine
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 GreasyCratez
//
// Original C++17 realtime-safe DSP:
//   - Complex Oscillator with PolyBLEP morph + first-order ADAA 5-stage parallel Wavefolder
//   - Audio/LFO Modulation Oscillator (Through-Zero Linear FM, Exponential FM, AM/Ring, Timbre FM, Cross-FM)
//   - Dual Physical Vactrol Low-Pass Gates (dual-stage CdS hysteresis + resonant TPT 2-pole SVF)
//   - 8x8 Illuminated Banana Pin Patch Matrix (audio-rate Mod Osc path + 4 bipolar row attenuverters)
//     plus 4 Precision Slewed Bipolar Patch Cables
//   - 5-Step Sequential Voltage Source (8 scales, 4 directions, 4 trigger sources)
//   - Pulser, ASD Envelope Generator, Source of Uncertainty, Inverter, Orbit Gravity Modulator
//   - Touchplate Arpeggiator & Preset Voltages
//   - Physical Dispersive Spring Reverb Tank, Stereo Synced Delay, 3-Band EQ, Width, Soft Limiter
//   - Circuit-Bent BENT Stage (REV GC-99): guaranteed 100% bit-identical when Bend = Off.
#pragma once

#include "vz_params.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>

namespace vz {

constexpr int MAX_VOICES = 6;
constexpr float kPi = 3.14159265358979323846f;
constexpr float kTwoPi = 6.28318530717958647692f;

using Patch = std::array<float, Count>;

static inline float clampf(float x, float lo, float hi) {
    return x < lo ? lo : (x > hi ? hi : x);
}

static inline float dbToLin(float db) {
    return std::pow(10.0f, db * 0.05f);
}

static inline float fastTanh(float x) {
    if (x > 3.0f) return 1.0f;
    if (x < -3.0f) return -1.0f;
    float x2 = x * x;
    return x * (27.0f + x2) / (27.0f + 9.0f * x2);
}

// Fast 2^x for per-sample FM / pitch modulation (accurate to ~0.15 cents across +-10 octaves)
static inline float fastExp2(float x) {
    x = clampf(x, -12.0f, 12.0f);
    float xi = std::floor(x);
    float f = x - xi;
    // Minimax cubic on [0, 1]
    float poly = 1.0f + f * (0.69314718f + f * (0.24022651f + f * 0.06662631f));
    int expBits = (int(xi) + 127) << 23;
    float pow2i = 1.0f;
    std::memcpy(&pow2i, &expBits, sizeof(pow2i));
    return pow2i * poly;
}

// 2048-point sine lookup table (zero per-sample std::sin in inner loops)
struct SinLut {
    static constexpr int N = 2048;
    float tbl[N + 1]{};
    SinLut() {
        for (int i = 0; i <= N; ++i)
            tbl[i] = std::sin(kTwoPi * float(i) / float(N));
    }
    inline float lookup(float ph01) const {
        float p = ph01 - std::floor(ph01);
        float idx = p * float(N);
        int i = int(idx);
        float frac = idx - float(i);
        return tbl[i] + frac * (tbl[i + 1] - tbl[i]);
    }
};

inline const SinLut& sinLut() {
    static const SinLut s;
    return s;
}

static inline float fastSin(float ph01) { return sinLut().lookup(ph01); }

static inline float polyBlep(float t, float dt) {
    if (dt <= 0.0f) return 0.0f;
    if (t < dt) {
        float u = t / dt;
        return u + u - u * u - 1.0f;
    }
    if (t > 1.0f - dt) {
        float u = (t - 1.0f) / dt;
        return u * u + u + u + 1.0f;
    }
    return 0.0f;
}

static inline uint32_t nextRng(uint32_t& s) {
    s = s * 1664525u + 1013904223u;
    return s;
}

static inline float randBipolar(uint32_t& s) {
    uint32_t r = nextRng(s);
    return float(int32_t(r)) * (1.0f / 2147483648.0f);
}

static inline float randUnit(uint32_t& s) {
    return float(nextRng(s) >> 8) * (1.0f / 16777216.0f);
}

// ============================================================================
// Quantizer scales for the 5-Step Sequential Voltage Source & Uncertainty
// ============================================================================
static inline float quantizeSemitone(float st, int scaleIdx) {
    if (scaleIdx <= 0) return st; // Raw CV (unquantized voltage)
    if (scaleIdx == 1) return std::round(st); // Chromatic
    static constexpr int kLens[6] = {5, 5, 7, 7, 5, 7};
    static constexpr int kScales[6][7] = {
        {0, 3, 5, 7, 10, 0, 0},     // 2: Penta Min
        {0, 2, 4, 7, 9, 0, 0},      // 3: Penta Maj
        {0, 2, 3, 5, 7, 8, 10},     // 4: Natural Minor
        {0, 2, 3, 5, 7, 9, 10},     // 5: Dorian
        {0, 2, 3, 7, 8, 0, 0},      // 6: Hirajoshi
        {0, 2, 4, 5, 7, 9, 11},     // 7: Harmonic / Major-Just flavor
    };
    int si = clampf(float(scaleIdx - 2), 0.0f, 5.0f) == 0.0f ? 0 : std::min(5, std::max(0, scaleIdx - 2));
    int len = kLens[si];
    float oct = std::floor(st / 12.0f);
    float rem = st - oct * 12.0f;
    float best = 0.0f;
    float bestD = 99.0f;
    for (int i = 0; i < len; ++i) {
        float cand = float(kScales[si][i]);
        float d = std::fabs(rem - cand);
        if (d < bestD) { bestD = d; best = cand; }
    }
    // Check octave wrap (12.0)
    if (std::fabs(rem - 12.0f) < bestD) { best = 12.0f; }
    return oct * 12.0f + best;
}

// Division to beats (quarter notes)
static inline float divToBeats(int idx, bool isDelay) {
    if (isDelay) {
        static constexpr float d[9] = {0.125f, 0.25f, 0.375f, 0.333333f, 0.5f, 0.75f, 1.0f, 1.5f, 2.0f};
        return d[std::min(8, std::max(0, idx))];
    }
    static constexpr float s[8] = {4.0f, 2.0f, 1.0f, 0.5f, 0.75f, 0.25f, 0.166667f, 0.125f};
    return s[std::min(7, std::max(0, idx))];
}

static inline float arpDivToBeats(int idx) {
    static constexpr float a[7] = {1.0f, 0.5f, 0.75f, 0.333333f, 0.25f, 0.166667f, 0.125f};
    return a[std::min(6, std::max(0, idx))];
}

static inline float pulsSyncToBeats(int idx) {
    static constexpr float p[8] = {0.0f, 4.0f, 2.0f, 1.0f, 0.5f, 0.75f, 0.25f, 0.166667f};
    return p[std::min(7, std::max(0, idx))];
}

// ============================================================================
// Block control state derived once per audio block
// ============================================================================
struct Controls {
    float bend = 0.0f;
    float wheel = 0.0f;
    float pressure = 0.0f;
    bool sustain = false;
};

struct Ctl {
    float sr = 44100.0f;
    float invSr = 1.0f / 44100.0f;
    float bpm = 120.0f;
    double ppq = 0.0;
    bool playing = false;

    // Page 1: VOLTZ
    float volumeLin = 0.5f;
    float timbre = 0.38f;
    float symm = 0.0f;
    int cwave = 0;
    int coct = 0;
    float mpitch = 12.0f;
    float mindex = 0.22f;
    int mmode = 0;
    int mwave = 0;
    float lpg1 = 0.72f;
    float lpg2 = 0.28f;
    float vdecay = 0.46f;

    // Page 2: OSC
    float cmorph = 0.18f;
    float cfine = 0.0f;
    float csub = 0.20f;
    float cdrift = 0.14f;
    int fstages = 1;
    float fwarp = 0.16f;
    float fover = 0.12f;
    float fbright = 0.0f;
    int mrange = 1;
    float mfine = 0.0f;
    int msync = 0;
    float mfb = 0.0f;
    float xfm = 0.0f;
    float amdepth = 0.0f;
    float tfm = 0.14f;
    float veltimb = 0.32f;

    // Page 3: LPG
    int g1mode = 0, g1src = 0, g1env = 0;
    float g1pan = -0.16f;
    int g2mode = 0, g2src = 0, g2env = 1;
    float g2pan = 0.16f;
    float vring = 0.28f;
    int vresp = 0;
    float vstrike = 0.38f;
    float vvel = 0.52f;
    float g1cut = 0.14f;
    float g2cut = 0.08f;
    float xfeed = 0.0f;
    float outdrv = 0.16f;

    // Page 4: PATCH (8x8 pins + 4 row-pair attenuverters)
    float attRow[8]{};
    uint8_t pinMaskCol[8]{}; // bit r = row r plugged into column c
    uint8_t pinMaskRow[8]{}; // bit c = col c plugged from row r

    // Page 5: CABLES (4 precision slewed cables)
    int csrc[4]{}, cdst[4]{};
    float camt[4]{}, cslew[4]{};

    // Page 6: SEQ & TOUCH
    float steps[5]{};
    int slen = 3; // 0=Off, 1=3, 2=4, 3=5
    int sscale = 2;
    int sdir = 0;
    int strig = 0;
    int sdiv = 3;
    float sslew = 0.08f;
    float sroute = 0.0f;
    int arp = 0;
    int arprate = 4;
    int presetv = 0;
    int invsrc = 0;

    // Page 7: MOD
    int pmode = 3;
    float pperiod = 3.5f;
    int psync = 0;
    float pshape = 0.32f;
    int emode = 1;
    float eatk = 4.0f;
    float esus = 0.48f;
    float edec = 420.0f;
    float urate = 2.2f;
    int umode = 0;
    float uslew = 0.45f;
    int utrig = 1;
    float ograv = 0.45f;
    float omass = 0.32f;
    float odamp = 0.22f;
    int otrig = 1;

    // Page 8: FX & PLAY
    float smix = 0.24f, sdecay = 0.56f, sboing = 0.42f, stone = 0.58f;
    float dmix = 0.16f, dfb = 0.36f, dtone = 0.56f;
    int dtime = 5;
    float eqlow = 1.5f, eqmid = 0.0f, eqhigh = 0.5f, width = 1.15f;
    int voices = 3;
    float glide = 12.0f;
    int bend = 2;
    int drone = 0;

    // Page 9: BENT (REV GC-99) - strictly gated on bendOn
    bool bendOn = false;
    float bOpto = 0.0f;
    float bSag = 0.0f;
    float bFold = 0.0f;
    float bXtalk = 0.0f;
    float bSpring = 0.0f;
    float bDrift = 0.0f;
    int bChip = 0;
};

// ============================================================================
// First-order ADAA 5-stage parallel Wavefolder
// ============================================================================
struct WestFolder {
    float xPrev = 0.0f;
    float fPrev = 0.0f;
    float dcX = 0.0f, dcY = 0.0f;
    float tiltLp = 0.0f;

    void reset() {
        xPrev = fPrev = dcX = dcY = tiltLp = 0.0f;
    }

    // Piecewise cell f_k(x) = sign(x) * max(|x| - t, 0)
    // Antiderivative F_k(x) = 0.5 * (|x| - t)^2 for |x| > t, else 0
    static inline float cellVal(float x, float t) {
        float ax = std::fabs(x);
        if (ax <= t) return 0.0f;
        return (x > 0.0f) ? (ax - t) : -(ax - t);
    }
    static inline float cellAnti(float x, float t) {
        float ax = std::fabs(x);
        if (ax <= t) return 0.0f;
        float d = ax - t;
        return 0.5f * d * d;
    }

    // Evaluate both f(x) and F(x) for the selected folder topology
    static inline void evalCurve(float x, int mode, float warp, float& fx, float& Fx) {
        // 5-stage parallel thresholds & weights (Esqueda et al. topology)
        // Soft outer saturation term uses piecewise clamp beyond +-2.8 for bounded energy
        float tScale = 1.0f - 0.35f * warp;
        if (mode == 0) {
            // 3-Stage (simpler 3-cell folder)
            static constexpr float th[3] = {0.22f, 0.55f, 0.92f};
            static constexpr float wg[3] = {-2.25f, 2.15f, -1.90f};
            fx = x;
            Fx = 0.5f * x * x;
            for (int k = 0; k < 3; ++k) {
                float tk = th[k] * tScale;
                fx += wg[k] * cellVal(x, tk);
                Fx += wg[k] * cellAnti(x, tk);
            }
        } else if (mode == 1) {
            // 5-Stage (Authentic 5-stage parallel cells)
            static constexpr float th[5] = {0.12f, 0.30f, 0.52f, 0.76f, 1.04f};
            static constexpr float wg[5] = {-1.85f, 2.35f, -2.50f, 2.35f, -2.10f};
            fx = x * 1.15f;
            Fx = 0.575f * x * x;
            for (int k = 0; k < 5; ++k) {
                float tk = th[k] * tScale;
                fx += wg[k] * cellVal(x, tk);
                Fx += wg[k] * cellAnti(x, tk);
            }
        } else if (mode == 2) {
            // Warp: shifted asymmetric thresholds + deep parallel folding
            float sh = 0.14f * warp;
            float th[5] = {0.10f + sh * 0.2f, 0.26f - sh * 0.3f, 0.46f + sh * 0.4f, 0.70f, 0.96f};
            static constexpr float wg[5] = {-2.10f, 2.60f, -2.70f, 2.45f, -2.15f};
            fx = x * 1.2f;
            Fx = 0.6f * x * x;
            for (int k = 0; k < 5; ++k) {
                float tk = std::max(0.05f, th[k] * tScale);
                fx += wg[k] * cellVal(x, tk);
                Fx += wg[k] * cellAnti(x, tk);
            }
        } else if (mode == 3) {
            // Cheby: crisp harmonic sine-folding approximation via analytic antiderivative
            // f(x) = sin(pi * x), F(x) = -cos(pi * x) / pi
            float k = (2.1f + 1.4f * warp);
            float u = x * k;
            float ph = u * (1.0f / kTwoPi);
            fx = fastSin(ph);
            Fx = -fastSin(ph + 0.25f) / k;
        } else {
            // Scream: hot diode-bridge 5-stage + aggressive extra fold cells
            static constexpr float th[5] = {0.09f, 0.22f, 0.39f, 0.59f, 0.84f};
            static constexpr float wg[5] = {-2.40f, 2.95f, -3.05f, 2.85f, -2.45f};
            fx = x * 1.35f;
            Fx = 0.675f * x * x;
            for (int k = 0; k < 5; ++k) {
                float tk = th[k] * (0.95f - 0.30f * warp);
                fx += wg[k] * cellVal(x, tk);
                Fx += wg[k] * cellAnti(x, tk);
            }
        }
    }

    inline float process(float in, float timbre, float symm, int mode, float warp,
                         float overdrv, float tilt, float bendFold, float sr) {
        float drive = 1.0f + overdrv * 2.4f;
        float pre = fastTanh(in * drive);
        float dry = pre;

        // Timbre drives input amplitude into parallel cells + blends clean/folded
        float gain = 0.35f + timbre * (mode == 4 ? 3.2f : 2.35f);
        float bias = symm * 0.72f + bendFold * 0.42f;
        float x = clampf(pre * gain + bias, -3.6f, 3.6f);

        float fx = 0.0f, Fx = 0.0f;
        evalCurve(x, mode, warp, fx, Fx);

        float dx = x - xPrev;
        float folded;
        if (std::fabs(dx) > 1e-4f) {
            folded = (Fx - fPrev) / dx;
        } else {
            float mid = 0.5f * (x + xPrev);
            float fm = 0.0f, Fm = 0.0f;
            evalCurve(mid, mode, warp, fm, Fm);
            folded = fm;
        }
        xPrev = x;
        fPrev = Fx;

        // Soft post-folder transistor ceiling & timbre crossfade
        folded = fastTanh(folded * (mode == 3 ? 0.95f : 0.72f));
        if (bendFold > 0.001f) {
            // Asymmetric untrimmed op-amp diode bite when BENT is on
            folded = fastTanh(folded * (1.0f + bendFold * 1.6f) + bendFold * 0.24f * folded * folded);
        }

        // Crossfade from pure core at timbre=0 into folded output
        float mix = clampf(timbre * 1.45f, 0.0f, 1.0f);
        float out = dry * (1.0f - mix) + folded * mix;

        // Fast 18 Hz DC blocker (removes symmetry & fold DC cleanly)
        float dcCoeff = 1.0f - (113.0f / sr);
        dcY = out - dcX + dcCoeff * dcY;
        dcX = out;
        out = dcY;

        // Gentle 1-pole Tone Tilt around 1 kHz
        float lpA = clampf(6283.0f / sr, 0.02f, 0.65f);
        tiltLp += lpA * (out - tiltLp);
        if (std::fabs(tilt) > 0.005f) {
            float hi = out - tiltLp;
            out = tiltLp * (1.0f - 0.45f * tilt) + hi * (1.0f + 0.65f * tilt);
        }
        return out;
    }
};

// ============================================================================
// Physical Vactrol Optocoupler + Resonant TPT Low-Pass Gate
// ============================================================================
struct VactrolLpg {
    float cell = 0.0f;     // primary photocell conductance (0..1.3)
    float mem = 0.0f;      // slow CdS luminescence memory charge
    float strikeEnv = 0.0f;// LED ping impulse
    float s1 = 0.0f, s2 = 0.0f; // 2-pole TPT SVF integrators
    float lifeEnv = 0.0f;  // smooth safety gate when LPG Mode = Lowpass and idle

    void reset() {
        cell = mem = strikeEnv = s1 = s2 = lifeEnv = 0.0f;
    }

    inline void ping(float force) {
        strikeEnv = std::max(strikeEnv, clampf(force, 0.0f, 1.25f));
    }

    inline float process(float in, float cv, float level, float bias, float vdecay,
                         float vring, int mode, int resp, bool voiceAlive,
                         bool droneOpen, float sr, float bendOpto, int bendChip,
                         float& outCellBright) {
        // Decay the short 4 ms LED strike flash
        float strikeDecay = std::exp(-1.0f / std::max(1.0f, 0.0045f * sr));
        strikeEnv *= strikeDecay;

        float led = clampf(cv + strikeEnv, 0.0f, 1.35f);

        // Optocoupler curve presets (Stock VTL / Fast Pluck / Sluggish / Bongo)
        float riseMs = 3.2f;
        float fastFallMs = 45.0f + vdecay * 380.0f;
        float slowFallMs = 180.0f + vdecay * 1350.0f;
        float memMix = 0.34f;
        if (resp == 1) { // Fast Pluck
            riseMs = 1.6f; fastFallMs = 22.0f + vdecay * 210.0f; slowFallMs = 95.0f + vdecay * 650.0f; memMix = 0.24f;
        } else if (resp == 2) { // Sluggish vintage cell
            riseMs = 7.5f; fastFallMs = 85.0f + vdecay * 560.0f; slowFallMs = 320.0f + vdecay * 2100.0f; memMix = 0.48f;
        } else if (resp == 3) { // Bongo (snappy rise, woody medium ring)
            riseMs = 2.0f; fastFallMs = 32.0f + vdecay * 260.0f; slowFallMs = 140.0f + vdecay * 880.0f; memMix = 0.38f;
        }

        // BENT Opto aging / chip swap (strictly zero when bend off)
        if (bendOpto > 0.001f || bendChip > 0) {
            if (bendChip == 1) { // Aged CdS
                riseMs *= 1.8f; fastFallMs *= 1.55f; slowFallMs *= 1.8f; memMix += 0.16f;
            } else if (bendChip == 2) { // Hot LED
                riseMs *= 0.55f; led = clampf(led * 1.28f, 0.0f, 1.45f);
            }
            fastFallMs *= (1.0f + bendOpto * 1.4f);
            slowFallMs *= (1.0f + bendOpto * 1.8f);
            led += bendOpto * 0.06f; // slight aged photocell light-leak
        }

        float riseA = 1.0f - std::exp(-1.0f / std::max(1.0f, riseMs * 0.001f * sr));
        float fastA = 1.0f - std::exp(-1.0f / std::max(1.0f, fastFallMs * 0.001f * sr));
        float slowA = 1.0f - std::exp(-1.0f / std::max(1.0f, slowFallMs * 0.001f * sr));

        // Dual-stage physical CdS hysteresis: fast response + optical memory charge
        if (led > cell) {
            cell += (led - cell) * riseA;
        } else {
            // Non-linear optical drop: slows down naturally as conductance approaches dark state
            float nonlin = 0.38f + 0.62f * clampf(cell, 0.0f, 1.0f);
            cell += (led - cell) * (fastA * nonlin);
        }
        if (led > mem) {
            mem += (led - mem) * (riseA * 0.42f);
        } else {
            mem += (led - mem) * slowA;
        }

        float opto = clampf(cell * (1.0f - memMix) + mem * memMix, 0.0f, 1.35f);
        float openAmt = clampf(opto * level + (droneOpen ? bias * level : 0.0f), 0.0f, 1.35f);

        // Smooth voice-life safety envelope so Lowpass-only mode releases cleanly when voice dies
        float lifeTarget = (voiceAlive || droneOpen) ? 1.0f : 0.0f;
        float lifeA = (lifeTarget > lifeEnv) ? 0.04f : (1.0f - std::exp(-1.0f / std::max(1.0f, 0.025f * sr)));
        lifeEnv += (lifeTarget - lifeEnv) * lifeA;

        outCellBright = clampf(openAmt, 0.0f, 1.0f);

        if (mode == 2) {
            // Amp only (VCA mode): clean gentle HF softening + smooth vactrol amplitude
            float amp = clampf(openAmt, 0.0f, 1.2f);
            return in * amp * lifeEnv;
        }

        // Lowpass or Both (Combo LPG): 2-pole TPT SVF with physical woody Strike Ring
        float effG = clampf(openAmt + (mode == 1 ? bias * 0.75f : bias * 0.35f), 0.0f, 1.25f);
        float fc = 48.0f * fastExp2(effG * 8.45f); // ~48 Hz .. ~16.8 kHz
        fc = clampf(fc, 35.0f, std::min(19500.0f, sr * 0.43f));

        // TPT SVF bilinear warp (fast tan approximation safe up to 0.43*sr)
        float wd = kPi * fc / sr;
        float g = std::tan(wd);

        // Authentic resonance peaks subtly in mid-sweep (woody bongo/marimba ring!)
        float midBell = 0.45f + 0.55f * (1.0f - std::fabs(clampf(effG, 0.0f, 1.0f) - 0.45f));
        float q = 0.65f + vring * (resp == 3 ? 2.65f : 1.95f) * midBell;
        float k = 1.0f / clampf(q, 0.55f, 4.2f);

        float a1 = 1.0f / (1.0f + g * (g + k));
        float a2 = g * a1;
        float a3 = g * a2;

        float v3 = in - s2;
        float v1 = a1 * s1 + a2 * v3;
        float v2 = s2 + a2 * s1 + a3 * v3;
        s1 = 2.0f * v1 - s1;
        s2 = 2.0f * v2 - s2;
        // Clamp filter state to guarantee stability under extreme audio-rate FM
        s1 = clampf(s1, -6.0f, 6.0f);
        s2 = clampf(s2, -6.0f, 6.0f);

        float lp = v2;
        if (mode == 0) {
            // Combo LPG: simultaneous frequency AND amplitude closing
            float amp = clampf(openAmt * 1.15f, 0.0f, 1.15f);
            // Smooth cubic-toe near zero so closed gate is truly silent
            amp = amp < 0.25f ? (amp * amp * 4.0f) : amp;
            return lp * amp;
        }
        // Lowpass only mode
        return lp * clampf(level * 0.95f, 0.0f, 1.0f) * lifeEnv;
    }
};

// ============================================================================
// Envelope Generator (Attack / Sustain / Decay; Transient/Sust/Self)
// ============================================================================
struct WestEnv {
    enum Stage { Idle, Atk, Sus, Dec };
    Stage st = Idle;
    float val = 0.0f;

    void reset() { st = Idle; val = 0.0f; }
    void trigger() { st = Atk; }
    void release(int mode) {
        if (mode == 1 && (st == Atk || st == Sus)) st = Dec;
    }

    inline float tick(int mode, float atkMs, float susLvl, float decMs,
                      bool gateHeld, float sr, bool& endPulse) {
        endPulse = false;
        float aSmp = std::max(1.0f, atkMs * 0.001f * sr);
        float dSmp = std::max(1.0f, decMs * 0.001f * sr);
        float aStep = 1.0f / aSmp;
        float dCoeff = std::exp(-4.6f / dSmp); // decays to ~1% in decMs

        if (st == Atk) {
            val += aStep;
            if (val >= 1.0f) {
                val = 1.0f;
                if (mode == 1 && gateHeld) st = Sus;
                else st = Dec;
            }
        } else if (st == Sus) {
            float target = clampf(susLvl, 0.0f, 1.0f);
            val += (target - val) * (1.0f - std::exp(-1.0f / std::max(1.0f, 0.015f * sr)));
            if (!gateHeld || mode != 1) st = Dec;
        } else if (st == Dec) {
            val *= dCoeff;
            if (val < 0.0015f) {
                val = 0.0f;
                endPulse = true;
                if (mode == 2 && gateHeld) {
                    st = Atk; // Self-Generating looping envelope!
                } else {
                    st = Idle;
                }
            }
        }
        return val;
    }
};

// ============================================================================
// Global West Coast Control Modules (Pulser, 5-Step Seq, Uncertainty, Orbit)
// ============================================================================
struct GlobalMods {
    // Pulser
    float pulsPhase = 0.0f;
    float pulsVal = 0.0f;
    bool pulsActive = false;

    // 5-Step Sequencer
    int seqIdx = 0;
    int seqDirSign = 1;
    float seqTarget = 0.0f;
    float seqCurr = 0.0f;
    double lastSeqBeat = -1.0;

    // Source of Uncertainty
    float uPhase = 0.0f;
    float uPrev = 0.0f, uNext = 0.0f, uCurr = 0.0f;
    float uStep = 0.0f, uStepSmooth = 0.0f;

    // Orbit Dual-Pendulum Gravity Attractor (bounded symplectic 2D physics)
    float ox = 0.65f, oy = 0.15f, ovx = 0.0f, ovy = 0.55f;

    // Cable slew filters (4 precision cables)
    float cableState[4]{};

    uint32_t rng = 0x20825929u;
    uint32_t bendRng = 0x99B37D51u;

    void reset() {
        pulsPhase = 0.0f; pulsVal = 0.0f; pulsActive = false;
        seqIdx = 0; seqDirSign = 1; seqTarget = 0.0f; seqCurr = 0.0f; lastSeqBeat = -1.0;
        uPhase = 0.0f; uPrev = uNext = uCurr = 0.0f; uStep = uStepSmooth = 0.0f;
        ox = 0.65f; oy = 0.15f; ovx = 0.0f; ovy = 0.55f;
        for (int i = 0; i < 4; ++i) cableState[i] = 0.0f;
        rng = 0x20825929u;
        bendRng = 0x99B37D51u;
    }

    void onKeyNote(const Ctl& c) {
        if (c.pmode == 1 || c.pmode == 2) {
            pulsPhase = 0.0f;
            pulsActive = true;
        }
        if (c.strig == 1) advanceSeq(c);
        if (c.utrig == 2) triggerUncert(c);
        if (c.otrig == 1) kickOrbit(c);
    }

    void kickOrbit(const Ctl& c) {
        float k = 0.45f + 0.55f * c.omass;
        ovx += (randBipolar(rng) * 0.45f) * k;
        ovy += (0.55f + randBipolar(rng) * 0.35f) * k;
    }

    void advanceSeq(const Ctl& c) {
        int nSteps = (c.slen == 0) ? 0 : (c.slen + 2); // 3, 4, or 5
        if (nSteps <= 0) return;
        if (c.sdir == 0) {
            seqIdx = (seqIdx + 1) % nSteps;
        } else if (c.sdir == 1) {
            seqIdx = (seqIdx + nSteps - 1) % nSteps;
        } else if (c.sdir == 2) {
            seqIdx += seqDirSign;
            if (seqIdx >= nSteps - 1) { seqIdx = nSteps - 1; seqDirSign = -1; }
            else if (seqIdx <= 0) { seqIdx = 0; seqDirSign = 1; }
        } else {
            seqIdx = int(nextRng(rng) % uint32_t(nSteps));
        }
        seqTarget = quantizeSemitone(c.steps[seqIdx], c.sscale);
        if (c.utrig == 3) triggerUncert(c);
    }

    void triggerUncert(const Ctl& c) {
        uPrev = uNext;
        if (c.umode == 1) {
            // Quantized 2^n random voltage
            float raw = randUnit(rng) * 24.0f;
            uStep = quantizeSemitone(raw, c.sscale == 0 ? 2 : c.sscale) / 24.0f * 2.0f - 1.0f;
        } else if (c.umode == 3) {
            // 2n Chaos logistic map step
            float cur = clampf(0.5f * (uStep + 1.0f), 0.05f, 0.95f);
            float nxt = 3.88f * cur * (1.0f - cur);
            uStep = clampf(nxt * 2.0f - 1.0f, -1.0f, 1.0f);
        } else {
            uStep = randBipolar(rng);
        }
        uNext = uStep;
    }

    struct TickOut {
        float seqNorm;    // 0..1
        float seqSemi;    // 0..24 st
        float pulser;     // 0..1
        bool pulsEdge;
        float uncertFlc;  // -1..1
        float uncertStp;  // -1..1
        float orbitX;     // -1..1
        float orbitY;     // -1..1
    };

    inline TickOut tick(const Ctl& c, bool anyHeld, float timeMod, float gravMod, bool envEndPulse) {
        TickOut o{};
        float dt = c.invSr;

        // 1. Pulser frequency (Free Hz or BPM-synced, modulated by Matrix TIME column!)
        float pHz = c.pperiod;
        if (c.psync > 0) {
            float beats = pulsSyncToBeats(c.psync);
            pHz = (c.bpm / 60.0f) / std::max(0.05f, beats);
        }
        pHz *= fastExp2(clampf(timeMod * 2.2f, -3.0f, 3.0f));
        if (c.bendOn && c.bDrift > 0.001f) {
            pHz *= (1.0f + randBipolar(bendRng) * c.bDrift * 0.35f);
        }
        pHz = clampf(pHz, 0.08f, 45.0f);

        bool pEdge = false;
        if (c.pmode == 0) {
            pulsVal = 0.0f;
        } else if (c.pmode == 3) {
            // Self-Cycling Pulser
            pulsPhase += pHz * dt;
            if (pulsPhase >= 1.0f) {
                pulsPhase -= std::floor(pulsPhase);
                pEdge = true;
            }
            // Shape: 0 = sharp spike decay, 0.5 = exp decay, 1.0 = smooth triangle
            if (c.pshape < 0.5f) {
                float expK = 2.0f + (1.0f - c.pshape * 2.0f) * 8.0f;
                pulsVal = std::exp(-pulsPhase * expK);
            } else {
                float peak = 0.05f + (c.pshape - 0.5f) * 0.9f;
                pulsVal = (pulsPhase < peak) ? (pulsPhase / peak) : (1.0f - (pulsPhase - peak) / std::max(0.01f, 1.0f - peak));
            }
        } else {
            // Transient or Sustained
            if (pulsActive) {
                if (c.pmode == 2 && anyHeld && pulsPhase > 0.15f) {
                    pulsVal = 0.85f;
                } else {
                    pulsPhase += pHz * dt;
                    if (pulsPhase >= 1.0f) { pulsActive = false; pulsVal = 0.0f; }
                    else pulsVal = std::exp(-pulsPhase * (3.0f + (1.0f - c.pshape) * 5.0f));
                }
            } else {
                pulsVal *= 0.995f;
            }
        }

        if (pEdge) {
            if (c.strig == 0) advanceSeq(c);
            if (c.utrig == 1) triggerUncert(c);
            if (c.otrig == 2) kickOrbit(c);
        }
        if (envEndPulse && c.strig == 3) {
            advanceSeq(c);
        }

        // Song Sync sequencer clock (uses BPM / ppqPos)
        if (c.strig == 2 && c.slen > 0) {
            float beatsPerStep = divToBeats(c.sdiv, false);
            double beatPos = c.playing ? c.ppq : (lastSeqBeat < 0.0 ? 0.0 : lastSeqBeat + (c.bpm / 60.0) * double(dt));
            if (lastSeqBeat < 0.0) lastSeqBeat = beatPos;
            int stepPrev = int(std::floor(lastSeqBeat / double(beatsPerStep)));
            int stepCurr = int(std::floor(beatPos / double(beatsPerStep)));
            if (stepCurr != stepPrev) advanceSeq(c);
            lastSeqBeat = beatPos;
        }

        // Smooth sequencer portamento
        if (c.slen == 0) {
            seqTarget = 0.0f;
        } else {
            seqTarget = quantizeSemitone(c.steps[std::min(4, std::max(0, seqIdx))], c.sscale);
        }
        float slewMs = 1.5f + c.sslew * c.sslew * 420.0f;
        float slewA = 1.0f - std::exp(-1.0f / std::max(1.0f, slewMs * 0.001f * c.sr));
        seqCurr += (seqTarget - seqCurr) * slewA;

        // 2. Source of Uncertainty
        uPhase += clampf(c.urate, 0.05f, 30.0f) * dt;
        if (uPhase >= 1.0f) {
            uPhase -= std::floor(uPhase);
            if (c.utrig == 0) triggerUncert(c);
        }
        // Smooth cosine interpolation for Fluctuate mode
        float smoothT = 0.5f - 0.5f * fastSin(uPhase * 0.5f + 0.25f);
        uCurr = uPrev + (uNext - uPrev) * smoothT;
        float uSlewA = 1.0f - std::exp(-1.0f / std::max(1.0f, (2.0f + c.uslew * 350.0f) * 0.001f * c.sr));
        uStepSmooth += (uStep - uStepSmooth) * uSlewA;

        // 3. Orbit Gravity Dual-Pendulum Attractor (symplectic integration, bounded)
        float gSpeed = (0.35f + clampf(c.ograv + gravMod * 0.6f, 0.0f, 1.2f) * 4.8f);
        float h = dt * gSpeed * 4.5f;
        float r2 = ox * ox + oy * oy + 0.12f;
        float invR = 1.0f / std::sqrt(r2);
        // Central pull + anharmonic chaos perturbation
        float ax = -ox * invR - c.omass * 1.45f * oy * oy * ox;
        float ay = -oy * invR + c.omass * 1.35f * ox * ox * oy;
        // Soft orbital energy thermostat (keeps orbit alive in Free Run, damps nicely with Orbit Damp)
        float energy = ox * ox + oy * oy + 0.5f * (ovx * ovx + ovy * ovy);
        float targetE = (c.otrig == 0) ? (0.85f - c.odamp * 0.45f) : (0.15f + (1.0f - c.odamp) * 0.75f);
        float damp = clampf((targetE - energy) * 0.45f, -1.5f, 1.5f);
        ovx = clampf(ovx + (ax + damp * ovx) * h, -2.5f, 2.5f);
        ovy = clampf(ovy + (ay + damp * ovy) * h, -2.5f, 2.5f);
        ox = clampf(ox + ovx * h, -1.2f, 1.2f);
        oy = clampf(oy + ovy * h, -1.2f, 1.2f);

        o.seqNorm = clampf(seqCurr / 24.0f, 0.0f, 1.0f);
        o.seqSemi = seqCurr;
        o.pulser = clampf(pulsVal, 0.0f, 1.0f);
        o.pulsEdge = pEdge;
        o.uncertFlc = clampf(uCurr, -1.0f, 1.0f);
        o.uncertStp = clampf(c.umode == 0 ? uCurr : uStepSmooth, -1.0f, 1.0f);
        o.orbitX = clampf(ox, -1.0f, 1.0f);
        o.orbitY = clampf(oy, -1.0f, 1.0f);
        return o;
    }
};

// ============================================================================
// Per-Voice West Coast Engine (Complex Osc + Mod Osc + Dual LPG)
// ============================================================================
struct Voice {
    bool active = false;
    bool held = false;
    bool sustained = false;
    int note = 60;
    int channel = 0;
    unsigned age = 0;
    float vel = 0.8f;
    float pitch = 60.0f;
    float targetPitch = 60.0f;
    float presetOffset = 0.0f;

    float cPhase = 0.0f;
    float subPhase = 0.0f;
    float mPhase = 0.0f;
    float prevC = 0.0f;
    float prevM = 0.0f;
    float driftPh = 0.0f;
    float driftVal = 0.0f;
    float railSagEnv = 0.0f;
    float lpg1Bright = 0.0f;
    float lpg2Bright = 0.0f;
    float lastFoldEnergy = 0.0f;

    WestFolder folder;
    VactrolLpg gate1, gate2;
    WestEnv env;

    uint32_t rng = 0x55AA1234u;
    uint32_t bendRng = 0xDEADBEEFu;

    void reset(uint32_t seed) {
        active = held = sustained = false;
        note = 60; channel = 0; age = 0; vel = 0.8f;
        pitch = targetPitch = 60.0f; presetOffset = 0.0f;
        cPhase = subPhase = mPhase = prevC = prevM = 0.0f;
        driftPh = 0.0f; driftVal = 0.0f; railSagEnv = 0.0f;
        lpg1Bright = lpg2Bright = lastFoldEnergy = 0.0f;
        folder.reset(); gate1.reset(); gate2.reset(); env.reset();
        rng = seed;
        bendRng = seed ^ 0x9E3779B9u;
    }

    void start(int n, float v, int ch, unsigned seq, float startPitch, float pOff, const Ctl& c) {
        active = true;
        held = true;
        sustained = false;
        note = n;
        channel = ch;
        age = seq;
        vel = clampf(v, 0.05f, 1.0f);
        targetPitch = float(n);
        pitch = (startPitch >= 0.0f && c.glide > 1.0f) ? startPitch : targetPitch;
        presetOffset = pOff;
        env.trigger();
        float strikeVel = 0.35f + 0.65f * vel;
        if (c.g1env == 2 || c.vstrike > 0.05f) gate1.ping(c.vstrike * strikeVel);
        if (c.g2env == 2 || c.vstrike > 0.05f) gate2.ping(c.vstrike * strikeVel * 0.85f);
    }

    void release(int envMode) {
        held = false;
        sustained = false;
        env.release(envMode);
    }

    static inline float evalModWave(float ph, float dt, int w) {
        float p = ph - std::floor(ph);
        if (w == 0) return fastSin(p);
        if (w == 1) {
            float t = (p < 0.25f) ? (4.0f * p) : (p < 0.75f ? (2.0f - 4.0f * p) : (4.0f * p - 4.0f));
            return t;
        }
        if (w == 2) {
            float s = 2.0f * p - 1.0f;
            return s - polyBlep(p, dt);
        }
        if (w == 3) {
            float sq = (p < 0.5f) ? 1.0f : -1.0f;
            sq += polyBlep(p, dt);
            float p2 = p + 0.5f; if (p2 >= 1.0f) p2 -= 1.0f;
            sq -= polyBlep(p2, dt);
            return sq;
        }
        // Folded rich modulator wave
        return fastSin(p) * 0.65f + fastSin(p * 3.0f) * 0.35f;
    }

    static inline float evalComplexCore(float ph, float subPh, float dt, int wave, float morph) {
        float p = ph - std::floor(ph);
        float s = fastSin(p);
        float tri = (p < 0.25f) ? (4.0f * p) : (p < 0.75f ? (2.0f - 4.0f * p) : (4.0f * p - 4.0f));
        float saw = (2.0f * p - 1.0f) - polyBlep(p, dt);
        float p2 = p + 0.5f; if (p2 >= 1.0f) p2 -= 1.0f;
        float sq = ((p < 0.5f) ? 1.0f : -1.0f) + polyBlep(p, dt) - polyBlep(p2, dt);

        float base = s;
        if (wave == 1) base = tri;
        else if (wave == 2) base = saw;
        else if (wave == 3) base = sq;
        else if (wave == 4) {
            // M-wave harmonic core
            base = 0.62f * s + 0.38f * fastSin(p * 2.0f + 0.25f) * fastSin(p);
        } else if (wave == 5) {
            base = 0.65f * s + 0.45f * fastSin(subPh);
        }

        // Continuous Morph sweeps Sine -> Tri -> Saw -> Pulse
        if (morph > 0.005f) {
            float m3 = morph * 3.0f;
            float mw = (m3 < 1.0f) ? (s + (tri - s) * m3)
                     : (m3 < 2.0f) ? (tri + (saw - tri) * (m3 - 1.0f))
                                   : (saw + (sq - saw) * (m3 - 2.0f));
            base = base * (1.0f - morph) + mw * morph;
        }
        return base;
    }

    inline void process(const Ctl& c, const Controls& ctrl, const GlobalMods::TickOut& gm,
                        const float cableMod[16], float& outL, float& outR, bool& envEnded) {
        float dt = c.invSr;

        // Smooth portamento (Portamento Slope)
        if (c.glide > 0.5f) {
            float gA = 1.0f - std::exp(-1.0f / std::max(1.0f, c.glide * 0.001f * c.sr));
            pitch += (targetPitch - pitch) * gA;
        } else {
            pitch = targetPitch;
        }

        // Subtle vintage VCO analog drift (~0.4 Hz wander)
        driftPh += 0.37f * dt;
        if (driftPh >= 1.0f) driftPh -= 1.0f;
        driftVal = fastSin(driftPh + float(age & 7) * 0.13f) * c.cdrift * 0.14f;

        // 1. Voice ASD Envelope (modulated by Matrix TIME column from previous cycle & Cables)
        float envDecMod = clampf(cableMod[12], -1.0f, 1.0f);
        float envDecMs = clampf(c.edec * fastExp2(envDecMod * 2.2f), 5.0f, 12000.0f);
        bool droneOpen = (c.drone == 2);
        float envVal = env.tick(c.emode, c.eatk, c.esus, envDecMs, held || sustained || droneOpen, c.sr, envEnded);

        // 2. Assemble the 8 Patch Matrix Row Sources (rows 0..7)
        float touchVal = clampf(vel * 0.65f + ctrl.pressure * 0.55f + ctrl.wheel * 0.35f, 0.0f, 1.2f);
        float invIn = envVal;
        if (c.invsrc == 1) invIn = gm.pulser;
        else if (c.invsrc == 2) invIn = gm.seqNorm;
        else if (c.invsrc == 3) invIn = 0.5f * (gm.uncertStp + 1.0f);
        else if (c.invsrc == 4) invIn = touchVal;
        else if (c.invsrc == 5) invIn = 0.5f * (prevM + 1.0f);
        float invertVal = 1.0f - clampf(invIn, 0.0f, 1.0f);

        float rowSrc[8] = {
            gm.seqNorm,     // 0: SEQ (0..1)
            envVal,         // 1: ENV (0..1)
            gm.pulser,      // 2: PULSER (0..1)
            gm.uncertStp,   // 3: UNCERT (-1..1)
            prevM,          // 4: MOD OSC (audio-rate / LFO -1..1!)
            touchVal,       // 5: TOUCH (0..1.2)
            invertVal,      // 6: INVERT (0..1)
            gm.orbitX,      // 7: ORBIT (-1..1)
        };

        // BENT Pin Crosstalk (capacitive bleed between adjacent matrix rows when Bend On)
        if (c.bendOn && c.bXtalk > 0.001f) {
            float xt = c.bXtalk * 0.42f;
            float tmp[8];
            for (int r = 0; r < 8; ++r)
                tmp[r] = rowSrc[r] + xt * (rowSrc[(r + 1) & 7] - rowSrc[(r + 7) & 7]) * 0.5f;
            for (int r = 0; r < 8; ++r) rowSrc[r] = tmp[r];
        }

        // Sum all plugged banana pins into the 8 Destination Columns!
        // Columns: 0=C.PITCH, 1=TIMBRE, 2=SYMM, 3=M.FREQ, 4=M.INDEX, 5=LPG 1, 6=LPG 2, 7=TIME
        float dst[8]{};
        for (int col = 0; col < 8; ++col) {
            uint8_t mask = c.pinMaskCol[col];
            if (!mask) continue;
            float s = 0.0f;
            for (int r = 0; r < 8; ++r) {
                if (mask & (1u << r)) {
                    s += rowSrc[r] * c.attRow[r];
                }
            }
            dst[col] = clampf(s, -2.0f, 2.0f);
        }

        // 3. Complex Oscillator base frequency + Sequencer + Matrix + Cables + Rail Sag
        float pitchSemi = pitch + float(c.coct * 12) + c.cfine * 0.01f
                        + ctrl.bend * float(c.bend) + presetOffset + driftVal;
        pitchSemi += gm.seqSemi * c.sroute; // direct normalled Seq->Pitch
        // If Row 0 (SEQ) is plugged into Col 0 (C.PITCH), scale cleanly by 24 semitones!
        if (c.pinMaskCol[0] & (1u << 0)) {
            // Already included in dst[0] as seqNorm * attRow[0]; give C.PITCH a 24 st span
            pitchSemi += dst[0] * 24.0f;
        } else {
            pitchSemi += dst[0] * 12.0f;
        }
        pitchSemi += cableMod[1] * 12.0f;
        if (c.bendOn && c.bSag > 0.001f) {
            pitchSemi -= railSagEnv * c.bSag * 3.8f; // starved rail pitch droop!
        }

        float cFreq = 440.0f * fastExp2((pitchSemi - 69.0f) * (1.0f / 12.0f));
        cFreq = clampf(cFreq, 14.0f, c.sr * 0.44f);

        // 4. Modulation Oscillator frequency (4 ranges: Key Track, Ratio, Free Hz, Lo LFO)
        float mSemiMod = dst[3] * 18.0f + cableMod[5] * 18.0f;
        float mFreq = 220.0f;
        if (c.mrange == 0) {
            // Key Track (semitones relative to played note)
            float mNote = pitch + float(c.coct * 12) + c.mpitch + c.mfine * 0.01f + ctrl.bend * float(c.bend) + mSemiMod;
            mFreq = 440.0f * fastExp2((mNote - 69.0f) * (1.0f / 12.0f));
        } else if (c.mrange == 1) {
            // Harmonic Ratio mode (maps -36..+36 to clean musical ratios 0.25x .. 8.0x)
            float ratio = fastExp2(c.mpitch * (1.0f / 12.0f));
            mFreq = cFreq * ratio * fastExp2((c.mfine * 0.01f + mSemiMod) * (1.0f / 12.0f));
        } else if (c.mrange == 2) {
            // Free Hz (16 Hz .. 4096 Hz exponential)
            float norm = (c.mpitch + 36.0f) / 72.0f;
            mFreq = 16.0f * fastExp2(norm * 8.0f + mSemiMod * (1.0f / 12.0f));
        } else {
            // Lo LFO (0.05 Hz .. 25.6 Hz)
            float norm = (c.mpitch + 36.0f) / 72.0f;
            mFreq = 0.05f * fastExp2(norm * 9.0f + mSemiMod * 0.25f);
        }
        mFreq = clampf(mFreq, 0.04f, c.sr * 0.44f);

        // Mod Osc cross-FM from Complex Osc + self-FM feedback
        float mFreqInst = mFreq * fastExp2(clampf(prevC * c.xfm * 2.8f + prevM * c.mfb * 2.2f, -4.0f, 4.0f));
        float mDt = clampf(mFreqInst * dt, 0.0f, 0.45f);
        float mNext = mPhase + mDt;
        bool mWrapped = (mNext >= 1.0f);
        mPhase = mNext - std::floor(mNext);
        float mOut = evalModWave(mPhase, mDt, c.mwave);
        prevM = mOut;

        // 5. Complex Oscillator FM (Through-Zero Linear, Exponential, AM/Ring, Timbre FM, Dual)
        float mIdx = clampf(c.mindex + dst[4] * 0.75f + cableMod[6] * 0.75f, 0.0f, 1.5f);
        float cFreqInst = cFreq;
        if (c.mmode == 0 || c.mmode == 4) {
            // True Through-Zero Linear FM (stably reverses phase when freq goes negative!)
            cFreqInst = cFreq * (1.0f + mOut * mIdx * 4.5f);
        } else if (c.mmode == 1) {
            // Exponential FM
            cFreqInst = cFreq * fastExp2(clampf(mOut * mIdx * 3.2f, -4.5f, 4.5f));
        }
        float cDt = clampf(cFreqInst * dt, -0.45f, 0.45f);
        cPhase += cDt;
        if (cPhase >= 1.0f) cPhase -= std::floor(cPhase);
        else if (cPhase < 0.0f) cPhase += std::ceil(-cPhase);

        // Hard/Soft/Sub sync options
        if (c.msync == 2 && mWrapped) cPhase = 0.0f;
        else if (c.msync == 1 && mWrapped) cPhase *= 0.25f;
        else if (c.msync == 3 && mWrapped) subPhase = 0.0f;

        subPhase += clampf(cFreq * 0.5f * dt, 0.0f, 0.25f);
        if (subPhase >= 1.0f) subPhase -= 1.0f;

        float morph = clampf(c.cmorph + cableMod[4] * 0.65f, 0.0f, 1.0f);
        float core = evalComplexCore(cPhase, subPhase, std::fabs(cDt), c.cwave, morph);
        float subSin = fastSin(subPhase);
        prevC = core;

        // AM / Ring Modulation
        float amAmt = clampf(c.amdepth + (c.mmode == 2 ? mIdx : 0.0f), 0.0f, 1.0f);
        float amSig = core * (1.0f - amAmt + amAmt * mOut);

        // 6. Wavefolder (Timbre + Symmetry + Timbre FM + Velocity + Matrix)
        float timbreFm = (c.tfm + (c.mmode == 3 ? mIdx : (c.mmode == 4 ? mIdx * 0.55f : 0.0f)) + cableMod[7] * 0.6f) * mOut;
        float effTimbre = clampf(c.timbre + dst[1] * 0.72f + cableMod[2] * 0.72f
                                 + (vel - 0.5f) * c.veltimb * 0.85f + timbreFm * 0.65f, 0.0f, 1.35f);
        float effSymm = clampf(c.symm + dst[2] * 0.85f + cableMod[3] * 0.85f, -1.0f, 1.0f);
        float bendFold = c.bendOn ? c.bFold : 0.0f;

        float folded = folder.process(amSig, effTimbre, effSymm, c.fstages, c.fwarp,
                                      c.fover, c.fbright, bendFold, c.sr);
        lastFoldEnergy = clampf(effTimbre, 0.0f, 1.0f);

        // 7. Dual Vactrol Low-Pass Gates (Channel 1 & Channel 2)
        float noiseVal = randBipolar(rng) * 0.65f;
        float g1In = folded;
        if (c.g1src == 1) g1In = folded * 0.82f + subSin * 0.45f;
        else if (c.g1src == 2) g1In = core * mOut;
        else if (c.g1src == 3) g1In = folded * 0.72f + mOut * 0.42f;
        g1In += subSin * c.csub * 0.55f;

        // Select normalled CV source for Gate 1 & Gate 2, PLUS Matrix LPG 1 / LPG 2 pins!
        // Gate Pulser & Matrix LPG CVs by voice activity so releasing keys lets vactrols & spring decay cleanly.
        bool keyOn = (held || sustained || droneOpen);
        float voiceGate = keyOn ? 1.0f : clampf(envVal * 1.4f, 0.0f, 1.0f);
        float velScale = (1.0f - c.vvel) + c.vvel * vel;

        float g1BaseCv = (c.g1env == 0) ? envVal
                       : (c.g1env == 1 ? gm.pulser * voiceGate
                       : (c.g1env == 2 ? 0.0f : (droneOpen || keyOn ? 0.78f : 0.0f)));
        if (c.g1env == 2 && gm.pulsEdge && keyOn) gate1.ping(c.vstrike * velScale);
        float g1Cv = clampf((g1BaseCv + dst[5] * 0.85f * voiceGate + cableMod[8] * 0.85f * voiceGate) * velScale, 0.0f, 1.35f);

        float g2BaseCv = (c.g2env == 0) ? envVal
                       : (c.g2env == 1 ? gm.pulser * voiceGate
                       : (c.g2env == 2 ? 0.0f : (droneOpen || keyOn ? 0.75f : 0.0f)));
        if (c.g2env == 2 && gm.pulsEdge && keyOn) gate2.ping(c.vstrike * velScale);
        float g2Cv = clampf((g2BaseCv + dst[6] * 0.85f * voiceGate + cableMod[9] * 0.85f * voiceGate) * velScale, 0.0f, 1.35f);

        float effVdec = clampf(c.vdecay + cableMod[10] * 0.65f, 0.0f, 1.0f);
        float bOpto = c.bendOn ? c.bOpto : 0.0f;
        int bChip = c.bendOn ? c.bChip : 0;

        float g1Out = gate1.process(g1In, g1Cv, c.lpg1, c.g1cut, effVdec, c.vring,
                                    c.g1mode, c.vresp, keyOn || envVal > 0.002f,
                                    droneOpen || (c.g1env == 3 && keyOn), c.sr, bOpto, bChip, lpg1Bright);

        float g2In = mOut;
        if (c.g2src == 1) g2In = subSin;
        else if (c.g2src == 2) g2In = folded;
        else if (c.g2src == 3) g2In = noiseVal;
        g2In = g2In * (1.0f - c.xfeed) + g1Out * c.xfeed;

        float g2Out = gate2.process(g2In, g2Cv, c.lpg2, c.g2cut, effVdec, c.vring,
                                    c.g2mode, c.vresp, keyOn || envVal > 0.002f,
                                    droneOpen || (c.g2env == 3 && keyOn), c.sr, bOpto * 1.15f, bChip, lpg2Bright);

        // Track amplitude for BENT Rail Sag
        float instAmp = std::fabs(g1Out) + std::fabs(g2Out);
        railSagEnv += (instAmp - railSagEnv) * 0.006f;

        // Stereo Dual-Channel Mixer with Pan Spread modulation & Drive
        float panMod = clampf(cableMod[13] * 0.75f, -0.8f, 0.8f);
        float p1 = clampf(c.g1pan + panMod, -1.0f, 1.0f);
        float p2 = clampf(c.g2pan - panMod, -1.0f, 1.0f);
        float l1 = std::sqrt(0.5f * (1.0f - p1)), r1 = std::sqrt(0.5f * (1.0f + p1));
        float l2 = std::sqrt(0.5f * (1.0f - p2)), r2 = std::sqrt(0.5f * (1.0f + p2));

        float mixL = g1Out * l1 + g2Out * l2;
        float mixR = g1Out * r1 + g2Out * r2;
        if (c.outdrv > 0.005f) {
            float drv = 1.0f + c.outdrv * 2.2f;
            float inv = 1.0f / (1.0f + c.outdrv * 0.65f);
            mixL = fastTanh(mixL * drv) * inv;
            mixR = fastTanh(mixR * drv) * inv;
        }
        outL = mixL;
        outR = mixR;

        // Deactivate voice once note released AND envelope + both vactrols have finished ringing
        if (!held && !sustained && !droneOpen && env.st == WestEnv::Idle
            && gate1.cell < 0.002f && gate1.mem < 0.002f && gate1.strikeEnv < 0.002f
            && gate2.cell < 0.002f && gate2.mem < 0.002f && gate2.strikeEnv < 0.002f
            && gate1.lifeEnv < 0.003f && gate2.lifeEnv < 0.003f) {
            active = false;
        }
    }
};

// ============================================================================
// Master Stereo FX: Physical Dispersive Spring Reverb Tank + Stereo Delay + EQ
// ============================================================================
struct Biquad {
    float b0 = 1, b1 = 0, b2 = 0, a1 = 0, a2 = 0;
    float z1L = 0, z2L = 0, z1R = 0, z2R = 0;
    void reset() { z1L = z2L = z1R = z2R = 0.0f; }
    void setLowShelf(float sr, float fc, float db) {
        float A = std::pow(10.0f, db / 40.0f);
        float w0 = kTwoPi * clampf(fc / sr, 0.001f, 0.45f);
        float cs = std::cos(w0), sn = std::sin(w0);
        float al = sn * 0.5f * std::sqrt(2.0f);
        float sA = 2.0f * std::sqrt(A) * al;
        float a0 = (A + 1.0f) + (A - 1.0f) * cs + sA;
        b0 = (A * ((A + 1.0f) - (A - 1.0f) * cs + sA)) / a0;
        b1 = (2.0f * A * ((A - 1.0f) - (A + 1.0f) * cs)) / a0;
        b2 = (A * ((A + 1.0f) - (A - 1.0f) * cs - sA)) / a0;
        a1 = (-2.0f * ((A - 1.0f) + (A + 1.0f) * cs)) / a0;
        a2 = ((A + 1.0f) + (A - 1.0f) * cs - sA) / a0;
    }
    void setPeak(float sr, float fc, float Q, float db) {
        float A = std::pow(10.0f, db / 40.0f);
        float w0 = kTwoPi * clampf(fc / sr, 0.001f, 0.45f);
        float cs = std::cos(w0), sn = std::sin(w0);
        float al = sn / (2.0f * Q);
        float a0 = 1.0f + al / A;
        b0 = (1.0f + al * A) / a0;
        b1 = (-2.0f * cs) / a0;
        b2 = (1.0f - al * A) / a0;
        a1 = (-2.0f * cs) / a0;
        a2 = (1.0f - al / A) / a0;
    }
    void setHighShelf(float sr, float fc, float db) {
        float A = std::pow(10.0f, db / 40.0f);
        float w0 = kTwoPi * clampf(fc / sr, 0.001f, 0.45f);
        float cs = std::cos(w0), sn = std::sin(w0);
        float al = sn * 0.5f * std::sqrt(2.0f);
        float sA = 2.0f * std::sqrt(A) * al;
        float a0 = (A + 1.0f) - (A - 1.0f) * cs + sA;
        b0 = (A * ((A + 1.0f) + (A - 1.0f) * cs + sA)) / a0;
        b1 = (-2.0f * A * ((A - 1.0f) + (A + 1.0f) * cs)) / a0;
        b2 = (A * ((A + 1.0f) + (A - 1.0f) * cs - sA)) / a0;
        a1 = (2.0f * ((A - 1.0f) - (A + 1.0f) * cs)) / a0;
        a2 = ((A + 1.0f) - (A - 1.0f) * cs - sA) / a0;
    }
    inline void process(float& L, float& R) {
        float oL = b0 * L + z1L;
        z1L = b1 * L - a1 * oL + z2L;
        z2L = b2 * L - a2 * oL;
        float oR = b0 * R + z1R;
        z1R = b1 * R - a1 * oR + z2R;
        z2R = b2 * R - a2 * oR;
        L = oL; R = oR;
    }
};

struct Fx {
    // Physical Spring Reverb Tank (8-stage dispersive allpass + dual coupled spring lines)
    static constexpr int kSpringMax = 8192;
    float sprL[kSpringMax]{}, sprR[kSpringMax]{};
    int sprW = 0;
    float ap1[8]{}, ap2[8]{};
    float sprLpL = 0.0f, sprLpR = 0.0f;
    float sprDcXL = 0.0f, sprDcYL = 0.0f, sprDcXR = 0.0f, sprDcYR = 0.0f;
    float sprPreHpX = 0.0f, sprPreHpY = 0.0f;
    float sprKickEnv = 0.0f;

    // Tempo-synced Stereo Delay (up to 2.2 s at 96 kHz -> 262144 samples, allocated once in constructor!)
    static constexpr int kDelMask = 262143;
    float delL[kDelMask + 1]{}, delR[kDelMask + 1]{};
    int delW = 0;
    float delLpL = 0.0f, delLpR = 0.0f;
    float delDcXL = 0.0f, delDcYL = 0.0f, delDcXR = 0.0f, delDcYR = 0.0f;
    float delTimeSm = 12000.0f;

    Biquad eqLo, eqMid, eqHi;
    float lastSr = 0.0f, lastLo = 999.0f, lastMid = 999.0f, lastHi = 999.0f;
    uint32_t bendRng = 0x50494E47u;

    void reset() {
        std::memset(sprL, 0, sizeof(sprL));
        std::memset(sprR, 0, sizeof(sprR));
        std::memset(ap1, 0, sizeof(ap1));
        std::memset(ap2, 0, sizeof(ap2));
        std::memset(delL, 0, sizeof(delL));
        std::memset(delR, 0, sizeof(delR));
        sprW = delW = 0;
        sprLpL = sprLpR = sprDcXL = sprDcYL = sprDcXR = sprDcYR = 0.0f;
        sprPreHpX = sprPreHpY = sprKickEnv = 0.0f;
        delLpL = delLpR = delDcXL = delDcYL = delDcXR = delDcYR = 0.0f;
        delTimeSm = 12000.0f;
        eqLo.reset(); eqMid.reset(); eqHi.reset();
        lastSr = 0.0f;
        bendRng = 0x50494E47u;
    }

    inline void updateEq(const Ctl& c) {
        if (lastSr != c.sr || lastLo != c.eqlow || lastMid != c.eqmid || lastHi != c.eqhigh) {
            lastSr = c.sr; lastLo = c.eqlow; lastMid = c.eqmid; lastHi = c.eqhigh;
            eqLo.setLowShelf(c.sr, 115.0f, c.eqlow);
            eqMid.setPeak(c.sr, 950.0f, 0.9f, c.eqmid);
            eqHi.setHighShelf(c.sr, 5200.0f, c.eqhigh);
        }
    }

    inline void process(float& L, float& R, const Ctl& c, float springMixMod) {
        // 1. 3-Band EQ
        eqLo.process(L, R);
        eqMid.process(L, R);
        eqHi.process(L, R);

        // 2. Physical Spring Reverb Tank
        float smix = clampf(c.smix + springMixMod * 0.65f, 0.0f, 1.0f);
        if (smix > 0.001f || (c.bendOn && c.bSpring > 0.01f)) {
            float mono = 0.5f * (L + R);
            // Input HPF (~150 Hz) so low sub doesn't muddy the spring tank
            float hpA = 1.0f - (940.0f / c.sr);
            sprPreHpY = mono - sprPreHpX + hpA * sprPreHpY;
            sprPreHpX = mono;
            float tankIn = fastTanh(sprPreHpY * 1.15f);

            // BENT Spring Kick: mechanical transient spring crash when Bend On
            if (c.bendOn && c.bSpring > 0.001f) {
                float a = std::fabs(mono);
                if (a > sprKickEnv + 0.14f) {
                    tankIn += randBipolar(bendRng) * c.bSpring * 0.65f;
                }
                sprKickEnv += (a - sprKickEnv) * 0.01f;
            }

            // Two prime-ratio spring delay times (~31.4 ms and ~38.7 ms scaled to sr)
            int d1 = std::min(kSpringMax - 8, std::max(64, int(c.sr * 0.0314f)));
            int d2 = std::min(kSpringMax - 8, std::max(64, int(c.sr * 0.0387f)));
            int r1 = (sprW - d1) & (kSpringMax - 1);
            int r2 = (sprW - d2) & (kSpringMax - 1);
            float y1 = sprL[r1];
            float y2 = sprR[r2];

            // 8-stage dispersive allpass chain for signature metallic spring chirp
            float dispG = 0.42f + c.sboing * 0.34f;
            float s1 = y1;
            float s2 = y2;
            for (int k = 0; k < 8; ++k) {
                float v1 = s1 - dispG * ap1[k];
                float o1 = dispG * v1 + ap1[k];
                ap1[k] = v1;
                s1 = o1;

                float v2 = s2 - dispG * ap2[k];
                float o2 = dispG * v2 + ap2[k];
                ap2[k] = v2;
                s2 = o2;
            }

            // Damping lowpass (Spring Tone) + 25 Hz DC blocker inside loop
            float lpA = clampf((1200.0f + c.stone * 8200.0f) * kTwoPi / c.sr, 0.05f, 0.85f);
            sprLpL += lpA * (s1 - sprLpL);
            sprLpR += lpA * (s2 - sprLpR);

            float dcC = 1.0f - (157.0f / c.sr);
            sprDcYL = sprLpL - sprDcXL + dcC * sprDcYL; sprDcXL = sprLpL;
            sprDcYR = sprLpR - sprDcXR + dcC * sprDcYR; sprDcXR = sprLpR;

            float fb = 0.25f + c.sdecay * 0.57f; // max 0.82 -> always decays cleanly
            float cross = 0.22f;
            float fbL = fastTanh((sprDcYL * (1.0f - cross) + sprDcYR * cross) * fb);
            float fbR = fastTanh((sprDcYR * (1.0f - cross) - sprDcYL * cross) * fb);

            sprL[sprW] = tankIn + fbL;
            sprR[sprW] = tankIn * 0.92f + fbR;
            sprW = (sprW + 1) & (kSpringMax - 1);

            float dryG = std::sqrt(1.0f - smix * 0.55f);
            float wetG = smix * 0.78f;
            L = L * dryG + sprDcYL * wetG;
            R = R * dryG + sprDcYR * wetG;
        }

        // 3. Tempo-synced Stereo Delay
        if (c.dmix > 0.001f) {
            float beats = divToBeats(c.dtime, true);
            float tgtSmp = clampf((60.0f / c.bpm) * beats * c.sr, 64.0f, float(kDelMask - 1024));
            delTimeSm += (tgtSmp - delTimeSm) * 0.002f;

            float dL = delTimeSm;
            float dR = clampf(delTimeSm * 1.035f, 64.0f, float(kDelMask - 512)); // subtle stereo width
            auto readFrac = [&](const float* buf, float d) {
                float rp = float(delW) - d;
                while (rp < 0.0f) rp += float(kDelMask + 1);
                int i0 = int(rp) & kDelMask;
                int i1 = (i0 + 1) & kDelMask;
                float fr = rp - std::floor(rp);
                return buf[i0] + fr * (buf[i1] - buf[i0]);
            };
            float tapL = readFrac(delL, dL);
            float tapR = readFrac(delR, dR);

            float lpA = clampf((800.0f + c.dtone * 11000.0f) * kTwoPi / c.sr, 0.04f, 0.92f);
            delLpL += lpA * (tapL - delLpL);
            delLpR += lpA * (tapR - delLpR);

            float dcC = 1.0f - (157.0f / c.sr);
            delDcYL = delLpL - delDcXL + dcC * delDcYL; delDcXL = delLpL;
            delDcYR = delLpR - delDcXR + dcC * delDcYR; delDcXR = delLpR;

            float fb = clampf(c.dfb, 0.0f, 0.88f);
            delL[delW] = fastTanh(L + delDcYR * fb);
            delR[delW] = fastTanh(R + delDcYL * fb);
            delW = (delW + 1) & kDelMask;

            float wet = c.dmix * 0.72f;
            float dry = std::sqrt(1.0f - c.dmix * 0.45f);
            L = L * dry + delDcYL * wet;
            R = R * dry + delDcYR * wet;
        }

        // 4. Stereo Width + Master Volume + Soft Safety Limiter
        float mid = 0.5f * (L + R);
        float side = 0.5f * (L - R) * c.width;
        L = fastTanh((mid + side) * c.volumeLin);
        R = fastTanh((mid - side) * c.volumeLin);
    }
};

} // namespace vz
