from pathlib import Path
import csv, math
from audio_preview import _decode_spu_adpcm
from instrument_map import DEFAULT_AUDIT_DIR, load_retail_catalog

root=Path(DEFAULT_AUDIT_DIR)
storage={}
with (root/'sample_storage_catalog.csv').open('r',encoding='utf-8-sig',newline='') as f:
    for row in csv.DictReader(f):
        if row.get('firstHwlOffset','').strip() and row.get('bytes','').strip():
            storage[int(row['spuIndex'])]=(int(row['firstHwlOffset']),int(row['bytes']))
hwl=(root/'KART.HWL').read_bytes()
c=load_retail_catalog()
for gid in [5,7]:
    x=next(i for i in c.instruments if i.global_id==gid)
    off,size=storage[x.spu_index]
    pcm=_decode_spu_adpcm(hwl[off:off+size])
    peak=max(abs(v) for v in pcm)
    rms=math.sqrt(sum(v*v for v in pcm)/max(1,len(pcm)))
    print(gid,c.instrument_display(gid),'vol',x.volume,'len',len(pcm),'peak',peak,'rms',round(rms,2),'rms_db',round(20*math.log10(max(rms,1)/32768),2))
