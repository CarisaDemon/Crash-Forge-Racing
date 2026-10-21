"""8-bot GT3 wheel static material packet template A/B/A comparison, same QA EXE."""
from pathlib import Path
from bench_no_focus_20261009 import bench
from PIL import Image,ImageDraw
import time,re
game=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music')
debug=game/'debug'
exe='ctr_native_tire_templates_20261010.exe'
flag=debug/'tires_packet_template_qa.enable'
snap=(debug/'level_pc_snapshot.enable',debug/'level_pc_snapshot_series.enable')
marks=[flag]+list(snap)
assert (game/exe).exists()
assert not any(p.exists() for p in marks)
assert not any((debug/p).exists() for p in (
 'perf.autorun','perf.exit_after_stress','perf.stop_after_frames','renderbucket_profile.enable'))
summary={}
try:
 for label,enabled in (('original_A',False),('tire_templates_B',True),('original_A2',False)):
  active=list(snap)+([flag] if enabled else [])
  seen={p.name for p in (debug/'perf').iterdir() if p.is_dir()}
  start=time.time()
  try:
   for p in active:p.write_text('1',encoding='ascii')
   print('TIRE_TPL_ABA_START',label,time.strftime('%H:%M:%S'),flush=True)
   bench(exe,5000)
   new=[p for p in (debug/'perf').iterdir() if p.is_dir() and p.name not in seen]
   assert new,'No new benchmark session'
   session=max(new,key=lambda p:p.stat().st_mtime)
   log=(session/'runtime.log').read_text(encoding='utf8',errors='replace')
   result=re.findall(r'\[PERF TEST\] RESULT frames=5000[^\r\n]*',log)
   assert result,'Benchmark incomplete'
   tplCount=log.count('[TIRE PACKET QA] static template built')
   if enabled: assert tplCount>0,'Not a valid template benchmark: flag did not exercise templates'
   print('TIRE_TPL_ABA_RESULT',label,session.name,result[-1],
         'template_meshes',tplCount,flush=True)
   page=Image.new('RGB',(1620,720));draw=ImageDraw.Draw(page)
   for i,frame in enumerate((240,800,1500,2500,3800)):
    file=debug/f'level_pc_series_after_{frame:04d}.ppm'
    assert file.exists() and file.stat().st_mtime>=start-2,'Stale screenshot'
    img=Image.open(file).convert('RGB');img.thumbnail((540,330))
    x=i%3*540;y=i//3*360
    page.paste(img,(x,y+18))
    draw.text((x+6,y+3),label+' frame='+str(frame),fill='white')
   dest=debug/f'pc_tire_tpl_{label}_20261010.jpg'
   page.save(dest,quality=82)
   print('TIRE_TPL_ABA_IMAGE',label,dest.name,flush=True)
   summary[label]=(session.name,result[-1],tplCount)
  finally:
   for p in active:p.unlink(missing_ok=True)
 print('TIRE_TPL_ABA_SUMMARY',summary,flush=True)
finally:
 for p in marks:p.unlink(missing_ok=True)
 print('TIRE_TPL_ABA_ALL_FLAGS_CLEANED',flush=True)
