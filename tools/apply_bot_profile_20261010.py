"""Opt-in per-bot loadout + CPU AI/render model profiling in CF:R.
Makes per-source SHA backup before any changes, aborts on concurrent edits.
No HUD, game mechanics, GPU draw order, or bot loadout selections modified.
"""
from pathlib import Path
import hashlib
root=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
perf=root/"platform"/"native_perf.c"
hdr=root/"include"/"platform"/"native_perf.h"
proc=root/"game"/"PROC.c"
render=root/"game"/"RenderBucket"/"RenderBucket_QueueExecute.c"
targets=[perf,hdr,proc,render]
before={p:p.read_bytes() for p in targets}
contents={p:before[p].decode("utf-8").replace("\r\n","\n") for p in targets}
out=dict(contents)
def patch(p,old,new,label):
 s=out[p]
 count=s.count(old)
 if count!=1:raise RuntimeError("%s requires single match, got %d"%(label,count))
 out[p]=s.replace(old,new,1)
patch(hdr,
'''struct NativePerfFrameInfo
''',
'''/* Per-bot CPU scopes. GPU time stays a shared asynchronous frame metric;
 * it CANNOT accurately be split across batched material draws by bot. */
enum NativePerfBotPhase
{
    NATIVE_PERF_BOT_AI = 0,
    NATIVE_PERF_BOT_RENDER,
    NATIVE_PERF_BOT_PHASE_COUNT
};

struct Instance;

struct NativePerfFrameInfo
''',"header bot types")
patch(hdr,
'''void NativePerf_StressTestBeginRace(void);
#else
''',
'''void NativePerf_StressTestBeginRace(void);
void NativePerf_BotBegin(int driverID, enum NativePerfBotPhase phase);
void NativePerf_BotEnd(int driverID, enum NativePerfBotPhase phase);
int NativePerf_BotIDForInstance(const struct Instance *inst);
#else
''',"header live functions")
patch(hdr,
'''static inline void NativePerf_StressTestBeginRace(void)
{
}
#endif
''',
'''static inline void NativePerf_StressTestBeginRace(void)
{
}
static inline void NativePerf_BotBegin(int driverID, enum NativePerfBotPhase phase)
{
    (void)driverID; (void)phase;
}
static inline void NativePerf_BotEnd(int driverID, enum NativePerfBotPhase phase)
{
    (void)driverID; (void)phase;
}
static inline int NativePerf_BotIDForInstance(const struct Instance *inst)
{
    (void)inst; return -1;
}
#endif
''',"header no-internal stubs")
patch(perf,
'''#include <macros.h>

#include "platform/native_audio.h"
''',
'''#include <macros.h>
#include <common.h>
#include <CharacterRegistry.h>
#include <VehiclePartRegistry.h>
#include <RacerLoadout.h>

#include "platform/native_audio.h"
''',"perf driver names")
patch(perf,
'''#define NATIVE_PERF_CSV_BUFFER_BYTES (4 * 1024 * 1024)
''',
'''#define NATIVE_PERF_CSV_BUFFER_BYTES (4 * 1024 * 1024)
#define NATIVE_PERF_BOT_CSV_BUFFER_BYTES (512 * 1024)
#define NATIVE_PERF_BOT_COUNT 8
''',"perf bot buffer constants")
patch(perf,
'''global_variable FILE *s_csvFile;
''',
'''struct NativePerfBotSlot
{
    u64 start[NATIVE_PERF_BOT_PHASE_COUNT];
    u64 ticks[NATIVE_PERF_BOT_PHASE_COUNT];
    u32 calls[NATIVE_PERF_BOT_PHASE_COUNT];
    int lastCharacter;
    int lastKart;
    int lastWheels;
    int logged;
};
global_variable struct NativePerfBotSlot s_botSlots[NATIVE_PERF_BOT_COUNT];
global_variable FILE *s_botCsvFile;
global_variable char s_botCsvBuffer[NATIVE_PERF_BOT_CSV_BUFFER_BYTES];
global_variable u32 s_botProfilerFrames;
global_variable FILE *s_csvFile;
''',"bot counters and stream")
patch(perf,
'''int NativePerf_ConfigureFromArgs(int argc, char **argv)
{
\tconst char *outputRoot = NativePerf_ArgValue(argc, argv, "--perf-dir");
\tFILE *markerFile = fopen("debug/perf.enable", "rb");
\tconst s32 markerEnabled = (markerFile != NULL);
\tconst s32 perfEnabled = NativePerf_ArgPresent(argc, argv, "--perf") || (outputRoot != NULL) || markerEnabled;
''',
'''int NativePerf_ConfigureFromArgs(int argc, char **argv)
{
\tconst char *outputRoot = NativePerf_ArgValue(argc, argv, "--perf-dir");
\tFILE *markerFile = fopen("debug/perf.enable", "rb");
    FILE *botMarker = fopen("debug/perf.bot_profile", "rb");
    const s32 botRequested = botMarker != NULL;
    if(botMarker)fclose(botMarker);
\tconst s32 markerEnabled = (markerFile != NULL);
\tconst s32 perfEnabled = NativePerf_ArgPresent(argc, argv, "--perf") || (outputRoot != NULL) || markerEnabled || botRequested;
''',"profile marker")
patch(perf,
'''\tNativePerf_WriteCsvHeader(s_csvFile);
\tfflush(s_csvFile);
\ts_enabled = 1;
''',
'''\tNativePerf_WriteCsvHeader(s_csvFile);
\tfflush(s_csvFile);
    if(botRequested)
    {
        char path[NATIVE_PERF_PATH_MAX];
        if(snprintf(path,sizeof(path),"%s/bot_profile.csv",s_outputDir)>0)
        {
            s_botCsvFile=fopen(path,"wb");
            if(s_botCsvFile)
            {
                setvbuf(s_botCsvFile,s_botCsvBuffer,_IOFBF,sizeof(s_botCsvBuffer));
                fprintf(s_botCsvFile,
                    "frame,level_id,driver_id,character_id,kart_id,wheels_id,ai_cpu_ms,render_cpu_ms,ai_calls,render_calls\\n");
                for(int i=0;i<NATIVE_PERF_BOT_COUNT;++i)
                {
                    s_botSlots[i].lastCharacter=-9999;
                    s_botSlots[i].lastKart=-9999;
                    s_botSlots[i].lastWheels=-9999;
                }
                Platform_Log("[BOTPROFILE] enabled, output=%s; render=CPU model preparation, NOT dedicated GPU timings\\n",path);
            }
            else Platform_Log("[BOTPROFILE] could not open output %s\\n",path);
        }
    }
\ts_enabled = 1;
''',"profile CSV open")
patch(perf,
'''\tif (s_csvFile != NULL)
\t{
\t\tfflush(s_csvFile);
\t\tfclose(s_csvFile);
\t\ts_csvFile = NULL;
\t}

\tsummaryFile = fopen(s_summaryPath, "wb");
''',
'''\tif (s_csvFile != NULL)
\t{
\t\tfflush(s_csvFile);
\t\tfclose(s_csvFile);
\t\ts_csvFile = NULL;
\t}
    if(s_botCsvFile != NULL)
    {
        fflush(s_botCsvFile);
        fclose(s_botCsvFile);
        s_botCsvFile=NULL;
        Platform_Log("[BOTPROFILE] saved %u measured bot-profile frames\\n",s_botProfilerFrames);
    }

\tsummaryFile = fopen(s_summaryPath, "wb");
''',"bot csv flush and close")
patch(perf,
'''\tmemset(s_frameBucketMs, 0, sizeof(s_frameBucketMs));
''',
'''\tmemset(s_frameBucketMs, 0, sizeof(s_frameBucketMs));
    if(s_botCsvFile)
        for(int i=0;i<NATIVE_PERF_BOT_COUNT;++i)
        {
            memset(s_botSlots[i].start,0,sizeof(s_botSlots[i].start));
            memset(s_botSlots[i].ticks,0,sizeof(s_botSlots[i].ticks));
            memset(s_botSlots[i].calls,0,sizeof(s_botSlots[i].calls));
        }
''',"bot new frame counters")
patch(perf,
'''\tfprintf(s_csvFile, "\\n");

\ts_rowsSinceFlush++;
''',
'''\tfprintf(s_csvFile, "\\n");

    if(s_botCsvFile && sdata && sdata->gGT)
    {
        const double toMs=1000.0/(double)SDL_GetPerformanceFrequency();
        struct GameTracker *gt=sdata->gGT;
        for(int i=0;i<NATIVE_PERF_BOT_COUNT;++i)
        {
            struct Driver *driver=gt->drivers[i];
            if(driver==NULL || (driver->actionsFlagSet & ACTION_BOT)==0)
                continue;
            const int c=RacerLoadout_GetCharacter(i);
            const int k=RacerLoadout_GetEffectiveKart(i);
            const int w=RacerLoadout_GetEffectiveWheels(i);
            struct NativePerfBotSlot *bot=&s_botSlots[i];
            if(!bot->logged || bot->lastCharacter!=c ||
               bot->lastKart!=k || bot->lastWheels!=w)
            {
                const char *charName=CharacterRegistry_GetDisplayName(c);
                const char *kartName=VehiclePartRegistry_GetDisplayName(VEHICLE_PART_KART,k);
                const char *wheelName=VehiclePartRegistry_GetDisplayName(VEHICLE_PART_WHEELS,w);
                Platform_Log("[BOTLOADOUT LIVE] level=%d bot=%d character=%d(%s) kart=%d(%s) wheels=%d(%s)\\n",
                    gt->levelID,i,c,charName?charName:"retail/unknown",
                    k,kartName?kartName:"original/inherited",
                    w,wheelName?wheelName:"original/inherited");
                bot->logged=1;
                bot->lastCharacter=c;bot->lastKart=k;bot->lastWheels=w;
            }
            fprintf(s_botCsvFile,"%u,%d,%d,%d,%d,%d,%.5f,%.5f,%u,%u\\n",
                s_frameIndex,gt->levelID,i,c,k,w,
                (double)bot->ticks[NATIVE_PERF_BOT_AI]*toMs,
                (double)bot->ticks[NATIVE_PERF_BOT_RENDER]*toMs,
                bot->calls[NATIVE_PERF_BOT_AI],
                bot->calls[NATIVE_PERF_BOT_RENDER]);
        }
        ++s_botProfilerFrames;
        if(s_botProfilerFrames%600u==0u)
        {
            fflush(s_botCsvFile);
            Platform_Log("[BOTPROFILE] frames=%u, per-bot AI/render CPU samples saved (GPU draws still shared)\\n",s_botProfilerFrames);
        }
    }

\ts_rowsSinceFlush++;
''',"bot per-frame rows")
patch(perf,
'''void NativePerf_BeginScope(enum NativePerfBucket bucket)
''',
'''void NativePerf_BotBegin(int driverID, enum NativePerfBotPhase phase)
{
    if(!s_botCsvFile || !s_frameOpen || driverID<0 ||
       driverID>=NATIVE_PERF_BOT_COUNT || phase<0 ||
       phase>=NATIVE_PERF_BOT_PHASE_COUNT)return;
    struct NativePerfBotSlot *slot=&s_botSlots[driverID];
    if(slot->start[phase]==0)
        slot->start[phase]=SDL_GetPerformanceCounter();
}

void NativePerf_BotEnd(int driverID, enum NativePerfBotPhase phase)
{
    if(!s_botCsvFile || !s_frameOpen || driverID<0 ||
       driverID>=NATIVE_PERF_BOT_COUNT || phase<0 ||
       phase>=NATIVE_PERF_BOT_PHASE_COUNT)return;
    struct NativePerfBotSlot *slot=&s_botSlots[driverID];
    const u64 now=SDL_GetPerformanceCounter();
    if(slot->start[phase] != 0 && now>=slot->start[phase])
    {
        slot->ticks[phase]+=now-slot->start[phase];
        ++slot->calls[phase];
    }
    slot->start[phase]=0;
}

int NativePerf_BotIDForInstance(const struct Instance *inst)
{
    if(!s_botCsvFile || !s_frameOpen || !inst || !sdata || !sdata->gGT)
        return -1;
    for(int i=0;i<NATIVE_PERF_BOT_COUNT;++i)
    {
        const struct Driver *driver=sdata->gGT->drivers[i];
        if(driver && driver->instSelf==inst &&
           (driver->actionsFlagSet & ACTION_BOT)!=0)
            return i;
    }
    return -1;
}

void NativePerf_BeginScope(enum NativePerfBucket bucket)
''',"Bot phase APIs")
patch(proc,
'''\t\tif (t->funcThTick != NULL)
\t\t{
#if defined(CTR_NATIVE)
\t\t\tt = ThTick_RunThreadNative(&context, t);
''',
'''\t\tif (t->funcThTick != NULL)
\t\t{
#if defined(CTR_NATIVE)
#if defined(CTR_INTERNAL)
            int botProfileID=-1;
            if(t->funcThTick==BOTS_ThTick_Drive && t->object!=NULL)
            {
                botProfileID=((struct Driver*)t->object)->driverID;
                NativePerf_BotBegin(botProfileID,NATIVE_PERF_BOT_AI);
            }
#endif
\t\t\tt = ThTick_RunThreadNative(&context, t);
#if defined(CTR_INTERNAL)
            if(botProfileID>=0)
                NativePerf_BotEnd(botProfileID,NATIVE_PERF_BOT_AI);
#endif
''',"bot actual AI thread tick timing")
patch(render,
'''\t\tscratch->nextEntryPtr32 = (u32)(uintptr_t)(entry + 1);

\t\tif (RenderBucket_PrepareDrawContext(&ctx, entry->inst, entry->instPlayerBase, param_2) == 0)
''',
'''\t\tscratch->nextEntryPtr32 = (u32)(uintptr_t)(entry + 1);
#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
        const int botModelID=NativePerf_BotIDForInstance(entry->inst);
        if(botModelID>=0)
            NativePerf_BotBegin(botModelID,NATIVE_PERF_BOT_RENDER);
#endif

\t\tif (RenderBucket_PrepareDrawContext(&ctx, entry->inst, entry->instPlayerBase, param_2) == 0)
''',"model preparation start")
patch(render,
'''\t\t\tcontinue;
\t\t}

#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
\t\tif (profile)
\t\t{
\t\t\tu64 now = SDL_GetPerformanceCounter();
''',
'''\t\t\t#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
            if(botModelID>=0)
                NativePerf_BotEnd(botModelID,NATIVE_PERF_BOT_RENDER);
            #endif
\t\t\tcontinue;
\t\t}

#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
\t\tif (profile)
\t\t{
\t\t\tu64 now = SDL_GetPerformanceCounter();
''',"model rejected end")
patch(render,
'''\t\tRenderBucket_DispatchDrawFunc(&ctx);
#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
\t\tif (profile)
''',
'''\t\tRenderBucket_DispatchDrawFunc(&ctx);
#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
        if(botModelID>=0)
            NativePerf_BotEnd(botModelID,NATIVE_PERF_BOT_RENDER);
\t\tif (profile)
''',"model completed end")
for p in targets:
 if p.read_bytes()!=before[p]:raise RuntimeError("Concurrent edit: "+str(p))
 if out[p]==contents[p]:raise RuntimeError("No change: "+str(p))
backups=root/"backups"/"bot_profile_20261010"
backups.mkdir(parents=True,exist_ok=True)
for p in targets:
 dest=backups/(p.name+".before_"+hashlib.sha256(before[p]).hexdigest()[:12]+".bak")
 if not dest.exists():dest.write_bytes(before[p])
 print("BACKUP",dest)
for p in targets:
 nl="\r\n" if b"\r\n" in before[p] else "\n"
 p.write_bytes(out[p].replace("\n",nl).encode("utf-8"))
 print("PATCHED",p.name)
print("OPT-IN: enabled only with debug/perf.bot_profile; no GPU-per-bot false attribution.")
