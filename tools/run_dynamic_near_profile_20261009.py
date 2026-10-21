"""Native CTR dynamic-list near-vs-direct PS1 path profiling, full 5000 frames."""
from pathlib import Path
from bench_no_focus_20261009 import bench
import re,time
game=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music')
debug=game/'debug'
exe='ctr_native_dyn_near_20261009.exe'
marker=debug/'level_dynamic_face_subprofile.enable'
assert (game/exe).exists() and not marker.exists()
assert not any((debug/m).exists() for m in (
 'level_dynamic_subprofile.enable','level_pc_material_preview.enable',
 'level_pc_gpu_replace_stress.txt','perf.autorun','perf.exit_after_stress',
 'perf.stop_after_frames'))
known={x.name for x in (debug/'perf').iterdir() if x.is_dir()}
try:
 marker.write_text('1',encoding='ascii')
 print('DYN_NEAR_QA_STARTED',time.strftime('%H:%M:%S'),flush=True)
 bench(exe,5000)
 recent=[x for x in (debug/'perf').iterdir() if x.is_dir() and x.name not in known]
 assert recent,'No new stress session'
 session=max(recent,key=lambda x:x.stat().st_mtime)
 lines=(session/'runtime.log').read_text(encoding='utf8',errors='replace').splitlines()
 results=[s for s in lines if '[PERF TEST] RESULT frames=5000' in s]
 assert results,'Stress test incomplete'
 regex=re.compile(r'calls=(\d+) selectMs=([\d.]+) textureMs=([\d.]+) emitMs=([\d.]+) rejected=(\d+) failed=(\d+) directCalls=(\d+) nearCalls=(\d+) directMs=([\d.]+) nearMs=([\d.]+)')
 rows=[r for r in lines if '[DYN FACE PROFILE] calls=' in r]
 totals=[0.]*10
 samples=0
 for row in rows:
  match=regex.search(row)
  if match:
   samples+=1
   totals=[a+b for a,b in zip(totals,map(float,match.groups()))]
 assert samples>0,'No near/direct profile rows'
 calls,sel,uv,emit,rej,fail,dc,nc,dm,nm=totals
 print('DYN_NEAR_QA_RESULT',session.name,results[-1],flush=True)
 print('DYN_NEAR_QA_SAMPLES',int(calls),'REJECTED',int(rej),'DIRECT',int(dc),'NEAR',int(nc),'FAILED',int(fail),flush=True)
 print('DYN_NEAR_QA_TIMING_MS','DIRECT',round(dm,3),'NEAR',round(nm,3),'SELECT',round(sel,3),'TEXTURE',round(uv,3),flush=True)
 print('DYN_NEAR_QA_AVERAGE_US','DIRECT',round(1000*dm/max(1,dc),4),'NEAR',round(1000*nm/max(1,nc),4),flush=True)
 print('DYN_NEAR_QA_EMIT_PERCENT','DIRECT',round(dm/max(dm+nm,0.001)*100,1),'NEAR',round(nm/max(dm+nm,0.001)*100,1),flush=True)
 report=debug/'pc_dynamic_near_profile_20261009.txt'
 report.write_text('Session '+session.name+'\n'+'\n'.join(rows)+'\n',encoding='utf-8')
 print('DYN_NEAR_QA_REPORT',report,flush=True)
finally:
 marker.unlink(missing_ok=True)
 print('DYN_NEAR_QA_MARKER_CLEANED',flush=True)
