"""Marker-only time breakdown of mainframe effects, no gameplay or artwork changes."""
from pathlib import Path
import shutil,hashlib
src=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source\game\MAIN\MainFrame_RenderFrame.c')
data=src.read_bytes()
sha=hashlib.sha256(data).hexdigest()
assert sha=='2c86d7b1e31e45b123b7c13581a25bc918b4c8bfb0bc4308e4616ada55a4b0cf',f'Source changed {sha}'
assert b'MainFrame_EffectStageProfileEnabled' not in data
eol=b'\r\n' if b'\r\n' in data else b'\n'
def byt(s):return s.encode('ascii').replace(b'\n',eol)
marker=byt('void MainFrame_RenderFrame(struct GameTracker *gGT, struct GamepadSystem *gGamepads)')
assert data.count(marker)==1
helper=byt(r'''#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
/* Stress-only: locate the expensive effect renderer without changing behavior. */
static int MainFrame_EffectStageProfileEnabled(void)
{
    static int checked, enabled;
    if(!checked)
    {
        FILE *f=fopen("debug/mainframe_effect_stages.enable","rb");
        enabled=(f!=NULL);
        if(f)fclose(f);
        checked=1;
        if(enabled)Platform_Log("[EFFECT STAGES] 12-step profiling enabled\\n");
    }
    return enabled && NativePerf_IsStressTestMeasuring();
}
static void MainFrame_EffectStageProfileRecord(unsigned slot,u64 duration)
{
    static u64 timeNs[12];
    static unsigned recorded[12];
    static unsigned windows;
    static const char *const stageNames[12]={
        "weather","confetti","beakerrain","splitlines","normalparticles",
        "worldenv","flag40","title","tires","shadows","heatparticles","fade"
    };
    if(slot>=12u)return;
    timeNs[slot]+=duration;
    ++recorded[slot];
    if(slot==11u && ++windows>=1200u)
    {
        for(unsigned i=0;i<12;++i)
        {
            Platform_Log("[EFFECT STAGES] name=%s frames=%u totalMs=%.3f perFrameMs=%.5f\\n",
                stageNames[i],recorded[i],(double)timeNs[i]/1000000.0,
                (double)timeNs[i]/1200000000.0);
            timeNs[i]=0;
            recorded[i]=0;
        }
        windows=0;
    }
}
#define MAINFRAME_EFFECT_STEP(slot,call) do { \
    if(MainFrame_EffectStageProfileEnabled()) { \
        u64 t=SDL_GetTicksNS(); \
        call; \
        MainFrame_EffectStageProfileRecord((slot),SDL_GetTicksNS()-t); \
    } else {call;} \
} while(0)
#else
#define MAINFRAME_EFFECT_STEP(slot,call) call
#endif

''')
patched=data.replace(marker,helper+marker,1)
pos=patched.index(marker)
start=patched.index(byt('\tMAINFRAME_PERF_BEGIN(NATIVE_PERF_BUCKET_MAINFRAME_EFFECTS);'),pos)
end=patched.index(byt('\tif (((gGT->renderFlags & RENDER_FLAG_DRAW_LEVEL) != 0) && (ptr_mesh_info != 0))'),start)
region=patched[start:end]
functions=[
 (0,'RenderAllWeather(gGT)'),
 (1,'RenderAllConfetti(gGT)'),
 (2,'RenderAllBeakerRain(gGT)'),
 (3,'RenderAllBoxSceneSplitLines(gGT)'),
 (4,'RenderAllNormalParticles(gGT)'),
 (5,'RenderDispEnv_World(gGT)'),
 (6,'RenderAllFlag0x40(gGT)'),
 (7,'RenderAllTitleDPP(gGT)'),
 (8,'RenderAllTires(gGT)'),
 (9,'RenderAllShadows(gGT)'),
 (10,'RenderAllHeatParticles(gGT)'),
 (11,'PushBuffer_FadeAllWindows()')
]
for i,fn in functions:
 needle=byt('\t'+fn+';')
 assert region.count(needle)==1,f'{fn} matches {region.count(needle)}'
 region=region.replace(needle,byt(f'\tMAINFRAME_EFFECT_STEP({i}, {fn});'),1)
patched=patched[:start]+region+patched[end:]
assert patched!=data
repo=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
bk=repo/'backups'/'effect_stage_profile_20261010'
bk.mkdir(parents=True,exist_ok=True)
backup=bk/'MainFrame_RenderFrame.c.before'
assert not backup.exists()
shutil.copy2(src,backup)
assert backup.read_bytes()==data
src.write_bytes(patched)
print('EFFECTS_STAGE_PROFILE_APPLIED', 'BEFORE',sha,'AFTER',hashlib.sha256(patched).hexdigest(),'BACKUP',backup,flush=True)
