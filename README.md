# Roomprint

Measurement-based IIR room correction for a live sound system. Developed for a Digital Signal Processing course at Rensselaer Polytechnic Institute by Skyler Bell, Blake Hopper, and Henry McManus.

An exponential sine sweep is played through a house sound system and recorded at ten weighted listening positions. Each recording is deconvolved into an impulse response, trimmed, smoothed and averaged across positions. Four cut-only peaking biquads are fitted by least squares to the gap between the averaged response and a bass-forward target curve. The resulting eighth-order filter runs in real time on an STM32F767 between the DJ mixer and the speaker processor.

The full write-up is the project report, *Roomprint: Measurement-Based IIR Room Correction for Live Sound Systems* (final report, December 2026). Figure numbers below refer to that report.

Result: the weighted bass error to the target fell from 6.2 dB to 1.3 dB and the mid error from 1.6 dB to 0.8 dB.

## Reproduce everything

Python 3.10 to 3.13, with the package versions in `requirements.txt`:

    git clone https://github.com/skylerbell/roomprint
    cd roomprint
    pip install -r requirements.txt
    python3 scripts/make_all.py

This runs, in order:

1. `scripts/design_filter.py`: target curve, least-squares biquad fit, coefficients and C header (writes `data/filter/`).
2. `scripts/make_starter_figures.py`: measurement figures.
3. `scripts/analyze_post.py`: before/after analysis of the post-filter recordings.

It rewrites every report figure in `figures/` and takes about 10 seconds. The MATLAB files in `matlab/` are separate checks (they need MATLAB) and are not part of this run. The firmware needs the STM32 hardware, so it is included to read, not to run here.

The coefficients committed in `data/filter/` are the ones running on the STM32. With the pinned versions, `make_all.py` reproduces them exactly; with other SciPy versions the least-squares fit can end a few iterations differently, which moves the filter response by less than 0.001 dB.

## Repository layout

| Folder | Contents |
|---|---|
| `scripts/` | Python measurement, filter design and analysis. `roomlib.py` holds the shared steps: resampling, deconvolution, trimming, smoothing. |
| `matlab/` | `check_take.m` (clipping check per take), `verify_filter.m` (MATLAB check of the exported filter), `compare_filter.m` (filter-on vs. bypass at one position). |
| `firmware/` | STM32 source. `filter_integration.c` is the filter stage (CMSIS `arm_biquad_cascade_df1_f32`). |
| `data/raw/` | Played sweep, before-filter recordings, position weights. |
| `data/raw/post/` | After-filter recordings (STM32 in the chain, filter on). |
| `data/filter/` | Designed filter: coefficients, C header, design summary, bench test audio. |
| `figures/` | Every figure in the report, as written by the scripts. |
| `report/archive/v2_slots/sections/04_approach.tex` | TikZ source for the block diagrams (Figs. 2 and 3). |

## Report figure → source

| Report figure | File in `figures/` | Made by |
|---|---|---|
| Fig. 1 clipped first take at position 4 | `sweep_spectrograms.png` | `make_starter_figures.py` |
| Figs. 2–3 block diagrams | `diagram_pipeline.png`, `diagram_signal_chain.png` | TikZ (`04_approach.tex`) |
| Fig. 4 energy decay / T60 | `starter_decay_t60.png` | `make_starter_figures.py` |
| Fig. 5 average response and target | `design_target.png` | `design_filter.py` |
| Fig. 6 biquad sections and cascade | `design_sections.png` | `design_filter.py` |
| Fig. 7 pole-zero plot | `design_polezero.png` | `design_filter.py` |
| Fig. 8 retake spectrograms | `starter_spectrograms_retake.png` | `make_starter_figures.py` |
| Fig. 9 impulse response and trim window | `starter_ir_window.png` | `make_starter_figures.py` |
| Fig. 10 smoothing comparison | `starter_smoothing_compare.png` | `make_starter_figures.py` |
| Fig. 11 all positions overlaid | `positions_overlay.png` | `make_starter_figures.py` |
| Fig. 12 design error per tier | `design_gap.png` | `design_filter.py` |
| Fig. 13 error vs. number of sections | `design_error_vs_sections.png` | `design_filter.py` |
| Fig. 14 predicted correction | `design_predicted.png` | `design_filter.py` |
| Fig. 15 measured filter effect | `measured_filter_effect.png` | `analyze_post.py` |
| Fig. 16 before/after room response | `measured_before_after.png` | `analyze_post.py` |
| Fig. 17 RMS error per position | `measured_error_per_position.png` | `analyze_post.py` |

The other `starter_*.png` files are early drafts that are not in the report.

## Data

- `room_sweep.wav`: the played sweep, exponential 20 Hz to 20 kHz over 20 s, starting 1 s into a 24 s file, 48 kHz, peak −6 dBFS. The scripts resample it to 44.1 kHz (ratio 147/160) to match the recordings.
- `x1.wav` … `x10.wav`: before-filter recordings (12/5), Shure SM56 into a Focusrite Scarlett, 44.1 kHz, 32-bit float. `x4_t2.wav` is the retake at position 4 and is used in all analysis.
- `x4_take1_clipped.wav`: the clipped first take at position 4, kept for Fig. 1.
- `weights.csv`: position weights (5 dance-floor center, 3 dance-floor edges and DJ booth, 1 outside the dance area).
- `post/x1.wav` … `post/x10.wav`: after-filter recordings (12/8), same positions and chain.

## Final filter (fs = 48 kHz)

| Section | f0 (Hz) | Gain (dB) | Q |
|---|---|---|---|
| 1 | 91.8 | −4.33 | 5.00 |
| 2 | 127.3 | −10.03 | 3.70 |
| 3 | 187.9 | −4.16 | 2.07 |
| 4 | 416.4 | −3.22 | 1.32 |

Coefficients are in `data/filter/sos_48k.csv` and `data/filter/filter_coeffs.h`.
