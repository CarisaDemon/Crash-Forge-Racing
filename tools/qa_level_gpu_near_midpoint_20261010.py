"""Hidden PC GPU near tessellation POS/RGB/UV parity plus world projection,
8 bot Oxide 5000 stress frames. Does not alter retail pixels or foreground.
"""
from pathlib import Path
import re
from bench_no_focus_20261009 import bench,GAME,PERF,MARK
ROOT=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
marker=MARK/'level_pc_geometry_parity_qa.enable'
shader=MARK/'level_pc_geometry_shader_qa.glsl'
sample=ROOT/'tools/qa_geometry_ratio_clamp_20261010.glsl'
assert not marker.exists(),'QA marker in use'
assert not shader.exists(),'QA shader override in use'
assert sample.exists()
before={p.name for p in PERF.iterdir() if p.is_dir()}
try:
 marker.write_text('1\n',encoding='ascii')
 shader.write_bytes(sample.read_bytes())
 bench('ctr_native_gpu_level_midpoint_20261010.exe',5000)
 folders=[p for p in PERF.iterdir() if p.is_dir() and p.name not in before]
 assert folders,'No new performance directory'
 folder=max(folders,key=lambda p:p.stat().st_mtime)
 log=(folder/'runtime.log').read_text(encoding='utf8',errors='replace')
 for line in log.splitlines():
  if '[LEVEL NEAR GPU QA]' in line or '[LEVEL GPU GEOM QA] FINAL' in line or '[PERF TEST] RESULT' in line:
   print('QA',line,flush=True)
 assert '[PERF TEST] RESULT frames=5000' in log,'Stress incomplete'
 match=re.search(r'\[LEVEL NEAR GPU QA\] FINAL count=(\d+) mismatches=(\d+) meanMaxError=([\d.]+) maxError=([\d.]+)',log)
 assert match,'Near GPU subdivision shader missing final summary'
 assert int(match[1])==1024 and int(match[2])==0,'GPU midpoint XYZ/UV/RGB differs from original'
 assert '[LEVEL GPU GEOM QA] FINAL samples=960' in log,'Static vertices parity incomplete'
 print('MIDPOINT_GPU_PARITY_PASS',folder,'tested=',match[1],'mismatches=',match[2],flush=True)
finally:
 marker.unlink(missing_ok=True)
 shader.unlink(missing_ok=True)
 print('QA_FLAGS_CLEANED',flush=True)
