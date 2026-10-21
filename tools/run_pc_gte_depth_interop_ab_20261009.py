"""Crash Forge PC/native GPU depth interop A/B validation.
Only runs game executable, never uses input/desktop, snapshots game framebuffer.
"""
from pathlib import Path
from bench_no_focus_20261009 import bench
import shutil,time,re
GAME=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music')
DBG=GAME/'debug'
EXEC='ctr_native_pc_depth_interop_20261009.exe'
MARKS=[
 DBG/'level_pc_gpu_replace_stress.txt',
 DBG/'level_pc_material_preview.enable',
 DBG/'level_pc_gpu_depth_stress.enable',
 DBG/'level_pc_gpu_draw_early_stress.enable',
 DBG/'level_pc_snapshot.enable',
 DBG/'level_pc_depth_interop_stress.enable']
assert (GAME/EXEC).exists(),f'Missing {EXEC}'
assert not any(m.exists() for m in MARKS),'Experiment flags active; do not touch'
try:
 for mode in ('retail_ot','gte_depth_interop'):
  print('RUN',mode,'START',time.strftime('%H:%M:%S'),flush=True)
  previous={d.name for d in (DBG/'perf').iterdir() if d.is_dir()}
  for m in MARKS[:-1]:m.write_text('3' if m.name.endswith('replace_stress.txt') else '1',encoding='ascii')
  if mode=='gte_depth_interop':MARKS[-1].write_text('1',encoding='ascii')
  try:bench(EXEC,5000)
  finally:
   for m in MARKS:m.unlink(missing_ok=True)
  newer=[p for p in (DBG/'perf').iterdir() if p.is_dir() and p.name not in previous]
  if newer:
   latest=max(newer,key=lambda p:p.stat().st_mtime)
   print('MODE',mode,'LOG_FOLDER',latest.name,flush=True)
   log=latest/'runtime.log'
   if log.exists():
    lines=log.read_text(encoding='utf8',errors='replace').splitlines()
    for key in ('[PERF TEST] RESULT','[LEVEL PC GPU] default framebuffer depth','[LEVEL PC GPU] STRESS ONLY'):
     matches=[x for x in lines if key in x]
     print('LOG',mode,key,matches[-1] if matches else '<NOT FOUND>',flush=True)
  for src in ('level_pc_snapshot_before.ppm','level_pc_snapshot_after.ppm'):
   f=DBG/src
   if f.exists():
    dest=DBG/(f.stem+'_'+mode+'.ppm')
    shutil.copy2(f,dest)
    print('QA_SNAPSHOT',mode,dest,flush=True)
  print('RUN',mode,'END',time.strftime('%H:%M:%S'),flush=True)
finally:
 for m in MARKS:m.unlink(missing_ok=True)
 print('ALL_EXPERIMENT_MARKERS_CLEARED',flush=True)
