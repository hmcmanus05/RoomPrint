# Roomprint

Measurement-based IIR room correction for a live sound system. Developed for a Digital Signal Processing course at Rensselaer Polytechnic Institute by Skyler Bell, Blake Hopper, and Henry McManus.

An exponential sine sweep is played through a house sound system and recorded at ten weighted listening positions. Each recording is deconvolved into an impulse response, trimmed, smoothed and averaged across positions. Four cut-only peaking biquads are fitted by least squares to the gap between the averaged response and a bass-forward target curve. The resulting eighth-order filter runs in real time on an STM32F767 between the DJ mixer and the speaker processor.

The full write-up is the project report, *Roomprint: Measurement-Based IIR Room Correction for Live Sound Systems* (final report, December 2026; [`report/Roomprint Final Report.pdf`](report/Roomprint%20Final%20Report.pdf)). Figure numbers below refer to that report.

Result: the weighted bass error to the target fell from 6.2 dB to 1.3 dB and the mid error from 1.6 dB to 0.8 dB.

## Reproduce everything

Python 3.10 to 3.13, with the package versions in `requirements.txt`:

    git clone https://github.com/hmcmanus05/RoomPrint
    cd RoomPrint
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
| `matlab/` | `check_take.m` (clipping check per take), `verify_filter.m` (MATLAB check of the exported filter), `compare_filter.m` (filter-on vs. bypass at one position), `SweepGeneration.m` (sweep generation script). |
| `firmware/` | STM32 source as run on the board. `roomprint.c` is the main program and filter loop (a four-stage direct form I biquad cascade), `init.c`/`init.h` set up the clocks, SAI, DMA and watchdog, and `filter_coeffs.h` holds the coefficients from `design_filter.py`. The STM32 HAL and the course template's `uart.h` are needed to build it and are not included. |
| `disco/` | Capture firmware for the STM32F769I-Disco and the PC script that saves its recordings (see below). |
| `data/raw/` | Played sweep, before-filter recordings, position weights. |
| `data/raw/post/` | After-filter recordings (STM32 in the chain, filter on). |
| `data/filter/` | Designed filter: coefficients, C header, design summary, bench test audio. |
| `figures/` | Every data figure in the report, as written by the scripts, plus the latency oscilloscope capture. |
| `report/04_approach.tex` | TikZ source for the block diagrams (Figs. 6(a) and 6(b)). |

## Report figure → source

| Report figure | File in `figures/` | Made by |
|---|---|---|
| Figs. 1–3 room layout and signal chains | (not in repo) | Drawings |
| Fig. 4 clipped first take at position 4 | `sweep_spectrograms.png` | `make_starter_figures.py` |
| Fig. 5 all positions overlaid | `positions_overlay.png` | `make_starter_figures.py` |
| Figs. 6(a), 6(b) block diagrams | `diagram_pipeline.png`, `diagram_signal_chain.png` | TikZ (`04_approach.tex`) |
| Fig. 7 energy decay / T60 | `starter_decay_t60.png` | `make_starter_figures.py` |
| Fig. 8 average response and target | `design_target.png` | `design_filter.py` |
| Fig. 9 biquad sections and cascade | `design_sections.png` | `design_filter.py` |
| Fig. 10 pole-zero plot | `design_polezero.png` | `design_filter.py` |
| Fig. 11 retake spectrograms | `starter_spectrograms_retake.png` | `make_starter_figures.py` |
| Fig. 12 smoothing comparison | `starter_smoothing_compare.png` | `make_starter_figures.py` |
| Fig. 13 design error per tier | `design_gap.png` | `design_filter.py` |
| Fig. 14 error vs. number of sections | `design_error_vs_sections.png` | `design_filter.py` |
| Fig. 15 predicted correction | `design_predicted.png` | `design_filter.py` |
| Fig. 16 RMS error per position | `measured_error_per_position.png` | `analyze_post.py` |
| Fig. 17 before/after room response | `measured_before_after.png` | `analyze_post.py` |
| Fig. 18 measured filter effect | `measured_filter_effect.png` | `analyze_post.py` |
| Fig. 19 measured latency (8.1 ms) | `latency_capture.png` | Oscilloscope capture (Analog Discovery 2, WaveForms) |

## Data

- `room_sweep.wav`: the played sweep, exponential 20 Hz to 20 kHz over 20 s, starting 1 s into a 24 s file, 48 kHz, peak −6 dBFS. The scripts resample it to 44.1 kHz (ratio 147/160) to match the recordings.
- `x1.wav` … `x10.wav`: before-filter recordings (12/5), Shure SM56 into a Focusrite Scarlett, 44.1 kHz, 32-bit float. `x4_t2.wav` is the retake at position 4 and is used in all analysis.
- `x4_take1_clipped.wav`: the clipped first take at position 4, kept for Fig. 4.
- `weights.csv`: position weights (5 dance-floor center, 3 dance-floor edges and DJ booth, 1 outside the dance area).
- `post/x1.wav` … `post/x10.wav`: after-filter recordings (12/8), same positions and chain.

## Disco capture (`disco/`)

A second board, the STM32F769I-Disco, works as a standalone measurement mic using its four onboard PDM microphones.

- `init.c`/`init.h`: clocks, SDRAM, UART, DMA and DFSDM setup.
- `rp_config.h`: capture length and DFSDM settings.
- `rp_capture.c`: records 30 s at 47,991 Hz through the four DFSDM filters, averages the four mics into external SDRAM, then sends the 16-bit samples over the ST-LINK UART at 921,600 baud.
- `capture_wav.py`: starts a capture from the PC and saves it as a mono 16-bit WAV.

With the firmware running on the board and no other program using the serial port:

    pip install pyserial
    python disco/capture_wav.py COM5 out.wav

Building it also needs the STM32 HAL, the Disco BSP SDRAM driver and the course template's `uart.h`, which are not included.

## Final filter (fs = 48 kHz)

| Section | f0 (Hz) | Gain (dB) | Q |
|---|---|---|---|
| 1 | 91.8 | −4.33 | 5.00 |
| 2 | 127.3 | −10.03 | 3.70 |
| 3 | 187.9 | −4.16 | 2.07 |
| 4 | 416.4 | −3.22 | 1.32 |

Coefficients are in `data/filter/sos_48k.csv` and `data/filter/filter_coeffs.h`.

## My contributions (Henry McManus)

- Firmware (`firmware/`): TODO
- Disco capture (`disco/`): TODO
- Hardware: TODO
- Measurements and analysis: TODO
