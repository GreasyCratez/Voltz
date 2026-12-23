// GreasyCratez Voltz: West Coast Style Modular Synthesizer
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 GreasyCratez
//
// Signal flow:
//   MIDI (Mono / Legato / 2 / 4 / 6 voices + Arpeggiator + Preset Voltages + Hold Drone)
//     -> Complex Oscillator (PolyBLEP Sine/Tri/Saw/Pulse/M + Morph + Sub + Analog Drift)
//        + ADAA 5-Stage Parallel Wavefolder (Timbre, Symmetry, Warp, Overdrive, Tone Tilt)
//     -> Modulation Oscillator (Key Track / Ratio / Free Hz / Lo LFO; Through-Zero Linear FM, Exp FM,
//        AM/Ring, Timbre FM, Cross-FM, Hard Sync)
//     -> 8x8 Illuminated Banana Pin Patch Matrix (8 color-coded rows x 8 destination cols + 4 live Q-Link
//        attenuverters) + 4 Precision Slewed Bipolar Patch Cables
//     -> 5-Step Sequential Voltage Source, Pulser, ASD Envelope Generator, Source of Uncertainty,
//        Inverter, Orbit Dual-Pendulum Gravity Modulator
//     -> Dual Physical Vactrol Low-Pass Gates (Both / Lowpass / Amp, dual-stage CdS optical hysteresis,
//        Strike Ping, Gate Cross, Stereo Pan, Drive)
//     -> Master Stereo FX: 3-Band EQ -> Physical Dispersive Spring Reverb Tank -> Tempo-Synced Stereo Delay
//        -> Width -> Volume -> Soft Limiter
//     -> Circuit-Bent BENT stage (REV GC-99): guaranteed 100% bit-identical when Bend = Off.
//
// Parameter 0 is Volume (harmless on load). Ends in GC_PLUGIN_ENTRY so MPC knobs follow preset picks.

#include "vz_engine.h"
#include "vz_bank.h"
#include "gc_preset_report.h"

#include <atomic>
#include <cstdio>
#include <memory>

using namespace vz;

static inline uint32_t hash32(uint32_t x) {
    x ^= x >> 16;
    x *= 0x7feb352du;
    x ^= x >> 15;
    x *= 0x846ca68bu;
    x ^= x >> 16;
    return x;
}

class Voltz : public mpc::Plugin {
    // Heap-allocated once in constructor (zero allocations in prepare/process!)
    std::unique_ptr<Voice[]> voices;
    std::unique_ptr<Fx> fx;
    GlobalMods gmod;
    Ctl ctl;
    Controls ctrl[16]{};

    std::atomic<bool> needClear{true};
    float sr = 44100.0f;
    float lastPitch = -1.0f;
    unsigned sequence = 0;
    int noteCounter = 0;

    // Mono/Legato stack & Arpeggiator held-note buffer
    int stack[16]{}, stackCh[16]{}, stackN = 0;
    int arpNotes[16]{}, arpCh[16]{}, arpN = 0;
    float arpVels[16]{};
    int arpIdx = 0, arpDir = 1, arpLastNote = -1;
    double arpBeatAccum = 0.0;
    bool droneActive = false;

    // Live Page 1 display meters (4 params: lpg1, lpg2, step, wave; throttled <= 12 Hz, quiet 2 s after load)
    static constexpr int kMeterFrames = 17;
    static constexpr int kWaveFrames = 25;
    int shownLive[kLive]{};
    float smoothLive[kLive]{};
    int liveClock = 0, liveQuiet = 0;

    // One-tap action keys (SPARK, CLEAR PINS, REPATCH, CLASSIC) + safe throttled host reports
    float sparkLast = 0.0f, clearLast = 0.0f, repatchLast = 0.0f, classicLast = 0.0f;
    int lastProgramSeen = -1;
    bool keysArmed = false;
    uint32_t actionSeed = 0x20859292u;
    bool pendingReport[Count]{};
    int reportNext = 0, reportLeft = 0;

    // Smoothed cable modulation outputs
    float cableMod[16]{};
    float lastTimeMod = 0.0f;
    float lastGravMod = 0.0f;

    static mpc::PluginInfo infoForHost() {
        mpc::PluginInfo i;
        i.name = "Voltz";
        i.vendor = "GreasyCratez";
        i.isInstrument = true;
        i.uniqueId = MPC_FOURCC('V', 'o', 'l', 'z');
        i.version = 1000; // 0.1.0
        i.numInputs = 0;
        i.numOutputs = 2;
        i.tailSamples = 441000;
        return i;
    }

    static int pick(float x, int n) {
        return std::min(n - 1, std::max(0, int(x + 0.5f)));
    }

    void initBank() {
        Patch seedPatch{};
        for (int j = 0; j < Count; ++j) {
            auto d = descriptor(j);
            if ((j >= kLiveStart && j < kLiveStart + kLive)
                || j == kspark || j == km_clear || j == km_repatch || j == km_classic) {
                d.automatable = false;
            }
            addParam(d);
            seedPatch[j] = d.def;
        }
        for (int idx = 0; idx < kNumPrograms; ++idx) {
            const auto& prog = factoryBank[idx];
            Patch p = seedPatch;
            for (int j = 0; j < prog.count; ++j)
                p[prog.values[j].id] = prog.values[j].value;
            addProgram(prog.name, std::vector<float>(p.begin(), p.end()));
        }
    }

    void queueSet(int idx, float val) {
        set(idx, val);
        if (!pendingReport[idx]) {
            pendingReport[idx] = true;
            ++reportLeft;
        }
    }

    void flushActionReports() {
        int sent = 0;
        for (int n = 0; n < Count && sent < 8 && reportLeft > 0; ++n) {
            int j = (reportNext + n) % Count;
            if (!pendingReport[j]) continue;
            pendingReport[j] = false;
            --reportLeft;
            ++sent;
            notifyHostParameterChanged(j);
            if (sent == 8 || reportLeft == 0) reportNext = (j + 1) % Count;
        }
    }

    // ---- Matrix quick actions (CLEAR, REPATCH, CLASSIC) ----
    void runClearPins() {
        for (int i = 0; i < 64; ++i) queueSet(kPinStart + i, 0.0f);
    }

    void runClassic208() {
        for (int i = 0; i < 64; ++i) queueSet(kPinStart + i, 0.0f);
        // Classic normalled banana pins:
        // SEQ->C.PITCH, ENV->TIMBRE, ENV->LPG 1, PULSER->LPG 2, UNCERT->SYMM
        queueSet(kPinStart + 0 * 8 + 0, 1.0f);
        queueSet(kPinStart + 1 * 8 + 1, 1.0f);
        queueSet(kPinStart + 1 * 8 + 5, 1.0f);
        queueSet(kPinStart + 2 * 8 + 6, 1.0f);
        queueSet(kPinStart + 3 * 8 + 2, 1.0f);
        queueSet(katt_se, 65.0f);
        queueSet(katt_pu, 55.0f);
        queueSet(katt_mt, 50.0f);
        queueSet(katt_io, 60.0f);
    }

    void runRepatch() {
        uint32_t s = hash32(actionSeed + 0x517cc1b7u);
        actionSeed = s;
        auto rf = [&]() { return randUnit(s); };
        auto ri = [&](int n) { return int(nextRng(s) % uint32_t(n)); };

        for (int i = 0; i < 64; ++i) queueSet(kPinStart + i, 0.0f);
        // Always ensure at least one playable gate & timbre connection
        queueSet(kPinStart + (rf() < 0.7f ? 1 : 2) * 8 + 5, 1.0f); // ENV or PULSER -> LPG 1
        queueSet(kPinStart + (rf() < 0.6f ? 1 : 7) * 8 + 1, 1.0f); // ENV or ORBIT -> TIMBRE
        if (rf() < 0.75f) queueSet(kPinStart + (rf() < 0.6f ? 2 : 6) * 8 + 6, 1.0f); // PULSER/INV -> LPG 2

        // Plug 3 to 6 musical West Coast banana cables
        int extra = 3 + ri(4);
        for (int k = 0; k < extra; ++k) {
            int r = ri(8);
            int c = ri(8);
            // Keep C.PITCH rare so patches stay playable unless SEQ or UNCERT
            if (c == 0 && r != 0 && r != 3 && rf() < 0.75f) c = 1 + ri(6);
            queueSet(kPinStart + r * 8 + c, 1.0f);
        }
        queueSet(katt_se, clampf(35.0f + rf() * 55.0f, -100.0f, 100.0f));
        queueSet(katt_pu, clampf((rf() < 0.25f ? -1.0f : 1.0f) * (30.0f + rf() * 55.0f), -100.0f, 100.0f));
        queueSet(katt_mt, clampf((rf() < 0.25f ? -1.0f : 1.0f) * (25.0f + rf() * 55.0f), -100.0f, 100.0f));
        queueSet(katt_io, clampf((rf() < 0.35f ? -1.0f : 1.0f) * (35.0f + rf() * 55.0f), -100.0f, 100.0f));
    }

    // ---- One-tap SPARK West Coast Patch Inventor (preserves Volume, FX & BENT) ----
    void runSpark(float amt) {
        uint32_t s = hash32(actionSeed + 0x9e3779b9u);
        actionSeed = s;
        auto rf = [&]() { return randUnit(s); };
        auto ri = [&](int n) { return int(nextRng(s) % uint32_t(n)); };
        auto blend = [&](int pid, float tgt) {
            float cur = get(pid);
            const auto& d = param(pid);
            queueSet(pid, clampf(cur + (tgt - cur) * amt, d.min, d.max));
        };

        // Pick a coherent West Coast archetype: Pluck/Bongo, 5-Step Seq, Glass FM Bell, or Orbit Pad
        int arch = ri(4);
        blend(ktimbre, 25.0f + rf() * 62.0f);
        blend(ksymm, (rf() * 2.0f - 1.0f) * 65.0f);
        if (rf() < amt) queueSet(kcwave, float(ri(kCWaves)));
        if (rf() < amt) queueSet(kfstages, float(ri(kFStages)));
        blend(kfwarp, rf() * 68.0f);
        blend(kcmorph, rf() * 48.0f);

        static constexpr float niceRatios[8] = {-12.0f, 0.0f, 7.0f, 12.0f, 19.0f, 24.0f, 14.6f, 16.7f};
        blend(kmpitch, niceRatios[ri(8)]);
        blend(kmindex, 12.0f + rf() * (arch == 2 ? 62.0f : 38.0f));
        if (rf() < amt) queueSet(kmmode, float(ri(kMModes)));
        if (rf() < amt) queueSet(kmwave, float(ri(kMWaves)));
        queueSet(kmrange, 1.0f); // Ratio stays musical

        blend(klpg1, 68.0f + rf() * 22.0f);
        blend(klpg2, 22.0f + rf() * 45.0f);
        blend(kvdecay, (arch == 0 ? 22.0f : (arch == 3 ? 65.0f : 36.0f)) + rf() * 32.0f);
        blend(kvring, 20.0f + rf() * 58.0f);
        blend(kvstrike, (arch == 3 ? 5.0f : 42.0f) + rf() * 40.0f);
        if (rf() < amt) queueSet(kvresp, float(ri(kVResps)));

        if (arch == 1) {
            queueSet(kg1env, 1.0f); // Pulser
            queueSet(kpmode, 3.0f); // Self-Cyc
            queueSet(kpsync, float(4 + ri(3)));
            queueSet(kslen, 3.0f);
            queueSet(ksscale, float(2 + ri(5)));
            queueSet(ksroute, 100.0f);
            for (int k = 0; k < 5; ++k) queueSet(ks1 + k, float(ri(16)));
        } else {
            queueSet(kg1env, 0.0f); // Env Gen
            queueSet(ksroute, 0.0f);
            if (arch == 3) {
                queueSet(kemode, 1.0f);
                blend(keatk, 240.0f + rf() * 520.0f);
                blend(kesus, 72.0f + rf() * 20.0f);
                blend(kedec, 900.0f + rf() * 1400.0f);
            } else {
                queueSet(kemode, 0.0f);
                blend(keatk, 1.0f + rf() * 6.0f);
                blend(kesus, 0.0f);
                blend(kedec, 180.0f + rf() * (arch == 2 ? 1200.0f : 360.0f));
            }
        }
        runRepatch();
    }

    int voiceLimit() const {
        static constexpr int lims[5] = {1, 1, 2, 4, 6};
        return lims[std::min(4, std::max(0, ctl.voices))];
    }

    float computePresetOffset() {
        ++noteCounter;
        if (ctl.presetv == 1) return 7.0f;
        if (ctl.presetv == 2) return 12.0f;
        if (ctl.presetv == 3) return -12.0f;
        if (ctl.presetv == 4) {
            static constexpr float q[4] = {0.0f, 5.0f, 10.0f, 12.0f};
            return q[noteCounter & 3];
        }
        if (ctl.presetv == 5) {
            static constexpr float sp[5] = {0.0f, 7.0f, 12.0f, 19.0f, 24.0f};
            return sp[noteCounter % 5];
        }
        return 0.0f;
    }

    void triggerVoiceNote(int note, float vel, int ch, bool isLegatoRetrig = false) {
        int lim = voiceLimit();
        float pOff = computePresetOffset();
        if (lim == 1) {
            Voice& v = voices[0];
            bool leg = (ctl.voices == 1 && v.active && v.held && isLegatoRetrig);
            if (leg) {
                v.note = note;
                v.targetPitch = float(note);
                v.vel = vel;
                v.presetOffset = pOff;
            } else {
                v.start(note, vel, ch, ++sequence, lastPitch, pOff, ctl);
            }
            lastPitch = float(note);
            return;
        }
        // Polyphonic allocation: reuse same note, else free voice, else oldest released, else oldest
        int slot = -1;
        for (int i = 0; i < lim; ++i)
            if (voices[i].active && voices[i].note == note && voices[i].channel == ch) { slot = i; break; }
        if (slot < 0) {
            for (int i = 0; i < lim; ++i) if (!voices[i].active) { slot = i; break; }
        }
        if (slot < 0) {
            unsigned bestAge = 0xffffffffu;
            for (int i = 0; i < lim; ++i) {
                if (!voices[i].held && voices[i].age < bestAge) { bestAge = voices[i].age; slot = i; }
            }
        }
        if (slot < 0) {
            unsigned bestAge = 0xffffffffu;
            for (int i = 0; i < lim; ++i) {
                if (voices[i].age < bestAge) { bestAge = voices[i].age; slot = i; }
            }
        }
        voices[slot].start(note, vel, ch, ++sequence, lastPitch, pOff, ctl);
        lastPitch = float(note);
    }

    void releaseVoiceNote(int note, int ch) {
        if (ctl.drone == 1) return; // Latch holds notes until next press or drone off
        int lim = voiceLimit();
        for (int i = 0; i < lim; ++i) {
            if (voices[i].active && voices[i].note == note && voices[i].channel == ch) {
                if (ctrl[ch].sustain) voices[i].sustained = true;
                else voices[i].release(ctl.emode);
            }
        }
    }

    void handleMidi(const mpc::MidiEvent& e) {
        int ch = e.channel() & 15;
        if (e.isNoteOn()) {
            int n = e.note();
            float vel = float(e.velocity()) / 127.0f;
            gmod.onKeyNote(ctl);

            // Latch mode: new chord clears old latched notes when no keys currently held
            if (ctl.drone == 1 && stackN == 0) {
                for (int i = 0; i < MAX_VOICES; ++i) voices[i].release(ctl.emode);
            }

            if (ctl.arp > 0) {
                // Add to Arp held buffer
                bool found = false;
                for (int i = 0; i < arpN; ++i)
                    if (arpNotes[i] == n) { arpVels[i] = vel; arpCh[i] = ch; found = true; break; }
                if (!found && arpN < 16) {
                    arpNotes[arpN] = n; arpVels[arpN] = vel; arpCh[arpN] = ch; ++arpN;
                    // Keep sorted for clean Up/Down/Up-Down
                    for (int a = 0; a < arpN - 1; ++a)
                        for (int b = a + 1; b < arpN; ++b)
                            if (arpNotes[b] < arpNotes[a]) {
                                std::swap(arpNotes[a], arpNotes[b]);
                                std::swap(arpVels[a], arpVels[b]);
                                std::swap(arpCh[a], arpCh[b]);
                            }
                }
                if (arpN == 1) {
                    arpIdx = 0; arpDir = 1; arpBeatAccum = 99.0; // trigger immediately
                }
                return;
            }

            if (voiceLimit() == 1) {
                bool hadHeld = (stackN > 0);
                if (stackN < 16) { stack[stackN] = n; stackCh[stackN] = ch; ++stackN; }
                triggerVoiceNote(n, vel, ch, hadHeld);
            } else {
                if (stackN < 16) { stack[stackN] = n; stackCh[stackN] = ch; ++stackN; }
                triggerVoiceNote(n, vel, ch, false);
            }
        } else if (e.isNoteOff()) {
            int n = e.note();
            if (ctl.arp > 0) {
                for (int i = 0; i < arpN; ++i) {
                    if (arpNotes[i] == n) {
                        for (int j = i; j < arpN - 1; ++j) {
                            arpNotes[j] = arpNotes[j + 1];
                            arpVels[j] = arpVels[j + 1];
                            arpCh[j] = arpCh[j + 1];
                        }
                        --arpN;
                        break;
                    }
                }
                if (arpN == 0 && arpLastNote >= 0) {
                    releaseVoiceNote(arpLastNote, ch);
                    arpLastNote = -1;
                }
                return;
            }
            for (int i = stackN - 1; i >= 0; --i) {
                if (stack[i] == n) {
                    for (int j = i; j < stackN - 1; ++j) { stack[j] = stack[j + 1]; stackCh[j] = stackCh[j + 1]; }
                    --stackN;
                    break;
                }
            }
            if (voiceLimit() == 1) {
                if (stackN > 0) {
                    triggerVoiceNote(stack[stackN - 1], voices[0].vel, stackCh[stackN - 1], true);
                } else {
                    releaseVoiceNote(n, ch);
                }
            } else {
                releaseVoiceNote(n, ch);
            }
        } else if (e.isPitchBend()) {
            ctrl[ch].bend = clampf(float(e.pitchBend()) / 8192.0f, -1.0f, 1.0f);
        } else if (e.isController()) {
            int cc = e.controller();
            float v = float(e.controllerValue()) / 127.0f;
            if (cc == 1) ctrl[ch].wheel = v;
            else if (cc == 64) {
                bool on = (e.controllerValue() >= 64);
                if (ctrl[ch].sustain && !on) {
                    for (int i = 0; i < MAX_VOICES; ++i)
                        if (voices[i].active && voices[i].sustained && voices[i].channel == ch)
                            voices[i].release(ctl.emode);
                }
                ctrl[ch].sustain = on;
            } else if (cc == 120 || cc == 123) {
                stackN = arpN = 0; arpLastNote = -1;
                for (int i = 0; i < MAX_VOICES; ++i) voices[i].release(ctl.emode);
            }
        } else if (e.isAftertouch()) {
            // Channel Aftertouch / Touchplate Pressure
            ctrl[ch].pressure = clampf(float(e.data[1]) / 127.0f, 0.0f, 1.0f);
        } else if (e.status() == 0xA0) {
            // Poly Aftertouch -> channel pressure
            ctrl[ch].pressure = clampf(float(e.data[2]) / 127.0f, 0.0f, 1.0f);
        } else if (e.isAllNotesOff()) {
            stackN = arpN = 0; arpLastNote = -1;
            for (int i = 0; i < MAX_VOICES; ++i) voices[i].release(ctl.emode);
        }
    }

    void derive(const Patch& p, const mpc::ProcessContext& ctx) {
        Ctl& c = ctl;
        c.sr = sr;
        c.invSr = 1.0f / sr;
        float bpm = float(ctx.transport.bpm);
        if (!ctx.transport.tempoValid || !(bpm >= 20.0f && bpm <= 400.0f)) bpm = 120.0f;
        c.bpm = bpm;
        c.ppq = ctx.transport.ppqPos;
        c.playing = ctx.transport.playing;

        // Page 1: VOLTZ
        c.volumeLin = dbToLin(clampf(p[kvolume], -40.0f, 6.0f));
        c.timbre = clampf(p[ktimbre] * 0.01f, 0.0f, 1.0f);
        c.symm = clampf(p[ksymm] * 0.01f, -1.0f, 1.0f);
        c.cwave = pick(p[kcwave], kCWaves);
        c.coct = int(std::round(clampf(p[kcoct], -2.0f, 2.0f)));
        c.mpitch = clampf(p[kmpitch], -36.0f, 36.0f);
        c.mindex = clampf(p[kmindex] * 0.01f, 0.0f, 1.0f);
        c.mmode = pick(p[kmmode], kMModes);
        c.mwave = pick(p[kmwave], kMWaves);
        c.lpg1 = clampf(p[klpg1] * 0.01f, 0.0f, 1.0f);
        c.lpg2 = clampf(p[klpg2] * 0.01f, 0.0f, 1.0f);
        c.vdecay = clampf(p[kvdecay] * 0.01f, 0.0f, 1.0f);

        // Page 2: OSC
        c.cmorph = clampf(p[kcmorph] * 0.01f, 0.0f, 1.0f);
        c.cfine = clampf(p[kcfine], -100.0f, 100.0f);
        c.csub = clampf(p[kcsub] * 0.01f, 0.0f, 1.0f);
        c.cdrift = clampf(p[kcdrift] * 0.01f, 0.0f, 1.0f);
        c.fstages = pick(p[kfstages], kFStages);
        c.fwarp = clampf(p[kfwarp] * 0.01f, 0.0f, 1.0f);
        c.fover = clampf(p[kfover] * 0.01f, 0.0f, 1.0f);
        c.fbright = clampf(p[kfbright] * 0.01f, -1.0f, 1.0f);
        c.mrange = pick(p[kmrange], kMRanges);
        c.mfine = clampf(p[kmfine], -100.0f, 100.0f);
        c.msync = pick(p[kmsync], kMSyncs);
        c.mfb = clampf(p[kmfb] * 0.01f, 0.0f, 1.0f);
        c.xfm = clampf(p[kxfm] * 0.01f, 0.0f, 1.0f);
        c.amdepth = clampf(p[kamdepth] * 0.01f, 0.0f, 1.0f);
        c.tfm = clampf(p[ktfm] * 0.01f, 0.0f, 1.0f);
        c.veltimb = clampf(p[kveltimb] * 0.01f, -1.0f, 1.0f);

        // Page 3: LPG
        c.g1mode = pick(p[kg1mode], kLpgModes);
        c.g1src = pick(p[kg1src], kG1Srcs);
        c.g1env = pick(p[kg1env], kLpgEnvs);
        c.g1pan = clampf(p[kg1pan] * 0.01f, -1.0f, 1.0f);
        c.g2mode = pick(p[kg2mode], kLpgModes);
        c.g2src = pick(p[kg2src], kG2Srcs);
        c.g2env = pick(p[kg2env], kLpgEnvs);
        c.g2pan = clampf(p[kg2pan] * 0.01f, -1.0f, 1.0f);
        c.vring = clampf(p[kvring] * 0.01f, 0.0f, 1.0f);
        c.vresp = pick(p[kvresp], kVResps);
        c.vstrike = clampf(p[kvstrike] * 0.01f, 0.0f, 1.0f);
        c.vvel = clampf(p[kvvel] * 0.01f, 0.0f, 1.0f);
        c.g1cut = clampf(p[kg1cut] * 0.01f, 0.0f, 1.0f);
        c.g2cut = clampf(p[kg2cut] * 0.01f, 0.0f, 1.0f);
        c.xfeed = clampf(p[kxfeed] * 0.01f, 0.0f, 1.0f);
        c.outdrv = clampf(p[koutdrv] * 0.01f, 0.0f, 1.0f);

        // Page 4: PATCH (8x8 pins + 4 row-pair bipolar attenuverters)
        float aSE = clampf(p[katt_se] * 0.01f, -1.0f, 1.0f);
        float aPU = clampf(p[katt_pu] * 0.01f, -1.0f, 1.0f);
        float aMT = clampf(p[katt_mt] * 0.01f, -1.0f, 1.0f);
        float aIO = clampf(p[katt_io] * 0.01f, -1.0f, 1.0f);
        c.attRow[0] = aSE; c.attRow[1] = aSE;
        c.attRow[2] = aPU; c.attRow[3] = aPU;
        c.attRow[4] = aMT; c.attRow[5] = aMT;
        c.attRow[6] = aIO; c.attRow[7] = aIO;

        for (int col = 0; col < 8; ++col) c.pinMaskCol[col] = 0;
        for (int r = 0; r < 8; ++r) {
            uint8_t rm = 0;
            for (int col = 0; col < 8; ++col) {
                if (p[kPinStart + r * 8 + col] >= 0.5f) {
                    c.pinMaskCol[col] |= uint8_t(1u << r);
                    rm |= uint8_t(1u << col);
                }
            }
            c.pinMaskRow[r] = rm;
        }

        // Page 5: CABLES
        static constexpr int kCS[4] = {kc1src, kc2src, kc3src, kc4src};
        static constexpr int kCD[4] = {kc1dst, kc2dst, kc3dst, kc4dst};
        static constexpr int kCA[4] = {kc1amt, kc2amt, kc3amt, kc4amt};
        static constexpr int kCL[4] = {kc1slew, kc2slew, kc3slew, kc4slew};
        for (int i = 0; i < 4; ++i) {
            c.csrc[i] = pick(p[kCS[i]], kCSrcs);
            c.cdst[i] = pick(p[kCD[i]], kCDsts);
            c.camt[i] = clampf(p[kCA[i]] * 0.01f, -1.0f, 1.0f);
            c.cslew[i] = clampf(p[kCL[i]] * 0.01f, 0.0f, 1.0f);
        }

        // Page 6: SEQ & TOUCH
        c.steps[0] = clampf(p[ks1], 0.0f, 24.0f);
        c.steps[1] = clampf(p[ks2], 0.0f, 24.0f);
        c.steps[2] = clampf(p[ks3], 0.0f, 24.0f);
        c.steps[3] = clampf(p[ks4], 0.0f, 24.0f);
        c.steps[4] = clampf(p[ks5], 0.0f, 24.0f);
        c.slen = pick(p[kslen], kSLens);
        c.sscale = pick(p[ksscale], kSScales);
        c.sdir = pick(p[ksdir], kSDirs);
        c.strig = pick(p[kstrig], kSTrigs);
        c.sdiv = pick(p[ksdiv], kSDivs);
        c.sslew = clampf(p[ksslew] * 0.01f, 0.0f, 1.0f);
        c.sroute = clampf(p[ksroute] * 0.01f, 0.0f, 1.0f);
        c.arp = pick(p[karp], kArps);
        c.arprate = pick(p[karprate], kArpRates);
        c.presetv = pick(p[kpresetv], kPresetVs);
        c.invsrc = pick(p[kinvsrc], kInvSrcs);

        // Page 7: MOD
        c.pmode = pick(p[kpmode], kPModes);
        c.pperiod = clampf(p[kpperiod], 0.15f, 25.0f);
        c.psync = pick(p[kpsync], kPSyncs);
        c.pshape = clampf(p[kpshape] * 0.01f, 0.0f, 1.0f);
        c.emode = pick(p[kemode], kEModes);
        c.eatk = clampf(p[keatk], 1.0f, 5000.0f);
        c.esus = clampf(p[kesus] * 0.01f, 0.0f, 1.0f);
        c.edec = clampf(p[kedec], 8.0f, 8000.0f);
        c.urate = clampf(p[kurate], 0.05f, 20.0f);
        c.umode = pick(p[kumode], kUModes);
        c.uslew = clampf(p[kuslew] * 0.01f, 0.0f, 1.0f);
        c.utrig = pick(p[kutrig], kUTrigs);
        c.ograv = clampf(p[kograv] * 0.01f, 0.0f, 1.0f);
        c.omass = clampf(p[komass] * 0.01f, 0.0f, 1.0f);
        c.odamp = clampf(p[kodamp] * 0.01f, 0.0f, 1.0f);
        c.otrig = pick(p[kotrig], kOTrigs);

        // Page 8: FX & PLAY
        c.smix = clampf(p[ksmix] * 0.01f, 0.0f, 1.0f);
        c.sdecay = clampf(p[ksdecay] * 0.01f, 0.0f, 1.0f);
        c.sboing = clampf(p[ksboing] * 0.01f, 0.0f, 1.0f);
        c.stone = clampf(p[kstone] * 0.01f, 0.0f, 1.0f);
        c.dmix = clampf(p[kdmix] * 0.01f, 0.0f, 1.0f);
        c.dtime = pick(p[kdtime], kDTimes);
        c.dfb = clampf(p[kdfb] * 0.01f, 0.0f, 0.92f);
        c.dtone = clampf(p[kdtone] * 0.01f, 0.0f, 1.0f);
        c.eqlow = clampf(p[keqlow], -12.0f, 12.0f);
        c.eqmid = clampf(p[keqmid], -12.0f, 12.0f);
        c.eqhigh = clampf(p[keqhigh], -12.0f, 12.0f);
        c.width = clampf(p[kwidth] * 0.01f, 0.0f, 2.0f);
        c.voices = pick(p[kvoices], kVoices);
        c.glide = clampf(p[kglide], 0.0f, 2000.0f);
        c.bend = int(std::round(clampf(p[kbend], 1.0f, 24.0f)));
        c.drone = pick(p[kdrone], kDrones);

        // Page 9: BENT (strictly gated on bendOn)
        c.bendOn = (p[kb_bend] >= 0.5f);
        if (c.bendOn) {
            c.bOpto = clampf(p[kb_opto] * 0.01f, 0.0f, 1.0f);
            c.bSag = clampf(p[kb_sag] * 0.01f, 0.0f, 1.0f);
            c.bFold = clampf(p[kb_fold] * 0.01f, 0.0f, 1.0f);
            c.bXtalk = clampf(p[kb_xtalk] * 0.01f, 0.0f, 1.0f);
            c.bSpring = clampf(p[kb_spring] * 0.01f, 0.0f, 1.0f);
            c.bDrift = clampf(p[kb_drift] * 0.01f, 0.0f, 1.0f);
            c.bChip = pick(p[kb_chip], kOptos);
        } else {
            c.bOpto = c.bSag = c.bFold = c.bXtalk = c.bSpring = c.bDrift = 0.0f;
            c.bChip = 0;
        }
    }

public:
    Voltz() : mpc::Plugin(infoForHost()),
              voices(std::make_unique<Voice[]>(MAX_VOICES)),
              fx(std::make_unique<Fx>()) {
        for (int i = 0; i < MAX_VOICES; ++i)
            voices[i].reset(0x20825900u + uint32_t(i * 7919));
        fx->reset();
        gmod.reset();
        initBank();
        std::fill(shownLive, shownLive + kLive, -1);
        std::fill(smoothLive, smoothLive + kLive, 0.0f);
    }

    bool formatValue(int index, float value, std::string& out) override {
        if ((index >= kLiveStart && index < kLiveStart + kLive)
            || index == kspark || index == km_clear || index == km_repatch || index == km_classic) {
            out.clear();
            return true;
        }
        if (index == kmpitch) {
            char buf[32];
            int rng = pick(get(kmrange), kMRanges);
            if (rng == 0) {
                std::snprintf(buf, sizeof(buf), "%+.1f st", value);
            } else if (rng == 1) {
                float r = std::pow(2.0f, value / 12.0f);
                std::snprintf(buf, sizeof(buf), "%.2f x", r);
            } else if (rng == 2) {
                float hz = 16.0f * std::pow(2.0f, ((value + 36.0f) / 72.0f) * 8.0f);
                if (hz >= 1000.0f) std::snprintf(buf, sizeof(buf), "%.2f kHz", hz * 0.001f);
                else std::snprintf(buf, sizeof(buf), "%.1f Hz", hz);
            } else {
                float hz = 0.05f * std::pow(2.0f, ((value + 36.0f) / 72.0f) * 9.0f);
                std::snprintf(buf, sizeof(buf), "%.2f Hz", hz);
            }
            out = buf;
            return true;
        }
        return false;
    }

    void prepare(double, int) override { reset(); }
    void reset() override { needClear.store(true, std::memory_order_release); }

    void process(mpc::ProcessContext& ctx) override {
        if (ctx.numOutputs < 1 || ctx.numFrames <= 0) return;

        Patch p{};
        for (int j = 0; j < Count; ++j) {
            float x = get(j);
            p[j] = std::isfinite(x) ? x : param(j).def;
        }

        float rate = (ctx.sampleRate >= 16000.0 && ctx.sampleRate <= 192000.0) ? float(ctx.sampleRate) : 44100.0f;
        if (needClear.exchange(false, std::memory_order_acq_rel) || sr != rate) {
            sr = rate;
            for (int i = 0; i < MAX_VOICES; ++i)
                voices[i].reset(0x20825900u + uint32_t(i * 7919));
            fx->reset();
            gmod.reset();
            stackN = arpN = 0; arpLastNote = -1; arpBeatAccum = 0.0;
            sequence = 0; noteCounter = 0; lastPitch = -1.0f;
            droneActive = false;
            for (int i = 0; i < 16; ++i) ctrl[i] = Controls{};
            std::fill(shownLive, shownLive + kLive, -1);
            std::fill(smoothLive, smoothLive + kLive, 0.0f);
            std::fill(cableMod, cableMod + 16, 0.0f);
            lastTimeMod = lastGravMod = 0.0f;
            liveClock = 0;
            liveQuiet = int(sr * 2.0f);
            sparkLast = p[kspark];
            clearLast = p[km_clear];
            repatchLast = p[km_repatch];
            classicLast = p[km_classic];
            lastProgramSeen = currentProgram();
            keysArmed = true;
            std::fill(pendingReport, pendingReport + Count, false);
            reportLeft = 0;
            reportNext = 0;
        }

        // Re-sync edge-detecting action keys cleanly on program pick (never misfire on preset load!)
        int curProg = currentProgram();
        if (!keysArmed || curProg != lastProgramSeen) {
            lastProgramSeen = curProg;
            sparkLast = p[kspark]; clearLast = p[km_clear];
            repatchLast = p[km_repatch]; classicLast = p[km_classic];
            keysArmed = true;
        }
        bool acted = false;
        if (std::fabs(p[kspark] - sparkLast) > 0.25f) {
            sparkLast = p[kspark];
            actionSeed ^= hash32(uint32_t(sequence) * 2654435761u + uint32_t(ctx.numFrames) + uint32_t(p[ktimbre] * 977.0f));
            runSpark(clampf(p[ksparkamt] * 0.01f, 0.1f, 1.0f));
            acted = true;
        }
        if (std::fabs(p[km_clear] - clearLast) > 0.25f) {
            clearLast = p[km_clear];
            runClearPins();
            acted = true;
        }
        if (std::fabs(p[km_repatch] - repatchLast) > 0.25f) {
            repatchLast = p[km_repatch];
            actionSeed ^= hash32(uint32_t(sequence + 17) * 2246822519u + uint32_t(ctx.numFrames));
            runRepatch();
            acted = true;
        }
        if (std::fabs(p[km_classic] - classicLast) > 0.25f) {
            classicLast = p[km_classic];
            runClassic208();
            acted = true;
        }
        if (acted) {
            for (int j = 0; j < Count; ++j) p[j] = get(j);
        }
        if (reportLeft > 0) flushActionReports();

        derive(p, ctx);
        fx->updateEq(ctl);

        // Self-Play Drone mode: keep voice 0 alive automatically when Hold Drone == Self-Play
        if (ctl.drone == 2) {
            if (!droneActive) {
                droneActive = true;
                voices[0].start(48, 0.85f, 0, ++sequence, -1.0f, 0.0f, ctl);
            }
        } else if (droneActive) {
            droneActive = false;
            if (stackN == 0) voices[0].release(ctl.emode);
        }

        int nFrames = ctx.numFrames;
        float* outL = ctx.outputs[0];
        float* outR = (ctx.numOutputs > 1) ? ctx.outputs[1] : nullptr;

        int evIdx = 0;
        int nEv = ctx.numMidiEvents;
        int lim = voiceLimit();
        float polyNorm = (lim <= 1) ? 0.88f : (lim == 2 ? 0.74f : (lim == 4 ? 0.62f : 0.52f));

        float maxLpg1 = 0.0f, maxLpg2 = 0.0f, maxFold = 0.0f;

        for (int i = 0; i < nFrames; ++i) {
            while (evIdx < nEv && ctx.midi[evIdx].sampleOffset <= i) {
                handleMidi(ctx.midi[evIdx++]);
            }

            // Touchplate Arpeggiator clock
            if (ctl.arp > 0 && arpN > 0) {
                double stepBeats = double(arpDivToBeats(ctl.arprate));
                arpBeatAccum += (double(ctl.bpm) / 60.0) * double(ctl.invSr);
                if (arpBeatAccum >= stepBeats) {
                    arpBeatAccum = 0.0;
                    if (arpLastNote >= 0) releaseVoiceNote(arpLastNote, arpCh[0]);
                    int pickIdx = 0;
                    if (ctl.arp == 1) { // Up
                        pickIdx = arpIdx % arpN;
                        arpIdx = (arpIdx + 1) % arpN;
                    } else if (ctl.arp == 2) { // Down
                        pickIdx = (arpN - 1 - (arpIdx % arpN));
                        arpIdx = (arpIdx + 1) % arpN;
                    } else if (ctl.arp == 3) { // Up-Down
                        if (arpN == 1) pickIdx = 0;
                        else {
                            pickIdx = std::min(arpN - 1, std::max(0, arpIdx));
                            arpIdx += arpDir;
                            if (arpIdx >= arpN - 1) { arpIdx = arpN - 1; arpDir = -1; }
                            else if (arpIdx <= 0) { arpIdx = 0; arpDir = 1; }
                        }
                    } else { // Random
                        pickIdx = int(nextRng(gmod.rng) % uint32_t(arpN));
                    }
                    arpLastNote = arpNotes[pickIdx];
                    triggerVoiceNote(arpNotes[pickIdx], arpVels[pickIdx], arpCh[pickIdx], false);
                    gmod.onKeyNote(ctl);
                }
            }

            bool anyHeld = (stackN > 0 || arpN > 0 || ctl.drone > 0);
            bool anyEnvEnd = false;
            for (int v = 0; v < lim; ++v) {
                if (voices[v].active && voices[v].env.st == WestEnv::Idle) { /* checked below */ }
            }

            GlobalMods::TickOut gm = gmod.tick(ctl, anyHeld, lastTimeMod, lastGravMod, false);

            // Evaluate 4 Precision Slewed Cables (CABLE 1..4)
            std::fill(cableMod, cableMod + 16, 0.0f);
            float leadEnv = voices[0].active ? voices[0].env.val : 0.0f;
            float leadLpg = voices[0].active ? voices[0].lpg1Bright : 0.0f;
            float leadMod = voices[0].active ? voices[0].prevM : 0.0f;
            float leadVel = voices[0].active ? voices[0].vel : 0.0f;
            float leadInv = 1.0f - clampf(leadEnv, 0.0f, 1.0f);

            for (int k = 0; k < 4; ++k) {
                int sIdx = ctl.csrc[k];
                int dIdx = ctl.cdst[k];
                if (sIdx == 0 || dIdx == 0 || std::fabs(ctl.camt[k]) < 0.001f) continue;
                float raw = 0.0f;
                switch (sIdx) {
                    case 1: raw = gm.seqNorm; break;
                    case 2: raw = leadEnv; break;
                    case 3: raw = gm.pulser; break;
                    case 4: raw = gm.uncertStp; break;
                    case 5: raw = gm.uncertFlc; break;
                    case 6: raw = leadMod; break;
                    case 7: raw = leadVel; break;
                    case 8: raw = ctrl[0].pressure; break;
                    case 9: raw = ctrl[0].wheel; break;
                    case 10: raw = leadInv; break;
                    case 11: raw = gm.orbitX; break;
                    case 12: raw = gm.orbitY; break;
                    case 13: raw = leadLpg; break;
                    default: break;
                }
                float slMs = 0.5f + ctl.cslew[k] * ctl.cslew[k] * 480.0f;
                float slA = 1.0f - std::exp(-1.0f / std::max(1.0f, slMs * 0.001f * sr));
                gmod.cableState[k] += (raw - gmod.cableState[k]) * slA;
                cableMod[dIdx] = clampf(cableMod[dIdx] + gmod.cableState[k] * ctl.camt[k], -1.5f, 1.5f);
            }

            // Matrix Col 7 (TIME) modulation fed back smoothly to Pulser & Env Decay
            float timeCol = 0.0f;
            uint8_t tMask = ctl.pinMaskCol[7];
            if (tMask) {
                float rVals[8] = {gm.seqNorm, leadEnv, gm.pulser, gm.uncertStp, leadMod,
                                  leadVel + ctrl[0].pressure, leadInv, gm.orbitX};
                for (int r = 0; r < 8; ++r)
                    if (tMask & (1u << r)) timeCol += rVals[r] * ctl.attRow[r];
            }
            lastTimeMod = clampf(timeCol + cableMod[11], -1.5f, 1.5f);
            lastGravMod = clampf(cableMod[15], -1.5f, 1.5f);

            float sumL = 0.0f, sumR = 0.0f;
            for (int v = 0; v < lim; ++v) {
                if (voices[v].active) {
                    float vL = 0.0f, vR = 0.0f;
                    bool eEnd = false;
                    voices[v].process(ctl, ctrl[voices[v].channel], gm, cableMod, vL, vR, eEnd);
                    if (eEnd) anyEnvEnd = true;
                    sumL += vL;
                    sumR += vR;
                    if (voices[v].lpg1Bright > maxLpg1) maxLpg1 = voices[v].lpg1Bright;
                    if (voices[v].lpg2Bright > maxLpg2) maxLpg2 = voices[v].lpg2Bright;
                    if (voices[v].lastFoldEnergy > maxFold) maxFold = voices[v].lastFoldEnergy;
                }
            }
            if (anyEnvEnd && ctl.strig == 3) gmod.advanceSeq(ctl);

            sumL *= polyNorm;
            sumR *= polyNorm;
            fx->process(sumL, sumR, ctl, cableMod[14]);

            if (!std::isfinite(sumL)) sumL = 0.0f;
            if (!std::isfinite(sumR)) sumR = 0.0f;
            outL[i] = clampf(sumL, -0.995f, 0.995f);
            if (outR) outR[i] = clampf(sumR, -0.995f, 0.995f);
        }
        while (evIdx < nEv) handleMidi(ctx.midi[evIdx++]);

        // Update 4 live Page 1 scope meters (strictly throttled <= 12 Hz, silent 2 s after load)
        if (liveQuiet > 0) {
            liveQuiet -= nFrames;
        } else {
            float targets[kLive] = {
                clampf(maxLpg1, 0.0f, 1.0f),
                clampf(maxLpg2, 0.0f, 1.0f),
                (ctl.slen == 0) ? 0.0f : clampf(float(gmod.seqIdx + 1) / 5.0f, 0.0f, 1.0f),
                clampf(maxFold > 0.01f ? maxFold : ctl.timbre, 0.0f, 1.0f),
            };
            for (int k = 0; k < kLive; ++k) {
                if (k == 2) smoothLive[k] = targets[k]; // step LED is discrete
                else {
                    smoothLive[k] += (targets[k] - smoothLive[k]) * (targets[k] > smoothLive[k] ? 0.55f : 0.25f);
                    if (smoothLive[k] < 0.01f) smoothLive[k] = 0.0f;
                }
            }
            liveClock += nFrames;
            int step = std::max(1, int(sr / 12.0f));
            if (liveClock >= step) {
                liveClock = 0;
                for (int k = 0; k < kLive; ++k) {
                    int nF = (k == 2) ? 6 : (k == 3 ? kWaveFrames : kMeterFrames);
                    int frame = std::min(nF - 1, std::max(0, int(std::round(smoothLive[k] * float(nF - 1)))));
                    if (frame != shownLive[k]) {
                        shownLive[k] = frame;
                        set(kLiveStart + k, float(frame) / float(nF - 1));
                        notifyHostParameterChanged(kLiveStart + k);
                    }
                }
            }
        }
    }
};

GC_PLUGIN_ENTRY(Voltz)
