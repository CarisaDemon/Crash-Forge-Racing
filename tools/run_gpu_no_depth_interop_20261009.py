"""Stress QA without experimental PS1 depth interop. Game-only screenshots."""
from pathlib import Path
from bench_no_focus_20261009 import bench
from PIL import Image,ImageDraw
import time,sys
far=int(sys.argv[1]) if len(sys.argv)>1 else 850
assert far in (0,300,450,850,1200,1500,2000,3000,5000)
game=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music')
d=game/'debug'
exe='ctr_native_gpu_near_fallback_20261009.exe'
flags={'level_pc_gpu_replace_stress.txt':'1','level_pc_gpu_near_fallback_stress.txt':str(far),
 'level_pc_material_preview.enable':'1','level_pc_gpu_depth_stress.enable':'1',
 'level_pc_gpu_draw_early_stress.enable':'1','level_pc_snapshot.enable':'1',
 'level_pc_snapshot_series.enable':'1','level_pc_texture_lod_index.txt':'2'}
files=[d/name for name in flags]
assert (game/exe).exists() and not any(f.exists() for f in files)
assert not (d/'level_pc_depth_interop_stress.enable').exists()
start=time.time()
known={x.name for x in (d/'perf').iterdir() if x.is_dir()}
try:
 for k,v in flags.items():(d/k).write_text(v,encoding='ascii')
 print('NO_DEPTH_INTEROP_TEST_BEGIN',flush=True)
 bench(exe,5000)
 sessions=[x for x in (d/'perf').iterdir() if x.is_dir() and x.name not in known]
 assert sessions,'No new stress log'
 latest=max(sessions,key=lambda p:p.stat().st_mtime)
 lines=(latest/'runtime.log').read_text(encoding='utf8',errors='replace').splitlines()
 result=[s for s in lines if '[PERF TEST] RESULT frames=5000' in s]
 assert result,'Not 5000 frames'
 print('NO_DEPTH_INTEROP_RESULT',latest.name,result[-1],flush=True)
 out=Image.new('RGB',(1620,720));dr=ImageDraw.Draw(out)
 for i,frame in enumerate((240,800,1500,2500,3800)):
  f=d/f'level_pc_series_after_{frame:04d}.ppm'
  assert f.exists() and f.stat().st_mtime>=start-2, 'Stale snapshot'
  im=Image.open(f).convert('RGB');im.thumbnail((540,330))
  x=i%3*540;y=i//3*360;out.paste(im,(x,y+18))
  dr.text((x+6,y+4),f'RETAIL NEAR GPU FAR NO DEPTH INTEROP FRAME={frame}',fill='white')
 name=d/f'pc_gpu_far{far}_nointerop_20261009.jpg';out.save(name,quality=82)
 print('NO_DEPTH_INTEROP_IMAGE',name,flush=True)
finally:
 for p in files:p.unlink(missing_ok=True)
 print('NO_DEPTH_INTEROP_MARKERS_CLEANED',flush=True)
