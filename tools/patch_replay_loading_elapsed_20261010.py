"""QA-only loading elapsed time playback fix, following ambient VBlank replay capture."""
from pathlib import Path
import hashlib,shutil
p=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source\game\MAIN\MainMain.c')
data=p.read_bytes()
sha='e3d99852be021a23216e040749454148e9ac654b83829e342435a0a255a2c0d2'
assert hashlib.sha256(data).hexdigest()==sha,'Concurrent source edit, abort'
end=b'\r\n' if b'\r\n' in data else b'\n'
def e(s):return s.encode('ascii').replace(b'\n',end)
anchor=e('''\t\t\t\tNativeSaveState_BeginFrame();
\t\t\t\tgGT = sdata->gGT;
\t\t\t\tgGS = sdata->gGamepads;''')
repl=e('''\t\t\t\tNativeSaveState_BeginFrame();
\t\t\t\tgGT = sdata->gGT;
\t\t\t\tgGS = sdata->gGamepads;
\t\t\t\t/* QA replay: the loading branch above sampled host-wall time before
\t\t\t\t * BeginFrame could install its recorded elapsedMS. Restore that
\t\t\t\t * exact sample for each replayed loading frame, just as normal
\t\t\t\t * gameplay already does in MainFrame_GameLogic. No effect unless
\t\t\t\t * explicitly enabled by the replay clock QA marker. */
\t\t\t\t{
\t\t\t\t\tstatic int clockQaRead,clockQaEnabled,clockQaLogged;
\t\t\t\t\tif(!clockQaRead)
\t\t\t\t\t{
\t\t\t\t\t\tFILE *f=fopen("debug/perf.replay_clock_qa.enable","rb");
\t\t\t\t\t\tclockQaEnabled=(f!=NULL);
\t\t\t\t\t\tif(f)fclose(f);
\t\t\t\t\t\tclockQaRead=1;
\t\t\t\t\t}
\t\t\t\t\tif(clockQaEnabled && sdata->Loading.stage!=LOAD_IDLE &&
\t\t\t\t\t   NativeReplayScheduler_ConsumeFrameElapsedTimeMS(&gGT->elapsedTimeMS) &&
\t\t\t\t\t   !clockQaLogged)
\t\t\t\t\t{
\t\t\t\t\t\tclockQaLogged=1;
\t\t\t\t\t\tPlatform_Log("[CTR Replay QA] loading elapsedMS from recorded frame\\\\n");
\t\t\t\t\t}
\t\t\t\t}''')
assert data.count(anchor)==1
out=data.replace(anchor,repl,1)
bak=p.parents[2]/'backups'/'replay_loading_clock_20261010'
assert not bak.exists(),'Backup exists, abort'
bak.mkdir(parents=True)
shutil.copy2(p,bak/'MainMain.c.before')
p.write_bytes(out)
print('REPLAY_LOADING_QA_PATCHED','old',sha,'new',hashlib.sha256(out).hexdigest(),
      'backup',bak,flush=True)
