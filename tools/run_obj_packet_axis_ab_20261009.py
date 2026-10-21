"""Native OBJ cached B3 screen-axis A/B, same build + 8 bots, no desktop input."""
from pathlib import Path
from bench_no_focus_20261009 import bench
import csv,statistics,time,re
GAME=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music')
DBG=GAME/'debug'
PERF=DBG/'perf'
EXE='ctr_native_pc_scale_obj_cache_20261009.exe'
OFF=DBG/'obj_packet_axis_cache.disable'
PROFILE=DBG/'renderbucket_profile.enable'
assert (GAME/EXE).exists()
assert not OFF.exists() and not PROFILE.exists(),'Unexpected active profiles'
try:
 for label,enabled in (('uncached',False),('cached',True)):
  last={d.name for d in PERF.iterdir() if d.is_dir()}
  if not enabled:OFF.write_text('1',encoding='ascii')
  PROFILE.write_text('1',encoding='ascii')
  print('OBJ_CACHE_A_B',label,'START',time.strftime('%H:%M:%S'),flush=True)
  try:bench(EXE,5000)
  finally:
   OFF.unlink(missing_ok=True)
   PROFILE.unlink(missing_ok=True)
  newer=[d for d in PERF.iterdir() if d.is_dir() and d.name not in last]
  if not newer:raise RuntimeError('Missing new stress logs for '+label)
  latest=max(newer,key=lambda p:p.stat().st_mtime)
  print('OBJ_CACHE_A_B_SESSION',label,latest.name,flush=True)
  with (latest/'frame_times.csv').open(encoding='utf8',errors='replace',newline='') as f:
   rows=[r for r in csv.DictReader(f)
      if r.get('level_id')=='13' and r.get('game_mode1')=='4194304'
      and r.get('bool_demo_mode')=='1' and r.get('loading_stage')=='-1']
  for key in ('total_ms','mainframe_execute_instances_ms','mainframe_level_geometry_ms','draw_otag_parse_ms','mainframe_effects_ms','triangles','draw_calls'):
   v=[float(row[key]) for row in rows if row.get(key)]
   if v:print('METRIC',label,key,'mean',round(statistics.mean(v),4),'n',len(v),flush=True)
  log=(latest/'runtime.log').read_text(encoding='utf8',errors='replace').splitlines()
  result=[l for l in log if '[PERF TEST] RESULT' in l]
  if result:print('BENCHMARK',label,result[-1],flush=True)
  profile=[l for l in log if '[RENDERBUCKET PROFILE]' in l]
  for key in ('obj','retail','dispatch'):
   ms=[float(v) for line in profile[-17:] for v in re.findall(r'\b'+key+r'=(\d+\.\d+)ms',line)]
   if ms:print('RENDERBUCKET_STAGE',label,key,'mean_last17_ms',round(statistics.mean(ms),4),flush=True)
finally:
 OFF.unlink(missing_ok=True)
 PROFILE.unlink(missing_ok=True)
 print('ALL_OBJ_AB_MARKERS_CLEANED',flush=True)
