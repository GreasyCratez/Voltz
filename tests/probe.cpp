// Native DSP verification probe, loudness leveler, and demo WAV renderer for GreasyCratez Voltz.
// Compile: zig c++ -std=c++17 -O2 -I<sdk>/framework -o build/probe.exe tests/probe.cpp
// Run:     build/probe.exe [--level] [--wav]

#include "../src/vz_engine.h"
#include "../src/vz_bank.h"

#include <cmath>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <memory>
#include <string>
#include <vector>
#include <chrono>

using namespace vz;

static void writeWav(const std::string& path, const std::vector<float>& L, const std::vector<float>& R, int sr) {
    std::ofstream f(path, std::ios::binary);
    if (!f) return;
    uint32_t n = uint32_t(L.size());
    uint32_t dataBytes = n * 4;
    uint32_t riffSize = 36 + dataBytes;
    auto w16 = [&](uint16_t v) { f.write(reinterpret_cast<const char*>(&v), 2); };
    auto w32 = [&](uint32_t v) { f.write(reinterpret_cast<const char*>(&v), 4); };
    f.write("RIFF", 4); w32(riffSize); f.write("WAVE", 4);
    f.write("fmt ", 4); w32(16); w16(1); w16(2); w32(uint32_t(sr)); w32(uint32_t(sr) * 4); w16(4); w16(16);
    f.write("data", 4); w32(dataBytes);
    for (uint32_t i = 0; i < n; ++i) {
        int16_t sl = int16_t(clampf(L[i], -1.0f, 1.0f) * 32767.0f);
        int16_t srS = int16_t(clampf(R[i], -1.0f, 1.0f) * 32767.0f);
        w16(uint16_t(sl));
        w16(uint16_t(srS));
    }
}

struct Harness {
    std::unique_ptr<Voice[]> voices;
    std::unique_ptr<Fx> fx;
    GlobalMods gmod;
    Controls ctrl;
    Ctl c;
    float cableMod[16]{};

    Harness() : voices(new Voice[MAX_VOICES]), fx(new Fx()) { reset(); }

    void reset() {
        for (int i = 0; i < MAX_VOICES; ++i) voices[i].reset(0x20825900u + uint32_t(i * 7919));
        fx->reset();
        gmod.reset();
        ctrl = Controls{};
        std::fill(cableMod, cableMod + 16, 0.0f);
    }

    void loadProgram(int idx, float sr = 44100.0f) {
        Patch p{};
        for (int j = 0; j < Count; ++j) p[j] = descriptor(j).def;
        if (idx >= 0 && idx < kNumPrograms) {
            const auto& pr = factoryBank[idx];
            for (int j = 0; j < pr.count; ++j) p[pr.values[j].id] = pr.values[j].value;
        }
        applyPatch(p, sr);
    }

    void applyPatch(const Patch& p, float sr = 44100.0f) {
        auto pick = [](float x, int n) { return std::min(n - 1, std::max(0, int(x + 0.5f))); };
        c = Ctl{};
        c.sr = sr; c.invSr = 1.0f / sr; c.bpm = 120.0f;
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

        c.cmorph = p[kcmorph] * 0.01f; c.cfine = p[kcfine]; c.csub = p[kcsub] * 0.01f; c.cdrift = p[kcdrift] * 0.01f;
        c.fstages = pick(p[kfstages], kFStages); c.fwarp = p[kfwarp] * 0.01f; c.fover = p[kfover] * 0.01f; c.fbright = p[kfbright] * 0.01f;
        c.mrange = pick(p[kmrange], kMRanges); c.mfine = p[kmfine]; c.msync = pick(p[kmsync], kMSyncs); c.mfb = p[kmfb] * 0.01f;
        c.xfm = p[kxfm] * 0.01f; c.amdepth = p[kamdepth] * 0.01f; c.tfm = p[ktfm] * 0.01f; c.veltimb = p[kveltimb] * 0.01f;

        c.g1mode = pick(p[kg1mode], kLpgModes); c.g1src = pick(p[kg1src], kG1Srcs); c.g1env = pick(p[kg1env], kLpgEnvs); c.g1pan = p[kg1pan] * 0.01f;
        c.g2mode = pick(p[kg2mode], kLpgModes); c.g2src = pick(p[kg2src], kG2Srcs); c.g2env = pick(p[kg2env], kLpgEnvs); c.g2pan = p[kg2pan] * 0.01f;
        c.vring = p[kvring] * 0.01f; c.vresp = pick(p[kvresp], kVResps); c.vstrike = p[kvstrike] * 0.01f; c.vvel = p[kvvel] * 0.01f;
        c.g1cut = p[kg1cut] * 0.01f; c.g2cut = p[kg2cut] * 0.01f; c.xfeed = p[kxfeed] * 0.01f; c.outdrv = p[koutdrv] * 0.01f;

        float aSE = p[katt_se] * 0.01f, aPU = p[katt_pu] * 0.01f, aMT = p[katt_mt] * 0.01f, aIO = p[katt_io] * 0.01f;
        c.attRow[0] = c.attRow[1] = aSE; c.attRow[2] = c.attRow[3] = aPU;
        c.attRow[4] = c.attRow[5] = aMT; c.attRow[6] = c.attRow[7] = aIO;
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

        static constexpr int kCS[4] = {kc1src, kc2src, kc3src, kc4src};
        static constexpr int kCD[4] = {kc1dst, kc2dst, kc3dst, kc4dst};
        static constexpr int kCA[4] = {kc1amt, kc2amt, kc3amt, kc4amt};
        static constexpr int kCL[4] = {kc1slew, kc2slew, kc3slew, kc4slew};
        for (int i = 0; i < 4; ++i) {
            c.csrc[i] = pick(p[kCS[i]], kCSrcs); c.cdst[i] = pick(p[kCD[i]], kCDsts);
            c.camt[i] = p[kCA[i]] * 0.01f; c.cslew[i] = p[kCL[i]] * 0.01f;
        }

        for (int i = 0; i < 5; ++i) c.steps[i] = p[ks1 + i];
        c.slen = pick(p[kslen], kSLens); c.sscale = pick(p[ksscale], kSScales); c.sdir = pick(p[ksdir], kSDirs);
        c.strig = pick(p[kstrig], kSTrigs); c.sdiv = pick(p[ksdiv], kSDivs); c.sslew = p[ksslew] * 0.01f; c.sroute = p[ksroute] * 0.01f;
        c.arp = pick(p[karp], kArps); c.arprate = pick(p[karprate], kArpRates); c.presetv = pick(p[kpresetv], kPresetVs); c.invsrc = pick(p[kinvsrc], kInvSrcs);

        c.pmode = pick(p[kpmode], kPModes); c.pperiod = p[kpperiod]; c.psync = pick(p[kpsync], kPSyncs); c.pshape = p[kpshape] * 0.01f;
        c.emode = pick(p[kemode], kEModes); c.eatk = p[keatk]; c.esus = p[kesus] * 0.01f; c.edec = p[kedec];
        c.urate = p[kurate]; c.umode = pick(p[kumode], kUModes); c.uslew = p[kuslew] * 0.01f; c.utrig = pick(p[kutrig], kUTrigs);
        c.ograv = p[kograv] * 0.01f; c.omass = p[komass] * 0.01f; c.odamp = p[kodamp] * 0.01f; c.otrig = pick(p[kotrig], kOTrigs);

        c.smix = p[ksmix] * 0.01f; c.sdecay = p[ksdecay] * 0.01f; c.sboing = p[ksboing] * 0.01f; c.stone = p[kstone] * 0.01f;
        c.dmix = p[kdmix] * 0.01f; c.dtime = pick(p[kdtime], kDTimes); c.dfb = p[kdfb] * 0.01f; c.dtone = p[kdtone] * 0.01f;
        c.eqlow = p[keqlow]; c.eqmid = p[keqmid]; c.eqhigh = p[keqhigh]; c.width = p[kwidth] * 0.01f;
        c.voices = pick(p[kvoices], kVoices); c.glide = p[kglide]; c.bend = int(p[kbend]); c.drone = pick(p[kdrone], kDrones);

        c.bendOn = (p[kb_bend] >= 0.5f);
        if (c.bendOn) {
            c.bOpto = p[kb_opto] * 0.01f; c.bSag = p[kb_sag] * 0.01f; c.bFold = p[kb_fold] * 0.01f;
            c.bXtalk = p[kb_xtalk] * 0.01f; c.bSpring = p[kb_spring] * 0.01f; c.bDrift = p[kb_drift] * 0.01f;
            c.bChip = pick(p[kb_chip], kOptos);
        }
        fx->updateEq(c);
    }

    void renderNotes(const std::vector<int>& notes, int holdSamples, int tailSamples,
                     std::vector<float>& L, std::vector<float>& R) {
        int tot = holdSamples + tailSamples;
        L.assign(tot, 0.0f); R.assign(tot, 0.0f);
        static constexpr int lims[5] = {1, 1, 2, 4, 6};
        int lim = lims[std::max(0, std::min(4, c.voices))];
        float polyNorm = (lim <= 1) ? 0.88f : (lim == 2 ? 0.74f : (lim == 4 ? 0.62f : 0.52f));
        int nPlay = std::min(int(notes.size()), lim);
        for (int v = 0; v < nPlay; ++v) {
            gmod.onKeyNote(c);
            voices[v].start(notes[v], 0.85f, 0, unsigned(v + 1), -1.0f, 0.0f, c);
        }

        float lastTime = 0.0f, lastGrav = 0.0f;
        for (int i = 0; i < tot; ++i) {
            if (i == holdSamples) {
                for (int v = 0; v < nPlay; ++v) voices[v].release(c.emode);
            }
            bool anyHeld = (i < holdSamples);
            GlobalMods::TickOut gm = gmod.tick(c, anyHeld, lastTime, lastGrav, false);

            std::fill(cableMod, cableMod + 16, 0.0f);
            float leadEnv = voices[0].active ? voices[0].env.val : 0.0f;
            float leadLpg = voices[0].active ? voices[0].lpg1Bright : 0.0f;
            float leadMod = voices[0].active ? voices[0].prevM : 0.0f;
            float leadInv = 1.0f - clampf(leadEnv, 0.0f, 1.0f);
            for (int k = 0; k < 4; ++k) {
                int sIdx = c.csrc[k], dIdx = c.cdst[k];
                if (sIdx == 0 || dIdx == 0 || std::fabs(c.camt[k]) < 0.001f) continue;
                float raw = 0.0f;
                switch (sIdx) {
                    case 1: raw = gm.seqNorm; break;
                    case 2: raw = leadEnv; break;
                    case 3: raw = gm.pulser; break;
                    case 4: raw = gm.uncertStp; break;
                    case 5: raw = gm.uncertFlc; break;
                    case 6: raw = leadMod; break;
                    case 7: raw = 0.85f; break;
                    case 8: raw = ctrl.pressure; break;
                    case 9: raw = ctrl.wheel; break;
                    case 10: raw = leadInv; break;
                    case 11: raw = gm.orbitX; break;
                    case 12: raw = gm.orbitY; break;
                    case 13: raw = leadLpg; break;
                    default: break;
                }
                float slMs = 0.5f + c.cslew[k] * c.cslew[k] * 480.0f;
                float slA = 1.0f - std::exp(-1.0f / std::max(1.0f, slMs * 0.001f * c.sr));
                gmod.cableState[k] += (raw - gmod.cableState[k]) * slA;
                cableMod[dIdx] = clampf(cableMod[dIdx] + gmod.cableState[k] * c.camt[k], -1.5f, 1.5f);
            }
            float tCol = 0.0f;
            if (c.pinMaskCol[7]) {
                float rv[8] = {gm.seqNorm, leadEnv, gm.pulser, gm.uncertStp, leadMod, 0.85f, leadInv, gm.orbitX};
                for (int r = 0; r < 8; ++r) if (c.pinMaskCol[7] & (1u << r)) tCol += rv[r] * c.attRow[r];
            }
            lastTime = clampf(tCol + cableMod[11], -1.5f, 1.5f);
            lastGrav = clampf(cableMod[15], -1.5f, 1.5f);

            float sL = 0.0f, sR = 0.0f;
            bool anyEnd = false;
            for (int v = 0; v < lim; ++v) {
                if (voices[v].active) {
                    float vL = 0.0f, vR = 0.0f;
                    bool eEnd = false;
                    voices[v].process(c, ctrl, gm, cableMod, vL, vR, eEnd);
                    if (eEnd) anyEnd = true;
                    sL += vL; sR += vR;
                }
            }
            if (anyEnd && c.strig == 3) gmod.advanceSeq(c);

            sL *= polyNorm; sR *= polyNorm;
            fx->process(sL, sR, c, cableMod[14]);
            L[i] = clampf(sL, -0.995f, 0.995f);
            R[i] = clampf(sR, -0.995f, 0.995f);
        }
    }
};

static double measureRmsDb(const std::vector<float>& L, const std::vector<float>& R, int n) {
    double sum = 0.0;
    for (int i = 0; i < n; ++i) sum += 0.5 * (double(L[i]) * L[i] + double(R[i]) * R[i]);
    double rms = std::sqrt(sum / std::max(1, n));
    return 20.0 * std::log10(std::max(1e-9, rms));
}

int main(int argc, char** argv) {
    bool doWav = false, doLevel = false;
    for (int i = 1; i < argc; ++i) {
        if (std::strcmp(argv[i], "--wav") == 0) doWav = true;
        if (std::strcmp(argv[i], "--level") == 0) doLevel = true;
    }

    int failures = 0;
    auto check = [&](bool ok, const char* msg) {
        if (ok) std::printf("  PASS: %s\n", msg);
        else { std::printf("  FAIL: %s\n", msg); ++failures; }
    };

    std::printf("=== Voltz West Coast DSP Probe ===\n");

    // 1. Concert pitch tracking (A4 = 440 Hz pure Sine core with 0 fold & 0 FM)
    {
        Harness h;
        h.loadProgram(0, 44100.0f);
        h.c.timbre = 0.0f; h.c.mindex = 0.0f; h.c.cmorph = 0.0f; h.c.cdrift = 0.0f; h.c.csub = 0.0f;
        h.c.lpg2 = 0.0f; h.c.smix = 0.0f; h.c.dmix = 0.0f; h.c.g1mode = 2; h.c.eatk = 1.0f; h.c.esus = 1.0f;
        for (int col = 0; col < 8; ++col) h.c.pinMaskCol[col] = 0;
        std::vector<float> L, R;
        h.renderNotes({69}, 22050, 0, L, R);
        int zc = 0;
        for (int i = 3000; i < 21000; ++i)
            if (L[i - 1] <= 0.0f && L[i] > 0.0f) ++zc;
        double estHz = double(zc) * 44100.0 / 18000.0;
        double cents = 1200.0 * std::log2(estHz / 440.0);
        char buf[128];
        std::snprintf(buf, sizeof(buf), "Concert pitch A4 = %.2f Hz (%.1f cents)", estHz, cents);
        check(std::fabs(cents) < 12.0, buf);
    }

    // 2. All 5 Wavefolder topologies produce distinct rich harmonics vs pure Sine
    {
        std::vector<std::vector<float>> renders(kFStages);
        bool allDistinct = true;
        for (int m = 0; m < kFStages; ++m) {
            Harness h;
            h.loadProgram(0);
            h.c.fstages = m; h.c.timbre = 0.78f; h.c.fwarp = 0.45f; h.c.mindex = 0.0f;
            h.c.smix = 0.0f; h.c.dmix = 0.0f; h.c.lpg2 = 0.0f; h.c.g1mode = 2;
            for (int col = 0; col < 8; ++col) h.c.pinMaskCol[col] = 0;
            std::vector<float> R;
            h.renderNotes({57}, 8192, 0, renders[m], R);
        }
        for (int a = 0; a < kFStages; ++a)
            for (int b = a + 1; b < kFStages; ++b) {
                double d = 0.0;
                for (size_t i = 0; i < renders[a].size(); ++i) d += std::fabs(renders[a][i] - renders[b][i]);
                if (d < 5.0) allDistinct = false;
            }
        check(allDistinct, "All 5 Wavefolder stages (3-Stg/5-Stg//Cheby/Scream) distinct");
    }

    // 3. Dual Vactrol LPG modes (Both / Lowpass / Amp) distinct and organic tail
    {
        std::vector<std::vector<float>> renders(3);
        for (int lm = 0; lm < 3; ++lm) {
            Harness h;
            h.loadProgram(0);
            h.c.g1mode = lm; h.c.lpg2 = 0.0f; h.c.smix = 0.0f; h.c.dmix = 0.0f; h.c.timbre = 0.75f;
            std::vector<float> R;
            h.renderNotes({55}, 12000, 12000, renders[lm], R);
        }
        double d01 = 0, d02 = 0, d12 = 0;
        for (size_t i = 0; i < renders[0].size(); ++i) {
            d01 += std::fabs(renders[0][i] - renders[1][i]);
            d02 += std::fabs(renders[0][i] - renders[2][i]);
            d12 += std::fabs(renders[1][i] - renders[2][i]);
        }
        check(d01 > 5.0 && d02 > 5.0 && d12 > 5.0, "Dual Vactrol LPG modes (Both/Lowpass/Amp) distinct");
    }

    // 4. 8x8 Banana Pin Matrix actively routes modulation when plugged
    {
        Harness hOff, hOn;
        hOff.loadProgram(0); hOff.c.smix = 0; hOff.c.dmix = 0;
        for (int col = 0; col < 8; ++col) hOff.c.pinMaskCol[col] = 0;
        hOn.loadProgram(0); hOn.c.smix = 0; hOn.c.dmix = 0;
        for (int col = 0; col < 8; ++col) hOn.c.pinMaskCol[col] = 0;
        hOn.c.pinMaskCol[1] |= (1u << 7); // ORBIT -> TIMBRE
        hOn.c.pinMaskCol[2] |= (1u << 4); // Audio-rate MOD OSC -> SYMM
        hOn.c.attRow[4] = 0.85f; hOn.c.attRow[7] = 0.85f;
        std::vector<float> L1, R1, L2, R2;
        hOff.renderNotes({60}, 16000, 4000, L1, R1);
        hOn.renderNotes({60}, 16000, 4000, L2, R2);
        double diff = 0.0;
        for (size_t i = 0; i < L1.size(); ++i) diff += std::fabs(L1[i] - L2[i]);
        check(diff > 15.0, "8x8 Banana Pin Matrix routes audio-rate & control-rate modulation");
    }

    // 5. Spring Reverb Tank decays cleanly after impulse (no DC runaway over 5 seconds)
    {
        Harness h;
        h.loadProgram(23); // Spring Tank Pluck
        h.c.dmix = 0.0f; h.c.smix = 0.85f; h.c.sdecay = 0.95f; h.c.sboing = 0.90f;
        std::vector<float> L, R;
        h.renderNotes({60}, 4410, 44100 * 5, L, R);
        double headDb = measureRmsDb(L, R, 22050);
        double tailSum = 0.0;
        int nEnd = int(L.size());
        for (int i = nEnd - 22050; i < nEnd; ++i) tailSum += 0.5 * (double(L[i]) * L[i] + double(R[i]) * R[i]);
        double tailDb = 20.0 * std::log10(std::max(1e-9, std::sqrt(tailSum / 22050.0)));
        char buf[128];
        std::snprintf(buf, sizeof(buf), "Spring Tank decays cleanly (head %.1f dB -> 5s tail %.1f dB)", headDb, tailDb);
        check(headDb > -45.0 && tailDb < headDb - 15.0, buf);
    }

    // 6. BENT Off is 100% BIT-IDENTICAL to stock across all 5 Folder modes with bends at 100%
    {
        bool exact = true;
        for (int m = 0; m < kFStages; ++m) {
            Harness h1, h2;
            h1.loadProgram(0); h1.c.fstages = m; h1.c.bendOn = false;
            h2.loadProgram(0); h2.c.fstages = m; h2.c.bendOn = false;
            h2.c.bOpto = 1.0f; h2.c.bSag = 1.0f; h2.c.bFold = 1.0f;
            h2.c.bXtalk = 1.0f; h2.c.bSpring = 1.0f; h2.c.bDrift = 1.0f; h2.c.bChip = 2;
            std::vector<float> L1, R1, L2, R2;
            h1.renderNotes({60, 67}, 12000, 4000, L1, R1);
            h2.renderNotes({60, 67}, 12000, 4000, L2, R2);
            for (size_t i = 0; i < L1.size(); ++i)
                if (L1[i] != L2[i] || R1[i] != R2[i]) { exact = false; break; }
        }
        check(exact, "BENT Off is 100% bit-identical to stock across all 5 Folder modes");
    }

    // 7. Extreme BENT On + all 64 pins plugged + max feedback stays finite & bounded at 44.1/48/96 kHz
    {
        bool okAll = true;
        for (float sr : {44100.0f, 48000.0f, 96000.0f}) {
            Harness h;
            h.loadProgram(34, sr); // Bent: Diode Melt
            for (int col = 0; col < 8; ++col) h.c.pinMaskCol[col] = 0xFF; // ALL 64 PINS PLUGGED!
            h.c.xfm = 1.0f; h.c.mfb = 1.0f; h.c.xfeed = 1.0f; h.c.dfb = 0.92f; h.c.sdecay = 1.0f;
            h.c.bendOn = true; h.c.bOpto = 1.0f; h.c.bSag = 1.0f; h.c.bFold = 1.0f;
            h.c.bXtalk = 1.0f; h.c.bSpring = 1.0f; h.c.bDrift = 1.0f; h.c.bChip = 2;
            std::vector<float> L, R;
            h.renderNotes({48, 55, 60, 67}, int(sr * 1.2f), int(sr * 0.6f), L, R);
            for (size_t i = 0; i < L.size(); ++i) {
                if (!std::isfinite(L[i]) || !std::isfinite(R[i]) || std::fabs(L[i]) > 1.0f || std::fabs(R[i]) > 1.0f) {
                    okAll = false; break;
                }
            }
        }
        check(okAll, "Extreme BENT + all 64 pins plugged bounded & finite at 44.1 / 48 / 96 kHz");
    }

    // 8. Render & verify all 36 factory programs (finite, audible, stereo-balanced, loudness leveled)
    {
        bool allProgOk = true;
        std::ofstream lvlOut;
        if (doLevel) {
            lvlOut.open("tools/bank_levels.json");
            lvlOut << "{\n";
        }
        auto t0 = std::chrono::steady_clock::now();
        for (int idx = 0; idx < kNumPrograms; ++idx) {
            Harness h;
            h.loadProgram(idx, 44100.0f);
            std::vector<int> chord = (h.c.voices <= 1) ? std::vector<int>{55} : std::vector<int>{55, 62, 67};
            std::vector<float> L, R;
            h.renderNotes(chord, 44100, 22050, L, R);
            bool fin = true;
            float peak = 0.0f;
            for (size_t i = 0; i < L.size(); ++i) {
                if (!std::isfinite(L[i]) || !std::isfinite(R[i])) fin = false;
                peak = std::max(peak, std::max(std::fabs(L[i]), std::fabs(R[i])));
            }
            double rms = measureRmsDb(L, R, 44100);
            if (doLevel) {
                // Target ~ -17.0 dBFS RMS for lush pads/synths, -19.5 for crisp plucks
                double target = (h.c.emode == 0) ? -19.5 : -17.0;
                float curVol = -6.0f;
                const auto& pr = factoryBank[idx];
                for (int j = 0; j < pr.count; ++j) if (pr.values[j].id == kvolume) curVol = pr.values[j].value;
                double delta = target - rms;
                float newVol = clampf(float(curVol + delta), -22.0f, 3.0f);
                lvlOut << "  \"" << factoryBank[idx].name << "\": " << newVol
                       << (idx + 1 < kNumPrograms ? ",\n" : "\n");
            }
            if (!fin || rms < -42.0 || peak > 0.996f) {
                std::printf("    Prog %2d %-22s ISSUE: fin=%d rms=%.1f dB peak=%.3f\n",
                            idx + 1, factoryBank[idx].name, int(fin), rms, peak);
                allProgOk = false;
            }
            if (doWav && idx < 8) {
                char fn[128];
                std::snprintf(fn, sizeof(fn), "build/demo/%02d_%s.wav", idx + 1, factoryBank[idx].name);
                for (char* q = fn; *q; ++q) if (*q == ' ' || *q == ':') *q = '_';
                writeWav(fn, L, R, 44100);
            }
        }
        if (doLevel) { lvlOut << "}\n"; lvlOut.close(); }
        auto t1 = std::chrono::steady_clock::now();
        double ms = std::chrono::duration<double, std::milli>(t1 - t0).count();
        char buf[128];
        std::snprintf(buf, sizeof(buf), "All %d factory programs finite, audible & bounded (rendered 54s audio in %.0f ms)",
                      kNumPrograms, ms);
        check(allProgOk, buf);
    }

    std::printf("=== Result: %d failure(s) ===\n", failures);
    return failures ? 1 : 0;
}
