# Correction filter (design output)

Regenerate everything: `python3 scripts/design_filter.py` from the project folder. Settings are in the CONFIG block at the top of that script.

| File | What it is |
|---|---|
| `sections.csv` | The filter as designed: one row per peaking biquad (center Hz, gain dB, Q). Currently 5: three bass cuts (70-300 Hz) and two broad mid-range sections (300 Hz-5 kHz) |
| `sos_48k.csv` | Same filter as second-order sections at 48 kHz, MATLAB/scipy form `[b0 b1 b2 a0 a1 a2]` |
| `filter_coeffs.h` | Drop-in C header for the STM32, CMSIS order `{b0, b1, b2, -a1, -a2}` per stage |
| `test_input_48k.wav` | Bench test signal: 2 s log sweep (-12 dBFS), 0.5 s silence, 1 s low-frequency noise. Stereo, same on L and R |
| `expected_output_48k.wav` | What the board should output for that input (float32 filter, same as CMSIS) |
| `design_summary.json` | Every number used: band, target, room/Schroeder values, error per section count, per-position results, stability checks |

Integration and bring-up steps for the firmware: `firmware/filter_integration.c`.
MATLAB check of the exported filter: `matlab/verify_filter.m`.
Design and "making of" plots: `figures/design_*.png`.

Max filter gain is about +1.2 dB (broad lift near 1.5-2 kHz); the ADC input pad gives headroom for it.

Inputs still provisional: position weights (equal until `data/raw/weights.csv` exists). Add the file and rerun.
