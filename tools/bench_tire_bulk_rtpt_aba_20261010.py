"""RTPT multi-vertex 3D wheel batching A/B/A, silent 5k-frame no-focus QA."""
from pathlib import Path
from bench_no_focus_20261009 import bench
from PIL import Image,ImageDraw
import time,re
GAME=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music')
D=GAME/'debug'
EXE='ctr_native_tire_bulk_rtpt_20261010.exe'
FLAG=D/'tires_bulk_rtpt_qa.enable'
SNAPS=[D/'level_pc_snapshot.enable',D/'level_pc_snapshot_series.enable']
FLAGS=[FLAG]+SNAPS
assert (GAME/EXE).exists(),'QA binary does not exist'
assert not any(x.exists() for x in FLAGS),'Concurrent benchmark marker present'
assert not any((D/x).exists() for x in (
 'perf.autorun','perf.exit_after_stress','perf.stop_after_frames',
 'tires_affine_cache_qa.enable','tires_packet_template_qa.enable'))
reports={}
try:
 for label,use_bulk in (('original_A',False),('bulk_RTPT_B',True),('original_A2',False)):
  recent={p.name for p in (D/'perf').iterdir() if p.is_dir()}
  active=SNAPS+([FLAG] if use_bulk else [])
  started=time.time()
  try:
   for p in active:p.write_text('1',encoding='ascii')
   print('BULK_ABA_START',label,time.strftime('%H:%M:%S'),flush=True)
   bench(EXE,5000)
   fresh=[p for p in (D/'perf').iterdir() if p.is_dir() and p.name not in recent]
   assert fresh,'No benchmark session'
   session=max(fresh,key=lambda p:p.stat().st_mtime)
   log=(session/'runtime.log').read_text(encoding='utf8',errors='replace')
   results=re.findall(r'\[PERF TEST\] RESULT frames=5000[^\r\n]*',log)
   assert results,'Incomplete stress measurement'
   init=re.findall(r'\[TIRE BULK QA\] mesh triangles=(\d+) vertices=(\d+) bulk positions=([^\r\n]+)',log)
   compare=re.findall(r'\[TIRE BULK QA\] RTPT_vs_RTPS compared=(\d+) mismatches=(\d+)',log)
   if use_bulk:
    assert init,'No wheel batch mesh was built - invalid B test'
    assert compare,'No GTE RTPT vs RTPS comparisons'
   else:
    assert not init,'Unexpected batch in baseline'
   print('BULK_ABA_RESULT',label,session.name,results[-1],flush=True)
   if init:print('BULK_ABA_MESH_COUNTS',init[:15],flush=True)
   if compare:
    print('BULK_ABA_GTE_PARITY',label,'compared',sum(int(x[0]) for x in compare),
          'mismatch',sum(int(x[1]) for x in compare),flush=True)
   canvas=Image.new('RGB',(1620,720));draw=ImageDraw.Draw(canvas)
   for idx,frame in enumerate((240,800,1500,2500,3800)):
    path=D/f'level_pc_series_after_{frame:04d}.ppm'
    assert path.exists() and path.stat().st_mtime>=started-2,'Stale/missing PPM'
    image=Image.open(path).convert('RGB')
    image.thumbnail((540,330))
    x=idx%3*540;y=idx//3*360
    canvas.paste(image,(x,y+18))
    draw.text((x+6,y+4),f'{label} frame={frame}',fill='white')
   dest=D/f'pc_tire_bulk_{label}_20261010.jpg'
   canvas.save(dest,quality=82)
   print('BULK_ABA_IMAGE',dest.name,flush=True)
   reports[label]=(session.name,results[-1],len(init),
          sum(int(x[1]) for x in compare))
  finally:
   for p in active:p.unlink(missing_ok=True)
 print('BULK_ABA_SUMMARY',reports,flush=True)
finally:
 for p in FLAGS:p.unlink(missing_ok=True)
 print('BULK_ABA_FLAGS_CLEANED',flush=True)
