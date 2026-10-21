"""Stress-test experimental explicit GPU queue only; NEVER touch desktop input."""
from pathlib import Path
from bench_no_focus_20261009 import bench
from PIL import Image,ImageDraw
import sys,time
mode=int(sys.argv[1]);assert mode in (1,2,3)
g=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music')
d=g/'debug';exe='ctr_native_gpu_explicit_queue_20261009.exe'
markers={'level_pc_gpu_replace_stress.txt':str(mode),
 'level_pc_material_preview.enable':'1','level_pc_gpu_depth_stress.enable':'1',
 'level_pc_gpu_draw_early_stress.enable':'1','level_pc_depth_interop_stress.enable':'1',
 'level_pc_gpu_depth_scale_stress.txt':'2.5','level_pc_snapshot.enable':'1',
 'level_pc_snapshot_series.enable':'1','level_pc_texture_lod_index.txt':'2'}
files=[d/k for k in markers]
assert (g/exe).exists() and not any(f.exists() for f in files)
before={x.name for x in (d/'perf').iterdir() if x.is_dir()}
started=time.time()
try:
 for name,val in markers.items():(d/name).write_text(val,encoding='ascii')
 print('EXPLICIT_QUEUE_ROLE',mode,'START',flush=True)
 bench(exe,5000)
 new=[x for x in (d/'perf').iterdir() if x.is_dir() and x.name not in before]
 assert new, 'No new benchmark'
 folder=max(new,key=lambda p:p.stat().st_mtime)
 log=(folder/'runtime.log').read_text(encoding='utf8',errors='replace').splitlines()
 result=[z for z in log if '[PERF TEST] RESULT frames=5000' in z]
 assert result, 'Stress incomplete'
 print('EXPLICIT_QUEUE_ROLE',mode,'SESSION',folder.name,flush=True)
 print('EXPLICIT_QUEUE_ROLE',mode,'RESULT',result[-1],flush=True)
 img=Image.new('RGB',(1620,720));dr=ImageDraw.Draw(img)
 for i,frame in enumerate((240,800,1500,2500,3800)):
  f=d/f'level_pc_series_after_{frame:04d}.ppm'
  assert f.exists() and f.stat().st_mtime>=started-2, f'Missing fresh capture {frame}'
  pic=Image.open(f).convert('RGB');pic.thumbnail((540,330))
  x=i%3*540;y=i//3*360;img.paste(pic,(x,y+18))
  dr.text((x+7,y+4),f'EXPLICIT GPU ROLE={mode} FRAME={frame}',fill='white')
 out=d/f'pc_gpu_explicit_role_{mode}_20261009.jpg';img.save(out,quality=80)
 print('EXPLICIT_QUEUE_ROLE',mode,'CAPTURE',out,flush=True)
finally:
 for f in files:f.unlink(missing_ok=True)
 print('EXPLICIT_QUEUE_FLAGS_CLEANED',flush=True)
