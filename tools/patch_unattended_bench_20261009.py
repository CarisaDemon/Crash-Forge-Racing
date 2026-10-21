from pathlib import Path
import hashlib
root=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
targets={
 'platform/native_perf.c': None,
 'include/platform/native_perf.h': None,
 'game/MAIN/MainMain.c': None,
 'platform/native_renderer.c': None,
 'platform/native_platform.c': None,
}
backup=root/'backups'/'autostress_benchmark_no_focus_20261009'
backup.mkdir(parents=True, exist_ok=True)
for rel in targets:
    path=root/rel
    data=path.read_bytes()
    b=backup/(path.name+'.original')
    if not b.exists(): b.write_bytes(data)
    assert b.read_bytes()==data, ('Concurrent modification detected',rel)
    targets[rel]=data.decode('utf8').replace('\r\n','\n')
def patch(rel,old,new,label):
    assert targets[rel].count(old)==1, (label,targets[rel].count(old))
    targets[rel]=targets[rel].replace(old,new,1)
    print('PATCH',label)
patch('platform/native_renderer.c',
'''\tSDL_WindowFlags windowFlags = SDL_WINDOW_OPENGL | SDL_WINDOW_RESIZABLE;

\tif (fullscreen)''',
'''\tSDL_WindowFlags windowFlags = SDL_WINDOW_OPENGL | SDL_WINDOW_RESIZABLE;

#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
\t/* During unattended stress benchmarks leave the user's keyboard and
\t * mouse focus completely with their other desktop applications. */
\t{
\t\tFILE *bench = fopen("debug/perf.autorun", "rb");
\t\tif (bench != NULL)
\t\t{
\t\t\tfclose(bench);
\t\t\twindowFlags |= SDL_WINDOW_NOT_FOCUSABLE;
\t\t\tPlatform_Log("[PERF TEST] SDL window NOT_FOCUSABLE (no desktop input capture)\\n");
\t\t}
\t}
#endif

\tif (fullscreen)''','non-focusable SDL window')

patch('platform/native_platform.c',
'''#ifdef _WIN32
\tif (SetPriorityClass(GetCurrentProcess(), HIGH_PRIORITY_CLASS))
\t\tPlatform_Log("[CTR Native] process priority: HIGH\\n");
\telse
\t\tPlatform_LogWarn("[CTR Native] process priority HIGH failed: %lu\\n", (unsigned long)GetLastError());
#endif''',
'''#ifdef _WIN32
\t{
\t\tDWORD priority = HIGH_PRIORITY_CLASS;
#if defined(CTR_INTERNAL)
\t\tFILE *benchmark = fopen("debug/perf.autorun", "rb");
\t\tif (benchmark != NULL)
\t\t{
\t\t\tfclose(benchmark);
\t\t\t/* Don't starve unrelated apps when the user is working. */
\t\t\tpriority = NORMAL_PRIORITY_CLASS;
\t\t}
#endif
\t\tif (SetPriorityClass(GetCurrentProcess(), priority))
\t\t\tPlatform_Log("[CTR Native] process priority: %s\\n",
\t\t\t\tpriority == HIGH_PRIORITY_CLASS ? "HIGH" : "NORMAL (unattended benchmark)");
\t\telse
\t\t\tPlatform_LogWarn("[CTR Native] process priority setup failed: %lu\\n", (unsigned long)GetLastError());
\t}
#endif''','respect desktop CPU workloads')

patch('platform/native_perf.c',
'''global_variable u32 s_stressStartFrameIndex;''',
'''global_variable u32 s_stressStartFrameIndex;
global_variable u32 s_stressStopAfterFrames;''','stress measured-frame budget storage')

patch('platform/native_perf.c',
'''\tif (active)
\t{
\t\ts_stressTestActive = 1;
\t\ts_stressTestMeasuring = 0;
\t\treturn;
\t}''',
'''\tif (active)
\t{
\t\tFILE *limit = fopen("debug/perf.stop_after_frames", "rb");
\t\ts_stressTestActive = 1;
\t\ts_stressTestMeasuring = 0;
\t\ts_stressStopAfterFrames = 0;
\t\tif (limit != NULL)
\t\t{
\t\t\tunsigned int parsed = 0;
\t\t\tif (fscanf(limit, "%u", &parsed) == 1 &&
\t\t\t    parsed >= 5000 && parsed <= 200000)
\t\t\t\ts_stressStopAfterFrames = (u32)parsed;
\t\t\tfclose(limit);
\t\t\tPlatform_Log("[PERF TEST] frame-limited run=%u measured frames\\n",
\t\t\t             s_stressStopAfterFrames);
\t\t}
\t\treturn;
\t}''','read benchmark cap once')
patch('platform/native_perf.c',
'''int NativePerf_IsStressTestMeasuring(void)
{
\treturn s_stressTestMeasuring;
}''',
'''int NativePerf_IsStressTestMeasuring(void)
{
\treturn s_stressTestMeasuring;
}

int NativePerf_StressTestReachedFrameLimit(void)
{
\treturn s_stressTestActive && s_stressTestMeasuring &&
\t       s_stressStopAfterFrames > 0 &&
\t       (s_frameIndex - s_stressStartFrameIndex) >= s_stressStopAfterFrames;
}''','stress budget trigger')
patch('include/platform/native_perf.h',
'''int NativePerf_IsStressTestMeasuring(void);
void NativePerf_StressTestBeginRace(void);''',
'''int NativePerf_IsStressTestMeasuring(void);
int NativePerf_StressTestReachedFrameLimit(void);
void NativePerf_StressTestBeginRace(void);''','stress header')
patch('game/MAIN/MainMain.c',
'''\t\t\t\t\tif (MainPerf_StressTestAllBotsFinished(gGT))
\t\t\t\t\t{
\t\t\t\t\t\tPlatform_Log("[PERF TEST] all 8 bots finished; returning to main menu\\n");
\t\t\t\t\t\tNativePerf_SetStressTestActive(0);
#if defined(CTR_PGO_TRAINING)
\t\t\t\t\t\t{
\t\t\t\t\t\t\tFILE *pgoExit =
\t\t\t\t\t\t\t\tfopen("debug/pgo.exit_after_stress", "rb");
\t\t\t\t\t\t\tif (pgoExit != NULL)
\t\t\t\t\t\t\t{
\t\t\t\t\t\t\t\tfclose(pgoExit);
\t\t\t\t\t\t\t\tremove("debug/pgo.exit_after_stress");
\t\t\t\t\t\t\t\tPlatform_Log(
\t\t\t\t\t\t\t\t\t"[PERF TEST] PGO training complete; clean exit\\n");
\t\t\t\t\t\t\t\tPlatform_RequestExit();
\t\t\t\t\t\t\t}
\t\t\t\t\t\t}
#endif''',
'''\t\t\t\t\tconst int limitReached = NativePerf_StressTestReachedFrameLimit();
\t\t\t\t\tif (limitReached || MainPerf_StressTestAllBotsFinished(gGT))
\t\t\t\t\t{
\t\t\t\t\t\tPlatform_Log("[PERF TEST] 8-bot run done (frameLimit=%d)\\n", limitReached);
\t\t\t\t\t\tNativePerf_SetStressTestActive(0);
\t\t\t\t\t\t{
\t\t\t\t\t\t\t/* One-shot clean process exit for no-focus unattended profiling.
\t\t\t\t\t\t\t * Never affect normal stress tests without an explicit marker. */
\t\t\t\t\t\t\tFILE *exit = fopen("debug/perf.exit_after_stress", "rb");
\t\t\t\t\t\t\tif (exit != NULL)
\t\t\t\t\t\t\t{
\t\t\t\t\t\t\t\tfclose(exit);
\t\t\t\t\t\t\t\tremove("debug/perf.exit_after_stress");
\t\t\t\t\t\t\t\tPlatform_Log("[PERF TEST] completed, requesting clean exit\\n");
\t\t\t\t\t\t\t\tPlatform_RequestExit();
\t\t\t\t\t\t\t}
\t\t\t\t\t\t}
#if defined(CTR_PGO_TRAINING)
\t\t\t\t\t\t{
\t\t\t\t\t\t\tFILE *pgoExit =
\t\t\t\t\t\t\t\tfopen("debug/pgo.exit_after_stress", "rb");
\t\t\t\t\t\t\tif (pgoExit != NULL)
\t\t\t\t\t\t\t{
\t\t\t\t\t\t\t\tfclose(pgoExit);
\t\t\t\t\t\t\t\tremove("debug/pgo.exit_after_stress");
\t\t\t\t\t\t\t\tPlatform_Log("[PERF TEST] PGO training complete; clean exit\\n");
\t\t\t\t\t\t\t\tPlatform_RequestExit();
\t\t\t\t\t\t\t}
\t\t\t\t\t\t}
#endif''','clean autoexit after measured stress')
for rel,txt in targets.items():
    path=root/rel
    path.write_bytes(txt.replace('\n','\r\n').encode('utf8'))
    print('WRITTEN',rel,hashlib.sha256(path.read_bytes()).hexdigest(),flush=True)
print('BENCHMARK_HARNESS_READY')
