"""Measurement figures for the report: Figs. 4, 5, 7, 11 and 12, made from data/raw/ (12/5 set).
Run from the project folder:  python3 scripts/make_starter_figures.py   (or scripts/make_all.py)
Method (Section IV): sweep resampled 48k->44.1k (147/160), regularized FFT deconvolution
(lambda = 1e-3 max|X|^2), trim -5/+500 ms around the direct sound, power-domain octave smoothing,
normalized to the 500-1500 Hz mean.
Report figures written: sweep_spectrograms (Fig. 4), positions_overlay (Fig. 5),
starter_decay_t60 (Fig. 7), starter_spectrograms_retake (Fig. 11), starter_smoothing_compare (Fig. 12)."""
import numpy as np, soundfile as sf, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.signal import resample_poly, spectrogram
from pathlib import Path

R = Path("data/raw"); OUT = Path("figures")
plt.rcParams.update({"font.size": 10, "axes.grid": True, "grid.alpha": .3, "figure.dpi": 150,
                     "axes.spines.top": False, "axes.spines.right": False})
FS = 44100
x48, fs48 = sf.read(R/"room_sweep.wav"); x48 = x48 if x48.ndim == 1 else x48[:, 0]
x = resample_poly(x48, 147, 160)
from matplotlib.ticker import FixedLocator, FixedFormatter, NullFormatter
TK = [20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000]
def ftick(a, lo, hi):
    t = [v for v in TK if lo <= v <= hi]; a.xaxis.set_major_locator(FixedLocator(t))
    a.xaxis.set_major_formatter(FixedFormatter([f"{v//1000}k" if v >= 1000 else str(v) for v in t])); a.xaxis.set_minor_formatter(NullFormatter())
POS = ["x1","x2","x3","x4_t2","x5","x6","x7","x8","x9","x10"]

def load(name):
    y, fs = sf.read(R/f"{name}.wav"); assert fs == FS; return y[:, 0] if y.ndim > 1 else y

def deconv(y):
    N = 1 << int(np.ceil(np.log2(len(x) + len(y))))
    X, Y = np.fft.rfft(x, N), np.fft.rfft(y, N)
    lam = 1e-3 * np.max(np.abs(X)**2)
    return np.fft.irfft(Y*np.conj(X)/(np.abs(X)**2 + lam), N)

def window(h, pre=0.005, post=0.5):
    k = int(np.argmax(np.abs(h)))                      # direct-sound peak
    n0 = int(pre*FS)                                   # roll so negative time (wrapped to the end) is kept
    return np.roll(h, n0 - k)[:n0 + int(post*FS)], k

def mag(hw, nfft=1 << 17):
    H = np.fft.rfft(hw, nfft); f = np.fft.rfftfreq(nfft, 1/FS); return f, np.abs(H)**2

def smooth(f, P, frac):
    c = np.concatenate([[0], np.cumsum(P)]); df = f[1]-f[0]; out = np.empty_like(P)
    lo = np.clip(np.floor(f*2**(-1/(2*frac))/df).astype(int), 0, len(P)-1)
    hi = np.clip(np.ceil(f*2**(1/(2*frac))/df).astype(int)+1, 1, len(P))
    out = (c[hi]-c[lo])/np.maximum(hi-lo, 1); return out

def norm_db(f, P):
    band = (f >= 500) & (f <= 1500); return 10*np.log10(P/np.mean(P[band]))

# ---- process all positions ----
H = {}
for p in POS:
    h = deconv(load(p)); hw, k = window(h); f, P = mag(hw); H[p] = (h, hw, k, P)
avgP = np.mean([H[p][3] for p in POS], axis=0)

# 1. played vs recorded spectrograms (retake)
fig, ax = plt.subplots(1, 2, figsize=(11, 3.6))
for a, sig, t in [(ax[0], x, "Played sweep (room_sweep.wav, resampled)"), (ax[1], load("x4_t2"), "Recorded at position 4 (x4_t2.wav)")]:
    fq, tt, S = spectrogram(sig, FS, nperseg=4096, noverlap=3072)
    a.pcolormesh(tt, fq, 10*np.log10(S+1e-14), shading="auto", vmin=-110, vmax=-40, cmap="viridis")
    a.set_yscale("log"); a.set_ylim(20, 20000); a.set_xlabel("Time (s)"); a.set_ylabel("Frequency (Hz)"); a.set_title(t, fontsize=10); a.grid(False)
fig.tight_layout(); fig.savefig(OUT/"starter_spectrograms_retake.png"); plt.close(fig)

# 2. smoothing comparison (tunable parameter)
f, P = mag(H["x4_t2"][1]); m = (f >= 20) & (f <= 2000)
fig, ax = plt.subplots(figsize=(9, 3.8))
ax.semilogx(f[m], norm_db(f, P)[m], lw=.5, color="0.7", label="raw")
ax.semilogx(f[m], norm_db(f, smooth(f, P, 6))[m], lw=1.4, color="C0", label="1/6 octave")
ax.semilogx(f[m], norm_db(f, smooth(f, P, 3))[m], lw=1.4, color="C3", label="1/3 octave")
ax.set_xlim(20, 2000); ftick(ax, 20, 2000); ax.set_ylim(-35, 25); ax.set_xlabel("Frequency (Hz)"); ax.set_ylabel("dB re 500-1500 Hz mean"); ax.legend(fontsize=8)
fig.tight_layout(); fig.savefig(OUT/"starter_smoothing_compare.png"); plt.close(fig)

# 3. Schroeder backward integration -> T60 (average of positions, broadband, from full IR)
fig, ax = plt.subplots(figsize=(7, 3.8)); T60s = []
for p in POS:
    h, _, k, _ = H[p]; e = np.roll(h, -k)[:int(1.0*FS)]**2
    edc = 10*np.log10(np.cumsum(e[::-1])[::-1]/np.sum(e)); tt = np.arange(len(edc))/FS
    i5, i25 = np.argmax(edc <= -5), np.argmax(edc <= -25)
    if i25 > i5:
        sl, b = np.polyfit(tt[i5:i25], edc[i5:i25], 1); T60s.append(-60/sl)
    ax.plot(tt*1e3, edc, lw=.8, alpha=.6)
T60 = np.median(T60s)
ax.plot([0, 1000], [0, -60*1.0/T60], "k--", lw=1.2, label="T20 line fit (median)")
ax.set_ylim(-60, 2); ax.set_xlabel("Time after direct sound (ms)"); ax.set_ylabel("Energy decay (dB)"); ax.legend(fontsize=8)
fig.tight_layout(); fig.savefig(OUT/"starter_decay_t60.png"); plt.close(fig)

print(f"T60 median={T60:.2f} s  ({', '.join(f'{v:.2f}' for v in T60s)})")

# 4. Fig. 4: played sweep vs. the clipped first take at position 4 (x4_take1_clipped.wav, replaced by x4_t2.wav)
y4 = load("x4_take1_clipped")
clip = np.flatnonzero(np.abs(y4) >= 0.999)/FS             # clipped sample times (s)
def f_at(t, n=8192):                                                           # strongest frequency in the recording around time t
    seg = y4[int(t*FS) - n//2:int(t*FS) + n//2]*np.hanning(n); F = np.fft.rfftfreq(n, 1/FS)
    return F[np.argmax(np.abs(np.fft.rfft(seg)))]
fig, ax = plt.subplots(1, 2, figsize=(11, 3.6))
for a, sig, ttl in [(ax[0], x, "room_sweep.wav (played)"), (ax[1], y4, "x4 first take (recorded)")]:
    fq, tt, S = spectrogram(sig, FS, nperseg=4096, noverlap=3072)
    a.pcolormesh(tt, fq, 10*np.log10(S+1e-14), shading="auto", vmin=-110, vmax=-40, cmap="viridis")
    a.set_yscale("log"); a.set_ylim(20, 20000); a.set_xlabel("Time (s)"); a.set_ylabel("Frequency (Hz)"); a.set_title(ttl, fontsize=10); a.grid(False)
ax[1].axvspan(clip.min()-0.05, clip.max()+0.05, color="red", alpha=.35)
ax[1].text(clip.max()+0.15, 35, f"clipped\n~{f_at(clip.min()):.0f}-{f_at(clip.max()):.0f} Hz", color="red", fontsize=8)
fig.tight_layout(); fig.savefig(OUT/"sweep_spectrograms.png"); plt.close(fig)
print(f"x4 first take: {len(clip)} clipped samples at {clip.min():.2f}-{clip.max():.2f} s (~{f_at(clip.min()):.0f}-{f_at(clip.max()):.0f} Hz), length {len(y4)/FS:.1f} s")

# 5. Fig. 5: all ten positions, 1/6-octave smoothed, with their power average
f, _ = mag(H["x1"][1]); m = (f >= 20) & (f <= 20000)
fig, ax = plt.subplots(figsize=(10, 4.6))
for c, p in zip(plt.cm.viridis(np.linspace(0, .9, len(POS))), POS):
    ax.semilogx(f[m], norm_db(f, smooth(f, H[p][3], 6))[m], lw=.9, color=c, label=p.split("_")[0].upper())
ax.semilogx(f[m], norm_db(f, smooth(f, avgP, 6))[m], lw=2.4, color="k", label="power average (unweighted)")
ax.set_xlim(20, 20000); ftick(ax, 20, 20000); ax.set_ylim(-60, 25)
ax.set_xlabel("Frequency (Hz)"); ax.set_ylabel("dB re 500-1500 Hz mean"); ax.legend(fontsize=7, ncol=4, loc="lower left")
fig.tight_layout(); fig.savefig(OUT/"positions_overlay.png"); plt.close(fig)
