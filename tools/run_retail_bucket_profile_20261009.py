"""Retail geometry bucket timing, uses same 32-bit QA executable with GPU disabled."""
from pathlib import Path
from bench_no_focus_20261009 import bench
import time,re
game=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music')
debug=game/'debug'
exe='ctr_native_gpu_far_strict_20261009.exe'
flags=[debug/'level_bucket_profile.enable']
assert (game/exe).exists() and not any(p.exists() for p in flags)
assert not (debug/'level_pc_gpu_far_low_direct_stress.enable').exists()
before={p.name for p in (debug/'perf').iterdir() if p.is_dir()}
try:
 for p in flags:p.write_text('1',encoding='ascii')
 print('BUCKET_PROFILE_BEGIN',time.strftime('%H:%M:%S'),flush=True)
 bench(exe,5000)
 sessions=[p for p in (debug/'perf').iterdir() if p.is_dir() and p.name not in before]
 assert sessions,'No performance session'
 session=max(sessions,key=lambda p:p.stat().st_mtime)
 lines=(session/'runtime.log').read_text(encoding='utf-8',errors='replace').splitlines()
 assert any('[PERF TEST] RESULT frames=5000' in x for x in lines),'Stress incomplete'
 rows=[x for x in lines if '[LEVEL BUCKET PROFILE] bucket=' in x]
 print('BUCKET_PROFILE_SESSION',session.name,'SAMPLES',len(rows),flush=True)
 for row in rows:print('BUCKET_PROFILE',row,flush=True)
 report=debug/'pc_retail_bucket_profile_20261009.txt'
 report.write_text('Session: '+session.name+'\n'+'\n'.join(rows)+'\n',encoding='utf-8')
 print('BUCKET_PROFILE_REPORT',report,flush=True)
finally:
 for p in flags:p.unlink(missing_ok=True)
 print('BUCKET_PROFILE_MARKERS_CLEANED',flush=True)
