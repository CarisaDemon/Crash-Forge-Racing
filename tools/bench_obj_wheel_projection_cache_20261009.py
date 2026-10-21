"""Native OBJ wheel projection reuse: A/B/A stress with resource profiles and game-only screenshots."""
from pathlib import Path
from bench_no_focus_20261009 import bench
from PIL import Image, ImageDraw
import time,re
game=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music')
debug=game/'debug'
perf=debug/'perf'
exe='ctr_native_obj_wheelcache_20261009.exe'
wheel=debug/'obj_wheel_projection_cache.enable'
profile=debug/'renderbucket_profile.enable'
snapshots=[debug/'level_pc_snapshot.enable',debug/'level_pc_snapshot_series.enable']
flags=[wheel,profile]+snapshots
assert (game/exe).is_file(),'QA exe not yet ready'
assert not any(f.exists() for f in flags),'Concurrent QA flags, refusing to run'
assert not any((debug/k).exists() for k in ('level_pc_gpu_replace_stress.txt','obj_packet_axis_cache.disable'))
summary={}
try:
 for label,enabled in (('baseline_A',False),('wheel_cache_B',True),('baseline_A2',False)):
  last={d.name for d in perf.iterdir() if d.is_dir()}
  markers=[profile]+snapshots+([wheel] if enabled else [])
  start=time.time()
  try:
   for f in markers:f.write_text('1',encoding='ascii')
   print('WHEEL_ABA_BEGIN',label,time.strftime('%H:%M:%S'),flush=True)
   bench(exe,5000)
   fresh=[d for d in perf.iterdir() if d.is_dir() and d.name not in last]
   assert fresh,'Missing performance session'
   session=max(fresh,key=lambda f:f.stat().st_mtime)
   logs=(session/'runtime.log').read_text(encoding='utf-8',errors='replace').splitlines()
   result=[l for l in logs if '[PERF TEST] RESULT frames=5000' in l]
   assert result,'Stress test did not complete 5000 frames'
   alloc=[l for l in logs if '[OBJ WHEEL CACHE] allocated' in l]
   hits=[l for l in logs if '[OBJ WHEEL CACHE] lookups=' in l]
   if enabled:
    assert alloc and hits, 'No wheel cache was exercised; abort unsafe speed claim'
   print('WHEEL_ABA_RESULT',label,session.name,result[-1],flush=True)
   print('WHEEL_ABA_USAGE',label,'allocations',len(alloc),'hit_reports',len(hits),
         'last_hit_sample',hits[-1] if hits else '',flush=True)
   profileLines=[l for l in logs if '[RENDERBUCKET PROFILE] frames=' in l]
   for l in profileLines[-4:]:print('WHEEL_ABA_OBJ_PROFILE',label,l,flush=True)
   contact=Image.new('RGB',(1620,720));draw=ImageDraw.Draw(contact)
   for index,frame in enumerate((240,800,1500,2500,3800)):
    imgfile=debug/f'level_pc_series_after_{frame:04d}.ppm'
    assert imgfile.exists() and imgfile.stat().st_mtime >= start-2,'Stale image '+str(frame)
    im=Image.open(imgfile).convert('RGB');im.thumbnail((540,330))
    x=index%3*540;y=index//3*360
    contact.paste(im,(x,y+18))
    draw.text((x+5,y+3),label+' frame='+str(frame),fill='white')
   picture=debug/f'pc_obj_wheelcache_{label}_20261009.jpg'
   contact.save(picture,quality=83)
   summary[label]=(session.name,result[-1],len(alloc),len(hits))
   print('WHEEL_ABA_PICTURE',label,picture.name,flush=True)
  finally:
   for f in markers:f.unlink(missing_ok=True)
 print('WHEEL_ABA_SUMMARY',summary,flush=True)
finally:
 for f in flags:f.unlink(missing_ok=True)
 print('WHEEL_ABA_ALL_MARKERS_CLEANED',flush=True)
