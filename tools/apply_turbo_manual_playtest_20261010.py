"""Conservative 1P Oxide Station manual native GPU experiment.
Back up and patch three source files. User's installed exe untouched.
"""
from pathlib import Path
import hashlib

root=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
rdr=root/"platform"/"native_level_pc.c"
hdr=root/"include"/"platform"/"native_renderer.h"
game=root/"game"/"226"/"226_00_DrawLevelOvr1P.c"
targets=[rdr,hdr,game]
raw={p:p.read_bytes() for p in targets}
txt={p:raw[p].decode("utf-8").replace("\r\n","\n") for p in targets}
out=dict(txt)
def one(p, old, new, label):
    a=out[p]
    n=a.count(old)
    if n!=1:raise RuntimeError("%s expected one match, got %s"%(label,n))
    out[p]=a.replace(old,new,1)

one(hdr,
'''int NativeRenderer_LevelPCEnabled(void);
''',
'''int NativeRenderer_LevelPCEnabled(void);
int NativeRenderer_LevelPCManualPlaytest(void);
''',"public manual preview flag")

one(rdr,
'''int NativeRenderer_LevelPCEnabled(void)
{
\treturn NativeRenderer_LevelPCPreviewMode() != 0;
}
''',
'''/* Explicitly opted-in human QA only: the game-side gate also restricts this
 * to Oxide Station single player. This flag is never set by normal gameplay. */
int NativeRenderer_LevelPCManualPlaytest(void)
{
    static int checked,requested;
    if (!checked)
    {
        FILE *f=fopen("debug/level_pc_gpu_manual_playtest.enable","rb");
        requested=(f!=NULL);
        if(f)fclose(f);
        checked=1;
        if(requested)
            Platform_Log("[LEVEL PC GPU] manual test requested (Oxide Station 1P only)\\n");
    }
    return requested;
}

int NativeRenderer_LevelPCEnabled(void)
{
\treturn NativeRenderer_LevelPCPreviewMode() != 0;
}
''',"manual preview flag implementation")

one(rdr,
'''return enabled && NativePerf_IsStressTestMeasuring();
}

static int NativeRenderer_LevelPCPerFaceCullQA''',
'''return enabled && NativePerf_IsStressTestMeasuring();
}

static int NativeRenderer_LevelPCPerFaceCullQA''', "noop" ) if False else None

one(rdr,
'''static int NativeRenderer_LevelPCStressDepthQA(void)
{
\tstatic int checked, enabled;
\tif (!checked)
\t{
\t\tFILE *f=fopen("debug/level_pc_gpu_depth_stress.enable","rb");
\t\tenabled=(f!=NULL);
\t\tif (f)fclose(f);
\t\tchecked=1;
\t}
\treturn enabled && NativePerf_IsStressTestMeasuring();
}
''',
'''static int NativeRenderer_LevelPCStressDepthQA(void)
{
\tstatic int checked, enabled;
\tif (!checked)
\t{
\t\tFILE *f=fopen("debug/level_pc_gpu_depth_stress.enable","rb");
\t\tenabled=(f!=NULL);
\t\tif (f)fclose(f);
\t\tchecked=1;
\t}
\treturn enabled &&
        (NativePerf_IsStressTestMeasuring() ||
         NativeRenderer_LevelPCManualPlaytest());
}
''',"allow manual native GPU depth")

one(game,
'''static int sDrawLevelOvr1P_NativeGpuOtMarkerArmed;
static int DrawLevelOvr1P_NativeGpuOtMarkerRequested(void)
''',
'''static int sDrawLevelOvr1P_NativeGpuOtMarkerArmed;

/* Human-controlled QA path, restricted to Oxide Station single-player.
 * In every other scene or multiplayer session, retail rendering is retained.
 * This is NOT the production native renderer. */
static int DrawLevelOvr1P_NativeGpuManualPlaytestAllowed(void)
{
    const struct GameTracker *gt=(sdata!=NULL)?sdata->gGT:NULL;
    return NativeRenderer_LevelPCManualPlaytest() && gt != NULL &&
           gt->levelID == OXIDE_STATION && gt->numPlyrCurrGame == 1 &&
           (gt->gameMode1 & (MAIN_MENU | GAME_CUTSCENE)) == 0;
}

static int DrawLevelOvr1P_NativeGpuOtMarkerRequested(void)
''',"1P manual Oxide gated helper")

one(game,
'''return requested && NativePerf_IsStressTestMeasuring() &&
           NativeRenderer_LevelPCEnabled();
''',
'''return requested &&
           (NativePerf_IsStressTestMeasuring() ||
            DrawLevelOvr1P_NativeGpuManualPlaytestAllowed()) &&
           NativeRenderer_LevelPCEnabled();
''',"manual marker allowed")

one(game,
'''\t    !mode || !NativePerf_IsStressTestMeasuring() ||
\t    !NativeRenderer_LevelPCEnabled() || mesh==NULL ||
''',
'''\t    !mode || !(NativePerf_IsStressTestMeasuring() ||
\t               DrawLevelOvr1P_NativeGpuManualPlaytestAllowed()) ||
\t    !NativeRenderer_LevelPCEnabled() || mesh==NULL ||
''',"manual 4x1 bypass guard")

one(game,
'''if(!threshold || !NativePerf_IsStressTestMeasuring())return 0;
''',
'''if(!threshold || !(NativePerf_IsStressTestMeasuring() ||
                     DrawLevelOvr1P_NativeGpuManualPlaytestAllowed()))return 0;
''',"manual conservative near fallback")

one(game,
'''\tu32 reserve = DrawLevelOvr1P_GetBspListReserve(role);
#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
\tconst int nativeStressMeasuring = NativePerf_IsStressTestMeasuring();
#endif
''',
'''\tu32 reserve = DrawLevelOvr1P_GetBspListReserve(role);
#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
    /* During manual 1P Oxide playtest retain the same conservative visibility
     * and bypass branch already validated by the automatic stress QA. */
\tconst int nativeStressMeasuring = NativePerf_IsStressTestMeasuring() ||
        DrawLevelOvr1P_NativeGpuManualPlaytestAllowed();
#endif
''',"allow manual for nonwater 4x1 list")

for p in targets:
    if p.read_bytes()!=raw[p]:raise RuntimeError("Concurrent source edit: "+str(p))
    if txt[p]==out[p]:raise RuntimeError("No changes in "+str(p))
backup=root/"backups"/"turbo_manual_playtest_20261010"
backup.mkdir(parents=True,exist_ok=True)
for p in targets:
    dest=backup/(p.name+".before_"+hashlib.sha256(raw[p]).hexdigest()[:12]+".bak")
    if not dest.exists():dest.write_bytes(raw[p])
    print("BACKUP",dest)
for p in targets:
    newline="\r\n" if b"\r\n" in raw[p] else "\n"
    p.write_bytes(out[p].replace("\n",newline).encode("utf-8"))
    print("PATCHED",p.name,len(out[p])-len(txt[p]))
print("DONE: manual feature remains unavailable without explicit debug files")
