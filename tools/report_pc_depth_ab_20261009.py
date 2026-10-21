from pathlib import Path
import csv,statistics
g=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\debug\perf')
sessions=[('retail_ot','2026-10-09_16-07-08_v2.0.8'),('gte_depth','2026-10-09_16-08-03_v2.0.8')]
for label,folder in sessions:
 path=g/folder/'frame_times.csv'
 with path.open(encoding='utf8',errors='replace',newline='') as f:
  rows=[x for x in csv.DictReader(f) if x.get('level_id')=='13' and x.get('game_mode1')=='4194304' and x.get('bool_demo_mode')=='1' and x.get('loading_stage')=='-1']
 print('MODE',label,'ROWS',len(rows))
 for fld in ('total_ms','mainframe_level_geometry_ms','mainframe_execute_instances_ms','render_submit_ms','draw_otag_parse_ms','draw_all_splits_ms','depth_state_changes','triangles','draw_calls','gpu_frame_ms_latest'):
  vals=[float(row[fld]) for row in rows if row.get(fld)]
  if vals:print('  ',fld,'mean',round(statistics.mean(vals),4),'p95',round(sorted(vals)[int(len(vals)*.95)],4),'total',round(sum(vals),1))
