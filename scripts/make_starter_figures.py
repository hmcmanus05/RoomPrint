"""Measurement figures for the report: Figs. 4, 5, 7, 11 and 12, made from data/raw/ (12/5 set).
Run from the project folder:  python3 scripts/make_starter_figures.py   (or scripts/make_all.py)
Method (Section IV): sweep resampled 48k->44.1k (147/160), regularized FFT deconvolution
(lambda = 1e-3 max|X|^2), trim -5/+500 ms around the direct sound, power-domain octave smoothing,
normalized to the 500-1500 Hz mean.
Report figures written: sweep_spectrograms (Fig. 4), positions_overlay (Fig. 5),
starter_decay_t60 (Fig. 7), starter_spectrograms_retake (Fig. 11), starter_smoothing_compare (Fig. 12).
starter_ir_window.png is also written but is not in the final report. The other starter_*.png files are early drafts not used in the report."""
import numpy as np, soundfile as sf, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.signal import resample_poly, spectrogram, freqz, tf2zpk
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

# 2. impulse response + window, and log view showing distortion products
h, hw, k, _ = H["x4_t2"]; t = (np.arange(len(h)) - k)/FS*1e3
fig, ax = plt.subplots(1, 2, figsize=(11, 3.6))
sel = (t > -50) & (t < 600)
ax[0].plot(t[sel], h[sel]/np.max(np.abs(h)), lw=.7, color="C0")
ax[0].axvspan(-5, 500, color="C1", alpha=.12, label="analysis window (-5 to +500 ms)")
ax[0].set_xlabel("Time relative to direct sound (ms)"); ax[0].set_ylabel("Normalized amplitude"); ax[0].legend(loc="upper right", fontsize=8)
pre = int(1.5*FS); hr = np.roll(h, pre - k); tr = (np.arange(len(hr)) - pre)/FS*1e3  # negative time wraps to the array end
sel = (tr > -1500) & (tr < 1000)
ax[1].plot(tr[sel], 20*np.log10(np.abs(hr[sel])/np.max(np.abs(h))+1e-9), lw=.4, color="C0")
ax[1].axvspan(-5, 500, color="C1", alpha=.12); ax[1].set_ylim(-110, 5)
ax[1].set_xlabel("Time relative to direct sound (ms)"); ax[1].set_ylabel("Level (dB re peak)")
fig.tight_layout(); fig.savefig(OUT/"starter_ir_window.png"); plt.close(fig)

# 3. smoothing comparison (tunable parameter)
f, P = mag(H["x4_t2"][1]); m = (f >= 20) & (f <= 2000)
fig, ax = plt.subplots(figsize=(9, 3.8))
ax.semilogx(f[m], norm_db(f, P)[m], lw=.5, color="0.7", label="raw")
ax.semilogx(f[m], norm_db(f, smooth(f, P, 6))[m], lw=1.4, color="C0", label="1/6 octave")
ax.semilogx(f[m], norm_db(f, smooth(f, P, 3))[m], lw=1.4, color="C3", label="1/3 octave")
ax.set_xlim(20, 2000); ftick(ax, 20, 2000); ax.set_ylim(-35, 25); ax.set_xlabel("Frequency (Hz)"); ax.set_ylabel("dB re 500-1500 Hz mean"); ax.legend(fontsize=8)
fig.tight_layout(); fig.savefig(OUT/"starter_smoothing_compare.png"); plt.close(fig)

# 4. Schroeder backward integration -> T60 (average of positions, broadband, from full IR)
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

# 5. illustrative peaking biquad at the largest bass peak of the average + pole-zero plot
f, _ = mag(H["x1"][1]); A6 = norm_db(f, smooth(f, avgP, 6))
b_ = (f >= 60) & (f <= 200); f0 = f[b_][np.argmax(A6[b_])]; G, Q, fsr = -8.0, 4.0, 47991
A = 10**(G/40); w0 = 2*np.pi*f0/fsr; al = np.sin(w0)/(2*Q)
bq = np.array([1+al*A, -2*np.cos(w0), 1-al*A]); aq = np.array([1+al/A, -2*np.cos(w0), 1-al/A]); bq, aq = bq/aq[0], aq/aq[0]
w, Hb = freqz(bq, aq, worN=np.logspace(np.log10(10), np.log10(20000), 2000), fs=fsr)
z, pz, _ = tf2zpk(bq, aq)
fig, ax = plt.subplots(1, 2, figsize=(11, 3.8), gridspec_kw={"width_ratios": [1.6, 1]})
ax[0].semilogx(w, 20*np.log10(np.abs(Hb)), color="C2", lw=1.5)
ax[0].set_xlim(20, 2000); ftick(ax[0], 20, 2000); ax[0].set_xlabel("Frequency (Hz)"); ax[0].set_ylabel("Gain (dB)")
th = np.linspace(0, 2*np.pi, 400); ax[1].plot(np.cos(th), np.sin(th), "k", lw=.6)
ax[1].plot(z.real, z.imag, "o", mfc="none", color="C0", ms=8, label="zeros")
ax[1].plot(pz.real, pz.imag, "x", color="C3", ms=8, label="poles")
ax[1].set_xlim(0.97, 1.005); ax[1].set_ylim(-0.03, 0.03); ax[1].set_aspect("equal"); ax[1].legend(fontsize=8)
ax[1].set_xlabel("Re(z)"); ax[1].set_ylabel("Im(z)")
fig.tight_layout(); fig.savefig(OUT/"starter_biquad_example.png"); plt.close(fig)

# 6. predicted effect of that one biquad on the average (bass band)
_, Hf = freqz(bq, aq, worN=f, fs=fsr); m = (f >= 20) & (f <= 500)
fig, ax = plt.subplots(figsize=(9, 3.8))
ax.semilogx(f[m], A6[m], color="k", lw=1.6, label="measured average (1/6 oct)")
ax.semilogx(f[m], 20*np.log10(np.abs(Hf[m])), color="C2", lw=1.2, label="one peaking biquad")
ax.semilogx(f[m], A6[m] + 20*np.log10(np.abs(Hf[m])), color="C0", lw=1.6, label="predicted corrected")
ax.axhline(0, color="0.5", lw=.8, ls=":"); ax.set_xlim(20, 500); ftick(ax, 20, 500); ax.set_ylim(-30, 20)
ax.set_xlabel("Frequency (Hz)"); ax.set_ylabel("dB re 500-1500 Hz mean"); ax.legend(fontsize=8)
fig.tight_layout(); fig.savefig(OUT/"starter_predicted_correction.png"); plt.close(fig)
# 7. before/after template: greedy cut-only design (Q=4, max -10 dB) on the average, applied to every position
def peq(f0, G, Q=4.0, fsr=47991):
    A = 10**(G/40); w0 = 2*np.pi*f0/fsr; al = np.sin(w0)/(2*Q)
    b = np.array([1+al*A, -2*np.cos(w0), 1-al*A]); a = np.array([1+al/A, -2*np.cos(w0), 1-al/A]); return b/a[0], a/a[0]
cur = A6.copy(); corr = np.zeros_like(f); band = (f >= 80) & (f <= 300); secs = []
for _ in range(4):
    i = np.argmax(np.where(band, cur, -99)); ex = cur[i]
    if ex < 2: break
    b, a = peq(f[i], -min(ex, 10)); _, Hs = freqz(b, a, worN=f, fs=47991); g = 20*np.log10(np.abs(Hs))
    cur += g; corr += g; secs.append((f[i], -min(ex, 10)))
mb = (f >= 80) & (f <= 400)
rms = lambda d: np.sqrt(np.mean(d[mb]**2))
before = [rms(norm_db(f, smooth(f, H[p][3], 6))) for p in POS]; after = [rms(norm_db(f, smooth(f, H[p][3], 6)) + corr) for p in POS]
fig, ax = plt.subplots(1, 2, figsize=(12, 4), gridspec_kw={"width_ratios": [1.5, 1]})
m = (f >= 20) & (f <= 1000)
for p in POS:
    d = norm_db(f, smooth(f, H[p][3], 6)); ax[0].semilogx(f[m], d[m], color="0.75", lw=.5); ax[0].semilogx(f[m], (d+corr)[m], color="C0", lw=.5, alpha=.35)
ax[0].semilogx(f[m], A6[m], "k", lw=1.8, label="average, uncorrected")
ax[0].semilogx(f[m], (A6+corr)[m], color="C0", lw=1.8, label="average, corrected (predicted)")
ax[0].axhline(0, color="C3", lw=1, ls="--", label="target (flat)"); ax[0].axvspan(80, 300, color="C2", alpha=.08, label="correction band")
ax[0].set_xlim(20, 1000); ftick(ax[0], 20, 1000); ax[0].set_ylim(-30, 20); ax[0].set_xlabel("Frequency (Hz)"); ax[0].set_ylabel("dB re 500-1500 Hz mean"); ax[0].legend(fontsize=7, loc="lower right")
ix = np.arange(len(POS)); ax[1].bar(ix-.2, before, .4, color="0.6", label="uncorrected"); ax[1].bar(ix+.2, after, .4, color="C0", label="corrected (predicted)")
ax[1].set_xticks(ix); ax[1].set_xticklabels([p.split("_")[0].upper() for p in POS], fontsize=8); ax[1].set_ylabel("RMS deviation from target, 80-400 Hz (dB)"); ax[1].legend(fontsize=7)
fig.tight_layout(); fig.savefig(OUT/"starter_before_after_template.png"); plt.close(fig)
print("sections:", [(round(a), round(b, 1)) for a, b in secs], "mean RMS before/after:", round(np.mean(before), 1), round(np.mean(after), 1))
print(f"f0={f0:.1f} Hz  T60 median={T60:.2f} s  ({', '.join(f'{v:.2f}' for v in T60s)})")

# 8. Fig. 4: played sweep vs. the clipped first take at position 4 (x4_take1_clipped.wav, replaced by x4_t2.wav)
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

# 9. Fig. 5: all ten positions, 1/6-octave smoothed, with their power average
f, _ = mag(H["x1"][1]); m = (f >= 20) & (f <= 20000)
fig, ax = plt.subplots(figsize=(10, 4.6))
for c, p in zip(plt.cm.viridis(np.linspace(0, .9, len(POS))), POS):
    ax.semilogx(f[m], norm_db(f, smooth(f, H[p][3], 6))[m], lw=.9, color=c, label=p.split("_")[0].upper())
ax.semilogx(f[m], norm_db(f, smooth(f, avgP, 6))[m], lw=2.4, color="k", label="power average (unweighted)")
ax.set_xlim(20, 20000); ftick(ax, 20, 20000); ax.set_ylim(-60, 25)
ax.set_xlabel("Frequency (Hz)"); ax.set_ylabel("dB re 500-1500 Hz mean"); ax.legend(fontsize=7, ncol=4, loc="lower left")
fig.tight_layout(); fig.savefig(OUT/"positions_overlay.png"); plt.close(fig)
