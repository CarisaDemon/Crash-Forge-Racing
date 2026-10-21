"""Compare static GPU 3x3 grid wireframe against retail PS1 geometry in the same frame."""
from pathlib import Path
from bench_no_focus_20261009 import bench
from PIL import Image,ImageDraw
import time
g=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music')
d=g/'debug';exe='ctr_native_gpu_grid_topology_20261009.exe'
flags={'level_pc_preview.enable':'1','level_pc_gpu_grid_topology_qa.enable':'1',
       'level_pc_snapshot.enable':'1','level_pc_snapshot_series.enable':'1'}
files=[d/k for k in flags]
assert (g/exe).exists() and not any(x.exists() for x in files)
assert not (d/'level_pc_gpu_replace_stress.txt').exists()
known={x.name for x in (d/'perf').iterdir() if x.is_dir()}
started=time.time()
try:
 for key,value in flags.items():(d/key).write_text(value,encoding='ascii')
 print('GRID_WIREFRAME_QA_START',flush=True)
 bench(exe,5000)
 recent=[x for x in (d/'perf').iterdir() if x.is_dir() and x.name not in known]
 assert recent,'Missing new benchmark'
 folder=max(recent,key=lambda p:p.stat().st_mtime)
 lines=(folder/'runtime.log').read_text(encoding='utf8',errors='replace').splitlines()
 assert any('[PERF TEST] RESULT frames=5000' in x for x in lines),'Benchmark failed'
 print('GRID_WIREFRAME_SESSION',folder.name,flush=True)
 for prefix in ('[LEVEL PC GPU] stress QA using grid','[LEVEL PC GPU] retail selector faces'):
  for row in [x for x in lines if prefix in x][-2:]:
   print('GRID_QA_LOG',row,flush=True)
 out=Image.new('RGB',(1620,710));dr=ImageDraw.Draw(out)
 for col,frame in enumerate((240,2500,3800)):
  for row,stage in enumerate(('before','after')):
   f=d/f'level_pc_series_{stage}_{frame:04d}.ppm'
   assert f.exists() and f.stat().st_mtime>=started-2,'Stale or missing capture'
   im=Image.open(f).convert('RGB');im.thumbnail((540,330))
   x=col*540;y=row*355;out.paste(im,(x,y+17))
   dr.text((x+6,y+3),f'GRID {stage.upper()} {frame}',fill='white')
 path=d/'pc_gpu_grid_wireframe_alignment_20261009.jpg';out.save(path,quality=83)
 print('GRID_WIREFRAME_IMAGE',path,flush=True)
finally:
 for f in files:f.unlink(missing_ok=True)
 print('GRID_WIREFRAME_MARKERS_CLEANED',flush=True)
