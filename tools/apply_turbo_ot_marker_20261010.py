"""Crash Forge - debug-only native static terrain OT marker.
Applies conservative one-shot edits after verifying exact match/sha.
No production behavior without debug/level_pc_gpu_ot_marker_stress.enable.
Backs up existing source, does not copy/install executable.
"""
from pathlib import Path
import hashlib, datetime
root=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
game=root/"game"/"226"/"226_00_DrawLevelOvr1P.c"
gpu=root/"platform"/"native_gpu.c"
targets=[game,gpu]
raw={p:p.read_bytes() for p in targets}
data={p:raw[p].decode("utf-8").replace("\r\n","\n") for p in targets}
updated=dict(data)
def one(file, old, new, label):
    s=updated[file]; n=s.count(old)
    if n != 1:
        raise RuntimeError(f"{label}: expected 1 occurrence, got {n}")
    updated[file]=s.replace(old,new,1)

one(game,
'''/* Test-only native GPU terrain bypass. Numeric marker:
 * debug/level_pc_gpu_replace_stress.txt
''',
'''/* Turbocharged-style native level OT insertion: stress-only test.
 * The B5 primitive carries one command word (0xB5000000) and is parsed by
 * ProcessPsyXPrims before the normal later-frame PS1 splits. B3 is reserved
 * for our native modular OBJ packets, so DO NOT reuse upstream's B3 here.
 * This marker must be armed before ANY retail terrain can be bypassed. */
static int sDrawLevelOvr1P_NativeGpuOtMarkerArmed;
static int DrawLevelOvr1P_NativeGpuOtMarkerRequested(void)
{
    static int checked, requested;
    if (!checked)
    {
        FILE *f=fopen("debug/level_pc_gpu_ot_marker_stress.enable","rb");
        requested=(f!=NULL);
        if(f)fclose(f);
        checked=1;
    }
    return requested && NativePerf_IsStressTestMeasuring() &&
           NativeRenderer_LevelPCEnabled();
}

/* Test-only native GPU terrain bypass. Numeric marker:
 * debug/level_pc_gpu_replace_stress.txt
''',"marker opt-in helper")

one(game,
'''\tif (!mode || !NativePerf_IsStressTestMeasuring() ||
\t    !NativeRenderer_LevelPCEnabled() || mesh==NULL ||
''',
'''\t/* No marker in the OT means any skipped polygons would disappear.
\t * Preserve the retail path if marker injection was requested but failed. */
\tif ((DrawLevelOvr1P_NativeGpuOtMarkerRequested() &&
\t     !sDrawLevelOvr1P_NativeGpuOtMarkerArmed) ||
\t    !mode || !NativePerf_IsStressTestMeasuring() ||
\t    !NativeRenderer_LevelPCEnabled() || mesh==NULL ||
''',"prevent silent polygon loss")

one(game,
'''\tu32 hostStackAnchor;

#ifdef CTR_NATIVE
\tDrawLevelOvr1P_BeginNativePointerCachePass(mesh);
''',
'''\tu32 hostStackAnchor;

#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
    sDrawLevelOvr1P_NativeGpuOtMarkerArmed=0;
#endif
#ifdef CTR_NATIVE
\tDrawLevelOvr1P_BeginNativePointerCachePass(mesh);
''',"reset arming on level entry")

one(game,
'''\tOvr226_800a0dc4_ClearProjectedScratch();
\tOvr226_800a0ddc_CopyScratchInitTable();

\tif (!Ovr226_800a0e10_DispatchBucketTable(renderList, pb, mesh, primMem, visFaceList))
''',
'''\tOvr226_800a0dc4_ClearProjectedScratch();
\tOvr226_800a0ddc_CopyScratchInitTable();

#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
    /* OT 0x3fc mirrors Turbocharged's layer placement: sky negative-depth
     * entries precede resident terrain, later gameplay/HUD entries follow.
     * Keep this packet in the SAME PrimMem as the original overlay so its
     * OT address is properly registered and survives native PS1 packet walk.
     * Reserve it BEFORE rasterizing: an incomplete bucket render can safely
     * fall back without ever suppressing geometry whose marker is absent.
     * This does NOT switch on any new mode for normal player gameplay. */
    if (DrawLevelOvr1P_NativeGpuOtMarkerRequested() &&
        pb->ptrOT != NULL && primMem->cursor != NULL &&
        primMem->end != NULL &&
        (uintptr_t)primMem->end >= (uintptr_t)primMem->cursor &&
        (uintptr_t)primMem->end - (uintptr_t)primMem->cursor >= 8u)
    {
        u32 *marker=(u32 *)primMem->cursor;
        marker[1]=0xB5000000u; /* 0xB5: reserved native terrain packet */
        DrawLevelOvr1P_AddRawPrimToOt(primMem,marker,1,&pb->ptrOT[0x3fc]);
        primMem->cursor=(void *)(marker+2);
        sDrawLevelOvr1P_NativeGpuOtMarkerArmed=1;
        static int loggedMarker;
        if(!loggedMarker)
        {
            Platform_Log("[LEVEL PC GPU] STRESS OT terrain marker inserted at 0x3fc (B5, 1 word)\\n");
            loggedMarker=1;
        }
    }
#endif

\tif (!Ovr226_800a0e10_DispatchBucketTable(renderList, pb, mesh, primMem, visFaceList))
''',"link scene marker before terrain bypass")

one(gpu,
'''\tcase 0x04:
\t{
\t\tDR_PSYX_TEX_FT4 *psyquad = (DR_PSYX_TEX_FT4 *)polyTag;
''',
'''\tcase 0x05:
\t{
\t\t/* Native 3D static level packet at its native PS1 OT position.
\t\t * Unlike upstream Turbocharged B3, Crash Forge reserves B3 for
\t\t * modular OBJ triangles; B5 is intentionally collision-free.
\t\t * Flush only prior PS1 batches, draw queued VBO once, then continue
\t\t * parsing later PS1 sprites, characters, particles and UI in order. */
#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
\t\tif (NativeRenderer_LevelPCEnabled())
\t\t{
\t\t\tif (NativeGpu_HasPendingSplits())
\t\t\t\tDrawAllSplits();
\t\t\tNativeRenderer_LevelPCDrawQueued();
\t\t\tstatic int markerSeen;
\t\t\tif(!markerSeen)
\t\t\t{
\t\t\t\tPlatform_Log("[LEVEL PC GPU] OT B5 marker consumed; prior PS1 splits flushed, native terrain drawn\\n");
\t\t\t\tmarkerSeen=1;
\t\t\t}
\t\t}
#endif
\t\treturn 1;
\t}
\tcase 0x04:
\t{
\t\tDR_PSYX_TEX_FT4 *psyquad = (DR_PSYX_TEX_FT4 *)polyTag;
''',"GPU parser B5")

# Build fails on any unexpected concurrent changes.
for p in targets:
    if p.read_bytes() != raw[p]:raise RuntimeError("Concurrent edit detected: "+str(p))
    if updated[p] == data[p]:raise RuntimeError("Patch no-op: "+str(p))
backup=root/"backups"/"turbo_native_ot_marker_20261010"
backup.mkdir(parents=True,exist_ok=True)
for p in targets:
    dest=backup/(p.name+".before_"+hashlib.sha256(raw[p]).hexdigest()[:12]+".bak")
    if not dest.exists():dest.write_bytes(raw[p])
    print("BACKUP",dest)
for p in targets:
    newline="\r\n" if b"\r\n" in raw[p] else "\n"
    p.write_bytes(updated[p].replace("\n",newline).encode("utf-8"))
    print("PATCHED",p.name,"chars+=",len(updated[p])-len(data[p]))
print("DONE: B5 stress-only marker installed in source; no executable changed")
