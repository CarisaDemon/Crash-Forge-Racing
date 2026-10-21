from pathlib import Path
import hashlib,shutil
root=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
src=root/'game/226/226_00_DrawLevelOvr1P.c'
raw=src.read_bytes()
sha=hashlib.sha256(raw).hexdigest()
assert sha=='9cc43877a1a510073da0c2be083efab4f07ebcb0823a557ff313155086958851',f'Concurrent source edit: {sha}'
nl=b'\r\n' if b'\r\n' in raw else b'\n'
def put(a,b):
 global raw
 a=a.encode('ascii').replace(b'\n',nl)
 b=b.encode('ascii').replace(b'\n',nl)
 assert raw.count(a)==1,repr(a[:90])+': occurrences='+str(raw.count(a))
 raw=raw.replace(a,b,1)
before=src.read_bytes()
put('''static void DrawLevelOvr1P_DynamicFaceSample(
    u64 selectNs,u64 uvNs,u64 emitNs,int rejected,int failed)
{
    static u64 totalSelect,totalUv,totalEmit;
    static u32 calls,rejectedCalls,failedCalls;
    totalSelect+=selectNs;totalUv+=uvNs;totalEmit+=emitNs;
    rejectedCalls+=(u32)(rejected!=0);
    failedCalls+=(u32)(failed!=0);''',
'''static void DrawLevelOvr1P_DynamicFaceSample(
    u64 selectNs,u64 uvNs,u64 emitNs,int rejected,int failed,int nearKind)
{
    static u64 totalSelect,totalUv,totalEmit,totalDirect,totalNear;
    static u32 calls,rejectedCalls,failedCalls,directCalls,nearCalls;
    totalSelect+=selectNs;totalUv+=uvNs;totalEmit+=emitNs;
    rejectedCalls+=(u32)(rejected!=0);
    failedCalls+=(u32)(failed!=0);
    if(nearKind==0){totalDirect+=emitNs;++directCalls;}
    if(nearKind==1){totalNear+=emitNs;++nearCalls;}''')
put('''        Platform_Log("[DYN FACE PROFILE] calls=%u selectMs=%.3f textureMs=%.3f emitMs=%.3f rejected=%u failed=%u\\n",
            calls,(double)totalSelect/1000000.0,
            (double)totalUv/1000000.0,(double)totalEmit/1000000.0,
            rejectedCalls,failedCalls);
        calls=0;rejectedCalls=0;failedCalls=0;
        totalSelect=0;totalUv=0;totalEmit=0;''',
'''        Platform_Log("[DYN FACE PROFILE] calls=%u selectMs=%.3f textureMs=%.3f emitMs=%.3f rejected=%u failed=%u directCalls=%u nearCalls=%u directMs=%.3f nearMs=%.3f\\n",
            calls,(double)totalSelect/1000000.0,
            (double)totalUv/1000000.0,(double)totalEmit/1000000.0,
            rejectedCalls,failedCalls,directCalls,nearCalls,
            (double)totalDirect/1000000.0,(double)totalNear/1000000.0);
        calls=0;rejectedCalls=0;failedCalls=0;directCalls=0;nearCalls=0;
        totalSelect=0;totalUv=0;totalEmit=0;totalDirect=0;totalNear=0;''')
put('''        DrawLevelOvr1P_DynamicFaceSample(t1-t0,0,0,1,0);''','''        DrawLevelOvr1P_DynamicFaceSample(t1-t0,0,0,1,0,-1);''')
put('''    const u64 t2=SDL_GetTicksNS();
    const int result=Ovr226_800a78a8_DynamicListNearOrDirect(
        pb,primMem,block,projected,indices,faceIndex,texture,0,0x24,inheritedOtIndex);
    const u64 t3=SDL_GetTicksNS();
    DrawLevelOvr1P_DynamicFaceSample(t1-t0,t2-t1,t3-t2,0,!result);''',
'''    const int nearKind=(DrawLevelOvr1P_GetProjectedNearMaskAtScratchOffset(
        projected,indices,0x24)!=0);
    const u64 t2=SDL_GetTicksNS();
    const int result=Ovr226_800a78a8_DynamicListNearOrDirect(
        pb,primMem,block,projected,indices,faceIndex,texture,0,0x24,inheritedOtIndex);
    const u64 t3=SDL_GetTicksNS();
    DrawLevelOvr1P_DynamicFaceSample(t1-t0,t2-t1,t3-t2,0,!result,nearKind);''')
backupdir=root/'backups'/'dyn_near_split_profile_20261009'
backupdir.mkdir(parents=True,exist_ok=True)
backup=backupdir/'226_00_DrawLevelOvr1P.c.before'
assert not backup.exists()
shutil.copy2(src,backup)
assert backup.read_bytes()==before
src.write_bytes(raw)
print('DYN_NEAR_SPLIT_PATCH_SUCCESS beforeSHA',sha,'afterSHA',hashlib.sha256(raw).hexdigest(),'backup',backup,flush=True)
