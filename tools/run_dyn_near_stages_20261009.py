"""Measure midpoint GTE versus recursive subdivision/OT, auto 8-bot stress, no desktop input."""
from pathlib import Path
from bench_no_focus_20261009 import bench
import time, re
game=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music')
d=game/'debug'
exe='ctr_native_dyn_stages_20261009.exe'
marker=d/'level_dynamic_near_stages.enable'
assert (game/exe).exists(), 'QA EXE absent'
assert not marker.exists(), 'Concurrent stage marker present'
assert not any((d/x).exists() for x in (
 'level_dynamic_face_subprofile.enable','level_dynamic_subprofile.enable',
 'level_pc_gpu_replace_stress.txt','level_pc_material_preview.enable',
 'perf.autorun','perf.exit_after_stress','perf.stop_after_frames'))
seen={p.name for p in (d/'perf').iterdir() if p.is_dir()}
try:
 marker.write_text('1',encoding='ascii')
 print('DYNAMIC_NEAR_STAGES_START',time.strftime('%H:%M:%S'),flush=True)
 bench(exe,5000)
 new=[p for p in (d/'perf').iterdir() if p.is_dir() and p.name not in seen]
 assert new, 'Missing new perf session'
 session=max(new,key=lambda p:p.stat().st_mtime)
 logs=(session/'runtime.log').read_text(encoding='utf8',errors='replace').splitlines()
 result=[line for line in logs if '[PERF TEST] RESULT frames=5000' in line]
 assert result,'Incomplete 5000 frame stress'
 pattern=re.compile(r'rootCalls=(\d+) midpointMs=([\d.]+) dispatchMs=([\d.]+) setupMs=([\d.]+) failed=(\d+) nonzeroMask=(\d+)')
 samples=[line for line in logs if '[DYN NEAR STAGES] rootCalls=' in line]
 counts=[0.,0.,0.,0.,0.,0.]
 valid=0
 for line in samples:
  match=pattern.search(line)
  if match:
   valid+=1
   counts=[a+b for a,b in zip(counts,map(float,match.groups()))]
 assert valid>0,'No near stage timing rows; see runtime.log'
 roots,mid,dispatch,setup,failed,nonzero=counts
 print('DYNAMIC_NEAR_STAGES_RESULT',session.name,result[-1],flush=True)
 print('DYNAMIC_NEAR_STAGES_SAMPLES',int(roots),'FAILED',int(failed),flush=True)
 print('DYNAMIC_NEAR_STAGES_MS','MIDPOINT_GTE',round(mid,3),'SETUP',round(setup,3),'RECURSIVE_OT',round(dispatch,3),flush=True)
 print('DYNAMIC_NEAR_STAGES_PERCENT','MIDPOINT',round(mid/(mid+setup+dispatch)*100,2),
       'SETUP',round(setup/(mid+setup+dispatch)*100,2),'RECURSIVE_OT',round(dispatch/(mid+setup+dispatch)*100,2),flush=True)
 print('DYNAMIC_NEAR_STAGES_US_PER_ROOT','MIDPOINT',round(1000*mid/roots,3),
       'RECURSIVE_OT',round(1000*dispatch/roots,3),flush=True)
 outfile=d/'pc_dynamic_near_stages_20261009.txt'
 outfile.write_text('Session: '+session.name+'\n'+'\n'.join(samples)+'\n',encoding='utf8')
 print('DYNAMIC_NEAR_STAGES_REPORT',str(outfile),flush=True)
finally:
 marker.unlink(missing_ok=True)
 print('DYNAMIC_NEAR_STAGES_MARKER_CLEANED',flush=True)
