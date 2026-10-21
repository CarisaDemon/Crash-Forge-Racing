"""Experimental PC GPU texture LOD comparison, own-game captures only, never desktop."""
from pathlib import Path
from bench_no_focus_20261009 import bench
from PIL import Image,ImageDraw
import time
g=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music')
d=g/'debug';exe='ctr_native_gpu_cull_series_20261009.exe'
markers={'level_pc_gpu_replace_stress.txt':'3','level_pc_material_preview.enable':'1',
         'level_pc_gpu_depth_stress.enable':'1','level_pc_gpu_draw_early_stress.enable':'1',
         'level_pc_depth_interop_stress.enable':'1','level_pc_gpu_depth_scale_stress.txt':'2.5',
         'level_pc_snapshot.enable':'1','level_pc_snapshot_series.enable':'1'}
flag=d/'level_pc_texture_lod_index.txt'
allflags=[d/x for x in markers]+[flag]
assert (g/exe).exists()
assert not any(x.exists() for x in allflags)
try:
 for lod in (1,2,3):
  for name,value in markers.items():(d/name).write_text(value,encoding='ascii')
  flag.write_text(str(lod),encoding='ascii')
  known={x.name for x in (d/'perf').iterdir() if x.is_dir()}
  print('PC_GPU_LOD',lod,'START',time.strftime('%H:%M:%S'),flush=True)
  try:bench(exe,5000)
  finally:
   for f in allflags:f.unlink(missing_ok=True)
  newer=[x for x in (d/'perf').iterdir() if x.is_dir() and x.name not in known]
  if newer:
   folder=max(newer,key=lambda p:p.stat().st_mtime)
   lines=(folder/'runtime.log').read_text(encoding='utf8',errors='replace').splitlines()
   print('PC_GPU_LOD',lod,'SESSION',folder.name,flush=True)
   for pattern in ('[PERF TEST] RESULT','[LEVEL PC GPU] texture LOD experiment=','[LEVEL PC GPU] retail selector faces'):
    matches=[z for z in lines if pattern in z]
    for z in matches[-2:]:print('LOD_LOG',lod,z,flush=True)
  ims=[]
  for frame in (240,800,1500,2500,3800):
   f=d/f'level_pc_series_after_{frame:04d}.ppm'
   if f.exists():
    im=Image.open(f).convert('RGB');im.thumbnail((540,330));ims.append((frame,im.copy()))
  out=Image.new('RGB',(1620,720));draw=ImageDraw.Draw(out)
  for i,(frame,im) in enumerate(ims):
   x=i%3*540;y=i//3*360;out.paste(im,(x,y+18))
   draw.text((x+7,y+4),f'GPU LOD={lod} FRAME={frame}',fill='white')
  target=d/f'pc_gpu_lod_{lod}_20261009.jpg'
  out.save(target,quality=80)
  print('PC_GPU_LOD',lod,'IMAGE',str(target),target.stat().st_size,flush=True)
finally:
 for f in allflags:f.unlink(missing_ok=True)
 print('PC_GPU_LOD ALL MARKERS CLEANED',flush=True)
