from pathlib import Path
import csv,sys,collections
base=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\debug\perf')
path=base/sys.argv[1]/'frame_times.csv'
cnt=0;tot=collections.defaultdict(float)
with path.open(encoding='utf-8',errors='replace',newline='',buffering=2**20) as f:
  rd=csv.DictReader(f)
  for r in rd:
    if r['level_id']!='13' or r['game_mode1']!='4194304' or r['bool_demo_mode']!='1' or r['loading_stage']!='-1':continue
    cnt+=1
    for k,v in r.items():
      if k.endswith('_ms') and v:
        try:tot[k]+=float(v)
        except:pass
print('STRESS_FRAMES',cnt)
for k,v in sorted(tot.items(),key=lambda kv:-kv[1])[:38]:
  print(f'{k}: {v/cnt:.4f}ms ({100*(v/cnt)/(tot["total_ms"]/cnt):.1f}% of frame)')
