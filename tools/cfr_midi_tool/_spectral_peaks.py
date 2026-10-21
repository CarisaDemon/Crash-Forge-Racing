import numpy as np
from instrument_map import load_retail_catalog, DEFAULT_AUDIT_DIR
from song_preview import _get_sample
c=load_retail_catalog()
for gid in [5,7]:
 i=next(x for x in c.instruments if x.global_id==gid)
 x=_get_sample(i.spu_index,DEFAULT_AUDIT_DIR).pcm.astype(float)
 x=x[:min(len(x),44100)]
 x=x-np.mean(x)
 w=np.hanning(len(x)); sp=np.abs(np.fft.rfft(x*w)); f=np.fft.rfftfreq(len(x),1/44100)
 inds=np.argpartition(sp[1:],-12)[-12:]+1
 inds=inds[np.argsort(sp[inds])[::-1]]
 print('\n',gid,c.instrument_display(gid),'base',i.base_pitch,'meta',i.midi_pitch)
 print([(round(float(f[j]),2),round(float(sp[j]),2)) for j in inds[:12]])
