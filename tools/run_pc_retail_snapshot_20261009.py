"""Capture native retail PS1 terrain baseline from same stress test, game framebuffer only."""
from pathlib import Path
from bench_no_focus_20261009 import bench
from PIL import Image, ImageDraw
import time
D=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\debug')
files=[D/'level_pc_snapshot.enable',D/'level_pc_snapshot_series.enable']
assert not any(p.exists() for p in files)
try:
 for p in files:p.write_text('1',encoding='ascii')
 bench('ctr_native_gpu_cull_series_20261009.exe',5000)
 ims=[]
 for frame in (240,800,1500,2500,3800):
  p=D/f'level_pc_series_after_{frame:04d}.ppm'
  if not p.exists():continue
  im=Image.open(p).convert('RGB')
  im.thumbnail((540,330))
  ims.append((frame,im.copy()))
 if ims:
  out=Image.new('RGB',(1620,720));draw=ImageDraw.Draw(out)
  for i,(f,im) in enumerate(ims):
   x=i%3*540;y=i//3*360
   out.paste(im,(x,y+18))
   draw.text((x+8,y+4),f'RETAIL FRAME={f}',fill='white')
  path=D/'pc_retail_series_20261009.jpg'
  out.save(path,quality=80)
  print('RETAIL_CONTACT',str(path),path.stat().st_size,flush=True)
finally:
 for p in files:p.unlink(missing_ok=True)
 print('RETAIL_FLAGS_CLEANED',flush=True)
