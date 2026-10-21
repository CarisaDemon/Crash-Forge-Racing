"""Test-only exact FULL_DYNAMIC direct low-quad GPU queue, never used in gameplay."""
from pathlib import Path
import hashlib, shutil
src=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
file=src/'game/226/226_00_DrawLevelOvr1P.c'
raw=file.read_bytes()
eol=b'\r\n' if b'\r\n' in raw else b'\n'
def lines(t): return t.encode('ascii').replace(b'\n',eol)
needle=lines('static int DrawLevelOvr1P_NativeGpuStressExplicitQueues(void)')
assert raw.count(needle)==1,'stress-queue helper changed'
assert b'DrawLevelOvr1P_FarLowDirectStressEnabled' not in raw, 'Patch already present'
old=lines('    return (mask!=0 && NativePerf_IsStressTestMeasuring());')
assert raw.count(old)==1, 'stress queue guard changed'
hook=lines('''\tif (directMask == 0)
\t{
\t\treturn 1;
\t}

\treturn Ovr226_800a1cc4_EmitFullDynamicDirectTail(pb, primMem, block, projected, indices, -1, texture);''')
assert raw.count(hook)==1,'Full-dynamic direct tail has changed'
helper=lines('''/* The retail far-LOD FULL_DYNAMIC bucket emits one quad from vertices 0..3.
 * Strict diagnostic: replace ONLY actual retail direct GT4 packets; the
 * near-subdivided and triangular cases stay on the PS1 OT path.
 * Marker ignored outside active stress test, never for user gameplay. */
static int DrawLevelOvr1P_FarLowDirectStressEnabled(void)
{
    static int checked, enabled;
    if(!checked)
    {
        FILE *f=fopen("debug/level_pc_gpu_far_low_direct_stress.enable","rb");
        enabled=(f!=NULL);
        if(f)fclose(f);
        checked=1;
        if(enabled)Platform_Log("[LEVEL PC GPU] strict far-LOD GT4 bucket marker active\\n");
    }
    return enabled;
}

''')
new=raw.replace(needle,helper+needle,1)
new=new.replace(old,lines('    return ((mask!=0 || DrawLevelOvr1P_FarLowDirectStressEnabled()) && NativePerf_IsStressTestMeasuring());'),1)
replacement=lines('''    if (directMask == 0)
    {
        return 1;
    }
#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
    if (DrawLevelOvr1P_FarLowDirectStressEnabled() &&
        NativePerf_IsStressTestMeasuring() && NativeRenderer_LevelPCEnabled() &&
        texture != NULL && ((texture->tpage>>7)&3)<3 &&
        DrawLevelOvr1P_GetDirectHandlerAddress(directMask) ==
             DRAW_LEVEL_OVR_RETAIL_LABEL_FULL_DYNAMIC_DIRECT_GT4_226)
    {
        const uintptr_t base=(uintptr_t)sDrawLevelOvr1P_CompiledQuadBase;
        const uintptr_t ptr=(uintptr_t)block;
        if (base != 0 && ptr >= base &&
            (ptr-base)%sizeof(*block)==0)
        {
            const size_t idx=(ptr-base)/sizeof(*block);
            if (idx < (size_t)sDrawLevelOvr1P_CompiledQuadCount &&
                sDrawLevelOvr1P_CompiledVertices != NULL &&
                sDrawLevelOvr1P_CompiledVertices[idx].valid &&
                NativeRenderer_LevelPCQueueBlock(sDrawLevelOvr1P_CompiledQuadBase, (int)idx))
            {
                static unsigned long accepted;
                if ((++accepted & 2047ul)==0)
                    Platform_Log("[LEVEL PC GPU] far-LOD direct GT4 queued=%lu\\n",accepted);
                return 1; /* Never emit the matching retail OT quad twice. */
            }
        }
    }
#endif
    return Ovr226_800a1cc4_EmitFullDynamicDirectTail(pb, primMem, block, projected, indices, -1, texture);''')
new=new.replace(hook,replacement,1)
assert new!=raw
backup=src/'backups'/'gpu_far_low_exact_bucket_20261009'
backup.mkdir(parents=True,exist_ok=True)
bak=backup/'226_00_DrawLevelOvr1P.c.before'
assert not bak.exists(),'backup exists; refuse overwrite'
shutil.copy2(file,bak)
assert hashlib.sha256(bak.read_bytes()).digest()==hashlib.sha256(raw).digest()
file.write_bytes(new)
print('PATCH_OK',len(raw),len(new),'BEFORE_SHA',hashlib.sha256(raw).hexdigest(),'AFTER_SHA',hashlib.sha256(new).hexdigest(),'BACKUP',bak,flush=True)
