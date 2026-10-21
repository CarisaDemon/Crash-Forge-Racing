"""QA native GPU vertex projections against PS1 source, non-overwriting wireframe overlay."""
from pathlib import Path
from bench_no_focus_20261009 import bench
from PIL import Image,ImageDraw
import time
game=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music')
d=game/'debug';exe='ctr_native_gpu_ground_only_20261009.exe'
flags={'level_pc_preview.enable':'1','level_pc_snapshot.enable':'1',
       'level_pc_snapshot_series.enable':'1'}
paths=[d/k for k in flags]
assert (game/exe).exists() and not any(f.exists() for f in paths)
assert not (d/'level_pc_gpu_replace_stress.txt').exists()
before={p.name for p in (d/'perf').iterdir() if p.is_dir()}
started=time.time()
try:
 for k,v in flags.items():(d/k).write_text(v,encoding='ascii')
 print('WIREFRAME_QA_START',flush=True)
 bench(exe,5000)
 new=[x for x in (d/'perf').iterdir() if x.is_dir() and x.name not in before]
 assert new,'No benchmark'
 session=max(new,key=lambda x:x.stat().st_mtime)
 logs=(session/'runtime.log').read_text(encoding='utf-8',errors='replace').splitlines()
 done=[z for z in logs if '[PERF TEST] RESULT frames=5000' in z]
 assert done,'Benchmark incomplete'
 print('WIREFRAME_QA_PERF',session.name,done[-1],flush=True)
 im=Image.new('RGB',(1620,710));dr=ImageDraw.Draw(im)
 for i,frame in enumerate((240,2500,3800)):
  for row,stage in enumerate(('before','after')):
   f=d/f'level_pc_series_{stage}_{frame:04d}.ppm'
   assert f.exists() and f.stat().st_mtime>=started-2,'Missing fresh '+str(f)
   pic=Image.open(f).convert('RGB');pic.thumbnail((540,330))
   x=i*540;y=row*355;im.paste(pic,(x,y+17))
   dr.text((x+7,y+2),f'{stage.upper()} frame={frame}',fill='white')
 target=d/'pc_gpu_wireframe_alignment_20261009.jpg';im.save(target,quality=83)
 print('WIREFRAME_QA_IMAGE',target,target.stat().st_size,flush=True)
finally:
 for f in paths:f.unlink(missing_ok=True)
 print('WIREFRAME_QA_MARKERS_CLEANED',flush=True)
