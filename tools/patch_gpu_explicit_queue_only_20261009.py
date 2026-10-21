from pathlib import Path
import shutil, hashlib, re
src=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
file=src/'game/226/226_00_DrawLevelOvr1P.c'
raw=file.read_bytes()
assert b'DrawLevelOvr1P_NativeGpuStressExplicitQueues' not in raw
needle=b'static struct LevVertex *const *DrawLevelOvr1P_GetCompiledBlockVertices('
assert raw.count(needle)==1
pat=rb'([ \t]*)if \(NativeRenderer_LevelPCEnabled\(\)\)\r?\n([ \t]*)NativeRenderer_LevelPCQueueBlock\(sDrawLevelOvr1P_CompiledQuadBase, \(int\)index\);'
found=list(re.finditer(pat,raw))
assert len(found)==1, 'unexpected implicit queue matches='+str(len(found))
backup=src/'backups'/'gpu_explicit_queues_20261009'
backup.mkdir(parents=True,exist_ok=True)
original=backup/'226_00_DrawLevelOvr1P.c.before'
assert not original.exists()
shutil.copy2(file,original)
eol=b'\r\n' if b'\r\n' in raw else b'\n'
helper=b'''/* Stress bypass may queue ONLY native blocks replacing actual PS1 packets.
 * Overlay-only mode retains automatic diagnostic queuing. */
static int DrawLevelOvr1P_NativeGpuStressExplicitQueues(void)
{
    static int checked,mask;
    if (!checked)
    {
        FILE *f=fopen("debug/level_pc_gpu_replace_stress.txt","rb");
        if (f)
        {
            if (fscanf(f,"%d",&mask)!=1 || mask<1 || mask>3) mask=0;
            fclose(f);
        }
        checked=1;
    }
    return (mask!=0 && NativePerf_IsStressTestMeasuring());
}

'''.replace(b'\n',eol)
def repl(m):
    return m.group(1)+b'if (NativeRenderer_LevelPCEnabled() &&'+eol+m.group(2)+b'    !DrawLevelOvr1P_NativeGpuStressExplicitQueues())'+eol+m.group(2)+b'NativeRenderer_LevelPCQueueBlock(sDrawLevelOvr1P_CompiledQuadBase, (int)index);'
patched=re.sub(pat,repl,raw,count=1).replace(needle,helper+needle,1)
assert len(patched)>len(raw) and raw!=patched
file.write_bytes(patched)
print('PATCH SUCCESS','SOURCE',str(file),'BACKUP',str(original),'SHA_BEFORE',hashlib.sha256(raw).hexdigest(),'SHA_AFTER',hashlib.sha256(patched).hexdigest(),flush=True)
