"""Benchmark compare normalized by comparable Oxide 8-bot scene complexity."""
from collections import defaultdict
from pathlib import Path
import csv,statistics,sys
ROOT=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\debug\perf')
COLS=['total_ms','mainframe_level_geometry_ms','level_draw_ovr_ms',
      'mainframe_execute_instances_ms','mainframe_effects_ms','render_submit_ms',
      'draw_otag_parse_ms','gpu_frame_ms_latest','triangles','draw_calls','gpu_splits']
def collect(name):
    out=defaultdict(list);rows=[]
    with (ROOT/name/'frame_times.csv').open(encoding='utf-8',errors='replace',newline='',buffering=4*1024*1024) as f:
        for r in csv.DictReader(f):
            if (r['level_id'],r['game_mode1'],r['loading_stage'],r['bool_demo_mode'])!=('13','4194304','-1','1'):continue
            v=tuple(float(r[k]) for k in COLS)
            rows.append(v)
            key=(int(v[8]//250),int(v[9]//25),int(v[10]//20))
            out[key].append(v)
    if not rows:raise ValueError('No stress rows for '+name)
    times=[v[0] for v in rows]
    print('RAW',name,'frames',len(rows),'fps',round(1000/statistics.fmean(times),2),
          'avgtri',round(statistics.fmean(v[8] for v in rows),1),
          'drawcalls',round(statistics.fmean(v[9] for v in rows),1),flush=True)
    return out,rows
a,aa=collect(sys.argv[1]);b,bb=collect(sys.argv[2])
bins={k:min(len(a[k]),len(b[k])) for k in a.keys()&b.keys() if min(len(a[k]),len(b[k]))>=20}
w=sum(bins.values())
print('MATCHED',len(bins),'bins',w,'weighted frames',round(w/len(bb)*100,1),'pct_of_new')
if not w:sys.exit(2)
for i,k in enumerate(COLS):
    va=sum(statistics.fmean(v[i] for v in a[key])*m for key,m in bins.items())/w
    vb=sum(statistics.fmean(v[i] for v in b[key])*m for key,m in bins.items())/w
    pct=(vb/va-1)*100 if va else 0
    print(k,'before',round(va,4),'after',round(vb,4),'change_pct',round(pct,2),flush=True)
