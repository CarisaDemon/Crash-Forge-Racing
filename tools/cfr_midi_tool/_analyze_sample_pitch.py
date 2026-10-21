import numpy as np
from instrument_map import load_retail_catalog, DEFAULT_AUDIT_DIR
from song_preview import _get_sample

def estimate(x, rate=44100):
    x=np.asarray(x,dtype=float)
    x=x[:min(len(x),rate)]
    if len(x)<1024:return 0
    x=x-np.mean(x)
    # autocorrelation via FFT
    n=1
    while n<2*len(x): n*=2
    spec=np.fft.rfft(x,n=n)
    ac=np.fft.irfft(spec*np.conj(spec),n=n)[:len(x)]
    lo=int(rate/1500); hi=min(len(ac)-1,int(rate/30))
    # bias normalization
    ac=ac/(np.arange(len(ac),0,-1))
    lag=lo+int(np.argmax(ac[lo:hi]))
    return rate/lag

c=load_retail_catalog()
for gid in [5,7]:
    i=next(x for x in c.instruments if x.global_id==gid)
    s=_get_sample(i.spu_index, DEFAULT_AUDIT_DIR)
    f=estimate(s.pcm)
    print(gid,c.instrument_display(gid),'rawFund',f,'base',i.base_pitch,'meta',i.midi_pitch,'at60',f*i.base_pitch/4096)
