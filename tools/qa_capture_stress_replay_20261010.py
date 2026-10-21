"""Record a single non-focusable silent 8-bot Oxide stress as an exact-input replay."""
from pathlib import Path
from bench_no_focus_20261009 import bench,GAME,PERF,MARK
import re,sys
exe='ctr_native_tire_bulk_rtpt_20261010.exe'
reports=GAME/'debug'/'reports'
past={str(p) for p in reports.glob('*/*') if p.is_dir()} if reports.exists() else set()
active=[MARK/'level_pc_snapshot.enable', MARK/'level_pc_snapshot_series.enable']
assert not any(p.exists() for p in active),'Concurrent snapshot benchmark flags'
assert not any((MARK/k).exists() for k in ('perf.autorun','perf.exit_after_stress','perf.stop_after_frames'))
before={str(p) for p in PERF.iterdir() if p.is_dir()}
try:
 for p in active:p.write_text('1',encoding='ascii')
 print('REPLAY_QA_CAPTURE_START',flush=True)
 bench(exe,5000,['--record'])
finally:
 for p in active:p.unlink(missing_ok=True)
new_reports=[p for p in reports.glob('*/*') if p.is_dir() and str(p) not in past]
if not new_reports:
 print('REPLAY_QA_RECORD_NOT_CREATED',flush=True)
 sys.exit(2)
report=max(new_reports,key=lambda p:p.stat().st_mtime)
print('REPLAY_QA_REPORT',report,flush=True)
for f in ('input.ctrreplay','state.ctrstates','metadata.txt','ctr-native.log'):
 p=report/f
 assert p.is_file() and p.stat().st_size>0,'Missing '+str(p)
 print('REPLAY_QA_FILE',f,p.stat().st_size,flush=True)
meta=(report/'metadata.txt').read_text(errors='replace')
print('REPLAY_QA_METADATA\n'+meta[:3700],flush=True)
assert 'finalized=1' in meta,'Recording report not finalized'
new_sessions=[p for p in PERF.iterdir() if p.is_dir() and str(p) not in before]
assert new_sessions,'No new stress data'
session=max(new_sessions,key=lambda p:p.stat().st_mtime)
log=(session/'runtime.log').read_text(errors='replace')
assert '[PERF TEST] RESULT frames=5000' in log,'Recording stress incomplete'
print('REPLAY_QA_CAPTURE_OK','report',report,'perf',session.name,flush=True)
(MARK/'replay_qa_20261010_path.txt').write_text(str((report/'input.ctrreplay').resolve()),encoding='utf8')
