"""Add marker-only dynamic-list stage timing; preserve retail function unmodified."""
from pathlib import Path
import hashlib,shutil
src=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
file=src/'game/226/226_00_DrawLevelOvr1P.c'
raw=file.read_bytes()
sha=hashlib.sha256(raw).hexdigest()
assert sha=='8d51d7f657e6c5fd80a1f704fec15f11d19dbf2cfaea0464ea4b0a39e7db6de6',f'Source changed concurrently: {sha}'
assert b'DrawLevelOvr1P_DynamicListProfileEnabled' not in raw
anchor=b'static int Ovr226_800a6fd0_EmitDynamicListQuadBlock('
assert raw.count(anchor)==1
eol=b'\r\n' if b'\r\n' in raw else b'\n'
helper=r'''#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
/* Non-shipping diagnostic: quantify GTE projection vs dynamic face writer.
 * If debug/level_dynamic_subprofile.enable is absent, normal retail path is unchanged. */
static int DrawLevelOvr1P_DynamicListProfileEnabled(void)
{
    static int checked, enabled;
    if (!checked)
    {
        FILE *f=fopen("debug/level_dynamic_subprofile.enable","rb");
        enabled=(f!=NULL);
        if (f) fclose(f);
        checked=1;
        if (enabled) Platform_Log("[DYN PROFILE] experimental timing active for DYNAMIC_LIST only\n");
    }
    return enabled && NativePerf_IsStressTestMeasuring();
}
static int Ovr226_800a6fd0_ProfiledDynamicListQuadBlock(
    struct PushBuffer *pb, struct PrimMem *primMem,
    struct mesh_info *mesh, struct QuadBlock *block)
{
    static u64 projectionNs, faceNs;
    static u32 blocks, overflowBlocks, failedBlocks;
    struct LevVertex *vertices=mesh->ptrVertexArray;
    struct DrawLevelOvr1PScratchVertex *projected=DrawLevelOvr1P_GetScratchVertices();
    const u64 t0=SDL_GetTicksNS();
    const int overflow=DrawLevelOvr1P_ProjectListGrid(
        vertices, block, projected, DRAW_LEVEL_OVR1P_PROJECTED_SOURCE_POS_FLAGS,
        DRAW_LEVEL_OVR1P_GRID_SLOT_WORD);
    const u64 t1=SDL_GetTicksNS();
    int result=1;
    if (overflow)
    {
        DrawLevelOvr1P_AppendRenderedQuadBlock(block);
        ++overflowBlocks;
    }
    else
    {
        for (int faceIndex=0;faceIndex<4;++faceIndex)
        {
            if(!Ovr226_800a7668_DynamicListSelectorNearGate(
                pb,primMem,projected,block,faceIndex))
            {
                result=0;
                ++failedBlocks;
                break;
            }
        }
    }
    const u64 t2=SDL_GetTicksNS();
    projectionNs+=t1-t0;
    faceNs+=t2-t1;
    if (++blocks>=10000u)
    {
        Platform_Log("[DYN PROFILE] blocks=%u projectMs=%.3f facesMs=%.3f overflow=%u failed=%u\n",
            blocks,(double)projectionNs/1000000.0,
            (double)faceNs/1000000.0,overflowBlocks,failedBlocks);
        blocks=0; projectionNs=0; faceNs=0;overflowBlocks=0;failedBlocks=0;
    }
    return result;
}
#endif

'''.replace('\n','\n').encode('ascii').replace(b'\n',eol)
wrapped=b'''#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
    if (DrawLevelOvr1P_DynamicListProfileEnabled())
        return Ovr226_800a6fd0_ProfiledDynamicListQuadBlock(pb,primMem,mesh,block);
#endif
'''.replace(b'\n',eol)
new=raw.replace(anchor,helper+anchor,1)
oldHead=anchor+b'struct PushBuffer *pb, struct PrimMem *primMem, struct mesh_info *mesh, struct QuadBlock *block)'+eol+b'{'+eol
assert new.count(oldHead)==1,'Function signature not found'
new=new.replace(oldHead,oldHead+wrapped,1)
assert new!=raw
folder=src/'backups'/'dyn_stage_subprofile_20261009'
folder.mkdir(parents=True,exist_ok=True)
backup=folder/'226_00_DrawLevelOvr1P.c.before'
assert not backup.exists(),'Refuse overwrite of previous backup'
shutil.copy2(file,backup)
assert backup.read_bytes()==raw
file.write_bytes(new)
print('DYNAMIC_PROFILE_PATCH_OK','backup',backup,'before',sha,'after',hashlib.sha256(new).hexdigest(),flush=True)
