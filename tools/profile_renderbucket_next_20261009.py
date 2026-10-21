"""Measure next CPU bottleneck using optimized installed O3 EXE, unchanged.
Runs 5000-frame AFK 8-bot non-focus stress, renderbucket substage instrumentation.
Never touches keyboard/mouse; marker cleaned reliably.
"""
from pathlib import Path
from bench_no_focus_20261009 import bench
import re,statistics,time
game=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music')
mark=game/'debug'/'renderbucket_profile.enable'
assert not mark.exists(),'Profile marker already in use'
assert (game/'ctr-native.exe').exists()
previous={x.name for x in (game/'debug'/'perf').iterdir() if x.is_dir()}
try:
 mark.write_text('1',encoding='ascii')
 print('OPTIMIZED_RENDERBUCKET_PROFILE_STARTED',time.strftime('%H:%M:%S'),flush=True)
 bench('ctr-native.exe',5000)
finally:
 mark.unlink(missing_ok=True)
 print('RENDERBUCKET_PROFILE_MARKER_CLEANED',flush=True)
new=[x for x in (game/'debug'/'perf').iterdir() if x.is_dir() and x.name not in previous]
if not new:raise RuntimeError('No new perf session')
folder=max(new,key=lambda x:x.stat().st_mtime)
print('PROFILE_SESSION',folder.name,flush=True)
log=(folder/'runtime.log').read_text(encoding='utf8',errors='replace')
matched=[x for x in log.splitlines() if '[RENDERBUCKET PROFILE]' in x]
print('NUMBER_RENDERBUCKET_INTERVALS',len(matched),flush=True)
for x in matched[-9:]:print(x,flush=True)
res=[x for x in log.splitlines() if '[PERF TEST] RESULT' in x]
if res:print('FINAL_FPS',res[-1],flush=True)
# Average repeated intervals, not only one high/low frame.
for field in ('reset','prepare','dispatch','obj','gltf','retail'):
 values=[float(v) for line in matched for v in re.findall(r'\b'+field+r'=(\d+\.\d+)ms',line)]
 if values:print('STAGE',field,'mean_ms',round(statistics.mean(values),4),'last_ms',values[-1],flush=True)
