"""Before/after analysis of the post-filter measurements (data/raw/post/x1..x10.wav, 12/8).
Run from the project root: python3 scripts/analyze_post.py
Levels are matched per position on 1.5-8 kHz (the filter is flat there; the board was not in the
chain for the 12/5 takes). Prints the filter effect at each section and RMS error to target
(before / predicted / measured), and saves figures/measured_*.png."""
import sys, os, numpy as np, soundfile as sf, json, csv
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import roomlib as rl
from scipy.signal import sosfreqz
import glob
post={'x%d'%i: 'data/raw/post/x%d.wav'%i for i in range(1,11)}
x=rl.sweep()
def resp(y):
    y=y if y.ndim==1 else y[:,0]
    h=rl.deconv(y,x); hw,k=rl.window(h); f,P=rl.power_spectrum(hw); return f,P,h,k
sos=np.loadtxt('data/filter/sos_48k.csv',delimiter=',',skiprows=1)
res={}
for i in range(1,11):
    p='x%d'%i; pre='x4_t2' if p=='x4' else p
    f,Pa,ha,ka=resp(rl.load(pre)); _,Pb,hb,kb=resp(sf.read(post[p])[0])
    S=lambda P,n: rl.smooth(f,P,n)
    d=10*np.log10(S(Pb,6)/S(Pa,6))
    hi=(f>=1500)&(f<=8000); off=np.median(d[hi])
    # also channel diff in post
    yb=sf.read(post[p])[0]; chd=20*np.log10(np.std(yb[:,1])/np.std(yb[:,0])) if yb.shape[1]>1 else 0
    res[p]=dict(f=f,d=d,off=off,Pa=Pa,Pb=Pb,ka=ka,kb=kb,chd=chd)
f=res['x1']['f']
_,H=sosfreqz(sos,worN=f,fs=48000); des=20*np.log10(np.abs(H)+1e-12)
fc=[91.8,127.3,187.9,416.4]
print('pos  offset(1.5-8k)  delay pre/post(ms)  ch R-L(dB)  | measured-offset at sections  | designed')
for p,r in res.items():
    vals=[np.interp(c,f,r['d'])-r['off'] for c in fc]
    print(p, round(r['off'],1), round(r['ka']/44.1,1), round(r['kb']/44.1,1), round(r['chd'],1), [round(v,1) for v in vals], [round(np.interp(c,f,des),1) for c in fc])
# avg delta minus offset vs design on bands
D=(dict(res={k:dict(d=v['d'],off=v['off'],Pa=v['Pa'],Pb=v['Pb']) for k,v in res.items()},f=f,des=des))

from scipy.signal import freqz
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
res=D['res']; f=D['f']
w,_=rl.weights(); POS=['x%d'%i for i in range(1,11)]
sos=np.loadtxt('data/filter/sos_48k.csv',delimiter=',',skiprows=1)
fg=np.geomspace(20,20000,900); I=lambda y: np.interp(fg,f,y)
C=20*np.log10(np.abs(sosfreqz(sos,worN=fg,fs=48000)[1]))
Pa=sum(wi*res[p]['Pa'] for wi,p in zip(w,POS))/w.sum()
Pb=sum(wi*res[p]['Pb']*10**(-res[p]['off']/10) for wi,p in zip(w,POS))/w.sum()   # level-aligned
m=(f>=500)&(f<=1500); norm=np.mean(Pa[m])
A6=I(10*np.log10(rl.smooth(f,Pa,6)/norm)); B6=I(10*np.log10(rl.smooth(f,Pb,6)/norm))
A1=I(10*np.log10(rl.smooth(f,Pa,1)/norm)); B1=I(10*np.log10(rl.smooth(f,Pb,1)/norm))
def lowshelf_db(f,G,fc,fs=48000):
    A=10**(G/40); w0=2*np.pi*fc/fs; al=np.sin(w0)/2*np.sqrt(2); c=np.cos(w0); sA=2*np.sqrt(A)*al
    b=np.array([A*((A+1)-(A-1)*c+sA),2*A*((A-1)-(A+1)*c),A*((A+1)-(A-1)*c-sA)]); a=np.array([(A+1)+(A-1)*c+sA,-2*((A-1)+(A+1)*c),(A+1)+(A-1)*c-sA])
    return 20*np.log10(np.abs(freqz(b/a[0],a/a[0],worN=f,fs=fs)[1]))
ref=np.mean(A6[(fg>=400)&(fg<=2000)])
tgt=ref+lowshelf_db(fg,6,105)-1.5*np.log2(np.maximum(fg/2000,1))
band=(fg>=70)&(fg<=300); band2=(fg>300)&(fg<=5000)
rms=lambda d: float(np.sqrt(np.mean(d**2)))
def err(r,Cc): return np.where(r-tgt>0, r+Cc-tgt, np.minimum(Cc,0))
# measured "after": error = room-after minus target; uncorrectable dips: use same rule with before-response
def errm(before,after): return np.where(before-tgt>0, after-tgt, np.minimum(after-before,0))
print('weighted avg     before  predicted  measured')
print('bass (1/6 oct)  %6.1f %9.1f %9.1f'%(rms(err(A6,0*fg)[band]),rms(err(A6,C)[band]),rms(errm(A6,B6)[band])))
print('mids (1 oct)    %6.1f %9.1f %9.1f'%(rms((A1-tgt)[band2]),rms((A1+C-tgt)[band2]),rms((B1-tgt)[band2])))
eff=B6-A6
for c in [91.8,127.3,187.9,416.4]: print(c,'designed %.1f measured avg %.1f'%(np.interp(c,fg,C),np.interp(c,fg,eff)))
print('rms(meas effect - design) 60-1000 Hz: %.1f dB'%rms((eff-C)[(fg>=60)&(fg<=1000)]))
print('rms 1-10k:',rms((eff-C)[(fg>=1000)&(fg<=10000)]))
# per position bass
print('pos before predicted measured (bass) | mids')
for p in POS:
    a6=I(10*np.log10(rl.smooth(f,res[p]['Pa'],6)/norm)); b6=I(10*np.log10(rl.smooth(f,res[p]['Pb']*10**(-res[p]['off']/10),6)/norm))
    a1=I(10*np.log10(rl.smooth(f,res[p]['Pa'],1)/norm)); b1=I(10*np.log10(rl.smooth(f,res[p]['Pb']*10**(-res[p]['off']/10),1)/norm))
    print(p,'%.1f %.1f %.1f | %.1f %.1f %.1f'%(rms(err(a6,0*fg)[band]),rms(err(a6,C)[band]),rms(errm(a6,b6)[band]),rms((a1-tgt)[band2]),rms((a1+C-tgt)[band2]),rms((b1-tgt)[band2])))
# figures
def ax_fmt(ax):
    ax.set_xscale('log'); ax.set_xlim(20,20000); ax.set_xticks([20,50,100,200,500,1000,2000,5000,10000,20000]); ax.set_xticklabels(['20','50','100','200','500','1k','2k','5k','10k','20k']); ax.minorticks_off(); ax.grid(alpha=.3); ax.set_xlabel('Frequency (Hz)')
fig,ax=plt.subplots(figsize=(9,4)); ax.plot(fg,eff,lw=1.6,label='Measured (after - before), weighted average'); ax.plot(fg,C,'--k',lw=1.4,label='Designed cascade')
for c in [91.8,127.3,187.9,416.4]: ax.axvline(c,color='0.6',ls=':',lw=1)
ax_fmt(ax); ax.set_ylim(-15,5); ax.set_ylabel('Gain (dB)'); ax.legend(loc='lower right',frameon=False); fig.tight_layout(); fig.savefig('figures/measured_filter_effect.png',dpi=150)
fig,ax=plt.subplots(figsize=(9,4)); ax.plot(fg,A6,lw=1.2,label='Before'); ax.plot(fg,B6,lw=1.2,label='After (measured)'); ax.plot(fg,A6+C,':',color='0.4',lw=1.2,label='After (predicted)'); ax.plot(fg,tgt,'--k',lw=1.4,label='Target')
ax.axvspan(70,300,color='0.92',zorder=0); ax.axvspan(300,5000,color='0.96',zorder=0)
ax_fmt(ax); ax.set_ylabel('Level (dB)'); ax.set_ylim(-40,15); ax.legend(loc='lower left',frameon=False,ncol=2); fig.tight_layout(); fig.savefig('figures/measured_before_after.png',dpi=150)

# per-position error bars
rows=[]
for p in POS:
    a6=I(10*np.log10(rl.smooth(f,res[p]['Pa'],6)/norm)); b6=I(10*np.log10(rl.smooth(f,res[p]['Pb']*10**(-res[p]['off']/10),6)/norm))
    a1=I(10*np.log10(rl.smooth(f,res[p]['Pa'],1)/norm)); b1=I(10*np.log10(rl.smooth(f,res[p]['Pb']*10**(-res[p]['off']/10),1)/norm))
    rows.append([rms(err(a6,0*fg)[band]),rms(err(a6,C)[band]),rms(errm(a6,b6)[band]),rms((a1-tgt)[band2]),rms((a1+C-tgt)[band2]),rms((b1-tgt)[band2])])
rows=np.array(rows); x=np.arange(10)
fig,axs=plt.subplots(1,2,figsize=(10,3.6),sharey=True)
for ax,o,t in [(axs[0],0,'Bass, 70-300 Hz'),(axs[1],3,'Mids, 300-5000 Hz')]:
    for j,(lab,col) in enumerate([('Before','#1f77b4'),('Predicted','#bbbbbb'),('Measured','#ff7f0e')]):
        ax.bar(x+(j-1)*0.27,rows[:,o+j],0.27,label=lab,color=col)
    ax.set_xticks(x); ax.set_xticklabels([str(i) for i in range(1,11)]); ax.set_xlabel('Position'); ax.set_title(t,fontsize=10); ax.grid(axis='y',alpha=.3)
axs[0].set_ylabel('RMS error to target (dB)'); axs[1].legend(frameon=False)
fig.tight_layout(); fig.savefig('figures/measured_error_per_position.png',dpi=150)
print(fig.get_size_inches()*150)
