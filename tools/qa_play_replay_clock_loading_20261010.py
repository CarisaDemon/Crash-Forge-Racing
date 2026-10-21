"""Replay same 8-bot stress, validate whole 5000 frames and framebuffer parity."""
from pathlib import Path
from bench_no_focus_20261009 import bench,GAME,PERF,MARK
import re,sys,statistics
from PIL import Image,ImageChops,ImageStat
EXE='ctr_native_replay_clock_loading_20261010.exe'
pathfile=MARK/'replay_clock_qa_20261010_path.txt'
assert pathfile.exists(),'No validated capture path'
replay=Path(pathfile.read_text(encoding='utf8').strip())
assert replay.exists() and replay.stat().st_size>1000
before={p.name for p in PERF.iterdir() if p.is_dir()}
flags=[MARK/'perf.replay_clock_qa.enable',
       MARK/'level_pc_snapshot.enable',
       MARK/'level_pc_snapshot_series.enable']
assert not any(x.exists() for x in flags),'Another test active'
try:
 for p in flags:p.write_text('1',encoding='ascii')
 print('QA_REPLAY_CLOCK_PLAY_START',replay,flush=True)
 bench(EXE,5000,['--replay',str(replay)])
finally:
 for p in flags:p.unlink(missing_ok=True)
fresh=[p for p in PERF.iterdir() if p.is_dir() and p.name not in before]
assert fresh,'Missing replay performance session'
session=max(fresh,key=lambda p:p.stat().st_mtime)
log=(session/'runtime.log').read_text(errors='replace')
events=[s for s in log.splitlines() if '[CTR Replay]' in s or '[CTR State]' in s or '[CTR Replay QA]' in s]
print('REPLAY_CLOCK_EVENTS_BEGIN',flush=True)
for e in events[:27]:print(e[:280],flush=True)
print('REPLAY_CLOCK_EVENTS_END',flush=True)
if '[CTR Replay] divergence at replay frame' in log:
 print('REPLAY_CLOCK_DIVERGENCE_DETECTED',flush=True)
 sys.exit(4)
result=re.findall(r'\[PERF TEST\] RESULT frames=5000[^\r\n]*',log)
if not result:
 print('REPLAY_CLOCK_INCOMPLETE_STRESS',flush=True)
 sys.exit(6)
assert '[CTR Replay] playing input replay:' in log
assert '[CTR State] restored bootstrap checkpoint' in log
original=MARK/'replay_clock_qa_record_frames_20261010'
pixels={}
for frame in (240,800,1500,2500,3800):
 a=Image.open(original/f'level_pc_series_after_{frame:04d}.ppm').convert('RGB')
 b=Image.open(MARK/f'level_pc_series_after_{frame:04d}.ppm').convert('RGB')
 assert a.size==b.size
 crop=(0,36,a.size[0],a.size[1]) # ignore FPS text overlay
 diff=ImageChops.difference(a.crop(crop),b.crop(crop))
 exact=diff.getbbox() is None
 mean=statistics.fmean(ImageStat.Stat(diff).mean)
 pixels[frame]=(exact,round(mean,5))
 print('REPLAY_CLOCK_PIXEL',frame,'exact',int(exact),
       'mean_abs',round(mean,6),flush=True)
print('REPLAY_CLOCK_PERF',session.name,result[-1],flush=True)
print('REPLAY_CLOCK_PIXEL_SUMMARY',pixels,flush=True)
if not all(x[0] for x in pixels.values()):
 print('REPLAY_CLOCK_NOT_PIXEL_IDENTICAL',flush=True)
 sys.exit(5)
print('REPLAY_CLOCK_DETERMINISTIC_SUCCESS',flush=True)
