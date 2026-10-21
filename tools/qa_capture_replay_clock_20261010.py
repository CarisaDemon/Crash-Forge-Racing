"""Record baseline 8-bot Oxide 5000-frame stress with ambient VBlank QA marker."""
from pathlib import Path
from bench_no_focus_20261009 import bench,GAME,PERF,MARK
import shutil,sys
EXE='ctr_native_replay_clock_20261010.exe'
ROOT=GAME/'debug'/'reports'
report_before={str(p) for p in ROOT.glob('*/*') if p.is_dir()} if ROOT.exists() else set()
perf_before={str(p) for p in PERF.iterdir() if p.is_dir()}
flags=[MARK/'perf.replay_clock_qa.enable',
       MARK/'level_pc_snapshot.enable',
       MARK/'level_pc_snapshot_series.enable']
assert not any(x.exists() for x in flags),'Active test markers: abort'
assert not any((MARK/x).exists() for x in
 ('perf.autorun','perf.exit_after_stress','perf.stop_after_frames'))
try:
 for p in flags:p.write_text('1',encoding='ascii')
 print('QA_REPLAY_CLOCK_RECORD_START',flush=True)
 bench(EXE,5000,['--record'])
finally:
 for p in flags:p.unlink(missing_ok=True)
reports=[p for p in ROOT.glob('*/*') if p.is_dir() and str(p) not in report_before]
assert reports,'No new replay report'
report=max(reports,key=lambda p:p.stat().st_mtime)
meta_path=report/'metadata.txt'
assert meta_path.exists()
meta=meta_path.read_text(errors='replace')
assert 'finalized=1' in meta,'Report incomplete'
assert 'frame_count=' in meta,'No recorded frames'
for n in ('input.ctrreplay','state.ctrstates','ctr-native.log'):
 p=report/n
 assert p.exists() and p.stat().st_size>1000,'Required report data missing '+n
 print('QA_REPORT_FILE',n,p.stat().st_size,flush=True)
sessions=[p for p in PERF.iterdir() if p.is_dir() and str(p) not in perf_before]
assert sessions,'No new performance session'
session=max(sessions,key=lambda p:p.stat().st_mtime)
log=(session/'runtime.log').read_text(errors='replace')
assert '[PERF TEST] RESULT frames=5000' in log,'Incomplete measured record'
assert '[CTR Replay QA] autonomous VBlank packet capture enabled' in log,'QA path was not used'
src=MARK/'replay_clock_qa_record_frames_20261010'
assert not src.exists(),'Recorded frame folder exists: do not overwrite'
src.mkdir()
for n in (240,800,1500,2500,3800):
 f=MARK/f'level_pc_series_after_{n:04d}.ppm'
 assert f.exists(),'Snapshot missing for '+str(n)
 shutil.copy2(f,src/f.name)
(MARK/'replay_clock_qa_20261010_path.txt').write_text(
 str((report/'input.ctrreplay').resolve()),encoding='utf8')
(MARK/'replay_clock_qa_20261010_record_session.txt').write_text(
 session.name,encoding='ascii')
print('QA_REPLAY_CLOCK_RECORD_OK',report.name,session.name,
      'frames',len(list(src.iterdir())),flush=True)
