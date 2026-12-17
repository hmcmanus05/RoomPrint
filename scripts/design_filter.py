"""Design the cut-only correction filter from the 12/5 measurements and export STM-ready files.
Run from the project folder:  python3 scripts/design_filter.py
Outputs: data/filter/*  (coefficients, C header, test signals, summary) and figures/design_*.png

Design choices (edit the CONFIG block, then rerun):
  - Band: 70 Hz (below this the speakers roll off; cuts can't help) to 300 Hz. Theory: Schroeder
    frequency f_S = 2000*sqrt(T60/V) ~ 100-110 Hz for this room; the transition region runs to a few
    times f_S, and the data confirm the bass excess is shared across positions up to ~300 Hz.
  - Target: data-derived reference level (mean of the averaged response, 400-2000 Hz) plus a standard
    +6 dB low-shelf "house curve" (corner 105 Hz) and a slow -1.5 dB/octave roll-off above 2 kHz,
    a bass-forward, smooth-top balance for house/dance music.
  - Two tiers, fit jointly by least squares on the weighted position average:
      Tier 1 (bass, 70-300 Hz): 1/6-octave smoothing, cut-only peaking biquads, G in [-12, 0] dB,
        Q in [0.5, 5]. Targets the room modes, which are shared across positions.
      Tier 2 (mids, 300 Hz-5 kHz): 1-octave smoothing so only the trend shared by all positions is
        left, broad sections only (Q in [0.5, 1.4]), gentle cuts only (G in [-4, 0] dB). Fixes tonal
        balance without chasing seat-specific reflections. Stops at 5 kHz: the dynamic measurement mic
        is not flat above that.
  - Designed at the STM32 rate fs = 48 kHz. Same filter on L and R.
"""
import sys, json, numpy as np, soundfile as sf, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FixedFormatter, NullFormatter
from scipy.signal import freqz, sosfilt, tf2zpk
from scipy.optimize import least_squares
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import roomlib as rl

# ---------------- CONFIG ----------------
FS_STM   = 48000
BAND     = (70.0, 300.0)               # tier 1
BAND2    = (300.0, 5000.0)             # tier 2
G2_RANGE, Q2_RANGE = (-4.0, 0.0), (0.5, 1.4)   # cut-only: highs are never boosted
HF_TILT_FROM, HF_TILT_DB_PER_OCT = 2000.0, 1.5     # target rolls off slowly above 2 kHz (dance/house balance)
N1 = 3                                # bass sections (from the bass-only study: a 4th adds ~0.1 dB)
REF_BAND = (400.0, 2000.0)
LIFT_DB, LIFT_FC = 6.0, 105.0
G_RANGE, Q_RANGE = (-12.0, 0.0), (0.5, 5.0)
MAX_SECTIONS = 6                      # firmware budget; tier-2 sections are added only while they help
STOP_DB = 0.1                         # use the fewest sections whose total RMS error is within this of the best (<= MAX_SECTIONS)
ROOM_DIMS_IN = (756, 235, 108)        # L, W, H in inches (approximate; walls jog in and out)
OUT = Path("data/filter"); FIG = Path("figures")
# ----------------------------------------

def peq(f0, G, Q, fs=FS_STM):
    A = 10**(G/40); w0 = 2*np.pi*f0/fs; al = np.sin(w0)/(2*Q); c = np.cos(w0)
    b = np.array([1+al*A, -2*c, 1-al*A]); a = np.array([1+al/A, -2*c, 1-al/A])
    return b/a[0], a/a[0]

def lowshelf_db(f, G, fc, fs=FS_STM):          # RBJ low shelf, S = 1
    A = 10**(G/40); w0 = 2*np.pi*fc/fs; al = np.sin(w0)/2*np.sqrt(2); c = np.cos(w0); sA = 2*np.sqrt(A)*al
    b = np.array([A*((A+1)-(A-1)*c+sA), 2*A*((A-1)-(A+1)*c), A*((A+1)-(A-1)*c-sA)])
    a = np.array([(A+1)+(A-1)*c+sA, -2*((A-1)+(A+1)*c), (A+1)+(A-1)*c-sA])
    _, H = freqz(b/a[0], a/a[0], worN=f, fs=fs); return 20*np.log10(np.abs(H))

def cascade_db(params, f):
    out = np.zeros_like(f)
    for f0, G, Q in params:
        b, a = peq(f0, G, Q); _, H = freqz(b, a, worN=f, fs=FS_STM); out += 20*np.log10(np.abs(H))
    return out

def ftick(ax, lo, hi):
    t = [v for v in [20, 50, 100, 200, 500, 1000, 2000, 5000, 10000] if lo <= v <= hi]
    ax.xaxis.set_major_locator(FixedLocator(t)); ax.xaxis.set_minor_formatter(NullFormatter())
    ax.xaxis.set_major_formatter(FixedFormatter([f"{v//1000}k" if v >= 1000 else str(v) for v in t]))
plt.rcParams.update({"font.size": 10, "axes.grid": True, "grid.alpha": .3, "figure.dpi": 150,
                     "axes.spines.top": False, "axes.spines.right": False})

# ---- measurements ----
f, M = rl.measure_all()
w, have_w = rl.weights()
Pavg = np.sum([wi*M[p]["P"] for wi, p in zip(w, rl.POS)], axis=0)/np.sum(w)
fg = np.geomspace(20, 20000, 900)                                  # log grid for fitting/plots
interp = lambda y: np.interp(fg, f, y)
A6 = interp(rl.db_re(f, rl.smooth(f, Pavg, 6)))
A1 = interp(rl.db_re(f, rl.smooth(f, Pavg, 1)))
Dpos = np.array([interp(rl.db_re(f, rl.smooth(f, M[p]["P"], 6))) for p in rl.POS])

# ---- room numbers ----
L, W, H = [d*0.0254 for d in ROOM_DIMS_IN]; V = L*W*H
T60_low = 0.97   # median octave-band T60 at 63-125 Hz from scripts/roomlib (Schroeder integration)
fS = 2000*np.sqrt(T60_low/V)

# ---- target ----
ref = np.mean(A6[(fg >= REF_BAND[0]) & (fg <= REF_BAND[1])])
target = ref + lowshelf_db(fg, LIFT_DB, LIFT_FC) - HF_TILT_DB_PER_OCT*np.log2(np.maximum(fg/HF_TILT_FROM, 1.0))
band = (fg >= BAND[0]) & (fg <= BAND[1])
band2 = (fg > BAND2[0]) & (fg <= BAND2[1])
gap = A6 - target
excess = gap > 0
def err(resp, C):
    """Correctable error: where the room is above target, aim to land on the target; where it is below
    (dips, speaker roll-off), a cut-only filter cannot help, so any cut there counts as error."""
    return np.where(resp - target > 0, resp + C - target, np.minimum(C, 0))

# ---- design: tier 1 (bass) + tier 2 (mids), fit jointly ----
def total_err(resp6, resp1, C):
    return np.concatenate([err(resp6, C)[band], (resp1 + C - target)[band2]])
def bounds_for(n1, n2):
    lo = [BAND[0], G_RANGE[0], Q_RANGE[0]]*n1 + [BAND2[0], G2_RANGE[0], Q2_RANGE[0]]*n2
    hi = [BAND[1], G_RANGE[1], Q_RANGE[1]]*n1 + [BAND2[1], G2_RANGE[1], Q2_RANGE[1]]*n2
    return np.array(lo, float), np.array(hi, float)
def fit(n1, n2):
    params = []
    for _ in range(n1):                                            # greedy starts, bass
        r = err(A6, cascade_db(params, fg)); i = np.argmax(np.where(band, r, -99)); params.append([fg[i], -min(max(r[i], 1), 12), 3.0])
    for _ in range(n2):                                            # greedy starts, mids (largest |deviation|)
        r = A1 + cascade_db(params, fg) - target; i = np.argmax(np.where(band2, np.abs(r), -99)); params.append([fg[i], float(np.clip(-r[i], -4, 3)), 1.0])
    lo, hi = bounds_for(n1, n2); x0 = np.clip(np.array(params).ravel(), lo+1e-6, hi-1e-6)
    res = least_squares(lambda x: total_err(A6, A1, cascade_db(x.reshape(-1, 3), fg)), x0, bounds=(lo, hi))
    return res.x.reshape(-1, 3)
rms = lambda d: float(np.sqrt(np.mean(d**2)))
def scores(C):
    return dict(bass=rms(err(A6, C)[band]), mids=rms((A1 + C - target)[band2]), total=rms(total_err(A6, A1, C)))
results = {0: (np.zeros((0, 3)), scores(0*fg))}
for n2 in range(0, MAX_SECTIONS - N1 + 1):
    p = fit(N1, n2); results[N1 + n2] = (p, scores(cascade_db(p, fg)))
best = min(v[1]["total"] for k, v in results.items() if k >= N1)
N_use = min(k for k, v in results.items() if k >= N1 and v[1]["total"] <= best + STOP_DB)   # fewest sections within STOP_DB of the best
P = results[N_use][0]; P = P[np.argsort(P[:, 0])]; C = cascade_db(P, fg)
tier = ["bass" if s_[0] <= BAND[1] else "mids" for s_ in P]

# ---- coefficients at 48 kHz ----
sos = np.array([np.concatenate(peq(*s)) for s in P])               # rows b0 b1 b2 1 a1 a2
poles = np.concatenate([tf2zpk(r[:3], r[3:])[1] for r in sos]); rmax = float(np.max(np.abs(poles)))
cms = np.column_stack([sos[:, 0:3], -sos[:, 4:6]]).astype(np.float32)   # CMSIS {b0,b1,b2,-a1,-a2}
# float32 check
sos32 = np.column_stack([cms[:, :3], np.ones(len(cms)), -cms[:, 3:]]).astype(np.float64)
_, H64 = freqz(*[np.array([1.0]), np.array([1.0])], worN=fg, fs=FS_STM)
H64 = np.ones_like(fg, complex); H32 = np.ones_like(fg, complex)
for r64, r32 in zip(sos, sos32):
    H64 *= freqz(r64[:3], r64[3:], worN=fg, fs=FS_STM)[1]; H32 *= freqz(r32[:3], r32[3:], worN=fg, fs=FS_STM)[1]
q_err = float(np.max(np.abs(20*np.log10(np.abs(H32)/np.abs(H64)))))
max_gain = float(np.max(20*np.log10(np.abs(H64))))

# ---- per-position prediction ----
Dpos1 = np.array([interp(rl.db_re(f, rl.smooth(f, M[p]["P"], 1))) for p in rl.POS])
per_before = [rms(err(d, 0*fg)[band]) for d in Dpos]; per_after = [rms(err(d, C)[band]) for d in Dpos]
per_before2 = [rms((d - target)[band2]) for d in Dpos1]; per_after2 = [rms((d + C - target)[band2]) for d in Dpos1]
plain = dict(before=rms((A6-target)[band]), after=rms((A6+C-target)[band]))

# ---- exports ----
np.savetxt(OUT/"sections.csv", P, delimiter=",", header="f0_Hz,gain_dB,Q", comments="", fmt="%.4f")
np.savetxt(OUT/"sos_48k.csv", sos, delimiter=",", header="b0,b1,b2,a0,a1,a2", comments="", fmt="%.12e")
with open(OUT/"filter_coeffs.h", "w") as fh:
    fh.write("/* Correction filter coefficients, generated by scripts/design_filter.py\n"
             f" * fs = {FS_STM} Hz, {len(P)} peaking biquads (bass + mid tiers), same filter on L and R.\n"
             f" * Max gain {max_gain:+.2f} dB (all sections are cuts).\n"
             " * CMSIS arm_biquad_cascade_df1_f32 order per stage: {b0, b1, b2, -a1, -a2}\n"
             " * (MATLAB/scipy a1, a2 are negated, as CMSIS expects).\n"
             + "".join(f" *   stage {i+1} ({t_}): f0 = {s[0]:.1f} Hz, G = {s[1]:+.2f} dB, Q = {s[2]:.2f}\n" for i, (s, t_) in enumerate(zip(P, tier)))
             + " */\n#ifndef FILTER_COEFFS_H\n#define FILTER_COEFFS_H\n\n#include \"arm_math.h\"\n\n"
             f"#define FILTER_NUM_STAGES {len(P)}\n\nstatic const float32_t filterCoeffs[5*FILTER_NUM_STAGES] = {{\n")
    for r in cms: fh.write("    " + ", ".join(f"{v:.9e}f" for v in r) + ",\n")
    fh.write("};\n\n#endif\n")
# bench reference: 2 s log sweep 20 Hz-20 kHz at -12 dBFS + 1 s pink-ish noise, and the expected filtered output
t = np.arange(int(2*FS_STM))/FS_STM; f1, f2, T = 20, 20000, 2.0
sw = 0.25*np.sin(2*np.pi*f1*T/np.log(f2/f1)*(np.exp(t/T*np.log(f2/f1))-1))
rng = np.random.default_rng(0); nz = rng.standard_normal(FS_STM); nz = np.cumsum(nz); nz -= np.convolve(nz, np.ones(2000)/2000, "same"); nz *= 0.25/np.max(np.abs(nz))
x = np.concatenate([sw, np.zeros(FS_STM//2), nz]).astype(np.float32)
y = sosfilt(sos32, x).astype(np.float32)
sf.write(OUT/"test_input_48k.wav", np.column_stack([x, x]), FS_STM, subtype="FLOAT")
sf.write(OUT/"expected_output_48k.wav", np.column_stack([y, y]), FS_STM, subtype="FLOAT")
summary = dict(target_hf_tilt=dict(from_Hz=HF_TILT_FROM, dB_per_octave=-HF_TILT_DB_PER_OCT), fs_Hz=FS_STM, sections=[dict(tier=t_, f0_Hz=round(s[0], 2), gain_dB=round(s[1], 2), Q=round(s[2], 3)) for s, t_ in zip(P, tier)],
               band_Hz=dict(tier1_bass=BAND, tier2_mids=BAND2), target=dict(reference_band_Hz=REF_BAND, reference_level_dB=round(float(ref), 2),
               low_shelf_gain_dB=LIFT_DB, low_shelf_corner_Hz=LIFT_FC),
               weights="from data/raw/weights.csv" if have_w else "EQUAL (weights.csv not found)",
               room=dict(L_m=round(L, 2), W_m=round(W, 2), H_m=round(H, 2), V_m3=round(V, 1), T60_low_s=T60_low, schroeder_Hz=round(float(fS), 1)),
               rms_error_dB_by_sections={str(k): {kk: round(vv, 2) for kk, vv in v[1].items()} for k, v in results.items()},
               per_position_rms_dB=dict(bass_before=[round(v, 2) for v in per_before], bass_after=[round(v, 2) for v in per_after],
                                        mids_before=[round(v, 2) for v in per_before2], mids_after=[round(v, 2) for v in per_after2]),
               plain_rms_vs_target_bass_dB={k: round(v, 2) for k, v in plain.items()}, max_pole_radius=rmax, max_filter_gain_dB=max_gain, float32_vs_float64_max_dB=q_err)
json.dump(summary, open(OUT/"design_summary.json", "w"), indent=2)

# ---- figures (data only; explanations go in captions) ----
XMAX = 10000
def bands(ax):
    ax.axvspan(*BAND, color="C2", alpha=.09, label="tier 1 band (bass)"); ax.axvspan(*BAND2, color="C4", alpha=.06, label="tier 2 band (mids)")

fig, ax = plt.subplots(figsize=(10, 3.9)); m = fg <= XMAX
for d in Dpos: ax.semilogx(fg[m], d[m], color="0.82", lw=.5)
ax.semilogx(fg[m], A6[m], "k", lw=1.5, label="average, 1/6-octave")
ax.semilogx(fg[m], A1[m], color="C1", lw=1.5, label="average, 1-octave")
ax.semilogx(fg[m], target[m], color="C3", lw=1.4, ls="--", label="target"); bands(ax)
ax.set_xlim(20, XMAX); ftick(ax, 20, XMAX); ax.set_ylim(-30, 20); ax.set_xlabel("Frequency (Hz)"); ax.set_ylabel("dB re 500-1500 Hz mean"); ax.legend(fontsize=7, loc="lower left", ncol=2)
fig.tight_layout(); fig.savefig(FIG/"design_target.png"); plt.close(fig)

g1 = np.where(band, A6 - target, np.nan); g2 = np.where(band2, A1 - target, np.nan)
fig, ax = plt.subplots(figsize=(10, 3.7)); m = (fg >= 40) & (fg <= XMAX)
ax.semilogx(fg[m], (A6-target)[m], color="0.75", lw=.8, label="average minus target, 1/6-octave")
ax.semilogx(fg[m], g1[m], color="k", lw=1.4, label="tier 1 error (1/6-octave)")
ax.semilogx(fg[m], g2[m], color="C1", lw=1.6, label="tier 2 error (1-octave)")
ax.semilogx(fg[m], -C[m], color="C2", lw=1.4, ls="--", label="filter (sign flipped)")
ax.axhline(0, color="0.4", lw=.8); bands(ax)
ax.set_xlim(40, XMAX); ftick(ax, 40, XMAX); ax.set_ylim(-20, 15); ax.set_xlabel("Frequency (Hz)"); ax.set_ylabel("dB"); ax.legend(fontsize=7, loc="lower left", ncol=2)
fig.tight_layout(); fig.savefig(FIG/"design_gap.png"); plt.close(fig)

fig, ax = plt.subplots(figsize=(10, 3.6)); m = (fg >= 20) & (fg <= XMAX)
for s_, t_ in zip(P, tier): ax.semilogx(fg[m], cascade_db([s_], fg)[m], lw=.9, alpha=.85, ls="-" if t_ == "bass" else "-.", label=f"{s_[0]:.0f} Hz ({t_})")
ax.semilogx(fg[m], C[m], "k", lw=1.8, label="cascade")
ax.axhline(0, color="0.5", lw=.6); ax.set_xlim(20, XMAX); ftick(ax, 20, XMAX); ax.set_xlabel("Frequency (Hz)"); ax.set_ylabel("Gain (dB)"); ax.legend(fontsize=7, ncol=3, loc="lower right")
fig.tight_layout(); fig.savefig(FIG/"design_sections.png"); plt.close(fig)

fig, ax = plt.subplots(1, 2, figsize=(10, 4.2), gridspec_kw={"width_ratios": [1, 1.2]})
th = np.linspace(0, 2*np.pi, 800)
for a_ in ax:
    a_.plot(np.cos(th), np.sin(th), "k", lw=.6)
    for r in sos:
        z, pz, _ = tf2zpk(r[:3], r[3:]); a_.plot(z.real, z.imag, "o", mfc="none", color="C0", ms=7); a_.plot(pz.real, pz.imag, "x", color="C3", ms=7)
    a_.set_xlabel("Re(z)"); a_.set_ylabel("Im(z)")
ax[0].set_aspect("equal"); ax[0].set_xlim(-1.3, 1.3); ax[0].set_ylim(-1.3, 1.3)
allz = np.concatenate([np.concatenate([tf2zpk(r[:3], r[3:])[0], tf2zpk(r[:3], r[3:])[1]]) for r in sos])
ax[1].set_xlim(min(allz.real.min()-0.01, 0.98), 1.005); ylim = max(0.03, np.abs(allz.imag).max()*1.15); ax[1].set_ylim(-ylim, ylim)
ax[1].plot([], [], "o", mfc="none", color="C0", label="zeros"); ax[1].plot([], [], "x", color="C3", label="poles"); ax[1].legend(fontsize=8, loc="center left")
fig.tight_layout(); fig.savefig(FIG/"design_polezero.png"); plt.close(fig)

fig = plt.figure(figsize=(13, 4.2)); gs = fig.add_gridspec(1, 3, width_ratios=[1.7, 1, 1])
ax0 = fig.add_subplot(gs[0]); m = fg <= XMAX
for d in Dpos: ax0.semilogx(fg[m], (d+C)[m], color="C0", lw=.5, alpha=.3)
ax0.semilogx(fg[m], A6[m], "k", lw=1.5, label="average, uncorrected")
ax0.semilogx(fg[m], (A6+C)[m], color="C0", lw=1.7, label="average, corrected (predicted)")
ax0.semilogx(fg[m], target[m], color="C3", lw=1.2, ls="--", label="target"); bands(ax0)
ax0.set_xlim(20, XMAX); ftick(ax0, 20, XMAX); ax0.set_ylim(-30, 20); ax0.set_xlabel("Frequency (Hz)"); ax0.set_ylabel("dB re 500-1500 Hz mean"); ax0.legend(fontsize=7, loc="lower left", ncol=2)
ix = np.arange(len(rl.POS)); lbl = [p.split("_")[0].upper() for p in rl.POS]
for k, (bb, aa, ttl) in enumerate([(per_before, per_after, f"Tier 1 error, {BAND[0]:.0f}-{BAND[1]:.0f} Hz, RMS (dB)"), (per_before2, per_after2, f"Tier 2 error, {BAND2[0]:.0f}-{BAND2[1]/1000:.0f}k Hz, RMS (dB)")]):
    a_ = fig.add_subplot(gs[k+1]); a_.bar(ix-.2, bb, .4, color="0.6", label="uncorrected"); a_.bar(ix+.2, aa, .4, color="C0", label="corrected (predicted)")
    a_.set_xticks(ix); a_.set_xticklabels(lbl, fontsize=7); a_.set_ylabel(ttl, fontsize=9); a_.legend(fontsize=7)
fig.tight_layout(); fig.savefig(FIG/"design_predicted.png"); plt.close(fig)

fig, ax = plt.subplots(figsize=(6.5, 3.6)); ks = sorted(results)
for key, col in [("total", "k"), ("bass", "C2"), ("mids", "C1")]:
    ax.plot(ks, [results[k][1][key] for k in ks], "o-", color=col, label=key)
ax.axvline(N_use, color="C3", ls="--", lw=1, label="sections used")
ax.set_xlabel("Number of biquad sections"); ax.set_ylabel("RMS error (dB)"); ax.set_xticks(ks); ax.legend(fontsize=8)
fig.tight_layout(); fig.savefig(FIG/"design_error_vs_sections.png"); plt.close(fig)

print(json.dumps(summary, indent=1))
