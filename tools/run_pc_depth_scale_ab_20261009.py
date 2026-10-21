"""Native GPU terrain depth calibration, test-only. Separate frames, no desktop input."""
from pathlib import Path
from bench_no_focus_20261009 import bench
from PIL import Image
import time
game=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music')
d=game/'debug'
exe='ctr_native_pc_scale_obj_cache_20261009.exe'
scaleMark=d/'level_pc_gpu_depth_scale_stress.txt'
markers=[
 d/'level_pc_gpu_replace_stress.txt',d/'level_pc_material_preview.enable',
 d/'level_pc_gpu_depth_stress.enable',d/'level_pc_gpu_draw_early_stress.enable',
 d/'level_pc_depth_interop_stress.enable',d/'level_pc_snapshot.enable',
 scaleMark]
assert (game/exe).exists()
assert not any(m.exists() for m in markers),'Markers currently in use'
try:
 for value in (2.0,2.5):
  prev={x.name for x in (d/'perf').iterdir() if x.is_dir()}
  for m in markers:
   m.write_text(str(value) if m==scaleMark else ('3' if m.name.endswith('replace_stress.txt') else '1'),encoding='ascii')
  print('DEPTH_SCALE',value,'START',time.strftime('%H:%M:%S'),flush=True)
  try:bench(exe,5000)
  finally:
   for m in markers:m.unlink(missing_ok=True)
  newer=[x for x in (d/'perf').iterdir() if x.is_dir() and x.name not in prev]
  if newer:
   folder=max(newer,key=lambda p:p.stat().st_mtime)
   lines=(folder/'runtime.log').read_text(encoding='utf8',errors='replace').splitlines()
   print('DEPTH_SCALE',value,'LOG',folder.name,flush=True)
   for key in ('[PERF TEST] RESULT','[LEVEL PC GPU] stress depth-world scale','[LEVEL PC GPU] test-only depth buffer'):
    vals=[line for line in lines if key in line]
    if vals:print('DEPTH_SCALE',value,vals[-1],flush=True)
  img=d/'level_pc_snapshot_after.ppm'
  if img.exists():
   target=d/('level_pc_depth_scale_'+str(value)+'.jpg')
   im=Image.open(img).convert('RGB');im.thumbnail((1000,600))
   im.save(target,'JPEG',quality=75,optimize=True)
   print('DEPTH_SCALE',value,'SCREENSHOT',target,'BYTES',target.stat().st_size,flush=True)
  print('DEPTH_SCALE',value,'END',time.strftime('%H:%M:%S'),flush=True)
finally:
 for m in markers:m.unlink(missing_ok=True)
 print('ALL_DEPTH_SCALE_MARKERS_CLEANED',flush=True)
