"""GPU terrain role (dynamic vs 4x1) visual stress QA. No mouse/keyboard."""
from pathlib import Path
from bench_no_focus_20261009 import bench
from PIL import Image,ImageDraw
import time
g=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music')
d=g/'debug'; exe='ctr_native_gpu_cull_series_20261009.exe'
markers={
 'level_pc_material_preview.enable':'1','level_pc_gpu_depth_stress.enable':'1',
 'level_pc_gpu_draw_early_stress.enable':'1','level_pc_depth_interop_stress.enable':'1',
 'level_pc_gpu_depth_scale_stress.txt':'2.5',
 'level_pc_snapshot.enable':'1','level_pc_snapshot_series.enable':'1',
 'level_pc_texture_lod_index.txt':'2'
}
modeFlag=d/'level_pc_gpu_replace_stress.txt'
flags=[d/name for name in markers]+[modeFlag]
assert (g/exe).exists() and not any(f.exists() for f in flags)
try:
 for mode in (1,2):
  before={x.name for x in (d/'perf').iterdir() if x.is_dir()}
  for name,value in markers.items():(d/name).write_text(value,encoding='ascii')
  modeFlag.write_text(str(mode),encoding='ascii')
  started=time.time()
  print('ROLE',mode,'START',flush=True)
  try:bench(exe,5000)
  finally:
   for flag in flags:flag.unlink(missing_ok=True)
  new=[x for x in (d/'perf').iterdir() if x.is_dir() and x.name not in before]
  assert new,'Missing stress session'
  session=max(new,key=lambda x:x.stat().st_mtime)
  logs=(session/'runtime.log').read_text(encoding='utf8',errors='replace').splitlines()
  print('ROLE',mode,'SESSION',session.name,flush=True)
  result=[s for s in logs if '[PERF TEST] RESULT frames=5000' in s]
  assert result, 'Stress not completed'
  print('ROLE',mode,'PERFORMANCE',result[-1],flush=True)
  out=Image.new('RGB',(1620,720));dr=ImageDraw.Draw(out)
  for i,frame in enumerate((240,800,1500,2500,3800)):
   p=d/f'level_pc_series_after_{frame:04d}.ppm'
   assert p.exists() and p.stat().st_mtime >=started-2, f'Missing fresh image {frame}'
   im=Image.open(p).convert('RGB');im.thumbnail((540,330))
   x=i%3*540;y=i//3*360;out.paste(im,(x,y+18))
   dr.text((x+8,y+4),f'GPU ROLE {mode}, LOD2, FRAME {frame}',fill='white')
  pic=d/f'pc_gpu_role_{mode}_lod2_20261009.jpg'
  out.save(pic,quality=80)
  print('ROLE',mode,'IMAGE',pic.name,pic.stat().st_size,flush=True)
finally:
 for flag in flags:flag.unlink(missing_ok=True)
 print('ALL_ROLE_FLAGS_CLEANED',flush=True)
