"""Native GPU only on ground-flag quadblocks, all other material retail. QA only."""
from pathlib import Path
from bench_no_focus_20261009 import bench
from PIL import Image,ImageDraw
import time
game=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music')
d=game/'debug'; exe='ctr_native_gpu_ground_only_20261009.exe'
flags={
 'level_pc_gpu_replace_stress.txt':'1',
 'level_pc_gpu_ground_only_stress.enable':'1',
 'level_pc_material_preview.enable':'1',
 'level_pc_gpu_depth_stress.enable':'1',
 'level_pc_gpu_draw_early_stress.enable':'1',
 'level_pc_snapshot.enable':'1',
 'level_pc_snapshot_series.enable':'1',
 'level_pc_texture_lod_index.txt':'2'
}
paths=[d/name for name in flags]
assert (game/exe).exists() and not any(p.exists() for p in paths)
assert not (d/'level_pc_depth_interop_stress.enable').exists()
known={p.name for p in (d/'perf').iterdir() if p.is_dir()}
start=time.time()
try:
 for name,value in flags.items():(d/name).write_text(value,encoding='ascii')
 print('GROUND_ONLY_START',flush=True)
 bench(exe,5000)
 newer=[p for p in (d/'perf').iterdir() if p.is_dir() and p.name not in known]
 assert newer,'No new stress session'
 session=max(newer,key=lambda p:p.stat().st_mtime)
 lines=(session/'runtime.log').read_text(encoding='utf8',errors='replace').splitlines()
 results=[x for x in lines if '[PERF TEST] RESULT frames=5000' in x]
 assert results,'No completed measurement'
 print('GROUND_ONLY_SESSION',session.name,flush=True)
 print('GROUND_ONLY_RESULT',results[-1],flush=True)
 for row in [x for x in lines if '[LEVEL PC GPU] stress bypass: GROUND' in x][-2:]:
  print('GROUND_FLAG',row,flush=True)
 canvas=Image.new('RGB',(1620,720));dr=ImageDraw.Draw(canvas)
 for i,frame in enumerate((240,800,1500,2500,3800)):
  f=d/f'level_pc_series_after_{frame:04d}.ppm'
  assert f.exists() and f.stat().st_mtime>=start-2,'Missing fresh screenshot'
  img=Image.open(f).convert('RGB');img.thumbnail((540,330))
  x=i%3*540;y=i//3*360;canvas.paste(img,(x,y+18))
  dr.text((x+6,y+4),f'GPU GROUND ONLY FRAME={frame}',fill='white')
 out=d/'pc_gpu_ground_only_20261009.jpg';canvas.save(out,quality=83)
 print('GROUND_ONLY_IMAGE',out.name,flush=True)
finally:
 for p in paths:p.unlink(missing_ok=True)
 print('GROUND_ONLY_TEST_FLAGS_CLEANED',flush=True)
