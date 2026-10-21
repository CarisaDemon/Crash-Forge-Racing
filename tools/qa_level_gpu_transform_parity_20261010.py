"""GPU-resident world vertex QA: silent Oxide8 5000 frames, no keyboard/mouse.
Only hidden GL transform feedback comparing source PS1 SXY/SZ; all PS1 pixels intact.
"""
from pathlib import Path
from bench_no_focus_20261009 import bench,GAME,PERF,MARK
import re
exe='ctr_native_gpu_level_projection_20261010.exe'
marker=MARK/'level_pc_geometry_parity_qa.enable'
assert not marker.exists(),'A projection QA marker already exists; leave user state alone'
before={p.name for p in PERF.iterdir() if p.is_dir()}
try:
 marker.write_text('1\n',encoding='ascii')
 bench(exe,5000)
 sessions=[p for p in PERF.iterdir() if p.is_dir() and p.name not in before]
 assert sessions,'No new engine session'
 latest=max(sessions,key=lambda x:x.stat().st_mtime)
 runtime=latest/'runtime.log'
 assert runtime.exists(),f'Missing runtime.log in {latest}'
 text=runtime.read_text(encoding='utf8',errors='replace')
 for line in text.splitlines():
  if '[LEVEL GPU GEOM QA]' in line or '[PERF TEST] RESULT frames=' in line:
   print('QA',line,flush=True)
 assert 'FINAL samples=' in text,'GPU projection QA did not produce final report'
 assert 'pixelsUnchanged=1' in text,'Probe missing no-pixel-write confirmation'
 assert '[PERF TEST] RESULT frames=5000' in text,'No clean finished 5000 frame stress'
 print('QA_RESULT_SESSION',latest,flush=True)
finally:
 marker.unlink(missing_ok=True)
 print('QA_MARKER_CLEARED',flush=True)
