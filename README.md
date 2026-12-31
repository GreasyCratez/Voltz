# GreasyCratez Voltz 0.1.0

![Voltz](docs/screenshots/voltz.png)

Standalone instrument • own 3D hardware skin • standard MIDI 

A West Coast style polyphonic synthesizer for Akai MPC standalones: a complex wavefolding oscillator, two vactrol
low-pass gates, a five-step voltage sequencer, a pulser, random voltages, a dispersive spring reverb and a banana-pin
patch matrix.

## What makes Voltz playable

- **Complex Oscillator + ADAA 5-Stage Parallel Wavefolder**: pure sine core morphing continuously through
  `Sine → Tri → Saw → Pulse`, plus `M Wave` and `Sub+Sin`, routed into five selectable band-limited wavefolder
  topologies (`3-Stage`, `5-Stage`, `Deep Warp`, `Cheby`, `Scream`) with **Timbre**, **Symmetry** (even/odd harmonic
  DC bias), **Warp**, **Overdrive**, and **Tone Tilt**.
- **Audio / LFO Modulation Oscillator**: runs in **Key Track**, **Ratio**, **Free Hz**, or **Lo LFO** range, driving
  **Through-Zero Linear FM** (dead-in-tune metallic bells and woody percussion), **Exponential FM**, **AM / Ring Mod**,
  **Timbre FM** (audio-rate wavefolder modulation), and **Dual** FM+Timbre, plus **C→M Cross-FM**, **Mod Self**, and
  **Hard/Soft/Sub Sync**—and doubles as a second independent audio voice into LPG 2.
- **Dual Vactrol Low-Pass Gates (`LPG 1` & `LPG 2`)**: models non-linear CdS optocouplers (fast LED flash,
  dual-stage optical hysteresis decay tail, and woody **Strike Ring** resonance), each independently switchable between
  **Both (LPG)**, **Lowpass**, and **Amp**, with **Ping Force** strikes, **Gate Cross** serial routing, stereo panning,
  and warm **Output Drive**.
- **Two-Tier Dynamic Patch Bay (`PATCH` & `CABLES`)**:
  - **`PATCH` — 8 × 8 Illuminated Banana-Pin Program Card**: 64 one-tap color-coded jacks connecting 8 West Coast
    sources (`SEQ`, `ENV`, `PULSER`, `UNCERT`, `MOD OSC` at audio rate, `TOUCH`, `INVERT`, `ORBIT`) to 8 destinations
    (`C.PITCH`, `TIMBRE`, `SYMM`, `M.FREQ`, `M.INDEX`, `LPG 1`, `LPG 2`, `TIME`), with **4 live Q-Link bipolar
    attenuverter knobs** right beside the grid plus one-tap **`CLASSIC`**, **`REPATCH`**, and **`CLEAR`** keys.
    Every pin is automatable in MPC sequences.
  - **`CABLES` — 4 Precision Bipolar Slewed Patch Cables**: `Source → Target → Amount (-100..+100%) → Slew` reaching
    extended targets (`Spring Mix`, `Pan Spread`, `Wave Morph`, `Vactrol`, `Orbit Grav`, `Env Decay`, `Pulser Spd`).
- **West Coast Control Sources & Performance**: **5-Step Sequential Voltage Source** (3–5 steps, 8 scales or raw
  unquantized CV, Fwd/Rev/Pendulum/Random, clocked by Pulser, Key, Song Sync, or Env End), **Pulser** (free or
  BPM-synced), **ASD Envelope Generator** (Transient / Sustained / Self-Generating), **Source of Uncertainty**
  (Fluctuate / Quantized / Stored / 2n Chaos), **Inverter**, **Orbit** dual-pendulum gravity modulator, **Touch
  Arpeggiator**, **Preset Voltages**, and **Hold Drone** (`Off` / `Latch` / `Self-Play`).
- **Authentic Output Stage & One-Tap `SPARK`**: physical 8-stage dispersive **Spring Reverb Tank**, tempo-synced stereo
  **Delay**, **3-Band EQ**, stereo **Width**, up to **6 voices** (`Mono / Legato / 2 / 4 / 6`), and a backlit **`SPARK`**
  key on `VOLTZ` that invents fresh musical West Coast patches and banana-pin topologies while preserving Volume, FX,
  and BENT.
- **Circuit-Bent `BENT` Board (`REV GC-99`)**: exposed 1973 phenolic amber PCB with six hardware bends (`Vactrol Age`,
  `Rail Sag`, `Fold Bleed`, `Pin X-Talk`, `Spring Kick`, `Clock Drift`), 3-way `Opto Type` (`Stock VTL` / `Aged CdS` /
  `Hot LED`), and master `Bend` toggle. With **Bend Off**, output is proven **100% bit-identical** to stock.

## Status (honest)

- **0.1.0**, first release. Tested on an MPC Key 61 (MPC OS 3.11). Not tried on a 64-bit (Gen2) MPC.
- Watch the CPU on dense six-voice chords with all 64 pins, Spring and Delay on; lower **Voices** on `FX` if needed.
  No hardware CPU figure is claimed.
- **PC-verified**: native DSP probe (concert A4 pitch tracking within 3.9 cents, all 5 wavefolder topologies distinct,
  all 3 LPG modes distinct, 8×8 banana matrix audio- and control-rate routing verified, Spring Tank clean decay, BENT
  Off 100% bit-identical across all 5 folder modes, extreme BENT + all 64 pins bounded at 44.1 / 48 / 96 kHz, all 36
  factory programs finite, audible, and loudness-leveled), SDK validator (0 errors / 0 warnings), host simulator PASS,
  preset report check PASS, logo check PASS, arm32 + arm64 cross-builds, desktop editor snapshot, and offline renders
  of all 9 pages inspected.
- **Not in this version**: no MPE, no MPC desktop software layout (`--desktop`), no hardware-controller CC map. Because
  Voltz is an **instrument**, it does **not** run on the MPC Sample (which loads effects only).

## Pages (6 function keys, vertical Q-Link columns of 4 on every page)

| Key | Page | What is on it |
|---|---|---|
| F1 | **VOLTZ** | Live **fold / gate scope** (folded wave oscilloscope, Dual CdS optical vactrol glow cells, 5-step blue LED bar) + backlit **SPARK** key & `SPARK AMT` · `COMPLEX`: Timbre, Symmetry, Wave, Octave · `MOD OSC`: Mod Freq, Mod Index, Mod Type, Mod Wave · `DUAL LPG`: LPG 1, LPG 2, Vactrol, Volume |
| F2 | **OSC** | `COMPLEX`: Wave Morph, Fine Tune, Sub Osc, VCO Drift · `FOLDER`: Fold Stage, Warp, Overdrive, Tone Tilt · `MOD OSC`: Mod Range, Mod Fine, Hard Sync, Mod Self · `CROSS MOD`: C→M FM, AM Depth, Timbre FM, Vel Timbre |
| F2 again | **LPG** | `GATE 1` & `GATE 2`: Mode (Both/Lowpass/Amp), Input, Env, Pan · `VACTROL`: Strike Ring, Opto Curve, Ping Force, Vel Gate · `MIXER`: LPG 1 Bias, LPG 2 Bias, Gate Cross, Output Drive |
| F3 | **PATCH** | **8 × 8 Illuminated Banana-Pin Program Card Matrix** (64 1-tap color-coded jacks + `CLASSIC`, `REPATCH`, `CLEAR` keys) · `ATTENUVERT`: Seq/Env, Puls/Rnd, Mod/Tch, Inv/Orb (-100..+100%) |
| F3 again | **CABLES** | Four Precision Bipolar Slewed Patch Cables (`CABLE 1`–`CABLE 4`): Source, Target, Amount (-100..+100%), Slew |
| F4 | **SEQ** | `STEPS 1-4`: Step 1–4 · `SEQ CTRL`: Step 5, Steps (Off/3/4/5), Quantize (Raw CV + 7 scales), Seq Dir · `SEQ CLOCK`: Seq Trig, Seq Div, Seq Glide, Seq→Pitch · `TOUCH`: Touch Arp, Arp Rate, Preset V, Inverter |
| F4 again | **MOD** | `PULSER`: Mode, Period, Puls Sync, Puls Shape · `ENVELOPE`: Mode, Attack, Sustain, Decay · `UNCERTAINTY`: Rand Rate, Rand Type, Rand Smooth, Rand Trig · `ORBIT GRAV`: Gravity, Chaos, Orbit Damp, Orbit Kick |
| F5 | **FX** | `SPRING TANK`: Spring Mix, Spring Dec, Tank Boing, Spring Tone · `DELAY`: Delay Mix, Delay Time, Delay Fb, Delay Tone · `TONE`: Low, Mid, High, Width · `PLAY`: Voices, Portamento, Bend Range, Hold Drone |
| F6 | **BENT** | Exposed 1973 phenolic amber PCB (`REV GC-99`, Banana-Lightning crest): `MOD A` (Vactrol Age, Rail Sag, Fold Bleed, Pin X-Talk) · `MOD B` (Spring Kick, Clock Drift, Opto Type, **BEND**) |

## Factory Programs (36)

West Coast Init, Berkeley Bongo, Vactrol Marimba, Folded Koto, Woodblock Pulse, Rubber Harp, 5-Step Cascade,
Pendulum Polyrhythm, Hirajoshi Loom, Uncertain Clockwork, Touchplate Arp, Bouncing Pulser, Deep Fold Bass, Rubber Acid
Folder, Sub Vactrol Thump, Wavefold Brass, Through-Zero Lead, Vocal Formant Fold, Folded Glass Bells, Clangorous Gong,
Ring Mod Kalimba, Metallic Tines, Cross-FM Shards, Spring Tank Pluck, Orbit Gravity Pad, Vactrol Choir, Lo-Fi LFO
Drift, Spiral Organ, Self-Playing Tide, Dual-LPG Serial, plus 6 Bent programs (`Bent: Aged Optos`, `Bent: Starved
Rails`, `Bent: Pin Crosstalk`, `Bent: Spring Crash`, `Bent: Diode Melt`, `Bent: Drifting Patch`).

## Browser Images

- `browser_images/soundsmode.png` (270 × 110): Sounds mode tile featuring a glowing folded waveform over an anodized
  West Coast banana-dot matrix in cobalt, crimson, and warm amber. Find Voltz under **Sounds → Plugins**.
- `browser_images/trackedit.png` (64 × 64): Circular Track Edit icon in matching cobalt/crimson/amber tones with the
  MPC white play arrow.

## Install

1. Copy the folder `GreasyCratez - VST - Voltz` into `VST2 Plugins` at the top of an MPC drive.
2. Requires **MPC OS 3.10.1 or later** with **Preferences → Enhancements (Beta) → Enable Enhancements** and
   **External Plugin Support** switched on.
3. Because Voltz is an **instrument**, it does **not** run on the MPC Sample.

## Changes

- **0.1.0** (2026-12-22): first release.

## Build

```bash
python tools/build_all.py
```

3D hardware plates in `tools/chassis/` are pre-baked with Blender 5.1 (`python tools/panel_paint.py` then
`blender -b -P tools/render_plates.py -- --all`); `build_all.py` never needs Blender.

## Contact

Found a bug? Open an issue here with the plugin version, your MPC model and MPC OS version.
Anything else: [support@greasy.wtf](mailto:support@greasy.wtf). New releases and announcements:
[Discord](https://greasy.wtf/discord). Made something with it? We love being tagged:
[X @GreasyCratez](https://x.com/GreasyCratez) · [Instagram @greasy.wtf](https://instagram.com/greasy.wtf) ·
[Reddit u/GreasyCratez](https://www.reddit.com/user/GreasyCratez/),
or post it in #show-and-tell on [Discord](https://greasy.wtf/discord).
All GreasyCratez plugins: [greasy.wtf/cratez](https://greasy.wtf/cratez) and [mpcplug.com](https://mpcplug.com).
The plugins are free. [Leave a tip](https://ko-fi.com/greazy).

## Licence

MIT (see [LICENSE](LICENSE)). Copyright (c) 2026 GreasyCratez.
Fonts: Barlow Semi Condensed and Titillium Web (SIL Open Font License, `tools/fonts/`).
All DSP, skins and presets are original code, written from public synthesis literature. Not affiliated with or endorsed by
any other maker.
