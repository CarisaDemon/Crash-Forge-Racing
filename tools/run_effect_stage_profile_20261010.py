"""One automatic 5000-frame stress test to rank the 12 native CTR effect sub-stages."""
from pathlib import Path
from bench_no_focus_20261009 import bench
import time,re,statistics
game=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music')
debug=game/'debug'
exe='ctr_native_effect_prof_20261010.exe'
flag=debug/'mainframe_effect_stages.enable'
assert (game/exe).exists(),'Experimental QA exe not ready'
assert not flag.exists(),'Existing profiler marker; refusing concurrent run'
assert not any((debug/k).exists() for k in
               ('perf.autorun','perf.exit_after_stress','perf.stop_after_frames',
                'renderbucket_profile.enable','level_pc_material_preview.enable'))
prior={p.name for p in (debug/'perf').iterdir() if p.is_dir()}
try:
 flag.write_text('1',encoding='ascii')
 print('EFFECT_PROFILE_START',time.strftime('%H:%M:%S'),flush=True)
 bench(exe,5000)
 dirs=[p for p in (debug/'perf').iterdir() if p.is_dir() and p.name not in prior]
 assert dirs,'No new stress log'
 folder=max(dirs,key=lambda p:p.stat().st_mtime)
 raw=(folder/'runtime.log').read_text(encoding='utf8',errors='replace')
 result=re.findall(r'\[PERF TEST\] RESULT frames=5000[^\r\n]*',raw)
 assert result,'Stress incomplete'
 pat=re.compile(r'\[EFFECT STAGES\] name=(\w+) frames=(\d+) totalMs=([\d.]+) perFrameMs=([\d.]+)')
 stages={}
 for name,count,total,per in pat.findall(raw):
  stages.setdefault(name,[]).append((float(total),int(count),float(per)))
 assert len(stages)>=10,'Profiler did not emit enough stages; see runtime log'
 summary=[]
 for name,rows in stages.items():
  total=sum(v[0] for v in rows)
  frames=sum(v[1] for v in rows)
  summary.append((name,frames,total,total/max(1,frames)))
 summary.sort(key=lambda x:x[3],reverse=True)
 print('EFFECT_PROFILE_RESULT',folder.name,result[-1],flush=True)
 for name,frames,total,each in summary:
  print('EFFECT_PROFILE_STAGE',name,'frames',frames,
        'totalMs',round(total,3),'msPerFrame',round(each,6),flush=True)
 out=debug/'pc_effect_stages_profile_20261010.txt'
 out.write_text('Session '+folder.name+'\n'+result[-1]+'\n'+
                '\n'.join(f'{name} frames={frames} totalMs={total:.3f} avgMs={each:.6f}'
                          for name,frames,total,each in summary)+'\n',encoding='utf8')
 print('EFFECT_PROFILE_REPORT',out,flush=True)
finally:
 flag.unlink(missing_ok=True)
 print('EFFECT_PROFILE_MARKER_CLEANED',flush=True)
