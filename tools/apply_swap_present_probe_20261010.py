"""Stage 11: opt-in thread CPU vs blocking SwapWindow profile and watchdog backoff.
Both disabled by default and built only with Windows internal debug controls.
Backup original source and verify all anchors before applying.
"""
from pathlib import Path
import hashlib
root=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
p=root/"platform"/"native_renderer.c"
raw=p.read_bytes()
nl="\r\n" if b"\r\n" in raw else "\n"
s=raw.decode("utf-8").replace("\r\n","\n")
old=s
def replace(a,b,label):
 global s
 n=s.count(a)
 if n!=1:raise RuntimeError(label+" anchor count: "+str(n))
 s=s.replace(a,b,1)
replace(
'''global_variable int s_swapWatchdogRecoveryStage = 0;
global_variable u64 s_swapWatchdogLastRecoveryCounter = 0;
''',
'''global_variable int s_swapWatchdogRecoveryStage = 0;
global_variable int s_swapWatchdogResyncAttempts = 0;
global_variable u64 s_swapWatchdogLastRecoveryCounter = 0;
''',"extra counter")
replace(
'''\ts_swapWatchdogRecoveryStage = 0;
\ts_swapWatchdogLastRecoveryCounter = 0;
''',
'''\ts_swapWatchdogRecoveryStage = 0;
\ts_swapWatchdogResyncAttempts = 0;
\ts_swapWatchdogLastRecoveryCounter = 0;
''',"reset on window context")
# There are multiple zero-stage assignments. The first only occurs in
# InvalidateSwapIntervalState above, and the global initial is separate.
replace(
'''void NativeRenderer_SwapWindow(void)
{
''',
'''/* Very low-overhead default. Opt-in internal diagnostics identify whether
 * a slow SDL_GL_SwapWindow consumes CPU (driver/software submission) or
 * blocks the calling thread (compositor/vblank/queue scheduling). */
#if defined(_WIN32) && defined(CTR_INTERNAL)
static int NativeRenderer_SwapProbeMarkerEnabled(const char *name)
{
    /* Each marker's first-open cost happens only in the optional path.
     * Windows normal mode never calls GetThreadTimes(). */
    FILE *f=fopen(name,"rb");
    const int enabled=(f!=NULL);
    if(f)fclose(f);
    return enabled;
}

static int NativeRenderer_SwapCpuProbeEnabled(void)
{
    static int checked,enabled;
    if(!checked)
    {
        enabled=NativeRenderer_SwapProbeMarkerEnabled("debug/swap_cpu_profile.enable");
        checked=1;
        if(enabled)Platform_Log("[SWAP CPU QA] diagnostic enabled (GetThreadTimes; every 600 swaps)\\\\n");
    }
    return enabled;
}

static int NativeRenderer_SwapBackoffEnabled(void)
{
    static int checked,enabled;
    if(!checked)
    {
        enabled=NativeRenderer_SwapProbeMarkerEnabled("debug/swap_watchdog_backoff_qa.enable");
        checked=1;
        if(enabled)Platform_Log("[SWAP CPU QA] watchdog resync backoff test enabled\\\\n");
    }
    return enabled;
}

static u64 NativeRenderer_SwapFileTimeTicks(FILETIME t)
{
    return ((u64)t.dwHighDateTime<<32) | (u64)t.dwLowDateTime;
}

static void NativeRenderer_ReportSwapCpu(double wallMs,double threadMs)
{
    static int n,slow;
    static double wallTotal,threadTotal,blockedTotal,maxWall;
    if(threadMs<0.0 || wallMs<0.0)return;
    if(threadMs>wallMs)threadMs=wallMs;
    ++n;
    wallTotal+=wallMs;
    threadTotal+=threadMs;
    blockedTotal+=wallMs-threadMs;
    if(wallMs>=5.0)++slow;
    if(wallMs>maxWall)maxWall=wallMs;
    if(n>=600)
    {
        Platform_Log("[SWAP CPU QA] frames=%d wall=%.3fms cpu=%.3fms blocked~=%.3fms slow>=5ms=%d maxWall=%.3fms\\\\n",
          n,wallTotal/n,threadTotal/n,blockedTotal/n,slow,maxWall);
        n=slow=0;
        wallTotal=threadTotal=blockedTotal=maxWall=0.0;
    }
}
#endif

void NativeRenderer_SwapWindow(void)
{
''',"add presentation QA helpers")
replace(
'''\tconst u64 frequency = s_swapPerformanceFrequency;

\tNativePerf_BeginScope(NATIVE_PERF_BUCKET_SWAP_WINDOW);
''',
'''\tconst u64 frequency = s_swapPerformanceFrequency;
#if defined(_WIN32) && defined(CTR_INTERNAL)
    const int profileThread=NativeRenderer_SwapCpuProbeEnabled();
    FILETIME threadCreate={0},threadExit={0},kernelBefore={0},userBefore={0};
    FILETIME kernelAfter={0},userAfter={0};
    const int haveThreadBefore=profileThread &&
        GetThreadTimes(GetCurrentThread(),&threadCreate,&threadExit,
                       &kernelBefore,&userBefore);
#endif

\tNativePerf_BeginScope(NATIVE_PERF_BUCKET_SWAP_WINDOW);
''',"sample CPU before swap")
replace(
'''\tif ((frequency != 0) && (endCounter >= beginCounter))
\t\tswapMs = (double)(endCounter - beginCounter) * 1000.0 / (double)frequency;

if (swapMs >= 8.0)
''',
'''\tif ((frequency != 0) && (endCounter >= beginCounter))
\t\tswapMs = (double)(endCounter - beginCounter) * 1000.0 / (double)frequency;
#if defined(_WIN32) && defined(CTR_INTERNAL)
    if(haveThreadBefore && GetThreadTimes(GetCurrentThread(),
        &threadCreate,&threadExit,&kernelAfter,&userAfter))
    {
        const u64 before=NativeRenderer_SwapFileTimeTicks(kernelBefore)+
                          NativeRenderer_SwapFileTimeTicks(userBefore);
        const u64 after=NativeRenderer_SwapFileTimeTicks(kernelAfter)+
                         NativeRenderer_SwapFileTimeTicks(userAfter);
        if(after>=before)
            NativeRenderer_ReportSwapCpu(swapMs,(double)(after-before)/10000.0);
    }
#endif

if (swapMs >= 8.0)
''',"report CPU after swap")
replace(
'''\t\t\t\t\ts_swapWatchdogRecoveryStage = 0;
\t\t\t\t\ts_swapWatchdogLastRecoveryCounter = 0;
''',
'''\t\t\t\t\ts_swapWatchdogRecoveryStage = 0;
\t\t\t\t\ts_swapWatchdogResyncAttempts = 0;
\t\t\t\t\ts_swapWatchdogLastRecoveryCounter = 0;
''',"reset after recovery")
replace(
'''\t\t\tconst u64 cooldownMs =
\t\t\t\t(s_swapWatchdogRecoveryStage == 0) ?
\t\t\t\tNATIVE_SWAP_WATCHDOG_RECOVERY_COOLDOWN_MS : 2000;
''',
'''\t\t\tu64 cooldownMs =
\t\t\t\t(s_swapWatchdogRecoveryStage == 0) ?
\t\t\t\tNATIVE_SWAP_WATCHDOG_RECOVERY_COOLDOWN_MS : 2000;
#if defined(_WIN32) && defined(CTR_INTERNAL)
            /* Once three consecutive resyncs failed, stop hammering the
             * already blocked compositor every two seconds. Normal retail
             * behavior is unchanged unless this specific QA marker exists. */
            if(s_swapWatchdogRecoveryStage>=2 &&
                s_swapWatchdogResyncAttempts>=3 &&
                NativeRenderer_SwapBackoffEnabled())
                cooldownMs=16000;
#endif
''',"backoff QA cooldown")
replace(
'''\t\t\t\t\ts_swapWatchdogRecoveryStage = 2;
\t\t\t\t}

\t\t\t\ts_swapWatchdogLastRecoveryCounter = endCounter;
''',
'''\t\t\t\t\ts_swapWatchdogRecoveryStage = 2;
\t\t\t\t\tif(s_swapWatchdogResyncAttempts<1000)
\t\t\t\t\t\t++s_swapWatchdogResyncAttempts;
\t\t\t\t}

\t\t\t\ts_swapWatchdogLastRecoveryCounter = endCounter;
''',"record futile resync attempts")
# Logging strings are authored in Python raw string with two escaped slashes.
# Normalize only the new QA Platform_Log calls to one C escape sequence.
s=s.replace('diagnostic enabled (GetThreadTimes; every 600 swaps)\\\\n"',
            'diagnostic enabled (GetThreadTimes; every 600 swaps)\\n"')
s=s.replace('watchdog resync backoff test enabled\\\\n"',
            'watchdog resync backoff test enabled\\n"')
s=s.replace('maxWall=%.3fms\\\\n",','maxWall=%.3fms\\n",')
if p.read_bytes()!=raw:raise RuntimeError("Concurrent edit detected")
folder=root/"backups"/"swap_cpu_profile_20261010"
folder.mkdir(parents=True,exist_ok=True)
bak=folder/(p.name+".before_"+hashlib.sha256(raw).hexdigest()[:12]+".bak")
if not bak.exists():bak.write_bytes(raw)
p.write_bytes(s.replace("\n",nl).encode("utf-8"))
print("BACKUP",bak)
print("PATCHED",p.name,"chars+",len(s)-len(old))
print("All changes opt-in; unmarked production SwapWindow stays identical.")
