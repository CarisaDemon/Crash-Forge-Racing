"""8-bot GPU terrain backface-culling safety QA, only same-game screenshots.
Mode 0: no culling; mode 1: CCW front; mode 2: CW front.
Each has PS1 world bypass, z-buffer, depth scale 2.5, early drawing,
5 frames of own-game framebuffer at staggered times. No keyboard/mouse.
"""
from pathlib import Path
from bench_no_focus_20261009 import bench
from PIL import Image,ImageDraw
import time,shutil
game=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music')
debug=game/'debug';exe='ctr_native_gpu_cull_series_20261009.exe'
assert (game/exe).exists()
markers={
 'level_pc_gpu_replace_stress.txt':'3',
 'level_pc_material_preview.enable':'1',
 'level_pc_gpu_depth_stress.enable':'1',
 'level_pc_gpu_draw_early_stress.enable':'1',
 'level_pc_depth_interop_stress.enable':'1',
 'level_pc_gpu_depth_scale_stress.txt':'2.5',
 'level_pc_snapshot.enable':'1',
 'level_pc_snapshot_series.enable':'1'
}
cull=debug/'level_pc_gpu_face_cull_stress.txt'
allmarkers=[debug/name for name in markers]+[cull]
assert not any(x.exists() for x in allmarkers),'Test markers already in use'
try:
 for mode in (0,1,2):
  print('GPU_CULL_QA',mode,'START',time.strftime('%H:%M:%S'),flush=True)
  known={x.name for x in (debug/'perf').iterdir() if x.is_dir()}
  for name,value in markers.items():(debug/name).write_text(value,encoding='ascii')
  cull.write_text(str(mode),encoding='ascii')
  try:bench(exe,5000)
  finally:
   for flag in allmarkers:flag.unlink(missing_ok=True)
  newer=[x for x in (debug/'perf').iterdir() if x.is_dir() and x.name not in known]
  if newer:
   folder=max(newer,key=lambda p:p.stat().st_mtime)
   txt=(folder/'runtime.log').read_text(encoding='utf8',errors='replace').splitlines()
   print('GPU_CULL_QA',mode,'PERF',folder.name,flush=True)
   for k in ('[PERF TEST] RESULT','[LEVEL PC GPU] stress face-cull GL_FRONT_FACE'):
    m=[z for z in txt if k in z]
    if m:print('LOG',mode,m[-1],flush=True)
  ims=[]
  for frame in (240,800,1500,2500,3800):
   p=debug/f'level_pc_series_after_{frame:04d}.ppm'
   if not p.exists():
    print('MISSING_IMAGE',mode,frame,flush=True);continue
   im=Image.open(p).convert('RGB')
   # Capture topological correctness in the visible game content only.
   im.thumbnail((540,330))
   ims.append((frame,im.copy()))
  if ims:
   canvas=Image.new('RGB',(540*3,360*2))
   dr=ImageDraw.Draw(canvas)
   for i,(frame,im) in enumerate(ims):
    x=(i%3)*540;y=(i//3)*360
    canvas.paste(im,(x,y+18))
    dr.text((x+7,y+4),f'CULL={mode} FRAME={frame}',fill='white')
   out=debug/f'pc_cull_series_mode_{mode}.jpg'
   canvas.save(out,'JPEG',quality=73,optimize=True)
   print('CONTACT_SHEET',out,'BYTES',out.stat().st_size,flush=True)
  print('GPU_CULL_QA',mode,'END',time.strftime('%H:%M:%S'),flush=True)
finally:
 for flag in allmarkers:flag.unlink(missing_ok=True)
 print('ALL_CULL_QA_FLAGS_CLEANED',flush=True)
