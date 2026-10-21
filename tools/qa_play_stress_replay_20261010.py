"""Playback unattended stress recording and compare game-only frames with original."""
from pathlib import Path
from bench_no_focus_20261009 import bench,GAME,PERF,MARK
import re,sys,shutil,statistics
from PIL import Image,ImageChops,ImageStat
exe='ctr_native_tire_bulk_rtpt_20261010.exe'
path_file=MARK/'replay_qa_20261010_path.txt'
assert path_file.is_file(),'No validated capture path'
replay=Path(path_file.read_text(encoding='utf8').strip())
assert replay.is_file() and replay.stat().st_size>1000,'Bad replay'
snapshots=[MARK/'level_pc_snapshot.enable', MARK/'level_pc_snapshot_series.enable']
assert not any(p.exists() for p in snapshots),'Other snapshot benchmark active'
original=MARK/'replay_qa_record_frames_20261010'
original.mkdir(exist_ok=True)
frames=(240,800,1500,2500,3800)
for n in frames:
 path=MARK/f'level_pc_series_after_{n:04d}.ppm'
 assert path.is_file(),'Recorded snapshot missing frame '+str(n)
 copied=original/path.name
 if not copied.exists():
  shutil.copy2(path,copied)
 before={p.name for p in PERF.iterdir() if p.is_dir()}
try:
 for p in snapshots:p.write_text('1',encoding='ascii')
 print('REPLAY_QA_PLAYBACK_START',replay,flush=True)
 bench(exe,5000,['--replay',str(replay)])
finally:
 for p in snapshots:p.unlink(missing_ok=True)
new=[p for p in PERF.iterdir() if p.is_dir() and p.name not in before]
assert new,'No playback perf directory'
session=max(new,key=lambda p:p.stat().st_mtime)
log=(session/'runtime.log').read_text(errors='replace')
events=[x for x in log.splitlines() if '[CTR Replay]' in x or '[CTR State]' in x]
print('REPLAY_QA_EVENTS_BEGIN',flush=True)
for s in events[:28]:print(s[:270],flush=True)
print('REPLAY_QA_EVENTS_END',flush=True)
if '[CTR Replay] divergence at replay frame' in log:
 print('REPLAY_QA_DIVERGENCE_DETECTED',flush=True)
 sys.exit(4)
result=re.findall(r'\[PERF TEST\] RESULT frames=5000[^\r\n]*',log)
assert result,'Playback did not finish 5000-frame stress race'
assert '[CTR Replay] playing input replay:' in log,'Playback mode not confirmed'
comparison={}
for n in frames:
 a=Image.open(original/f'level_pc_series_after_{n:04d}.ppm').convert('RGB')
 b=Image.open(MARK/f'level_pc_series_after_{n:04d}.ppm').convert('RGB')
 assert a.size==b.size,'Changed screenshot geometry'
 # FPS HUD draws varying numbers; omit its first 35 px only
 roi=(0,36,a.size[0],a.size[1])
 a=a.crop(roi)
 b=b.crop(roi)
 diff=ImageChops.difference(a,b)
 hist=diff.histogram()
 same=diff.getbbox() is None
 avg=statistics.fmean(ImageStat.Stat(diff).mean)
 comparison[n]=(same,round(avg,5),diff.getbbox())
 print('REPLAY_QA_FRAME',n,'exact',same,'avg_abs_per_channel',round(avg,6),
       'bbox',diff.getbbox(),flush=True)
print('REPLAY_QA_RESULT',session.name,result[-1],flush=True)
print('REPLAY_QA_COMPARISON',comparison,flush=True)
if not all(item[0] for item in comparison.values()):
 print('REPLAY_QA_NOT_PIXEL_IDENTICAL; no deterministic perf claims',flush=True)
 sys.exit(5)
print('REPLAY_QA_DETERMINISTIC_CONFIRMED',flush=True)
