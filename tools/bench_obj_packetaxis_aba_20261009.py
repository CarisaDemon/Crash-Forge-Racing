"""Benchmark opt-in rigid OBJ B3 screen coordinate packet quantization A/B/A, QA exe only."""
from pathlib import Path
from bench_no_focus_20261009 import bench
from PIL import Image,ImageDraw
import time,re,statistics
g=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music')
d=g/'debug'
exe='ctr_native_obj_packetaxis_20261009.exe'
marker=d/'obj_packet_axis_cache.enable'
prof=d/'renderbucket_profile.enable'
shots=[d/'level_pc_snapshot.enable',d/'level_pc_snapshot_series.enable']
flags=[marker,prof]+shots
assert (g/exe).is_file() and not any(f.exists() for f in flags)
assert not (d/'level_pc_gpu_replace_stress.txt').exists()
resultdata={}
try:
 for label,enabled in (('original_A',False),('axis_cache_B',True),('original_A2',False)):
  active=[prof]+shots+([marker] if enabled else [])
  known={p.name for p in (d/'perf').iterdir() if p.is_dir()}
  start=time.time()
  try:
   for f in active:f.write_text('1',encoding='ascii')
   print('AXIS_ABA_START',label,time.strftime('%H:%M:%S'),flush=True)
   bench(exe,5000)
   new=[p for p in (d/'perf').iterdir() if p.is_dir() and p.name not in known]
   assert new,'No new performance session'
   session=max(new,key=lambda p:p.stat().st_mtime)
   rows=(session/'runtime.log').read_text(encoding='utf8',errors='replace').splitlines()
   result=[x for x in rows if '[PERF TEST] RESULT frames=5000' in x]
   assert result,'Incomplete stress test'
   enabledLogs=[x for x in rows if '[OBJ AXIS CACHE QA] ON' in x]
   if enabled:assert enabledLogs,'Axis cache marker did not take effect'
   profileRows=[x for x in rows if '[RENDERBUCKET PROFILE]' in x and ' obj=' in x]
   # This profile is diagnostic and workload dependent.
   objStats=[]
   for row in profileRows:
    m=re.search(r'\bobj=(\d+\.\d+)ms/(\d+)',row)
    if m and int(m.group(2))>=100:
     objStats.append((float(m.group(1)),int(m.group(2))))
   if objStats:
    print('AXIS_OBJ_PROFILE',label,'sampled_intervals',len(objStats),
          'mean_ms',round(statistics.mean(v[0] for v in objStats),4),
          'max_ms',round(max(v[0] for v in objStats),4),flush=True)
   print('AXIS_ABA_RESULT',label,session.name,result[-1],flush=True)
   contact=Image.new('RGB',(1620,720));draw=ImageDraw.Draw(contact)
   for i,frame in enumerate((240,800,1500,2500,3800)):
    src=d/f'level_pc_series_after_{frame:04d}.ppm'
    assert src.exists() and src.stat().st_mtime>=start-2,'Stale game screenshot '+str(frame)
    im=Image.open(src).convert('RGB');im.thumbnail((540,330))
    x=i%3*540;y=i//3*360
    contact.paste(im,(x,y+18))
    draw.text((x+5,y+4),f'{label} frame={frame}',fill='white')
   pic=d/f'pc_obj_axis_{label}_20261009.jpg'
   contact.save(pic,quality=82)
   resultdata[label]=(session.name,result[-1])
   print('AXIS_ABA_IMAGE',label,pic.name,flush=True)
  finally:
   for f in active:f.unlink(missing_ok=True)
 print('AXIS_ABA_SUMMARY',resultdata,flush=True)
finally:
 for f in flags:f.unlink(missing_ok=True)
 print('AXIS_ABA_ALL_MARKERS_CLEANED',flush=True)
