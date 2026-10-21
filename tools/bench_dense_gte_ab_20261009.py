"""Safe native GTE reciprocal memoization A/B, same EXE, no desktop input."""
from pathlib import Path
from bench_no_focus_20261009 import bench
from PIL import Image,ImageDraw
import time
g=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music')
d=g/'debug';exe='ctr_native_gpu_far_strict_20261009.exe'
flags=['gte_dense_cache.enable','level_pc_snapshot.enable','level_pc_snapshot_series.enable']
assert (g/exe).exists() and not any((d/x).exists() for x in flags)
assert (d/'gte_division_cache.disable').exists(), 'Do not alter existing user override: baseline intentionally disables hashed GTE cache' 
assert not any((d/x).exists() for x in ('level_pc_material_preview.enable',
 'level_pc_gpu_replace_stress.txt','level_pc_gpu_far_low_direct_stress.enable'))
try:
 for label,dense in [('original_division',False),('dense_cache',True)]:
  markers={x:'1' for x in flags if x!='gte_dense_cache.enable'}
  if dense:markers['gte_dense_cache.enable']='1'
  before={p.name for p in (d/'perf').iterdir() if p.is_dir()}
  started=time.time()
  try:
   for k,v in markers.items():(d/k).write_text(v,encoding='ascii')
   print('GTE_AB_START',label,time.strftime('%H:%M:%S'),flush=True)
   bench(exe,5000)
   sessions=[p for p in (d/'perf').iterdir() if p.is_dir() and p.name not in before]
   assert sessions,'No new perf session'
   session=max(sessions,key=lambda p:p.stat().st_mtime)
   lines=(session/'runtime.log').read_text(encoding='utf8',errors='replace').splitlines()
   result=[line for line in lines if '[PERF TEST] RESULT frames=5000' in line]
   assert result,'Stress failed before 5000 frames'
   print('GTE_AB_RESULT',label,session.name,result[-1],flush=True)
   canvas=Image.new('RGB',(1620,720));draw=ImageDraw.Draw(canvas)
   for i,frame in enumerate((240,800,1500,2500,3800)):
    imagepath=d/f'level_pc_series_after_{frame:04d}.ppm'
    assert imagepath.exists() and imagepath.stat().st_mtime>=started-2,'Missing fresh image'
    im=Image.open(imagepath).convert('RGB');im.thumbnail((540,330))
    x=i%3*540;y=i//3*360;canvas.paste(im,(x,y+18))
    draw.text((x+6,y+3),f'{label} frame={frame}',fill='white')
   pic=d/f'pc_gte_{label}_20261009.jpg';canvas.save(pic,quality=82)
   print('GTE_AB_IMAGE',label,pic,flush=True)
  finally:
   for k in markers:(d/k).unlink(missing_ok=True)
finally:
 for x in flags:(d/x).unlink(missing_ok=True)
 print('GTE_AB_ALL_FLAGS_CLEANED',flush=True)
