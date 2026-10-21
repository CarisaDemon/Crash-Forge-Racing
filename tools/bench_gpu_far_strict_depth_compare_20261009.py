"""Single-exe matched A/B for far GT4 terrain and optional experimental depth."""
from pathlib import Path
from bench_no_focus_20261009 import bench
from PIL import Image,ImageDraw
import time
g=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music')
d=g/'debug'
exe='ctr_native_gpu_far_strict_20261009.exe'
activeNames=('level_pc_gpu_far_low_quad_qa.enable','level_pc_gpu_far_low_direct_stress.enable',
 'level_pc_material_preview.enable','level_pc_gpu_depth_stress.enable',
 'level_pc_gpu_draw_early_stress.enable','level_pc_snapshot.enable',
 'level_pc_snapshot_series.enable')
common={'level_pc_snapshot.enable':'1','level_pc_snapshot_series.enable':'1'}
config={
 'retail_same_exe':common,
 'far_no_depth':dict(common,**{
  'level_pc_gpu_far_low_quad_qa.enable':'1','level_pc_gpu_far_low_direct_stress.enable':'1',
  'level_pc_material_preview.enable':'1','level_pc_gpu_draw_early_stress.enable':'1'
 })
}
assert (g/exe).exists()
assert not any((d/x).exists() for x in activeNames)
assert not (d/'level_pc_gpu_replace_stress.txt').exists()
assert not (d/'level_pc_depth_interop_stress.enable').exists()
try:
 for label,markers in config.items():
  before={p.name for p in (d/'perf').iterdir() if p.is_dir()}
  started=time.time()
  try:
   for k,v in markers.items():(d/k).write_text(v,encoding='ascii')
   print('AB_START',label,time.strftime('%H:%M:%S'),flush=True)
   bench(exe,5000)
   new=[p for p in (d/'perf').iterdir() if p.is_dir() and p.name not in before]
   assert new,'Missing session'
   session=max(new,key=lambda p:p.stat().st_mtime)
   lines=(session/'runtime.log').read_text(encoding='utf8',errors='replace').splitlines()
   result=[x for x in lines if '[PERF TEST] RESULT frames=5000' in x]
   assert result,'Incomplete measurement'
   print('AB_RESULT',label,session.name,result[-1],flush=True)
   page=Image.new('RGB',(1620,720));dr=ImageDraw.Draw(page)
   for i,frame in enumerate((240,800,1500,2500,3800)):
    src=d/f'level_pc_series_after_{frame:04d}.ppm'
    assert src.exists() and src.stat().st_mtime>=started-2,'Stale capture'
    im=Image.open(src).convert('RGB');im.thumbnail((540,330))
    x=i%3*540;y=i//3*360;page.paste(im,(x,y+18))
    dr.text((x+5,y+3),f'{label} frame={frame}',fill='white')
   dest=d/f'pc_gpu_strict_{label}_20261009.jpg'
   page.save(dest,quality=82)
   print('AB_IMAGE',label,str(dest),flush=True)
  finally:
   for name in markers:(d/name).unlink(missing_ok=True)
finally:
 for name in activeNames:(d/name).unlink(missing_ok=True)
 print('AB_ALL_MARKERS_CLEANED',flush=True)
