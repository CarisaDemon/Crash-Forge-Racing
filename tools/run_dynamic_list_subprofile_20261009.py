"""Measure dynamic level GTE projection and face output independently, only stress."""
from pathlib import Path
from bench_no_focus_20261009 import bench
import re, time
g=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music')
d=g/'debug';exe='ctr_native_dyn_subprof_20261009.exe'
mark=d/'level_dynamic_subprofile.enable'
assert (g/exe).exists(),'Missing QA build'
assert not mark.exists() and not (d/'level_pc_material_preview.enable').exists()
before={p.name for p in (d/'perf').iterdir() if p.is_dir()}
try:
 mark.write_text('1',encoding='ascii')
 print('DYNAMIC_SUBPROFILE_START',time.strftime('%H:%M:%S'),flush=True)
 bench(exe,5000)
 sessions=[p for p in (d/'perf').iterdir() if p.is_dir() and p.name not in before]
 assert sessions,'No new stress session'
 session=max(sessions,key=lambda p:p.stat().st_mtime)
 lines=(session/'runtime.log').read_text(encoding='utf8',errors='replace').splitlines()
 result=[x for x in lines if '[PERF TEST] RESULT frames=5000' in x]
 assert result,'Incomplete stress test'
 rows=[x for x in lines if '[DYN PROFILE] blocks=' in x]
 assert rows,'No dynamic list profiling samples'
 match=re.compile(r'blocks=(\d+) projectMs=([\d.]+) facesMs=([\d.]+) overflow=(\d+) failed=(\d+)')
 accum=[0.,0.,0.,0.,0.]
 for row in rows:
  m=match.search(row)
  if m:
   values=list(map(float,m.groups()))
   accum=[a+b for a,b in zip(accum,values)]
 print('DYNAMIC_SUBPROFILE_RESULT',session.name,result[-1],flush=True)
 print('DYNAMIC_SUBPROFILE_BLOCKS',int(accum[0]),'PROJECTION_MS',round(accum[1],2),
       'FACES_MS',round(accum[2],2),'OVERFLOW',int(accum[3]),'FAILED',int(accum[4]),flush=True)
 print('DYNAMIC_SUBPROFILE_PER_BLOCK_US',round(1000*accum[1]/max(1,accum[0]),3),
       round(1000*accum[2]/max(1,accum[0]),3),flush=True)
 textout=d/'pc_dynamic_subprofile_20261009.txt'
 textout.write_text('Session: '+session.name+'\n'+'\n'.join(rows)+'\n',encoding='utf-8')
 print('DYNAMIC_SUBPROFILE_REPORT',textout,flush=True)
finally:
 mark.unlink(missing_ok=True)
 print('DYNAMIC_SUBPROFILE_MARKER_CLEANED',flush=True)
