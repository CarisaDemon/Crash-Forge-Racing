"""Validate real GLSL drawing of native OBJ resident VBO in isolated framebuffer."""
from pathlib import Path
from bench_no_focus_20261009 import bench,GAME,PERF,MARK
import re,time
EXE='ctr_native_gpu_models_shader_20261010.exe'
flags=[MARK/'gpu_models_resident_qa.enable',
       MARK/'gpu_models_shader_probe_qa.enable']
assert (GAME/EXE).exists(),'QA binary missing'
assert not any(p.exists() for p in flags),'Other model QA marker already present'
assert not any((MARK/x).exists() for x in
 ('perf.autorun','perf.exit_after_stress','perf.stop_after_frames')),'Another benchmark is active'
before={p.name for p in PERF.iterdir() if p.is_dir()}
try:
 for p in flags:p.write_text('1',encoding='ascii')
 print('GPU_SHADER_QA_BEGIN',time.strftime('%H:%M:%S'),flush=True)
 bench(EXE,5000)
 sessions=[p for p in PERF.iterdir() if p.is_dir() and p.name not in before]
 assert sessions,'No benchmark session created'
 session=max(sessions,key=lambda p:p.stat().st_mtime)
 log=(session/'runtime.log').read_text(errors='replace')
 result=re.findall(r'\[PERF TEST\] RESULT frames=5000[^\r\n]*',log)
 assert result,'Incomplete stress test'
 mesh=re.findall(r'\[MODEL GPU QA\] resident mesh=',log)
 assert len(mesh)>=4,'GPU resident model cache inactive'
 probe=re.search(r'\[MODEL GPU QA\] hidden shader draw shaderLinked=(\d+) meshTris=(\d+) activePixels=(\d+)/16384 glError=0x([0-9a-f]+)',log)
 assert probe,'No hidden draw QA result'
 print('GPU_SHADER_QA_PROBE',probe.group(0),flush=True)
 assert int(probe.group(1))==1,'Shader did not link'
 assert int(probe.group(3))>100,'Vertex shader did not draw visible triangles'
 assert int(probe.group(4),16)==0,'GL API error'
 assert '[MODEL GPU QA] VBO create failed' not in log
 assert '[MODEL GPU QA] shader link fail' not in log
 print('GPU_SHADER_QA_RESULT',session.name,result[-1],flush=True)
 print('GPU_SHADER_QA_PASSED',len(mesh),'resident_meshes',flush=True)
finally:
 for p in flags:p.unlink(missing_ok=True)
 print('GPU_SHADER_QA_FLAGS_CLEANED',flush=True)
