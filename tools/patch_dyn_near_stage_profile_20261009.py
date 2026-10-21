"""Marker-only split of dynamic near subdivision into midpoint GTE and recursive OT emit."""
from pathlib import Path
import hashlib,shutil
root=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
file=root/'game/226/226_00_DrawLevelOvr1P.c'
original=file.read_bytes()
sha=hashlib.sha256(original).hexdigest()
assert sha=='7c1e09e76e9d13a0b3b7e852b8b7a2ceb9839f0cead42641a282f993f3bf05df', 'Source changed concurrently: '+sha
assert b'DynamicNearStageProfile' not in original
eol=b'\r\n' if b'\r\n' in original else b'\n'
def enc(s):return s.encode('ascii').replace(b'\n',eol)
anchor='''static int Ovr226_800a78a8_DynamicListNearOrDirect(struct PushBuffer *pb, struct PrimMem *primMem, const struct QuadBlock *block,
                                                   const struct DrawLevelOvr1PScratchVertex *projected, const int *indices, int faceIndex,
                                                   const struct TextureLayout *texture, int depth, u32 thresholdScratchOffset, int inheritedOtIndex)
{
    u32 nearMask = DrawLevelOvr1P_GetProjectedNearMaskAtScratchOffset(projected, indices, thresholdScratchOffset);'''
# Preserve source's tabs; use direct substring detection
needle=enc('static int Ovr226_800a78a8_DynamicListNearOrDirect(')
assert original.count(needle)==2, 'Expected declaration and definition'
start=original.rfind(needle)
body=original[start:original.find(enc('static void Ovr226_800a79a0_PrepareDynamicListDeepestUv('),start)]
assert b'u32 nearMask = DrawLevelOvr1P_GetProjectedNearMaskAtScratchOffset' in body
assert b'Ovr226_800a74a0_BuildDynamicListSubdivisionFrame(sub, projected, indices);' in body
assert b'return Ovr226_800a725c_DispatchDynamicListHelperWrappers' in body
helper=enc(r'''#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
/* Runtime test flag; never touch normal CTR rendering without marker. */
static int DrawLevelOvr1P_DynamicNearStageProfileEnabled(void)
{
    static int checked,enabled;
    if(!checked)
    {
        FILE *f=fopen("debug/level_dynamic_near_stages.enable","rb");
        enabled=(f!=NULL);
        if(f)fclose(f);
        checked=1;
        if(enabled)Platform_Log("[DYN NEAR STAGES] instrumenting 1/8 root near calls\n");
    }
    return enabled && NativePerf_IsStressTestMeasuring();
}
static void DrawLevelOvr1P_DynamicNearStageProfileRecord(
    u64 buildNs,u64 dispatchNs,u64 setupNs,u32 mask,int ok)
{
    static u64 sumBuild,sumDispatch,sumSetup;
    static u32 calls,failed,halfMask;
    sumBuild+=buildNs;
    sumDispatch+=dispatchNs;
    sumSetup+=setupNs;
    failed+=(u32)(!ok);
    halfMask+=(u32)((mask & 0x3cu)!=0);
    if(++calls>=4000u)
    {
        Platform_Log("[DYN NEAR STAGES] rootCalls=%u midpointMs=%.3f dispatchMs=%.3f setupMs=%.3f failed=%u nonzeroMask=%u\n",
            calls,(double)sumBuild/1000000.0,
            (double)sumDispatch/1000000.0,
            (double)sumSetup/1000000.0,failed,halfMask);
        calls=0;failed=0;halfMask=0;
        sumBuild=0;sumDispatch=0;sumSetup=0;
    }
}
#endif

''')
# place definition after declaration block, safely before definition
patched=original[:start]+helper+original[start:]
start=patched.rfind(needle)
end=patched.find(enc('static void Ovr226_800a79a0_PrepareDynamicListDeepestUv('),start)
region=patched[start:end]
old=enc('''	struct DrawLevelOvr1PScratchVertex *sub = DrawLevelOvr1P_GetSubdivisionFrame(depth);
	Ovr226_800a74a0_BuildDynamicListSubdivisionFrame(sub, projected, indices);

	u32 handlerAddress = *CTR_SCRATCHPAD_PTR(u32, DRAW_LEVEL_OVR1P_DIRECT_NEAR_HANDLER_TABLE_OFFSET + nearMask);
	int handlerSlot = DrawLevelOvr1P_GetNearSubdivisionTableSlot(nearMask);
	DrawLevelOvr1P_SetPreviousRecursiveHandler(handlerAddress);

	return Ovr226_800a725c_DispatchDynamicListHelperWrappers(pb, primMem, block, sub, faceIndex, texture, depth + 1, handlerAddress, handlerSlot,
	                                                         inheritedOtIndex);''')
new=enc('''#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
	static u32 sNearStageSampleIndex;
	const int stageSample = (depth == 0) &&
	    DrawLevelOvr1P_DynamicNearStageProfileEnabled() &&
	    ((++sNearStageSampleIndex & 7u) == 0u);
	const u64 t0 = stageSample ? SDL_GetTicksNS() : 0;
#endif
	struct DrawLevelOvr1PScratchVertex *sub = DrawLevelOvr1P_GetSubdivisionFrame(depth);
	Ovr226_800a74a0_BuildDynamicListSubdivisionFrame(sub, projected, indices);
#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
	const u64 t1 = stageSample ? SDL_GetTicksNS() : 0;
#endif
	u32 handlerAddress = *CTR_SCRATCHPAD_PTR(u32, DRAW_LEVEL_OVR1P_DIRECT_NEAR_HANDLER_TABLE_OFFSET + nearMask);
	int handlerSlot = DrawLevelOvr1P_GetNearSubdivisionTableSlot(nearMask);
	DrawLevelOvr1P_SetPreviousRecursiveHandler(handlerAddress);
#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
	const u64 t2 = stageSample ? SDL_GetTicksNS() : 0;
#endif
	int result=Ovr226_800a725c_DispatchDynamicListHelperWrappers(pb, primMem, block, sub, faceIndex, texture, depth + 1, handlerAddress, handlerSlot,
	                                                            inheritedOtIndex);
#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
	if(stageSample)
	{
		const u64 t3=SDL_GetTicksNS();
		DrawLevelOvr1P_DynamicNearStageProfileRecord(t1-t0,t3-t2,t2-t1,nearMask,result);
	}
#endif
	return result;''')
assert region.count(old)==1, 'Near body differs; refusing unsafe edit'
patched=patched[:start]+region.replace(old,new,1)+patched[end:]
bk=root/'backups'/'dyn_near_stage_profile_20261009'
bk.mkdir(parents=True,exist_ok=True)
backup=bk/'226_00_DrawLevelOvr1P.c.before'
assert not backup.exists(),'Backup already present'
shutil.copy2(file,backup)
assert backup.read_bytes()==original
file.write_bytes(patched)
print('NEAR_STAGE_PROFILE_PATCH_OK', 'OLD_SHA',sha,'NEW_SHA',hashlib.sha256(patched).hexdigest(),'BACKUP',backup,flush=True)
