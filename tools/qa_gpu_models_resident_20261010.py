"""Validate staging/upload of immutable OBJ meshes into GPU resident VBOs.
Run standard Oxide stress without focus or sound, and keep PS1 pixel output.
"""
from pathlib import Path
from bench_no_focus_20261009 import bench,GAME,PERF,MARK
from PIL import Image,ImageDraw
import re,time
exe='ctr_native_gpu_models_resident_20261010.exe'
flag=MARK/'gpu_models_resident_qa.enable'
shots=[MARK/'level_pc_snapshot.enable',MARK/'level_pc_snapshot_series.enable']
markers=[flag]+shots
assert (GAME/exe).exists(),'Missing QA binary'
assert not any(p.exists() for p in markers),'QA marker already active'
assert not any((MARK/n).exists() for n in
 ('perf.autorun','perf.exit_after_stress','perf.stop_after_frames',
  'gpu_models_resident_qa.disable')), 'Other benchmark active'
before={p.name for p in PERF.iterdir() if p.is_dir()}
start=time.time()
try:
 for p in markers:p.write_text('1',encoding='ascii')
 print('GPU_MODEL_QA_BEGIN',time.strftime('%H:%M:%S'),flush=True)
 bench(exe,5000)
 fresh=[p for p in PERF.iterdir() if p.is_dir() and p.name not in before]
 assert fresh,'No new QA performance directory'
 session=max(fresh,key=lambda p:p.stat().st_mtime)
 log=(session/'runtime.log').read_text(encoding='utf8',errors='replace')
 assert '[PERF TEST] RESULT frames=5000' in log,'Incomplete 5000-frame stress test'
 assert '[MODEL GPU QA] immutable model VBO residency enabled' in log,'QA opt-in not enabled'
 done=re.findall(r'\[MODEL GPU QA\] resident mesh=(\d+) tris=(\d+) verts=(\d+) bytes=(\d+) wheelMask=0x([0-9a-f]+) totalMeshes=(\d+) totalBytes=(\d+) GL=OK',log)
 print('GPU_MODEL_QA_RESIDENT_MESH_COUNT',len(done),flush=True)
 assert len(done)>=3,'Not enough resident mesh uploads to validate characters/karts/wheels'
 assert any(int(x[4],16)!=0 for x in done),'3D wheels did not upload'
 assert any(int(x[4],16)==0 for x in done),'Rigid custom body/kart did not upload'
 for line in re.findall(r'\[MODEL GPU QA\][^\r\n]+',log)[:32]:
  print('GPU_MODEL_QA_LOG',line,flush=True)
 assert '[MODEL GPU QA] VBO create failed' not in log,'GL resource creation failed'
 canvas=Image.new('RGB',(1620,720));draw=ImageDraw.Draw(canvas)
 for i,frame in enumerate((240,800,1500,2500,3800)):
  imagefile=MARK/f'level_pc_series_after_{frame:04d}.ppm'
  assert imagefile.exists() and imagefile.stat().st_mtime>=start-2,'Missing fresh screenshot '+str(frame)
  im=Image.open(imagefile).convert('RGB')
  im.thumbnail((540,330))
  x=(i%3)*540;y=(i//3)*360
  canvas.paste(im,(x,y+18))
  draw.text((x+6,y+3),f'GPU resident QA frame={frame}',fill='white')
 output=MARK/'pc_gpu_models_resident_qa_20261010.jpg'
 canvas.save(output,quality=84)
 result=re.search(r'\[PERF TEST\] RESULT frames=5000[^\r\n]*',log)
 print('GPU_MODEL_QA_RESULT',session.name,result.group(0) if result else '(none)',flush=True)
 print('GPU_MODEL_QA_SCREENSHOTS',output.name,output.stat().st_size,flush=True)
 print('GPU_MODEL_QA_UPLOADED_TRIANGLES',sum(int(x[1]) for x in done),flush=True)
 print('GPU_MODEL_QA_MAX_RESIDENT_BYTES',max(int(x[6]) for x in done),flush=True)
finally:
 for p in markers:p.unlink(missing_ok=True)
 print('GPU_MODEL_QA_FLAGS_CLEANED',flush=True)
