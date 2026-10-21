"""A/B/A of GL streaming buffer rename, same native CTR exe, no desktop input."""
from pathlib import Path
from bench_no_focus_20261009 import bench
from PIL import Image,ImageDraw
import time,re
game=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music')
debug=game/'debug'
exe='ctr_native_vbo_orphan_20261010.exe'
marker=debug/'gpu_vbo_orphan_qa.enable'
shots=[debug/'level_pc_snapshot.enable',debug/'level_pc_snapshot_series.enable']
flags=[marker]+shots
assert (game/exe).exists(),'QA binary missing'
assert not any(p.exists() for p in flags),'Concurrent run markers present'
assert not any((debug/f).exists() for f in (
 'perf.autorun','perf.exit_after_stress','perf.stop_after_frames',
 'level_pc_gpu_replace_stress.txt','tires_packet_template_qa.enable'))
summary={}
try:
 for label,active in [('original_A',False),('vbo_orphan_B',True),('original_A2',False)]:
  files=shots+([marker] if active else [])
  before={p.name for p in (debug/'perf').iterdir() if p.is_dir()}
  start=time.time()
  try:
   for f in files:f.write_text('1',encoding='ascii')
   print('VBO_ABA_BEGIN',label,time.strftime('%H:%M:%S'),flush=True)
   bench(exe,5000)
   fresh=[p for p in (debug/'perf').iterdir() if p.is_dir() and p.name not in before]
   assert fresh,'No new perf session'
   session=max(fresh,key=lambda p:p.stat().st_mtime)
   logs=(session/'runtime.log').read_text(encoding='utf8',errors='replace')
   result=re.findall(r'\[PERF TEST\] RESULT frames=5000[^\r\n]*',logs)
   assert result,'Incomplete 5000-frame measurement'
   enabled='[GPU VBO QA] GL buffer orphaning active during stress' in logs
   assert enabled == active,'VBO QA flag state does not match test label'
   print('VBO_ABA_RESULT',label,session.name,result[-1],flush=True)
   contact=Image.new('RGB',(1620,720));draw=ImageDraw.Draw(contact)
   for i,frame in enumerate((240,800,1500,2500,3800)):
    file=debug/f'level_pc_series_after_{frame:04d}.ppm'
    assert file.exists() and file.stat().st_mtime>=start-2,'Stale snapshot frame '+str(frame)
    im=Image.open(file).convert('RGB');im.thumbnail((540,330))
    x=i%3*540;y=i//3*360
    contact.paste(im,(x,y+18))
    draw.text((x+6,y+3),f'{label} frame={frame}',fill='white')
   picture=debug/f'pc_vbo_orphan_{label}_20261010.jpg'
   contact.save(picture,quality=83)
   summary[label]=(session.name,result[-1])
   print('VBO_ABA_IMAGE',picture.name,flush=True)
  finally:
   for f in files:f.unlink(missing_ok=True)
 print('VBO_ABA_SUMMARY',summary,flush=True)
finally:
 for f in flags:f.unlink(missing_ok=True)
 print('VBO_ABA_FLAGS_CLEANED',flush=True)
