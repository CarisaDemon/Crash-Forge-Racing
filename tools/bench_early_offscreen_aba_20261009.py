"""Pixel and performance A-B-A for experimental early packed-SXY culling; no input."""
from pathlib import Path
from bench_no_focus_20261009 import bench
from PIL import Image,ImageDraw,ImageChops,ImageStat
import time,re
g=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music')
d=g/'debug';exe='ctr_native_earlyoffscreen_20261009.exe'
candidate=d/'level_early_offscreen_nclip_qa.enable'
images=['240','800','1500','2500','3800']
shots=(d/'level_pc_snapshot.enable',d/'level_pc_snapshot_series.enable')
flags=(candidate,)+shots
assert (g/exe).exists() and not any(p.exists() for p in flags)
assert not (d/'level_pc_gpu_replace_stress.txt').exists()
assert not (d/'level_dynamic_near_stages.enable').exists()
reports={}
try:
 for label,early in [('original_A',False),('early_B',True),('original_A2',False)]:
  markers=list(shots)+([candidate] if early else [])
  previous={p.name for p in (d/'perf').iterdir() if p.is_dir()}
  start=time.time()
  try:
   for p in markers:p.write_text('1',encoding='ascii')
   print('EARLY_ABA_START',label,time.strftime('%H:%M:%S'),flush=True)
   bench(exe,5000)
   new=[p for p in (d/'perf').iterdir() if p.is_dir() and p.name not in previous]
   assert new,'No new performance session'
   session=max(new,key=lambda p:p.stat().st_mtime)
   lines=(session/'runtime.log').read_text(encoding='utf8',errors='replace').splitlines()
   result=[s for s in lines if '[PERF TEST] RESULT frames=5000' in s]
   assert result,'Incomplete stress test'
   counts=[]
   for line in lines:
    m=re.search(r'\[EARLY OFFSCREEN QA\] faces=(\d+) earlyCulled=(\d+)',line)
    if m:counts.append(tuple(map(int,m.groups())))
   reports[label]={'session':session.name,'result':result[-1],
                   'checked':sum(n for n,_ in counts),
                   'culled':sum(n for _,n in counts)}
   print('EARLY_ABA_RESULT',label,session.name,result[-1],flush=True)
   print('EARLY_ABA_CULL',label,'faces',reports[label]['checked'],'culled',reports[label]['culled'],flush=True)
   contact=Image.new('RGB',(1620,720));draw=ImageDraw.Draw(contact)
   for i,frame in enumerate(images):
    source=d/f'level_pc_series_after_{int(frame):04d}.ppm'
    assert source.exists() and source.stat().st_mtime>=start-2,'Stale or missing image'
    img=Image.open(source).convert('RGB')
    snapshot=d/f'early_offscreen_{label}_frame{frame}_20261009.png'
    img.save(snapshot)
    img.thumbnail((540,330))
    x=i%3*540;y=i//3*360
    contact.paste(img,(x,y+18))
    draw.text((x+6,y+4),f'{label}: frame={frame}',fill='white')
   path=d/f'pc_early_offscreen_{label}_20261009.jpg'
   contact.save(path,quality=81)
   print('EARLY_ABA_CONTACT',label,str(path),flush=True)
  finally:
   for p in markers:p.unlink(missing_ok=True)
 try:
  for frame in images:
   a=Image.open(d/f'early_offscreen_original_A_frame{frame}_20261009.png').convert('RGB')
   b=Image.open(d/f'early_offscreen_early_B_frame{frame}_20261009.png').convert('RGB')
   if a.size==b.size:
    stat=ImageStat.Stat(ImageChops.difference(a,b))
    print('EARLY_ABA_PIXEL_DIFF',frame,'MAE',round(sum(stat.mean)/3,3),flush=True)
 except Exception as e:
  print('EARLY_ABA_IMAGE_COMPARE_FAIL',repr(e),flush=True)
 print('EARLY_ABA_SUMMARY',reports,flush=True)
finally:
 for p in flags:p.unlink(missing_ok=True)
 print('EARLY_ABA_ALL_FLAGS_CLEANED',flush=True)
