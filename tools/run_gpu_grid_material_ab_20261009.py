"""Test geometric 3x3 grid VBO as dynamic terrain replacement, interop OFF, own-game QA."""
from pathlib import Path
from bench_no_focus_20261009 import bench
from PIL import Image,ImageDraw
import time
g=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music')
d=g/'debug';exe='ctr_native_gpu_grid_topology_20261009.exe'
flags={
 'level_pc_gpu_grid_topology_qa.enable':'1',
 'level_pc_gpu_replace_stress.txt':'1',
 'level_pc_material_preview.enable':'1',
 'level_pc_gpu_depth_stress.enable':'1',
 'level_pc_gpu_draw_early_stress.enable':'1',
 'level_pc_snapshot.enable':'1',
 'level_pc_snapshot_series.enable':'1',
 'level_pc_texture_lod_index.txt':'2'
}
files=[d/k for k in flags]
assert (g/exe).exists() and not any(p.exists() for p in files)
assert not (d/'level_pc_depth_interop_stress.enable').exists()
last={x.name for x in (d/'perf').iterdir() if x.is_dir()}
started=time.time()
try:
 for k,v in flags.items():(d/k).write_text(v,encoding='ascii')
 print('GPU_GRID_MATERIAL_START',flush=True)
 bench(exe,5000)
 new=[x for x in (d/'perf').iterdir() if x.is_dir() and x.name not in last]
 assert new,'No new benchmark'
 latest=max(new,key=lambda p:p.stat().st_mtime)
 lines=(latest/'runtime.log').read_text(encoding='utf-8',errors='replace').splitlines()
 result=[x for x in lines if '[PERF TEST] RESULT frames=5000' in x]
 assert result,'Test not complete'
 print('GRID_MATERIAL_LOG',latest.name,result[-1],flush=True)
 for prefix in ('[LEVEL PC GPU] stress QA using grid','[LEVEL PC GPU] retail selector faces'):
  for row in [x for x in lines if prefix in x][-2:]:print('QA',row,flush=True)
 canvas=Image.new('RGB',(1620,720));dr=ImageDraw.Draw(canvas)
 for i,frame in enumerate((240,800,1500,2500,3800)):
  f=d/f'level_pc_series_after_{frame:04d}.ppm'
  assert f.exists() and f.stat().st_mtime>=started-2,'Stale screenshot'
  im=Image.open(f).convert('RGB');im.thumbnail((540,330))
  x=i%3*540;y=i//3*360;canvas.paste(im,(x,y+18))
  dr.text((x+7,y+3),f'GPU GRID 3x3 FRAME {frame}',fill='white')
 pic=d/'pc_gpu_grid_material_20261009.jpg';canvas.save(pic,quality=83)
 print('GRID_MATERIAL_IMAGE',pic,flush=True)
finally:
 for p in files:p.unlink(missing_ok=True)
 print('GRID_MATERIAL_MARKERS_CLEANED',flush=True)
