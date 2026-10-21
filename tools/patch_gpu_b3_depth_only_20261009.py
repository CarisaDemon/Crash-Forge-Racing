from pathlib import Path
import shutil,hashlib
root=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
file=root/'platform/native_gpu.c'
old=file.read_bytes()
assert b'NativeGpu_LevelPCB3DepthOnlyStressEnabled' not in old
bk=root/'backups'/'gpu_b3_depth_only_20261009'
bk.mkdir(parents=True,exist_ok=True)
backup=bk/'native_gpu.c.before'
assert not backup.exists()
shutil.copy2(file,backup)
eol=b'\r\n' if b'\r\n' in old else b'\n'
helper=b'''/* Restrict experimental PS1 depth interoperability to native opaque B3.
 * Retail world, HUD, ghosts and sprite OT order must remain untouched.
 * Never enabled in normal gameplay, only explicit stress benchmark QA. */
static int NativeGpu_LevelPCB3DepthOnlyStressEnabled(void)
{
    static int checked,enabled,logged;
    if(!checked)
    {
        FILE *f=fopen("debug/level_pc_gpu_b3_only_depth_stress.enable","rb");
        enabled=(f!=NULL);
        if(f) fclose(f);
        checked=1;
    }
    if(!enabled || !NativePerf_IsStressTestMeasuring()) return 0;
    if(!logged)
    {
        Platform_Log("[LEVEL PC GPU] stress depth interop: B3 only (retail OT preserved)\\n");
        logged=1;
    }
    return 1;
}

'''.replace(b'\n',eol)
anchor=b'void DrawSplit(const GPUDrawSplit *split)'
assert old.count(anchor)==1
new=old.replace(anchor,helper+anchor,1)
needle=b'(split->nativeDepthCandidate || NativeGpu_LevelPCDepthInteropStressEnabled()) &&'
assert new.count(needle)==1
replacement=b'(split->nativeDepthCandidate ||'+eol+b'         (NativeGpu_LevelPCDepthInteropStressEnabled() &&'+eol+b'          !NativeGpu_LevelPCB3DepthOnlyStressEnabled())) &&'
new=new.replace(needle,replacement,1)
file.write_bytes(new)
print('B3_DEPTH_QA_PATCH','BEFORE_SHA',hashlib.sha256(old).hexdigest(),'AFTER_SHA',hashlib.sha256(new).hexdigest(),'BACKUP',backup,flush=True)
