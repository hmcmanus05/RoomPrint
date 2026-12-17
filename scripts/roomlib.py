"""Shared measurement helpers: load 12/5 takes, deconvolve, window, smooth (method per README/outline)."""
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
from pathlib import Path
R = Path("data/raw"); FS = 44100
POS = ["x1","x2","x3","x4_t2","x5","x6","x7","x8","x9","x10"]

def sweep():
    x, fs = sf.read(R/"room_sweep.wav"); x = x if x.ndim == 1 else x[:, 0]
    return resample_poly(x, 147, 160)            # 48 kHz -> 44.1 kHz to match the recordings

def load(name):
    y, fs = sf.read(R/f"{name}.wav"); assert fs == FS; return y[:, 0] if y.ndim > 1 else y

def deconv(y, x):
    N = 1 << int(np.ceil(np.log2(len(x) + len(y))))
    X, Y = np.fft.rfft(x, N), np.fft.rfft(y, N)
    lam = 1e-3*np.max(np.abs(X)**2)
    return np.fft.irfft(Y*np.conj(X)/(np.abs(X)**2 + lam), N)

def window(h, pre=0.005, post=0.5):
    k = int(np.argmax(np.abs(h))); n0 = int(pre*FS)
    return np.roll(h, n0 - k)[:n0 + int(post*FS)], k

def power_spectrum(hw, nfft=1 << 17):
    H = np.fft.rfft(hw, nfft); return np.fft.rfftfreq(nfft, 1/FS), np.abs(H)**2

def smooth(f, P, frac):
    """Power average over a 1/frac-octave band centred on each bin."""
    c = np.concatenate([[0], np.cumsum(P)]); df = f[1]-f[0]
    lo = np.clip(np.floor(f*2**(-1/(2*frac))/df).astype(int), 0, len(P)-1)
    hi = np.clip(np.ceil(f*2**(1/(2*frac))/df).astype(int)+1, 1, len(P))
    return (c[hi]-c[lo])/np.maximum(hi-lo, 1)

def db_re(f, P, lo=500, hi=1500):
    m = (f >= lo) & (f <= hi); return 10*np.log10(P/np.mean(P[m]))

def measure_all():
    x = sweep(); out = {}
    for p in POS:
        h = deconv(load(p), x); hw, k = window(h); f, P = power_spectrum(hw); out[p] = dict(h=h, k=k, hw=hw, P=P)
    return f, out

def weights():
    p = R/"weights.csv"
    if p.exists():
        import csv; w = {r["pos"]: float(r["weight"]) for r in csv.DictReader(open(p))}
        missing = [q for q in POS if q not in w and q.split("_")[0] not in w]
        if missing: raise ValueError(f"weights.csv has no weight for {missing}")
        return np.array([w.get(q, w.get(q.split("_")[0])) for q in POS]), True
    return np.ones(len(POS)), False
