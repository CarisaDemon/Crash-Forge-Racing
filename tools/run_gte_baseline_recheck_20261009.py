"""A-B-A control: recheck old exact GTE divider after dense-cache benchmark."""
from pathlib import Path
from bench_no_focus_20261009 import bench
from PIL import Image,ImageDraw
import time
g=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music');d=g/'debug'
exe='ctr_native_gpu_far_strict_20261009.exe'
flags=(d/'level_pc_snapshot.enable',d/'level_pc_snapshot_series.enable')
assert (g/exe).exists() and (d/'gte_division_cache.disable').exists()
assert not (d/'gte_dense_cache.enable').exists()
assert not any(p.exists() for p in flags)
before={p.name for p in (d/'perf').iterdir() if p.is_dir()}
start=time.time()
try:
 for p in flags:p.write_text('1',encoding='ascii')
 print('GTE_ABA_RECHECK_START',flush=True)
 bench(exe,5000)
 new=[p for p in (d/'perf').iterdir() if p.is_dir() and p.name not in before]
 assert new,'No performance session'
 session=max(new,key=lambda p:p.stat().st_mtime)
 rows=(session/'runtime.log').read_text(encoding='utf8',errors='replace').splitlines()
 result=[row for row in rows if '[PERF TEST] RESULT frames=5000' in row]
 assert result,'Missing 5000-frame result'
 print('GTE_ABA_RECHECK_RESULT',session.name,result[-1],flush=True)
 img=Image.new('RGB',(1620,720));draw=ImageDraw.Draw(img)
 for i,frame in enumerate((240,800,1500,2500,3800)):
  path=d/f'level_pc_series_after_{frame:04d}.ppm'
  assert path.exists() and path.stat().st_mtime>=start-2
  im=Image.open(path).convert('RGB');im.thumbnail((540,330))
  x=i%3*540;y=i//3*360;img.paste(im,(x,y+18))
  draw.text((x+6,y+3),f'GTE original retest frame={frame}',fill='white')
 target=d/'pc_gte_original_division_recheck_20261009.jpg'
 img.save(target,quality=82)
 print('GTE_ABA_RECHECK_IMAGE',target,flush=True)
finally:
 for p in flags:p.unlink(missing_ok=True)
 print('GTE_ABA_MARKERS_CLEANED',flush=True)
