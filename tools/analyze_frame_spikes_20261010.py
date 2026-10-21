"""Crash Forge slow-frame attribution across comprehensive QA stress runs."""
from pathlib import Path
import csv,json,collections,statistics
root=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\debug\perf')
sha='a7648c53e678d3f90a8a403963ec2b5b18e7f17ce96c330936759750ffa536b8'
out=[]
for meta in sorted(root.glob('*/full_profile_data.json')):
 try:x=json.loads(meta.read_text(encoding='utf8'))
 except:continue
 if x.get('exe_sha256')!=sha:continue
 path=meta.parent/'frame_times.csv'
 rows=[]
 with path.open(encoding='utf8',errors='replace',newline='') as file:
  for row in csv.DictReader(file):
   if row.get('level_id')=='13' and row.get('game_mode1')=='4194304' and row.get('bool_demo_mode')=='1' and row.get('loading_stage')=='-1':
    rows.append(row)
 if not rows:continue
 out.append(f'RUN {meta.parent.name} ablation_mask={x["ablated_parts_mask"]} measured_frames={len(rows)}')
 for threshold,label in [(5,'BELOW_200_FPS'),(8.333,'BELOW_120_FPS'),(16.667,'BELOW_60_FPS')]:
  slow=[r for r in rows if float(r['total_ms'])>threshold]
  pct=100*len(slow)/len(rows)
  counter=collections.Counter(r['dominant_bucket'] for r in slow)
  causes=', '.join(f'{k}:{v}' for k,v in counter.most_common(8))
  out.append(f' {label}: {len(slow)} frames ({pct:.2f}%); largest stage: {causes}')
  if threshold==8.333 and slow:
   names=['mainframe_level_geometry_ms','mainframe_execute_instances_ms','mainframe_effects_ms','render_submit_ms','swap_window_ms']
   out.append('  WHEN_BELOW_120_FPS (different nested/disjoint timers): ' + ', '.join(f'{k}={statistics.fmean(float(r[k]) for r in slow):.3f}ms' for k in names))
 out.append('')
dest=root/'FULL_FRAME_SPIKE_ANALYSIS_20261010.txt'
dest.write_text('\n'.join(out)+'\n',encoding='utf8')
print('WROTE',dest)
print('\n'.join(out))
