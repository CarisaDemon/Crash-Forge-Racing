"""A/B/A of combined per-wheel affine transforms, 8-bot Oxide, silent no-focus."""
from pathlib import Path
from bench_no_focus_20261009 import bench
from PIL import Image, ImageDraw
import time, re
GAME=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music')
D=GAME/'debug'
EXE='ctr_native_tire_affine_20261010.exe'
AFF=D/'tires_affine_cache_qa.enable'
SNAPS=[D/'level_pc_snapshot.enable',D/'level_pc_snapshot_series.enable']
ALL=[AFF]+SNAPS
assert (GAME/EXE).exists(),'Missing QA exe'
assert not any(f.exists() for f in ALL),'Preexisting marker - refuse concurrent test'
assert not any((D/k).exists() for k in
 ('perf.autorun','perf.exit_after_stress','perf.stop_after_frames',
  'tires_packet_template_qa.enable','gpu_vbo_orphan_qa.enable'))
results={}
try:
 for label,optimized in (('original_A',False),('wheel_affine_B',True),('original_A2',False)):
  before={p.name for p in (D/'perf').iterdir() if p.is_dir()}
  markers=SNAPS+([AFF] if optimized else [])
  t=time.time()
  try:
   for m in markers:m.write_text('1',encoding='ascii')
   print('AFFINE_ABA_START',label,time.strftime('%H:%M:%S'),flush=True)
   bench(EXE,5000)
   fresh=[p for p in (D/'perf').iterdir() if p.is_dir() and p.name not in before]
   assert fresh,'No new perf session'
   session=max(fresh,key=lambda p:p.stat().st_mtime)
   log=(session/'runtime.log').read_text(encoding='utf8',errors='replace')
   match=re.findall(r'\[PERF TEST\] RESULT frames=5000[^\r\n]*',log)
   assert match,'Incomplete stress test'
   verify=re.findall(r'\[TIRE AFFINE QA\] comparisons=(\d+) mismatches=(\d+) maxDeltaXYZ=(\d+)',log)
   if optimized:assert '[TIRE AFFINE QA] affine wheel transform ON' in log,'Not enabled'
   if optimized:assert verify,'No affine comparisons: must not count speedup'
   if not optimized:assert 'affine wheel transform ON' not in log,'Unexpected enabled baseline'
   if verify:
    sums=[sum(int(row[i]) for row in verify) for i in range(3)]
    print('AFFINE_QA_MISMATCH_COUNTS',label,'compared',sums[0],
          'mismatched',sums[1],'maxDelta',max(int(row[2]) for row in verify),flush=True)
   print('AFFINE_ABA_RESULT',label,session.name,match[-1],flush=True)
   sheet=Image.new('RGB',(1620,720))
   draw=ImageDraw.Draw(sheet)
   for idx,frame in enumerate((240,800,1500,2500,3800)):
    f=D/f'level_pc_series_after_{frame:04d}.ppm'
    assert f.exists() and f.stat().st_mtime>=t-2,'Missing/fake prior screenshot '+str(frame)
    pic=Image.open(f).convert('RGB')
    pic.thumbnail((540,330))
    x=(idx%3)*540;y=(idx//3)*360
    sheet.paste(pic,(x,y+18))
    draw.text((x+6,y+4),f'{label} frame {frame}',fill='white')
   path=D/f'pc_tire_affine_{label}_20261010.jpg'
   sheet.save(path,quality=82)
   print('AFFINE_ABA_IMAGE',path,flush=True)
   results[label]=(session.name,match[-1],verify[-1] if verify else None)
  finally:
   for m in markers:m.unlink(missing_ok=True)
 print('AFFINE_ABA_SUMMARY',results,flush=True)
finally:
 for m in ALL:m.unlink(missing_ok=True)
 print('AFFINE_ABA_FLAGS_CLEANED',flush=True)
