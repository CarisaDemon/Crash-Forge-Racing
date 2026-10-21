from pathlib import Path
import shutil, hashlib, datetime
root=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
src=root/'game'/'226'/'226_00_DrawLevelOvr1P.c'
backup=root/'backups'/'render_architecture_probe_20261009'
backup.mkdir(parents=True,exist_ok=True)
dst=backup/'226_00_DrawLevelOvr1P_BEFORE.c'
original=src.read_bytes()
if not dst.exists(): dst.write_bytes(original)
assert dst.read_bytes()==original, 'Backup mismatch: refusing edit'
s=original.decode('utf-8').replace(chr(13)+chr(10),chr(10))
assert 'DrawLevelOvr1P_BucketProfileBegin(' not in s
header='#include <platform/native_perf.h>\n'
assert s.count(header)==1
s=s.replace(header,header+'#include <SDL3/SDL.h>\n',1)
anchor='static int Ovr226_800a0e10_DispatchBucketTable('
assert s.count(anchor)==1
inject=r"""#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
/* Experimental diagnostic only. Disabled by default unless the marker exists.
 * Measures the original retail bucket dispatcher without changing its output.
 * Run this in an isolated build, then remove once a direct native path is ready.
 */
static int DrawLevelOvr1P_BucketProfileEnabled(void)
{
    static int checked, enabled;
    if (!checked)
    {
        FILE *f = fopen("debug/level_bucket_profile.enable", "rb");
        enabled = (f != NULL);
        if (f != NULL) fclose(f);
        checked = 1;
    }
    return enabled;
}
static u64 sDrawLevelOvr1P_BucketNs[OVR226_BUCKET_COUNT];
static u64 sDrawLevelOvr1P_BucketCalls[OVR226_BUCKET_COUNT];
static u32 sDrawLevelOvr1P_BucketFrames;
static u64 DrawLevelOvr1P_BucketProfileBegin(void)
{
    return SDL_GetTicksNS();
}
static void DrawLevelOvr1P_BucketProfileEnd(u32 index, u64 start)
{
    if (index < OVR226_BUCKET_COUNT)
    {
        sDrawLevelOvr1P_BucketNs[index] += SDL_GetTicksNS() - start;
        ++sDrawLevelOvr1P_BucketCalls[index];
    }
}
static void DrawLevelOvr1P_BucketProfileFrame(void)
{
    if (++sDrawLevelOvr1P_BucketFrames < 1200) return;
    sDrawLevelOvr1P_BucketFrames = 0;
    Platform_Log("[LEVEL BUCKET PROFILE] 1200 frames / 11 retail buckets (ms total and calls)\n");
    for (u32 i = 0; i < OVR226_BUCKET_COUNT; ++i)
    {
        Platform_Log("[LEVEL BUCKET PROFILE] bucket=%u kind=%u role=%u totalMs=%.3f calls=%llu\n",
            i, (u32)sDrawLevelOvr1PBuckets[i].kind, (u32)sDrawLevelOvr1PBuckets[i].role,
            (double)sDrawLevelOvr1P_BucketNs[i] / 1000000.0,
            (unsigned long long)sDrawLevelOvr1P_BucketCalls[i]);
        sDrawLevelOvr1P_BucketNs[i] = 0;
        sDrawLevelOvr1P_BucketCalls[i] = 0;
    }
}
#endif

"""
s=s.replace(anchor,inject+anchor,1)
old='''		Ovr226_800a0e44_ApplyBucketSetup(setupAddress);

		if (!Ovr226_800a0e78_DispatchBucketHandler(handlerAddress, bucketValue, pb, mesh, primMem, visFaceList))
		{
			return 0;
		}'''
assert s.count(old)==1
new='''		Ovr226_800a0e44_ApplyBucketSetup(setupAddress);
#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
		if (DrawLevelOvr1P_BucketProfileEnabled())
		{
			const u64 bucketStart = DrawLevelOvr1P_BucketProfileBegin();
			const int success = Ovr226_800a0e78_DispatchBucketHandler(handlerAddress, bucketValue, pb, mesh, primMem, visFaceList);
			DrawLevelOvr1P_BucketProfileEnd(bucketIndex, bucketStart);
			if (!success) return 0;
		}
		else
#endif
		if (!Ovr226_800a0e78_DispatchBucketHandler(handlerAddress, bucketValue, pb, mesh, primMem, visFaceList))
		{
			return 0;
		}'''
s=s.replace(old,new,1)
old='''	if (!DrawLevelOvr1P_ConsumeClipRecords(pb, primMem))
	{
		return;
	}
#if defined(CTR_NATIVE)
	DrawLevelOvr1P_LogProjectionCache();'''
assert s.count(old)==1
new='''	if (!DrawLevelOvr1P_ConsumeClipRecords(pb, primMem))
	{
		return;
	}
#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
	if (DrawLevelOvr1P_BucketProfileEnabled())
		DrawLevelOvr1P_BucketProfileFrame();
#endif
#if defined(CTR_NATIVE)
	DrawLevelOvr1P_LogProjectionCache();'''
s=s.replace(old,new,1)
src.write_bytes(s.replace(chr(10),chr(13)+chr(10)).encode('utf-8'))
assert src.read_bytes()!=original
print('BACKUP',dst)
print('BEFORE_SHA256',hashlib.sha256(original).hexdigest())
print('SOURCE_EDITED',src)
print('NEW_SHA256',hashlib.sha256(src.read_bytes()).hexdigest())
print('MARKER_DEFAULT_OFF',True)
