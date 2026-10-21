"""Read existing perf CSV to find renderer GPU upload vs parser/driver stalls."""
from pathlib import Path
import csv,statistics
d=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\debug\perf')
recent=['2026-10-10_00-11-13_v2.0.8','2026-10-10_00-12-19_v2.0.8','2026-10-10_00-13-18_v2.0.8']
keys=['total_ms','renderer_vertex_upload_ms','renderer_draw_triangles_ms',
      'draw_otag_parse_ms','draw_all_splits_ms','render_submit_ms',
      'swap_window_ms','mainframe_effects_ms','mainframe_queue_instances_ms',
      'mainframe_execute_instances_ms','mainframe_level_geometry_ms',
      'gpu_frame_ms_latest']
for name in recent:
 p=d/name/'frame_times.csv'
 if not p.is_file():continue
 vals={k:[] for k in keys}
 with p.open(newline='',encoding='utf-8') as f:
  for row in csv.DictReader(f):
   if float(row.get('triangles','0') or 0)<4700:continue
   if float(row.get('draw_calls','0') or 0)<145:continue
   for k in keys:
    vals[k].append(float(row[k] or 0))
 print('SESSION',name,'GAMEPLAY_FRAMES',len(vals['total_ms']),flush=True)
 for k in keys:
  a=vals[k]
  if len(a)<50:continue
  a.sort()
  print(k,'avg=',round(statistics.mean(a),5),'p95=',round(a[int(len(a)*.95)],4),
        'p99=',round(a[int(len(a)*.99)],4),flush=True)
