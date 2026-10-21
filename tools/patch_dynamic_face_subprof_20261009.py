"""Add QA-only sampled timing to the dynamic face selector and near/OT stage."""
from pathlib import Path
import hashlib,shutil
root=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
source=root/'game/226/226_00_DrawLevelOvr1P.c'
raw=source.read_bytes()
sha=hashlib.sha256(raw).hexdigest()
assert sha=='353d183e30ee937ad6a29346b5f077ae6e6deafd6ff851bfeacaeb01b42e52d3', 'Source modified since checkpoint36: '+sha
assert b'DrawLevelOvr1P_DynamicFaceProfileEnabled' not in raw
nl=b'\r\n' if b'\r\n' in raw else b'\n'
def enc(s):return s.encode('ascii').replace(b'\n',nl)
anchor=b'static int Ovr226_800a7668_DynamicListSelectorNearGate('
assert raw.count(anchor)==1
helper=enc(r'''#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
/* Sample 1 of 13 face calls: preserve retail selection, texture and OT packet
 * logic, measure substage costs without GPU or altered user graphics. */
static int DrawLevelOvr1P_DynamicFaceProfileEnabled(void)
{
    static int checked,enabled;
    if (!checked)
    {
        FILE *f=fopen("debug/level_dynamic_face_subprofile.enable","rb");
        enabled=(f!=NULL);
        if(f)fclose(f);
        checked=1;
        if(enabled)Platform_Log("[DYN FACE PROFILE] 1/13 sample active\n");
    }
    return enabled && NativePerf_IsStressTestMeasuring();
}
static void DrawLevelOvr1P_DynamicFaceSample(
    u64 selectNs,u64 uvNs,u64 emitNs,int rejected,int failed)
{
    static u64 totalSelect,totalUv,totalEmit;
    static u32 calls,rejectedCalls,failedCalls;
    totalSelect+=selectNs;totalUv+=uvNs;totalEmit+=emitNs;
    rejectedCalls+=(u32)(rejected!=0);
    failedCalls+=(u32)(failed!=0);
    if(++calls>=20000u)
    {
        Platform_Log("[DYN FACE PROFILE] calls=%u selectMs=%.3f textureMs=%.3f emitMs=%.3f rejected=%u failed=%u\n",
            calls,(double)totalSelect/1000000.0,
            (double)totalUv/1000000.0,(double)totalEmit/1000000.0,
            rejectedCalls,failedCalls);
        calls=0;rejectedCalls=0;failedCalls=0;
        totalSelect=0;totalUv=0;totalEmit=0;
    }
}
static int Ovr226_800a7668_ProfiledFaceGate(
    struct PushBuffer *pb,struct PrimMem *primMem,
    struct DrawLevelOvr1PScratchVertex *projected,
    struct QuadBlock *block,int faceIndex)
{
    int indices[4];
    u32 directMask=0;
    const u64 t0=SDL_GetTicksNS();
    const u32 tableWord=DrawLevelOvr1P_Select4x1ProjectedFace(projected,block,faceIndex,indices);
    const int passes=Ovr226_800a3c70_SelectAndStoreGround4x1SelectorDirectMask(
        projected,indices,tableWord,&directMask);
    const u64 t1=SDL_GetTicksNS();
    if(!passes)
    {
        DrawLevelOvr1P_DynamicFaceSample(t1-t0,0,0,1,0);
        return 1;
    }
    const u32 maxDepth=DrawLevelOvr1P_GetProjectedMaxDepth(projected,indices);
    const int inheritedOtIndex=Ovr226_800a3d98_ResolveGround4x1SelectorOtIndex(
        block,projected,maxDepth,faceIndex);
    struct TextureLayout *texture=Ovr226_800a3e00_SelectGround4x1SelectorTexture(
        block,projected,maxDepth);
    if(texture!=NULL)DrawLevelOvr1P_WriteProjectedUv(projected,indices,texture,tableWord);
    const u64 t2=SDL_GetTicksNS();
    const int result=Ovr226_800a78a8_DynamicListNearOrDirect(
        pb,primMem,block,projected,indices,faceIndex,texture,0,0x24,inheritedOtIndex);
    const u64 t3=SDL_GetTicksNS();
    DrawLevelOvr1P_DynamicFaceSample(t1-t0,t2-t1,t3-t2,0,!result);
    return result;
}
#endif

''')
new=raw.replace(anchor,helper+anchor,1)
head=anchor+b'struct PushBuffer *pb, struct PrimMem *primMem, struct DrawLevelOvr1PScratchVertex *projected,'+nl+b'                                                       struct QuadBlock *block, int faceIndex)'+nl+b'{'+nl
assert new.count(head)==1,'Unexpected near-gate signature'
patch=enc('''#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
    static u32 qaSampleCounter;
    if(DrawLevelOvr1P_DynamicFaceProfileEnabled() &&
       (++qaSampleCounter % 13u)==0u)
        return Ovr226_800a7668_ProfiledFaceGate(pb,primMem,projected,block,faceIndex);
#endif
''')
new=new.replace(head,head+patch,1)
backupdir=root/'backups'/'dyn_face_subprofile_20261009'
backupdir.mkdir(parents=True,exist_ok=True)
bak=backupdir/'226_00_DrawLevelOvr1P.c.before'
assert not bak.exists(),'Previous backup exists, abort'
shutil.copy2(source,bak)
assert bak.read_bytes()==raw
source.write_bytes(new)
print('DYNAMIC_FACE_PROFILE_PATCH_OK','OLD_SHA',sha,'NEW_SHA',hashlib.sha256(new).hexdigest(),'BACKUP',bak,flush=True)
