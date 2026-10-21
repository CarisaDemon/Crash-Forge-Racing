"""Compare GPU dynamic terrain with original near-camera fallback, no desktop input."""
from pathlib import Path
from bench_no_focus_20261009 import bench
from PIL import Image,ImageDraw
import sys,time
near=int(sys.argv[1]);assert near in (0,300,450,600,850,1200)
g=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music');d=g/'debug'
exe='ctr_native_gpu_near_fallback_20261009.exe'
markers={'level_pc_gpu_replace_stress.txt':'1','level_pc_material_preview.enable':'1',
 'level_pc_gpu_depth_stress.enable':'1','level_pc_gpu_draw_early_stress.enable':'1',
 'level_pc_depth_interop_stress.enable':'1','level_pc_gpu_depth_scale_stress.txt':'2.5',
 'level_pc_snapshot.enable':'1','level_pc_snapshot_series.enable':'1',
 'level_pc_texture_lod_index.txt':'2'}
if near:markers['level_pc_gpu_near_fallback_stress.txt']=str(near)
files=[d/k for k in markers]
assert (g/exe).exists() and not any(f.exists() for f in files)
before={x.name for x in (d/'perf').iterdir() if x.is_dir()}
started=time.time()
try:
 for k,v in markers.items():(d/k).write_text(v,encoding='ascii')
 print('NEAR_GATE',near,'BEGIN',flush=True)
 bench(exe,5000)
 new=[x for x in (d/'perf').iterdir() if x.is_dir() and x.name not in before]
 assert new,'Missing new stress session'
 latest=max(new,key=lambda p:p.stat().st_mtime)
 lines=(latest/'runtime.log').read_text(encoding='utf8',errors='replace').splitlines()
 res=[x for x in lines if '[PERF TEST] RESULT frames=5000' in x]
 assert res,'Stress did not finish'
 print('NEAR_GATE',near,'SESSION',latest.name,flush=True)
 print('NEAR_GATE',near,'RESULT',res[-1],flush=True)
 for pattern in ('[LEVEL PC GPU] stress near-zone fallback','[LEVEL PC GPU] stress-only PS1 terrain bypass'):
  for row in [x for x in lines if pattern in x][-2:]:print('NEAR_GATE',near,'LOG',row,flush=True)
 img=Image.new('RGB',(1620,720));dr=ImageDraw.Draw(img)
 for i,frame in enumerate((240,800,1500,2500,3800)):
  f=d/f'level_pc_series_after_{frame:04d}.ppm'
  assert f.exists() and f.stat().st_mtime>=started-2, 'Missing fresh capture '+str(frame)
  im=Image.open(f).convert('RGB');im.thumbnail((540,330))
  x=i%3*540;y=i//3*360;img.paste(im,(x,y+18))
  dr.text((x+5,y+3),f'GPU DYNAMIC, NEAR-Z {near}, FRAME {frame}',fill='white')
 out=d/f'pc_gpu_dynamic_near_z{near}_20261009.jpg';img.save(out,quality=82)
 print('NEAR_GATE',near,'IMAGE',out.name,flush=True)
finally:
 for f in files:f.unlink(missing_ok=True)
 print('ALL_NEAR_GATE_FLAGS_CLEANED',flush=True)
