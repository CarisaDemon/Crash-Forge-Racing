from bench_no_focus_20261009 import bench,GAME,PERF,MARK
from pathlib import Path
import re
flags=[MARK/'gpu_models_resident_qa.enable',MARK/'gpu_models_projection_qa.enable']
assert not any(f.exists() for f in flags)
before={p.name for p in PERF.iterdir() if p.is_dir()}
try:
 for f in flags:f.write_text('1',encoding='ascii')
 bench('ctr_native_gpu_models_projection_20261010.exe',5000)
 sessions=[p for p in PERF.iterdir() if p.is_dir() and p.name not in before]
 assert sessions,'No PERF session'
 session=max(sessions,key=lambda x:x.stat().st_mtime)
 log=(session/'runtime.log').read_text(errors='replace')
 for line in log.splitlines():
  if '[MODEL GPU QA]' in line or '[PERF TEST] RESULT' in line:
   print(line,flush=True)
 assert '[PERF TEST] RESULT frames=5000' in log
 assert 'projection QA samples=' in log
 print('QA_PROJECTION_REPORT',session,flush=True)
finally:
 for f in flags:f.unlink(missing_ok=True)
 print('QA_MARKERS_CLEANED',flush=True)
