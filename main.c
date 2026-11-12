#define _CRT_SECURE_NO_WARNINGS
#define SDL_MAIN_HANDLED

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <signal.h>

#if defined(_WIN32)
#include <io.h>
#include <direct.h>
#else
#include <unistd.h>
#endif

#if __GNUC__
#include <SDL3/SDL.h>
#include <SDL3/SDL_main.h>
#define _EnterCriticalSection(x)
#define EnterCriticalSection(x)
#define ExitCriticalSection()
#endif

#include "platform/native_assets.h"
#include "platform/native_log.h"
#include "platform/native_memory.h"
#include "platform/native_jobs.h"
#include "platform/native_wheel_jobs.h"
#include "platform/native_perf.h"
#include "platform/native_replay_scheduler.h"
#include "platform/native_savestate.h"
#include "platform/native_pc_render.h"

#ifndef __GNUC__
#define __attribute__(x)
#endif

#include <platform.h>

#include "game/game_unity.h"

#include "game/zGlobal_RDATA.c"
#include "game/zGlobal_DATA.c"
#include "game/zGlobal_SDATA.c"
#include "platform/native_world.c"

#undef RECT

#include "platform/native_disc_image.c"
#include "platform/native_assets.c"
#include "platform/native_mod_packages.c"
#include "platform/native_custom_tracks.c"
#include "platform/native_music_selection.c"
#include "platform/native_localization.c"
#include "platform/native_audio.c"

#include "platform/native_menu_music_clock.c"
#include "platform/native_custom_music.c"
#include "platform/native_engine_audio.c"
#include "platform/native_jobs.c"
#include "platform/native_occlusion_async.c"
#include "platform/native_wheel_jobs.c"
#include "platform/native_memory.c"
#include "platform/native_checkpoint.c"
#include "platform/native_checkpoint_file.c"
#include "platform/native_cd.c"
#include "platform/native_gpu_links.c"
#include "platform/native_gpu.c"
#include "platform/native_pc_render.c"
#include "platform/native_gte_core.c"
#include "platform/native_glad.c"
#include "platform/native_input.c"
#include "platform/native_input_glyphs.c"
#include "platform/native_inline_c.c"
#include "platform/native_libapi.c"
#include "platform/native_libetc.c"
#include "platform/native_libgte.c"
#include "platform/native_libgpu.c"
#include "platform/native_libpad.c"
#include "platform/native_libspu.c"
#include "platform/native_log.c"
#include "platform/native_memcard.c"
#include "platform/native_memcard_adapter.c"
#include "platform/native_perf.c"
#include "platform/native_platform.c"
#include "platform/native_replay_scheduler.c"
#include "platform/native_renderer.c"
#include "platform/native_level_pc.c"
#include "platform/native_level_gpu_projection_qa.c"
#include "platform/native_level_gpu_midpoint_qa.c"
#include "platform/native_gltf.c"
#include "platform/native_obj.c"
#include "platform/native_gpu_model_qa.c"
#include "platform/native_savestate.c"
#include "platform/native_state.c"
#include "platform/native_str.c"

#ifndef CC
#if __GNUC__
#if _WIN32
#ifndef __clang__
#define CC "MINGW-GCC"
#else
#define CC "MINGW-CLANG"
#endif
#else
#ifndef __clang__
#define CC "GCC"
#else
#define CC "CLANG"
#endif
#endif
#elif defined(_MSC_VER)
#define CC "MSVC"
#else
#define CC "Unknown"
#endif
#endif

#ifndef CTR_NATIVE_VERSION
#define CTR_NATIVE_VERSION "0.0.0-dev"
#endif

#ifndef CTR_NATIVE_BUILD_ID
#define CTR_NATIVE_BUILD_ID "unknown"
#endif

#if defined(_WIN32)
/* SDL_GetBasePath() is UTF-8, while chdir()/fopen() use the ANSI code page: a game folder with accents or enie
 * (for example C:\Users\Jose with an accent\Juegos) could not be entered and the game did not start. Prefer the
 * 8.3 short name (pure ASCII: valid for fopen and for SDL's UTF-8 APIs), else enter it with the wide API and use ".". */
static const char *NativeWin_UsableBasePath(const char *utf8)
{
	static char converted[MAX_PATH * 4];
	wchar_t wide[MAX_PATH * 2];
	wchar_t shortWide[MAX_PATH * 2];
	const unsigned char *c;
	DWORD shortLen;
	int ascii = 1;

	if (utf8 == NULL)
		return NULL;
	for (c = (const unsigned char *)utf8; *c != 0; c++)
	{
		if (*c >= 0x80)
		{
			ascii = 0;
			break;
		}
	}
	if (ascii || (GetACP() == CP_UTF8))
		return utf8;
	if (MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, utf8, -1, wide, (int)(sizeof(wide) / sizeof(wide[0]))) == 0)
		return utf8;

	shortLen = GetShortPathNameW(wide, shortWide, (DWORD)(sizeof(shortWide) / sizeof(shortWide[0])));
	if ((shortLen > 0) && (shortLen < (DWORD)(sizeof(shortWide) / sizeof(shortWide[0]))))
	{
		int shortAscii = 1;
		for (DWORD i = 0; i < shortLen; i++)
		{
			if (shortWide[i] >= 0x80)
			{
				shortAscii = 0;
				break;
			}
		}
		if (shortAscii &&
		    (WideCharToMultiByte(CP_ACP, 0, shortWide, -1, converted, (int)sizeof(converted), NULL, NULL) > 0))
		{
			printf("[CTR Native] base path has non-ASCII characters; using short name %s\n", converted);
			return converted;
		}
	}

	/* No ASCII short name (8.3 names are often disabled on non-system drives): enter the folder with the wide API
	 * and use it as a relative base. Asset sub-paths are ASCII, so fopen and SDL both keep working. */
	if (_wchdir(wide) == 0)
	{
		printf("[CTR Native] base path has non-ASCII characters and no short name; using the current directory\n");
		return ".";
	}

	printf("[CTR Native] WARNING: cannot enter the game folder; move the game to a folder without special characters\n");
	return utf8;
}
#endif

static int NativeConsole_ShouldPauseOnError(void)
{
#if defined(_WIN32)
	DWORD consoleProcesses[2];
	DWORD consoleProcessCount;

	if (GetConsoleWindow() == NULL)
		return 0;

	consoleProcessCount = GetConsoleProcessList(consoleProcesses, (DWORD)(sizeof(consoleProcesses) / sizeof(consoleProcesses[0])));
	return (consoleProcessCount == 1) && (consoleProcesses[0] == GetCurrentProcessId());
#else
	return 0;
#endif
}

static s32 NativeConsole_Return(const u32 result)
{
	if ((result != 0) && NativeConsole_ShouldPauseOnError())
	{
		fflush(stdout);
		fflush(stderr);
		fprintf(stderr, "\n[CTR Native] Press Enter to close this window...");
		fflush(stderr);

		while (getchar() != '\n' && !feof(stdin))
		{
		}
	}

	return (s32)result;
}

// TODO(aalhendi): just make an argparser?
static int NativeArg_IsVersion(const char *arg)
{
	return (arg != NULL) && ((strcmp(arg, "--version") == 0) || (strcmp(arg, "-v") == 0));
}



#if defined(CTR_WIN64)
// Win64 test builds: on a crash, write the exception and the unwound call stack (module+offset) to win64_crash.txt
// next to the exe, so the faulting game function can be found even when the fault itself is inside a system DLL.
static LONG WINAPI NativeWin64_CrashFilter(EXCEPTION_POINTERS *info)
{
	char path[MAX_PATH];
	DWORD n = GetModuleFileNameA(NULL, path, MAX_PATH);
	while ((n > 0) && (path[n - 1] != '\\') && (path[n - 1] != '/'))
		n--;
	if ((n == 0) || (n + 16 >= MAX_PATH))
		return EXCEPTION_CONTINUE_SEARCH;
	strcpy(path + n, "win64_crash.txt");
	FILE *f = fopen(path, "w");
	if (f == NULL)
		return EXCEPTION_CONTINUE_SEARCH;
	const EXCEPTION_RECORD *rec = info->ExceptionRecord;
	fprintf(f, "exception=%08lx address=%p\n", (unsigned long)rec->ExceptionCode, rec->ExceptionAddress);
	if (rec->NumberParameters >= 2)
		fprintf(f, "access=%llu target=%016llx\n", (unsigned long long)rec->ExceptionInformation[0], (unsigned long long)rec->ExceptionInformation[1]);
	CONTEXT ctx = *info->ContextRecord;
	for (int i = 0; (i < 64) && (ctx.Rip != 0); i++)
	{
		HMODULE mod = NULL;
		char name[MAX_PATH] = "?";
		GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT, (LPCSTR)(uintptr_t)ctx.Rip, &mod);
		if (mod != NULL)
			GetModuleFileNameA(mod, name, MAX_PATH);
		const char *base = strrchr(name, '\\');
		fprintf(f, "#%02d rip=%016llx %s+0x%llx\n", i, (unsigned long long)ctx.Rip, base ? base + 1 : name,
		        (unsigned long long)(ctx.Rip - (DWORD64)(uintptr_t)mod));
		DWORD64 imageBase = 0;
		PRUNTIME_FUNCTION fn = RtlLookupFunctionEntry(ctx.Rip, &imageBase, NULL);
		if (fn == NULL)
		{
			ctx.Rip = *(const DWORD64 *)(uintptr_t)ctx.Rsp; // leaf function: return address on top of the stack
			ctx.Rsp += 8;
			continue;
		}
		PVOID handlerData = NULL;
		DWORD64 establisher = 0;
		RtlVirtualUnwind(UNW_FLAG_NHANDLER, imageBase, ctx.Rip, fn, &ctx, &handlerData, &establisher, NULL);
	}
	fclose(f);
	return EXCEPTION_CONTINUE_SEARCH;
}

// abort() and CRT invalid-parameter errors end the process with a fast fail (0xC0000409) that never reaches the
// filter above: write their stack the same way. Codes: E0000001 = abort(), E0000002 = CRT invalid parameter.
static void NativeWin64_CrashHere(DWORD code)
{
	CONTEXT ctx;
	EXCEPTION_RECORD rec;
	EXCEPTION_POINTERS info;
	memset(&rec, 0, sizeof(rec));
	RtlCaptureContext(&ctx);
	rec.ExceptionCode = code;
	rec.ExceptionAddress = (PVOID)(uintptr_t)ctx.Rip;
	info.ExceptionRecord = &rec;
	info.ContextRecord = &ctx;
	NativeWin64_CrashFilter(&info);
}

static void NativeWin64_AbortSignal(int sig)
{
	(void)sig;
	NativeWin64_CrashHere(0xE0000001u);
}

static void NativeWin64_InvalidParameter(const wchar_t *expression, const wchar_t *function, const wchar_t *file,
                                         unsigned int line, uintptr_t reserved)
{
	(void)expression;
	(void)function;
	(void)file;
	(void)line;
	(void)reserved;
	NativeWin64_CrashHere(0xE0000002u);
	TerminateProcess(GetCurrentProcess(), 0xC0000409u);
}
#endif

int main(int argc, char *argv[])
{
#if defined(CTR_WIN64)
	SetUnhandledExceptionFilter(NativeWin64_CrashFilter);
	signal(SIGABRT, NativeWin64_AbortSignal);
	_set_invalid_parameter_handler(NativeWin64_InvalidParameter);
	{
		// P32 pointers keep only 32 bits: refuse to run if code, stack or heap ended up above 2 GB.
		void *probe = malloc(64u << 20);
		const uintptr_t limit = 0x80000000u;
		if (((uintptr_t)&probe >= limit) || ((uintptr_t)probe >= limit) || ((uintptr_t)(void *)&main >= limit))
		{
			fprintf(stderr, "CTR Native Win64: memory above 2 GB (exe must be built without LARGEADDRESSAWARE)\n");
			return 3;
		}
		free(probe);
	}
#endif
#if defined(CTR_NATIVE)
	NativeSession_ConfigureFromArgs(argc, argv);
	for (int argIndex = 1; argIndex < argc; argIndex++)
	{
		// Stress Test (MM_Title, MM_Mods): --stress-players=2..4 --stress-track=<custom track id> --stress-autostart
		if (strncmp(argv[argIndex], "--stress-players=", 17) == 0)
			g_nativeStressPlayers = atoi(argv[argIndex] + 17);
		else if (strncmp(argv[argIndex], "--stress-track=", 15) == 0)
			snprintf(g_nativeStressTrack, sizeof(g_nativeStressTrack), "%s", argv[argIndex] + 15);
		else if (strncmp(argv[argIndex], "--stress-level=", 15) == 0)
			g_nativeStressLevel = atoi(argv[argIndex] + 15);
#if defined(CTR_INTERNAL)
		else if (strcmp(argv[argIndex], "--test-background") == 0)
			g_nativeTestBackground = 1;
		else if (strncmp(argv[argIndex], "--test-exit-after-frames=", 25) == 0)
			g_nativeTestExitFrames = atoi(argv[argIndex] + 25);
#endif
		else if (strcmp(argv[argIndex], "--gl-safe") == 0)
			g_nativeGLSafeArg = 1;
		else if (strcmp(argv[argIndex], "--stress-autostart") == 0)
			g_nativeStressAutostart = 1;
	}
#endif

	for (int argIndex = 1; argIndex < argc; argIndex++)
	{
		if (NativeArg_IsVersion(argv[argIndex]))
		{
			printf("CTR Native %s (%s)\n", CTR_NATIVE_VERSION, CTR_NATIVE_BUILD_ID);
			return 0;
		}
#if defined(CTR_NATIVE)
		/* Launcher feature probe: do not initialize SDL, scan mods or access
		 * the original disc. Clean launch is supported from this version. */
		if (strcmp(argv[argIndex], "--supports-no-mods") == 0)
		{
			puts("CFR_NO_MODS_V1");
			return 0;
		}
#endif
	}

#if defined(CTR_NATIVE)
	if (NativeSession_NoModsActive())
		printf("[CFR CLEAN] --no-mods: community racers, karts, wheels, tracks and soundpacks disabled for this process\n");
#endif
	printf("[CTR Native] Starting...\n");
	fflush(stdout);

	const char *sdlBasePath = SDL_GetBasePath();
#if defined(_WIN32)
	sdlBasePath = NativeWin_UsableBasePath(sdlBasePath);
#endif
	printf("[CTR Native] SDL base path: %s\n", sdlBasePath ? sdlBasePath : "(null)");
	fflush(stdout);

	if (!NativeAssets_Init(sdlBasePath))
	{
		fprintf(stderr, "[CTR Native] Failed to initialize asset paths.\n");
		return NativeConsole_Return(1);
	}

	printf("[CTR Native] Version: %s (%s)\n", CTR_NATIVE_VERSION, CTR_NATIVE_BUILD_ID);
	printf("[CTR Native] Built with: " CC "\n");
	printf("[CTR Native] Base: %s\n", NativeAssets_GetBaseDir());
	printf("[CTR Native] Assets: %s\n", NativeAssets_GetAssetDir());
	fflush(stdout);

	if (chdir(NativeAssets_GetBaseDir()) != 0)
	{
		fprintf(stderr, "[CTR Native] Failed to enter base directory: %s\n", NativeAssets_GetBaseDir());
		return NativeConsole_Return(1);
	}

	if (!NativeAssets_Validate())
	{
		return NativeConsole_Return(1);
	}

#if defined(CTR_NATIVE)
	/* Fast, non-graphical verification for creator-installed LEV/VRM packs.
	   Does not start the game or touch keyboard/mouse. */
	for (int argIndex = 1; argIndex < argc; argIndex++)
	{
		if (strcmp(argv[argIndex], "--list-custom-tracks") == 0)
		{
			NativeCustomTracks_Scan();
			printf("[CustomTracks] found=%d\\n", NativeCustomTracks_Count());
			for (int trackIndex = 0; trackIndex < NativeCustomTracks_Count(); trackIndex++)
			{
				printf("[CustomTracks] %d: %s\\n", trackIndex,
				       NativeCustomTracks_Name(trackIndex));
			}
			fflush(stdout);
			return 0;
		}
	}
#endif

#if defined(CTR_INTERNAL)
	if (NativeReplayScheduler_PrepareReportFromArgs(argc, argv) != 0)
	{
		return NativeConsole_Return(1);
	}
#endif

#ifdef USE_16BY9
	printf("[CTR Native] Widescreen\n");
	Platform_Init("Crash Team Racing", 1920, 1080);
#else
	printf("[CTR Native] 4:3\n");
	Platform_Init("Crash Team Racing", 800, 600);
#endif

#if defined(CTR_INTERNAL)
	if (NativePerf_ConfigureFromArgs(argc, argv) != 0)
	{
		Platform_LogFlush();
		Platform_Shutdown();
		return NativeConsole_Return(1);
	}
#endif

	NativeJobs_Init();

	Platform_InitScratchpad();
	Platform_RepairResidentPointers(0);

#if defined(CTR_INTERNAL)
	if (NativeReplayScheduler_ConfigureFromArgs(argc, argv) != 0)
	{
		Platform_LogFlush();
		NativeJobs_Shutdown();
		Platform_Shutdown();
		return NativeConsole_Return(1);
	}
#else
	(void)argc;
	(void)argv;
#endif

	const int result = CTR_Main();

#if defined(CTR_NATIVE)
	/* Release host-side mod resources while the renderer/context still exists. */
#if defined(CTR_CSEQ_LIBERATION)
	NativeMusicRegistry_Shutdown();
#endif
	NativeOccAsync_Shutdown();
	NativeObj_Shutdown();
	CharacterRegistry_Shutdown();
#endif

	NativeWheelJobs_Shutdown();
	NativeJobs_Shutdown();
	Platform_Shutdown();
	return NativeConsole_Return(result);
}
