"""Profile 1/13 of DYNAMIC_LIST faces, same PS1 renderer, test-only marker."""
from pathlib import Path
from bench_no_focus_20261009 import bench
import re,time
game=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music')
d=game/'debug';exe='ctr_native_dynface_prof_20261009.exe'
mark=d/'level_dynamic_face_subprofile.enable'
assert (game/exe).exists()
assert not mark.exists() and not (d/'level_dynamic_subprofile.enable').exists()
assert not (d/'level_pc_material_preview.enable').exists()
previous={p.name for p in (d/'perf').iterdir() if p.is_dir()}
try:
 mark.write_text('1',encoding='ascii')
 print('FACE_SUBPROFILE_STARTED',time.strftime('%H:%M:%S'),flush=True)
 bench(exe,5000)
 sessions=[p for p in (d/'perf').iterdir() if p.is_dir() and p.name not in previous]
 assert sessions,'No perf session'
 folder=max(sessions,key=lambda p:p.stat().st_mtime)
 log=(folder/'runtime.log').read_text(encoding='utf8',errors='replace').splitlines()
 result=[x for x in log if '[PERF TEST] RESULT frames=5000' in x]
 assert result,'Stress incomplete'
 samples=[x for x in log if '[DYN FACE PROFILE] calls=' in x]
 assert samples,'Profile missing'
 pat=re.compile(r'calls=(\d+) selectMs=([\d.]+) textureMs=([\d.]+) emitMs=([\d.]+) rejected=(\d+) failed=(\d+)')
 tot=[0.]*6
 for row in samples:
  m=pat.search(row)
  if m:tot=[a+b for a,b in zip(tot,map(float,m.groups()))]
 print('FACE_SUBPROFILE_STRESS',folder.name,result[-1],flush=True)
 print('FACE_SUBPROFILE_SAMPLES',int(tot[0]),'SELECT_MS',round(tot[1],3),
       'TEXTURE_MS',round(tot[2],3),'EMIT_MS',round(tot[3],3),
       'REJECTED',int(tot[4]),'FAILED',int(tot[5]),flush=True)
 summed=sum(tot[1:4])
 print('FACE_SUBPROFILE_PERCENTAGES','SELECT',round(tot[1]/summed*100,2),
       'TEXTURE',round(tot[2]/summed*100,2),'EMIT',round(tot[3]/summed*100,2),flush=True)
 report=d/'pc_dynamic_face_profile_20261009.txt'
 report.write_text('Session '+folder.name+'\n'+'\n'.join(samples)+'\n',encoding='utf8')
 print('FACE_SUBPROFILE_REPORT',report,flush=True)
finally:
 mark.unlink(missing_ok=True)
 print('FACE_SUBPROFILE_FLAG_CLEANED',flush=True)
