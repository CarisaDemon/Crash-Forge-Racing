from pathlib import Path
import csv, math
from audio_preview import _decode_spu_adpcm
from instrument_map import DEFAULT_AUDIT_DIR, load_retail_catalog
from song_preview import ctr_note_pitch

root=Path(DEFAULT_AUDIT_DIR)
storage={}
with (root/'sample_storage_catalog.csv').open('r',encoding='utf-8-sig',newline='') as f:
    for row in csv.DictReader(f):
        if row.get('firstHwlOffset','').strip() and row.get('bytes','').strip():
            storage[int(row['spuIndex'])]=(int(row['firstHwlOffset']),int(row['bytes']))
hwl=(root/'KART.HWL').read_bytes()
c=load_retail_catalog()
cases=[(5,60),(7,40)]
for gid,note in cases:
    x=next(i for i in c.instruments if i.global_id==gid)
    off,size=storage[x.spu_index]
    pcm=_decode_spu_adpcm(hwl[off:off+size])
    pitch=ctr_note_pitch(x.base_pitch,note)
    # how many source PCM samples are traversed during first 250ms at 44.1k output
    src_count=max(1,min(len(pcm),int(44100*0.25*pitch/4096)))
    q=pcm[:src_count]
    rms=math.sqrt(sum(v*v for v in q)/len(q))
    eff=rms*(x.volume/255)
    print(gid,x.label,'note',note,'pitch',pitch,'src250',src_count,'rms',round(rms,1),'eff',round(eff,1),'db',round(20*math.log10(max(eff,1)/32768),2))
