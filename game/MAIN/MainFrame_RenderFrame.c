#include <common.h>
#if defined(CTR_NATIVE)
#include <NativeHangout.h>
#endif

#if defined(CTR_NATIVE)
#include "platform/native_log.h"
#endif

#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
#include <platform/native_perf.h>
#define MAINFRAME_PERF_BEGIN(bucket) NativePerf_BeginScope(bucket)
#define MAINFRAME_PERF_END(bucket)   NativePerf_EndScope(bucket)
#else
#define MAINFRAME_PERF_BEGIN(bucket) ((void)0)
#define MAINFRAME_PERF_END(bucket)   ((void)0)
#endif

#ifdef CTR_INTERNAL
volatile int gCtrDebugSkipLevelGeometry = 0;
#endif

#if defined(CTR_NATIVE)
#include <stdlib.h>
#include <string.h>

struct NativeHudDiscardState
{
	int active;
	struct OTMem savedOT;
	void *savedPrimCursor;
	s32 savedPrimCount;
	uint32_t *savedPlayerOT[4];
	uint32_t *savedUiPushOT;
};

static uint32_t *s_nativeHudDiscardOT;
static u32 s_nativeHudDiscardOTBytes;

static uint32_t *NativeHud_DiscardRemapOT(
	uint32_t *ptr,
	uint32_t *oldStart,
	uint32_t *oldEnd,
	uint32_t *newStart)
{
	if (ptr == NULL || oldStart == NULL || oldEnd == NULL ||
	    ptr < oldStart || ptr >= oldEnd)
	{
		return newStart;
	}

	return newStart + (ptr - oldStart);
}

static int NativeHud_ShouldHideGameplay(const struct GameTracker *gGT)
{
	if (gGT == NULL || !Platform_GetHudHidden())
		return 0;

	/* Menus/results stay usable. During END_OF_RACE the live Finished/Loser
	 * phase is still hideable, but once the results menu takes over it remains
	 * visible so H can never leave the player navigating blindly. */
	if ((gGT->gameMode1 & MAIN_MENU) != 0)
		return 0;
	if ((gGT->hudFlags & HUD_FLAG_CUP_STANDINGS) != 0)
		return 0;
	if (((gGT->gameMode1 & END_OF_RACE) != 0) &&
	    gGT->timerEndOfRaceVS == 0)
		return 0;
	return 1;
}

static int NativeHud_BeginDiscard(
	struct GameTracker *gGT,
	struct NativeHudDiscardState *state)
{
	struct DB *db;
	u32 bytes;
	uint32_t *oldStart;
	uint32_t *oldEnd;
	int i;

	if (state == NULL)
		return 0;
	memset(state, 0, sizeof(*state));

	if (!NativeHud_ShouldHideGameplay(gGT) || gGT->backBuffer == NULL)
		return 0;

	db = gGT->backBuffer;
	bytes = db->otMem.capacityBytes;
	if (bytes < sizeof(uint32_t))
		return 0;

	if (s_nativeHudDiscardOTBytes < bytes)
	{
		uint32_t *grown = (uint32_t *)realloc(s_nativeHudDiscardOT, bytes);
		if (grown == NULL)
			return 0;
		s_nativeHudDiscardOT = grown;
		s_nativeHudDiscardOTBytes = bytes;
	}

	memset(s_nativeHudDiscardOT, 0, bytes);

	state->savedOT = db->otMem;
	state->savedPrimCursor = db->primMem.cursor;
	state->savedPrimCount = db->primMem.primitiveCount;
	for (i = 0; i < 4; i++)
		state->savedPlayerOT[i] = gGT->pushBuffer[i].ptrOT;
	state->savedUiPushOT = gGT->pushBuffer_UI.ptrOT;

	oldStart = state->savedOT.start;
	oldEnd = state->savedOT.end;

	db->otMem.start = s_nativeHudDiscardOT;
	db->otMem.end = (uint32_t *)((char *)s_nativeHudDiscardOT + bytes);
	db->otMem.cursor = NativeHud_DiscardRemapOT(
		state->savedOT.cursor, oldStart, oldEnd, s_nativeHudDiscardOT);
	db->otMem.uiOT = NativeHud_DiscardRemapOT(
		state->savedOT.uiOT, oldStart, oldEnd, s_nativeHudDiscardOT);

	for (i = 0; i < 4; i++)
	{
		gGT->pushBuffer[i].ptrOT = NativeHud_DiscardRemapOT(
			state->savedPlayerOT[i], oldStart, oldEnd, s_nativeHudDiscardOT);
	}
	gGT->pushBuffer_UI.ptrOT = NativeHud_DiscardRemapOT(
		state->savedUiPushOT, oldStart, oldEnd, s_nativeHudDiscardOT);

	state->active = 1;
	return 1;
}

static void NativeHud_EndDiscard(
	struct GameTracker *gGT,
	struct NativeHudDiscardState *state)
{
	int i;

	if (gGT == NULL || state == NULL || !state->active)
		return;

	gGT->backBuffer->otMem = state->savedOT;
	gGT->backBuffer->primMem.cursor = state->savedPrimCursor;
	gGT->backBuffer->primMem.primitiveCount = state->savedPrimCount;
	for (i = 0; i < 4; i++)
		gGT->pushBuffer[i].ptrOT = state->savedPlayerOT[i];
	gGT->pushBuffer_UI.ptrOT = state->savedUiPushOT;
	state->active = 0;
}

static void NativeHud_Force3DModelsHidden(void)
{
	const struct GameTracker *gGT = sdata->gGT;
	u32 mode;

	if (!Platform_GetHudHidden())
		return;

	/* UI_INSTANCE_InitAll re-births these only in their own modes and nobody
	 * clears them, so after Adventure -> Arcade they point into the reset
	 * instance pool. Touch them only where retail owns them, never mid-load. */
	if (gGT == NULL || sdata->Loading.stage != LOAD_IDLE)
		return;
	mode = gGT->gameMode1;
	if ((mode & CRYSTAL_CHALLENGE) != 0)
	{
		if (sdata->ptrHudCrystal != NULL) sdata->ptrHudCrystal->flags |= HIDE_MODEL;
		return;
	}
	if ((mode & ADVENTURE_MODE) == 0 ||
	    (mode & (ADVENTURE_ARENA | RELIC_RACE | TIME_TRIAL)) != 0)
		return;

	if (sdata->ptrHudC != NULL) sdata->ptrHudC->flags |= HIDE_MODEL;
	if (sdata->ptrHudT != NULL) sdata->ptrHudT->flags |= HIDE_MODEL;
	if (sdata->ptrHudR != NULL) sdata->ptrHudR->flags |= HIDE_MODEL;
}
#endif

void MainFrame_RenderFrame(struct GameTracker *gGT, struct GamepadSystem *gGamepads)
{
#if defined(CTR_NATIVE)
	/* Detect a 16:9 <-> 4:3 change even while paused in Options, before
	 * rendering the cameras, sky, decals or independent HUD layers. */
	extern void MainInit_NativeSyncTwoPlayerLayout(struct GameTracker *);
	MainInit_NativeSyncTwoPlayerLayout(gGT);
#endif

	struct Level *lev = gGT->level1;
	struct mesh_info *ptr_mesh_info = 0;

	/* Modo PC (solo build de prueba): arranca la lista de tramos "mundo 3D". */
	NPR_BEGIN_FRAME();

	MAINFRAME_PERF_BEGIN(NATIVE_PERF_BUCKET_MAINFRAME_SETUP);
#if defined(CTR_NATIVE)
	{
		struct NativeHudDiscardState discard;
		int discarding = NativeHud_BeginDiscard(gGT, &discard);
		DrawUnpluggedMsg(gGT, gGamepads);
		DrawFinalLap(gGT);
		if (discarding)
			NativeHud_EndDiscard(gGT, &discard);
	}
#else
	DrawUnpluggedMsg(gGT, gGamepads);
	DrawFinalLap(gGT);
#endif

	ElimBG_HandleState(gGT);

	if (lev != 0)
	{
		ptr_mesh_info = lev->ptr_mesh_info;
	}

	if ((gGT->renderFlags & RENDER_FLAG_VISMEM_REFRESH_MASK) != 0)
	{
		/* Camera/PVS fallbacks keep TEST's spectator view valid now, so do not
		 * rebuild the complete PS1 visibility memory on every host render. */
		MainFrame_VisMemFullFrame(gGT, gGT->level1);
	}


	if ((gGT->renderFlags & RENDER_FLAG_DRAW_LEVEL) != 0)
	{
		if (gGT->visMem1 != 0)
		{
			if (lev != 0)
			{
				CTR_CycleTex_LEV(lev->ptr_anim_tex, gGT->timer);
			}
		}
	}

	if ((sdata->ptrActiveMenu != 0) ||
	    ((gGT->gameMode1 & END_OF_RACE) != 0)
#if defined(CTR_NATIVE)
	    || ((gGT->levelID == NAUGHTY_DOG_CRATE) && LOAD_IsOpen_Podiums())
#endif
	   )
	{
		RECTMENU_CollectInput();
	}
#if defined(CTR_NATIVE)
	else
	{
		/* Mouse is UI-only. Never carry a gameplay click into a later menu. */
		Platform_ConsumeMouseUiTaps();
	}
#endif

	if (sdata->ptrActiveMenu != 0)
	{
		if (sdata->Loading.stage == LOAD_IDLE)
		{
			RECTMENU_ProcessState();
		}
	}

	RainLogic(gGT);
	DropRain_MakeSound(gGT);
	MenuHighlight();
	MAINFRAME_PERF_END(NATIVE_PERF_BUCKET_MAINFRAME_SETUP);

	MAINFRAME_PERF_BEGIN(NATIVE_PERF_BUCKET_MAINFRAME_EFFECTS);
	RenderAllWeather(gGT);
	RenderAllConfetti(gGT);
	// NOTE(aalhendi): ASM-verified NTSC-U 926 subrange 0x800364f8-0x80036538.
	if (((gGT->renderFlags & RENDER_FLAG_STARS) != 0) && (gGT->stars.numStars != 0))
	{
		RenderStars(&gGT->pushBuffer[0], &gGT->backBuffer->primMem, &gGT->stars, gGT->numPlyrCurrGame);
	}

	if (((gGT->renderFlags & RENDER_FLAG_MULTIPLAYER_DECALS) != 0) && (gGT->numPlyrCurrGame > 1))
	{
		DecalMP_01(gGT);
	}
	MAINFRAME_PERF_END(NATIVE_PERF_BUCKET_MAINFRAME_EFFECTS);

	MAINFRAME_PERF_BEGIN(NATIVE_PERF_BUCKET_MAINFRAME_HUD);
#if defined(CTR_NATIVE)
	{
		struct NativeHudDiscardState discard;
		int discarding = NativeHud_BeginDiscard(gGT, &discard);
		NativeWorld_DrawGhostWarning();
		RenderAllHUD(gGT);
		if (discarding)
		{
			NativeHud_EndDiscard(gGT, &discard);
			NativeHud_Force3DModelsHidden();
		}
	}
#else
	RenderAllHUD(gGT);
#endif
	MAINFRAME_PERF_END(NATIVE_PERF_BUCKET_MAINFRAME_HUD);

	MAINFRAME_PERF_BEGIN(NATIVE_PERF_BUCKET_MAINFRAME_EFFECTS);
	RenderAllBeakerRain(gGT);

	RenderAllBoxSceneSplitLines(gGT);
	MAINFRAME_PERF_END(NATIVE_PERF_BUCKET_MAINFRAME_EFFECTS);

#if defined(CTR_NATIVE)
	/* The render queue snapshots instance matrices. Rebuild Hub turbo transforms
	   from the interpolated kart BEFORE queueing, otherwise the flames render
	   with the previous frame's logical transform.
	   Same gate as retail turbo processing (RenderAllFlag0x40): loading clears RENDER_FLAG_EFFECT_BUCKETS on its
	   first frame, while ADVENTURE_ARENA is already set and the finished race's turbos still sit in the bucket
	   with their memory being reused by the incoming hub (x64 crash reading 0xFFFFFFFFFFFFFFFF). */
	if (Platform_GetHighRefreshMode() && ((gGT->gameMode1 & ADVENTURE_ARENA) != 0) &&
	    ((gGT->renderFlags & RENDER_FLAG_EFFECT_BUCKETS) != 0))
	{
		VehTurbo_VisualTransformBucket(gGT->threadBuckets[TURBO].thread);
	}
#endif
	MAINFRAME_PERF_BEGIN(NATIVE_PERF_BUCKET_MAINFRAME_QUEUE_INSTANCES);
	RenderBucket_QueueAllInstances(gGT);
	MAINFRAME_PERF_END(NATIVE_PERF_BUCKET_MAINFRAME_QUEUE_INSTANCES);

	MAINFRAME_PERF_BEGIN(NATIVE_PERF_BUCKET_MAINFRAME_EFFECTS);
	RenderAllNormalParticles(gGT);

	RenderDispEnv_World(gGT); // == RenderDispEnv_World ==

	if (((gGT->renderFlags & RENDER_FLAG_MULTIPLAYER_DECALS) != 0) && (gGT->numPlyrCurrGame > 1))
	{
		DecalMP_02(gGT);
	}

	RenderAllFlag0x40(gGT); // I need a better name
	RenderAllTitleDPP(gGT);
	MAINFRAME_PERF_END(NATIVE_PERF_BUCKET_MAINFRAME_EFFECTS);

	MAINFRAME_PERF_BEGIN(NATIVE_PERF_BUCKET_MAINFRAME_EXECUTE_INSTANCES);
	NPR_WORLD_BEGIN(gGT); /* karts, personajes y objetos 3D */
	RenderBucket_ExecuteAllInstances(gGT);
	NPR_WORLD_END(gGT);
	MAINFRAME_PERF_END(NATIVE_PERF_BUCKET_MAINFRAME_EXECUTE_INSTANCES);

	MAINFRAME_PERF_BEGIN(NATIVE_PERF_BUCKET_MAINFRAME_EFFECTS);
	NPR_WORLD_BEGIN(gGT); /* ruedas */
	RenderAllTires(gGT);
	NPR_WORLD_END(gGT);

	RenderAllShadows(gGT);

	RenderAllHeatParticles(gGT);

	PushBuffer_FadeAllWindows();
	MAINFRAME_PERF_END(NATIVE_PERF_BUCKET_MAINFRAME_EFFECTS);

	if (((gGT->renderFlags & RENDER_FLAG_DRAW_LEVEL) != 0) && (ptr_mesh_info != 0))
	{
#ifdef CTR_INTERNAL
		if (gCtrDebugSkipLevelGeometry == 0)
#endif
		{
			MAINFRAME_PERF_BEGIN(NATIVE_PERF_BUCKET_MAINFRAME_LEVEL_GEOMETRY);
			RenderAllLevelGeometry(gGT, lev, ptr_mesh_info);
			MAINFRAME_PERF_END(NATIVE_PERF_BUCKET_MAINFRAME_LEVEL_GEOMETRY);
		}

		MAINFRAME_PERF_BEGIN(NATIVE_PERF_BUCKET_MAINFRAME_POST_LEVEL);
		RenderDispEnv_World(gGT); // == RenderDispEnv_World ==

		if (((gGT->hudFlags & HUD_FLAG_RACE_HUD) != 0) && (gGT->numPlyrCurrGame > 1)
#if defined(CTR_NATIVE)
		    && !NativeHud_ShouldHideGameplay(gGT)
#endif
		   )
		{
			UI_RenderFrame_Wumpa3D_2P3P4P(gGT);
		}

		if (((gGT->renderFlags & RENDER_FLAG_MULTIPLAYER_DECALS) != 0) && (gGT->numPlyrCurrGame > 1))
		{
			DecalMP_03(gGT);
		}

		int dotLightsLoadReady = sdata->Loading.stage != LOAD_REQUESTED;

		if (
		    // if not cutscene
		    // if not in adventure arena
		    // if not in main menu
		    ((gGT->gameMode1 & (GAME_CUTSCENE | ADVENTURE_ARENA | MAIN_MENU)) == 0) && dotLightsLoadReady)
		{
			DotLights_AudioAndVideo(gGT);
		}

		if ((gGT->renderFlags & RENDER_FLAG_SPLIT_SCREEN_LINES) != 0)
		{
			WindowBoxLines(gGT);

			WindowDivsionLines(gGT);
		}

		// if game is not loading
		if (sdata->Loading.stage == LOAD_IDLE)
		{
			// If game is not paused
			if ((gGT->gameMode1 & PAUSE_ALL) == 0)
			{
#if defined(CTR_NATIVE)
				if (!NativeWorld_IsActive() && (!Platform_GetHighRefreshMode() ||
				    !LOAD_IsOpen_RacingOrBattle() ||
				    ((gGT->gameMode1 & (MAIN_MENU | ADVENTURE_ARENA | GAME_CUTSCENE)) != 0) ||
				    Platform_GetLegacy30HzTicks() > 0))
				{
					PickupBots_Update();
				}
#else
				PickupBots_Update();
#endif
			}

#if defined(CTR_NATIVE)
			// NOTE(aalhendi): Native menu/adventure-hub LEVs may publish no
			// restart table. Retail lap stats assume the table exists whenever
			// this caller reaches them; keep the ASM-verified lap function intact.
			if ((gGT->level1 != NULL) && (gGT->level1->ptr_restart_points != NULL) && (gGT->level1->cnt_restart_points != 0))
			{
				if (!NativeWorld_IsActive() && (!Platform_GetHighRefreshMode() ||
				    !LOAD_IsOpen_RacingOrBattle() ||
				    ((gGT->gameMode1 & (MAIN_MENU | ADVENTURE_ARENA | GAME_CUTSCENE)) != 0) ||
				    Platform_GetLegacy30HzTicks() > 0))
				{
					PlayLevel_UpdateLapStats();
				}
			}
#else
			PlayLevel_UpdateLapStats();
#endif
		}
		MAINFRAME_PERF_END(NATIVE_PERF_BUCKET_MAINFRAME_POST_LEVEL);
	}

	// If in main menu, or in adventure arena,
	// or in End-Of-Race menu
	if ((gGT->gameMode1 & (ADVENTURE_ARENA | END_OF_RACE | MAIN_MENU)) != 0)
	{
		MAINFRAME_PERF_BEGIN(NATIVE_PERF_BUCKET_MAINFRAME_REFRESHCARD);
		RefreshCard_Entry();
		MAINFRAME_PERF_END(NATIVE_PERF_BUCKET_MAINFRAME_REFRESHCARD);
	}

	// clear swapchain
	if (((gGT->renderFlags & RENDER_FLAG_CLEAR_BACK_BUFFER) != 0) && ((lev->clearColor[0].enable != 0) || (lev->clearColor[1].enable != 0)))
	{
		MAINFRAME_PERF_BEGIN(NATIVE_PERF_BUCKET_MAINFRAME_CLEAR_SCREEN);
		CAM_ClearScreen(gGT);
		MAINFRAME_PERF_END(NATIVE_PERF_BUCKET_MAINFRAME_CLEAR_SCREEN);
	}

	MAINFRAME_PERF_BEGIN(NATIVE_PERF_BUCKET_MAINFRAME_UI);
	if ((gGT->renderFlags & RENDER_FLAG_CHECKERED_FLAG) != 0)
	{
		RaceFlag_DrawSelf();
	}

#ifdef CTR_NATIVE
	if (!Platform_GetHudHidden())
	{
		int fps = Platform_GetDisplayFPS();
		if (fps > 0)
		{
			char fpsText[48];
			{
				const int limitMode = Platform_GetFPSLimitMode();
				if (limitMode == PLATFORM_FPS_LIMIT_UNLIMITED)
					snprintf(fpsText, sizeof(fpsText), "FPS: %d / %s", fps,
					         NativeLocalization_Translate("Unlimited"));
				else if (limitMode == PLATFORM_FPS_LIMIT_DISPLAY_HZ)
					snprintf(fpsText, sizeof(fpsText), "FPS: %d / %d HZ",
						fps, Platform_GetDisplayRefreshFPS());
				else
					snprintf(fpsText, sizeof(fpsText), "FPS: %d / %d FPS",
						fps, Platform_GetHighRefreshTargetFPS());
			}
			DecalFont_DrawLine(fpsText, 8, 2, FONT_SMALL, WHITE);
		}

		if (Platform_GetPerfOverlayMode())
		{
			char perfText[96];
			char rendererText[96];
			const double frameMs = Platform_GetLastFrameTimeMS();
			const double gpuMs = Platform_GetLastGpuFrameMS();

			if (Platform_GetGpuTimingMode() && gpuMs >= 0.0)
				snprintf(perfText, sizeof(perfText),
					"FRAME: %.2f ms  GPU: %.2f ms", frameMs, gpuMs);
			else
				snprintf(perfText, sizeof(perfText),
					"FRAME: %.2f ms  GPU: OFF", frameMs);

			snprintf(rendererText, sizeof(rendererText),
				"VRAM: %s  Z: %s",
				Platform_GetExperimentalCompactVRAMMode() ? "RG8 EXP" : "RG32F",
				Platform_GetExperimentalZBufferMode() ? "CUSTOM EXP" : "OFF");

			DecalFont_DrawLine(perfText, 8, 12, FONT_SMALL, WHITE);
			DecalFont_DrawLine(rendererText, 8, 22, FONT_SMALL, WHITE);
		}
	}

	/*
	 * Crash Forge: Racing - compact title-only experimental build stamp.
	 * Two 62.5%-size rows, y=194/202, fit within the 216px title viewport.
	 * Compile date/time is in the official Windows build host's Argentina
	 * local time. Mark the zone explicitly rather than confusing users.
	 * Never draw this on submenus, Mods, Options or menu transitions.
	 */
	if (MM_NativeTitleRootVisible())
	{
		static const char buildLabel[] =
			"EXPERIMENTAL v" CTR_NATIVE_VERSION;
		static const char dateLabel[] =
			__DATE__ " " __TIME__ " ART UTC-3";
		DecalFont_DrawLineScaledNative(buildLabel, 8, 194, FONT_SMALL,
		                               ORANGE, FP(0.625));
		DecalFont_DrawLineScaledNative(dateLabel, 8, 202, FONT_SMALL,
		                               WHITE, FP(0.625));
	}

	/* Keep menu chrome usable while paused/options are open, but remove it
	   together with the live HUD when H is hiding gameplay overlays. */
	if (!Platform_GetHudHidden() || sdata->ptrActiveMenu != 0)
		RECTMENU_NativeTouchUpdateDrawChrome();
#endif
	RenderDispEnv_UI(gGT);
	MAINFRAME_PERF_END(NATIVE_PERF_BUCKET_MAINFRAME_UI);

	MAINFRAME_PERF_BEGIN(NATIVE_PERF_BUCKET_MAINFRAME_RENDER_VSYNC);
	RenderVSYNC(gGT);
	MAINFRAME_PERF_END(NATIVE_PERF_BUCKET_MAINFRAME_RENDER_VSYNC);

#ifndef CTR_NATIVE
	RenderFMV();
#endif

#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
	/* Diagnostic: sample the packet arena consumed before GPU submission.
	 * Only the high-water mark is logged every 1200 rendered frames. */
	if (gGT->backBuffer != NULL && gGT->backBuffer->primMem.start != NULL)
	{
		static u32 primFrames = 0, primNearFull = 0;
		static size_t primPeak = 0;
		const struct PrimMem *pm = &gGT->backBuffer->primMem;
		const size_t used = (size_t)((uintptr_t)pm->cursor - (uintptr_t)pm->start);
		if (used > primPeak) primPeak = used;
		if (pm->capacityBytes != 0 && used >= (size_t)pm->capacityBytes * 9u / 10u) ++primNearFull;
		if (++primFrames >= 1200)
		{
			Platform_Log("[PRIMMEM] level=%d mode=0x%x used=%u peak=%u capacity=%u near90_frames=%u\n",
				gGT->levelID, (unsigned)gGT->gameMode1,
				(unsigned)used, (unsigned)primPeak,
				(unsigned)pm->capacityBytes, (unsigned)primNearFull);
			primFrames = primNearFull = 0;
			primPeak = 0;
		}
	}
#endif

	RenderSubmit(gGT);
}

void DrawUnpluggedMsg(struct GameTracker *gGT, struct GamepadSystem *gGamepads)
{
	int posY;
	int lngArrStart;
	int skipMainMenuTopLevel;
	RECT window;
	int i;

	skipMainMenuTopLevel = 0;

	if (LOAD_IsOpen_MainMenu())
	{
		// if main menu is open, assume 230 loaded,
		// quit if menu is at highest level (no ptrNext to draw)
		// maybe a member of D230.c?
		if (sdata->ptrActiveMenu == (struct RectMenu *)0x800B4540)
		{
			skipMainMenuTopLevel = ((*(int *)0x800b4548 & 0x10) == 0);
		}
	}

	// dont draw error in cutscene, if no controllers are missing currently,
	// in demo mode, or at the highest main-menu level.
	if ((gGT->gameMode1 & GAME_CUTSCENE) != 0)
	{
		return;
	}

	if (MainFrame_HaveAllPads(gGT->numPlyrNextGame))
	{
		return;
	}

	if (gGT->boolDemoMode != 0)
	{
		return;
	}

	if (skipMainMenuTopLevel != 0)
	{
		return;
	}

	// position of error
	posY = data.errorPosY[sdata->errorMessagePosIndex];

	// "Controller 1" or "Controller 2"
	lngArrStart = 0;

	window.x = 0xffec;
	window.y = posY - 3;
	window.w = 0x228;
	window.h = 0;

	// if more than 2 players, or if multitap used
	if ((gGT->numPlyrNextGame > 2) || (gGamepads->slotBuffer[0].controllerData == (PAD_ID_MULTITAP << 4)))
	{
		// change to "1A", "1B", "1C", "1D",
		lngArrStart = 2;
	}

	for (i = 0; i < gGT->numPlyrNextGame; i++)
	{
		struct ControllerPacket *ptrControllerPacket = gGamepads->gamepad[i].ptrControllerPacket;

		if (ptrControllerPacket != 0)
		{
			if (ptrControllerPacket->plugged == PLUGGED)
			{
				continue;
			}
		}

		// if controller is unplugged

		DecalFont_DrawLine(sdata->lngStrings[data.lngIndex_gamepadUnplugged[lngArrStart + i]], 0x100, posY + window.h, FONT_SMALL, (JUSTIFY_CENTER | ORANGE));

		// add for each line
		window.h += 8;
	}

	DecalFont_DrawLine(sdata->lngStrings[LNG_PLEASE_INSERT_A_CONTROLLER], 0x100, posY + window.h, FONT_SMALL, (JUSTIFY_CENTER | ORANGE));

	// add for each line
	window.h += 8;

	// add 3 pixels above, 3 pixels bellow
	window.h += 6;

	RECTMENU_DrawInnerRect(&window, 1, gGT->backBuffer->otMem.uiOT);
}

void DrawFinalLap(struct GameTracker *gGT)
{
	int i;
	int textTimer;
	struct PushBuffer *pb;

	int startX;
	int endX;
	int posY;

	SVec2 resultPos;

	// number of players
	for (i = 0; i < 4; i++)
	{
		// time remaining in animation
		textTimer = sdata->finalLapTextTimer[i];

		// skip if not drawing "FINAL LAP"
		if (textTimer == 0)
		{
			continue;
		}

		// turn "time remaining" into "time elapsed",
		// 90 frames total in animation, 1.5 seconds
		textTimer = 90 - textTimer;

		// camera
		pb = &gGT->pushBuffer[i];

		// << 0x10, >> 0x12
		posY = pb->rect.h / 4;

		// fly from right to center
		if (textTimer <= 10)
		{
			startX = pb->rect.w + 100;
			endX = pb->rect.w / 2;

			goto DrawFinalLapString;
		}

		// sit in center
		if (textTimer <= 0x50)
		{
			startX = pb->rect.w / 2;
			endX = startX;

			// for duration
			textTimer -= 10;

			goto DrawFinalLapString;
		}

		// fly from center to left
		startX = pb->rect.w / 2;
		endX = -100;
		textTimer -= 0x50;

	DrawFinalLapString:

		UI_Lerp2D_Linear(resultPos.v, (s16)startX, (s16)posY, (s16)endX, (s16)posY, textTimer, 10);

		// need to specify OT, or else "FINAL LAP" will draw on top of character icons,
		// and by doing this, "FINAL LAP" draws under the character icons instead
		DecalFont_DrawLineOT(sdata->lngStrings[LNG_FINAL_LAP], resultPos.x, resultPos.y, FONT_BIG, (JUSTIFY_CENTER | ORANGE), pb->ptrOT);

		sdata->finalLapTextTimer[i]--;
	}
}

void RainLogic(struct GameTracker *gGT)
{
	int i;
	struct QuadBlock *camQB;
	int numPlyrCurrGame;

	numPlyrCurrGame = gGT->numPlyrCurrGame;

	for (i = 0; i < numPlyrCurrGame; i++)
	{
		PushBuffer_UpdateFrustum(&gGT->pushBuffer[i]);

		camQB = gGT->cameraDC[i].ptrQuadBlock;

		// skip if camera isn't over quadblock
		if (camQB == 0)
		{
			continue;
		}

		// assume numPlayers is never zero,
		// assume weather_intensity is always valid

		gGT->rainBuffer[i].numParticles_max = (camQB->weather_intensity << 2) / numPlyrCurrGame;

		gGT->rainBuffer[i].vanishRate = (camQB->weather_vanishRate << 2) / numPlyrCurrGame;
	}
}

void MenuHighlight()
{
	int fc;
	int trig;

	fc = sdata->frameCounter << 7;
	trig = MATH_Sin(fc);

	trig = (trig << 6) >> 0xc;

	// sine curve of green, plus base color
	sdata->menuRowHighlight_Normal.self = ((trig + 0x40) * 0x100) | 0x80;
	sdata->menuRowHighlight_Green.self = ((trig + 0xA0) * 0x100) | 0x400040;
}

void RenderAllWeather(struct GameTracker *gGT)
{
	int numPlyrCurrGame = gGT->numPlyrCurrGame;

	// only if rain is enabled
	if ((gGT->renderFlags & RENDER_FLAG_RAIN) == 0)
	{
		return;
	}

	// only for single player,
	// probably Naughty Dog's last-minute hack
	if (numPlyrCurrGame > 1)
	{
		return;
	}

	RenderWeather(&gGT->pushBuffer[0], &gGT->backBuffer->primMem, &gGT->rainBuffer[0], numPlyrCurrGame, gGT->gameMode1 & PAUSE_ALL);
}

void RenderAllConfetti(struct GameTracker *gGT)
{
	int i;
	int numWinners = gGT->numWinners;

	// only if confetti is enabled
	if ((gGT->renderFlags & RENDER_FLAG_CONFETTI) == 0)
	{
		return;
	}

	// only if someone needs confetti
	if (numWinners == 0)
	{
		return;
	}

	for (i = 0; i < numWinners; i++)
	{
		DrawConfetti(&gGT->pushBuffer[gGT->winnerIndex[i]], &gGT->backBuffer->primMem, &gGT->confetti, gGT->frameTimer_Confetti, gGT->gameMode1 & PAUSE_ALL);
	}
}

void RenderAllHUD(struct GameTracker *gGT)
{
	int hudFlags;
	int gameMode1;

	hudFlags = gGT->hudFlags;
	gameMode1 = gGT->gameMode1;

#if defined(CTR_NATIVE)
	/* Hangout Customization owns the full UI surface. Keep the underlying HUD
	 * state intact, but skip drawing it while the selector or its flag wipe is
	 * active so returning to Hangout requires no state reconstruction. */
	if (NativeHangout_ShouldHideGameplayHud())
		return;

	/* Never draw racing, lap, ranking or crate HUD on the native main
	 * title screen. A stale custom-track selection previously re-armed
	 * HUD_FLAG_RACE_HUD during MainGameStart_Initialize on return. */
	if (gGT->levelID == MAIN_MENU_LEVEL &&
	    (gameMode1 & MAIN_MENU) != 0)
	{
		if ((hudFlags & HUD_FLAG_RACE_HUD) != 0)
		{
			Platform_Log("[MENU HUD] cleared stale race HUD on title\n");
			gGT->hudFlags &=
				~(HUD_FLAG_RACE_HUD | HUD_FLAG_RENDER_LESS);
		}
		return;
	}
#endif

	// if drawing intro-race title bars
	if ((gGT->numPlyrCurrGame == 1) && ((hudFlags & HUD_FLAG_INTRO_RACE_TITLE_BARS) != 0) && ((gameMode1 & START_OF_RACE) != 0))
	{
		UI_RaceStart_IntroText1P();
	}

	// if not drawing intro-race title bars
	else
	{
		// if no hud
		if ((hudFlags & HUD_FLAG_RACE_HUD) == 0)
		{
			// if standings
			if ((hudFlags & HUD_FLAG_CUP_STANDINGS) != 0)
			{
				UI_CupStandings_InputAndDraw();
			}
		}

		// if hud
		else
		{
			// if not adv hub
			if ((gameMode1 & ADVENTURE_ARENA) == 0)
			{
				// if not drawing end of race
				if (
				    // end of race is not reached
				    ((gameMode1 & END_OF_RACE) == 0) ||

				    // cooldown after end of race not expired
				    (gGT->timerEndOfRaceVS != 0))
				{
					// not crystal challenge
					if ((gameMode1 & CRYSTAL_CHALLENGE) == 0)
					{
						UI_RenderFrame_Racing();
					}

					// if crystal challenge
					else
					{
						UI_RenderFrame_CrystChall();
					}
				}

				// drawing end of race
				else
				{
					if ((u32)(sdata->Loading.stage + 5) > 1)
					{
						if ((gameMode1 & CRYSTAL_CHALLENGE) == 0)
						{
							if ((gameMode1 & TIME_TRIAL) == 0)
							{
								if ((gameMode1 & ARCADE_MODE) == 0)
								{
									if ((gameMode1 & RELIC_RACE) == 0)
									{
										if ((gameMode1 & ADVENTURE_MODE) != 0)
										{
											AA_EndEvent_DrawMenu();
										}
										else if ((gGT->gameMode2 & CUP_ANY_KIND) == 0)
										{
											VB_EndEvent_DrawMenu();
										}
										else
										{
											gGT->hudFlags = (hudFlags & HUD_FLAG_CLEAR_RACE_HUD_MASK) | HUD_FLAG_CUP_STANDINGS;
										}
									}
									else
									{
										RR_EndEvent_DrawMenu();
									}
								}
								else
								{
									AA_EndEvent_DrawMenu();
								}
							}
							else
							{
								TT_EndEvent_DrawMenu();
							}
						}
						else
						{
							CC_EndEvent_DrawMenu();
						}
					}

					return;
				}
			}

			// if adv hub
			else
			{
				// load on last frame of waiting to load 232,
				// leave transition at 1 (see later in func),
				// and load the 232 overlay
				if (gGT->overlayTransition > 1)
				{
					gGT->overlayTransition--;
					if (gGT->overlayTransition == 1)
					{
						LOAD_OvrThreads(2);
					}
				}

				// if 233 is still loaded
				if (!LOAD_IsOpen_AdvHub())
				{
					// if any transition is over
					if (gGT->pushBuffer_UI.fadeFromBlack_currentValue > 0xfff)
					{
						UI_RenderFrame_AdvHub();
					}
				}

				// if 232 overlay is loaded
				else
				{
					// if any transition is over
					if (gGT->pushBuffer_UI.fadeFromBlack_currentValue > 0xfff)
					{
						AH_Map_Main();
#if defined(CTR_NATIVE)
						NativeHangout_Render(gGT);
#endif

#if defined(CTR_NATIVE)
						if (NativeHangout_IsActive())
						{
							/* Drop any stale request that was queued before
							 * Hangout took ownership of the hub. */
							sdata->AkuHint_RequestedHint = -1;
							sdata->AkuHint_boolInterruptWarppad = 0;
							sdata->AkuAkuHintState = 0;
							sdata->boolDraw3D_AdvMask = 0;
						}
						else
#endif
						if (sdata->AkuHint_RequestedHint != -1)
						{
							AH_MaskHint_Start(sdata->AkuHint_RequestedHint, sdata->AkuHint_boolInterruptWarppad);

							// erase submitted request
							sdata->AkuHint_RequestedHint = -1;
							sdata->AkuHint_boolInterruptWarppad = 0;
						}
					}

					// if first frame of transition to 232
					if (gGT->overlayTransition != 0)
					{
						gGT->overlayTransition = 0;

						INSTANCE_LevDelayedLInBs(gGT->level1->ptrInstDefs, gGT->level1->numInstances);

						// allow instances again
						gGT->gameMode2 &= ~(NO_LEV_INSTANCE);

						// fade transition
						gGT->pushBuffer_UI.fadeFromBlack_desiredResult = 0x1000;
						gGT->pushBuffer_UI.fade_step = 0x2aa;
					}
				}
			}
		}
	}
}

void RenderAllBeakerRain(struct GameTracker *gGT)
{
	int numPlyrCurrGame = gGT->numPlyrCurrGame;

	// only if beaker rain is enabled
	if ((gGT->renderFlags & RENDER_FLAG_BEAKER_RAIN) == 0)
	{
		return;
	}

	// only for 1P/2P
	if (numPlyrCurrGame > 2)
	{
		return;
	}

	RedBeaker_RenderRain(&gGT->pushBuffer[0], &gGT->backBuffer->primMem, &gGT->JitPools.rain, numPlyrCurrGame, gGT->gameMode1 & PAUSE_ALL);
}

void RenderAllBoxSceneSplitLines(struct GameTracker *gGT)
{
	// Check 233 overlay, cause levelID is set and MainFrame_RenderFrame runs before 233 loads.
	if (LOAD_IsOpen_Podiums())
	{
		if (gGT->levelID == NAUGHTY_DOG_CRATE)
		{
			CS_BoxScene_InstanceSplitLines();
		}
	}
}

void RenderBucket_QueueAllInstances(struct GameTracker *gGT)
{
	int lod;
	int *RBI;
	int numPlyrCurrGame = gGT->numPlyrCurrGame;

	if ((gGT->renderFlags & RENDER_FLAG_RENDER_BUCKET) == 0)
	{
		return;
	}

	lod = numPlyrCurrGame - 1;
	if ((gGT->gameMode1 & RELIC_RACE) != 0)
	{
		lod |= 4;
	}

	RBI = RenderBucket_QueueLevInstances(&gGT->cameraDC[0], &gGT->backBuffer->otMem, gGT->ptrRenderBucketInstance, (u8)sdata->LOD[lod], numPlyrCurrGame,
	                                     gGT->gameMode1 & PAUSE_ALL);

	RBI = RenderBucket_QueueNonLevInstances(gGT->JitPools.instance.taken.first, &gGT->backBuffer->otMem, (void *)RBI, (u8)sdata->LOD[lod], numPlyrCurrGame,
	                                        gGT->gameMode1 & PAUSE_ALL);

	// Aug prototype
#if 0
		// ptrEnd of otmem is less than ptrCurr otmem
    if (*(uint32_t *)(*(int *)(PTR_DAT_8008d2ac + 0x10) + 0x98) <
        *(uint32_t *)(*(int *)(PTR_DAT_8008d2ac + 0x10) + 0x9c)) {
      printf("OTMEM OVERFLOW!\n");
    }
#endif

	// null terminator at end of list
	*RBI = 0;
}

void RenderAllNormalParticles(struct GameTracker *gGT)
{
	int i;

	if ((gGT->renderFlags & RENDER_FLAG_PARTICLES) == 0)
	{
		return;
	}

	for (i = 0; i < gGT->numPlyrCurrGame; i++)
	{
		Particle_RenderList(&gGT->pushBuffer[i], gGT->particleList_ordinary);
	}
}

void RenderDispEnv_World(struct GameTracker *gGT)
{
	int i;
	struct PushBuffer *pb;
	for (i = 0; i < gGT->numPlyrCurrGame; i++)
	{
		pb = &gGT->pushBuffer[i];
		PushBuffer_SetDrawEnv_Normal(&pb->ptrOT[0x3ff], pb, gGT->backBuffer, 0, 0);
	}
}

// I need a better name
void RenderAllFlag0x40(struct GameTracker *gGT)
{
	if ((gGT->renderFlags & RENDER_FLAG_EFFECT_BUCKETS) == 0)
	{
		return;
	}

	if (LOAD_IsOpen_RacingOrBattle())
	{
		RB_Player_ToggleInvisible();
		RB_Player_ToggleFlicker();
		RB_Burst_ProcessBucket(gGT->threadBuckets[BURST].thread);
		RB_Blowup_ProcessBucket(gGT->threadBuckets[BLOWUP].thread);

		RB_Spider_DrawWebs(gGT->threadBuckets[SPIDER].thread, &gGT->pushBuffer[0]);
		RB_Follower_ProcessBucket(gGT->threadBuckets[FOLLOWER].thread);
		RB_StartText_ProcessBucket(gGT->threadBuckets[STARTTEXT].thread);
	}

	if (LOAD_IsOpen_AdvHub())
	{
		if ((gGT->gameMode1 & ADVENTURE_ARENA) != 0)
		{
			AH_WarpPad_AllWarppadNum();
		}
	}

	VehTurbo_ProcessBucket(gGT->threadBuckets[TURBO].thread);

	int i;
	struct PushBuffer *pb;
	for (i = 0; i < gGT->numPlyrCurrGame; i++)
	{
		pb = &gGT->pushBuffer[i];
		VehGroundSkids_Main(gGT->threadBuckets[PLAYER].thread, pb);
		VehGroundSkids_Main(gGT->threadBuckets[ROBOT].thread, pb);
	}
}

void RenderAllTitleDPP(struct GameTracker *gGT)
{
	if ((gGT->gameMode1 & MAIN_MENU) == 0)
	{
		return;
	}
	if (!LOAD_IsOpen_MainMenu())
	{
		return;
	}
	MM_Title_SetTrophyDPP();
}

void RenderBucket_ExecuteAllInstances(struct GameTracker *gGT)
{
	if ((gGT->renderFlags & RENDER_FLAG_RENDER_BUCKET) == 0)
	{
		return;
	}

	RenderBucket_Execute(gGT->ptrRenderBucketInstance, &gGT->backBuffer->primMem);
}

void RenderAllTires(struct GameTracker *gGT)
{
	int numPlyrCurrGame;
	struct PrimMem *gGT_primMem;

	if ((gGT->renderFlags & RENDER_FLAG_TIRES) == 0)
	{
		return;
	}

	gGT_primMem = &gGT->backBuffer->primMem;
	numPlyrCurrGame = gGT->numPlyrCurrGame;

	if (gGT->threadBuckets[PLAYER].thread != 0)
	{
		DrawTires_Solid(gGT->threadBuckets[PLAYER].thread, gGT_primMem, numPlyrCurrGame);
		DrawTires_Reflection(gGT->threadBuckets[PLAYER].thread, gGT_primMem, numPlyrCurrGame);
	}

	if (gGT->numBotsNextGame != 0)
	{
		DrawTires_Solid(gGT->threadBuckets[ROBOT].thread, gGT_primMem, numPlyrCurrGame);
		DrawTires_Reflection(gGT->threadBuckets[ROBOT].thread, gGT_primMem, numPlyrCurrGame);
	}

	if (gGT->threadBuckets[GHOST].thread != 0)
	{
		DrawTires_Solid(gGT->threadBuckets[GHOST].thread, gGT_primMem, numPlyrCurrGame);
		DrawTires_Reflection(gGT->threadBuckets[GHOST].thread, gGT_primMem, numPlyrCurrGame);
	}
}

void RenderAllShadows(struct GameTracker *gGT)
{
	if ((gGT->renderFlags & RENDER_FLAG_SHADOWS) == 0)
	{
		return;
	}
	VehGroundShadow_Main();
}

void RenderAllHeatParticles(struct GameTracker *gGT)
{
	if ((gGT->renderFlags & RENDER_FLAG_HEAT_EFFECT) == 0)
	{
		return;
	}

	Torch_Main(gGT->particleList_heatWarp, &gGT->pushBuffer[0], &gGT->backBuffer->primMem, gGT->numPlyrCurrGame, gGT->swapchainIndex * 0x128);
}

static s32 RenderAllLevelGeometry_ScaleDistanceShift8(s32 distToScreen, s32 scale)
{
	s32 product = CTR_MipsMulLo(distToScreen, scale);

	if (product < 0)
	{
		product = CTR_MipsAddLo(product, 0xff);
	}

	return CTR_MipsSra(product, 8);
}

void RenderAllLevelGeometry(struct GameTracker *gGT, struct Level *level1, struct mesh_info *ptr_mesh_info)
{
	int i;
	s32 distToScreen;
	int numPlyrCurrGame;
	struct MainRenderLevelGeometryScratch *scratch;
	struct PushBuffer *pushBuffer;

	if (level1 == 0)
	{
		return;
	}

	if (ptr_mesh_info == 0)
	{
		return;
	}

	numPlyrCurrGame = gGT->numPlyrCurrGame;

	if (numPlyrCurrGame == 1)
	{
		CTR_ClearRenderLists_1P2P(gGT, 1);

		// === Temporary 60FPS macros ===
		// Emulate 30fps on 60fps for SCVert and OVert

		// if no SCVert
		if ((level1->configFlags & 4) == 0)
		{
			// assume OVert (no primitives generated here)
			AnimateWater1P(gGT->timer, level1->numWaterVertices, level1->ptr_water, level1->ptr_tex_waterEnvMap, gGT->visMem1->visOVertList[0]);
		}

		// if SCVert
		else
		{
			// draw SCVert (no primitives generated here
			AnimateQuad(gGT->timer << 7, level1->numSCVert, level1->ptrSCVert, gGT->visMem1->visSCVertList[0]);
		}

		// camera of player 1
		pushBuffer = &gGT->pushBuffer[0];
		scratch = CTR_SCRATCHPAD_PTR(struct MainRenderLevelGeometryScratch, 0);

		if (
		    // adv character selection screen
		    (gGT->levelID == ADVENTURE_GARAGE) ||

		    // cutscene that's not Crash Bandicoot intro
		    // where he's sleeping and snoring on a hill
		    (((gGT->gameMode1 & GAME_CUTSCENE) != 0) && (gGT->levelID != INTRO_CRASH)))
		{
			// relationship between near-clip and far-clip,
			// for each RenderList LOD set in the level
			scratch->depthScale = 0x1e00;
			scratch->bspLodDistanceThreshold = 0x640;
			scratch->textureLodDepthThreshold0 = 0x640;
			scratch->textureLodDepthThreshold1 = 0x500;
			scratch->topLevelNearDepthThreshold = 0x280;
			scratch->recursiveNearDepthThreshold = 0x140;
			scratch->fullDynamicFadeDepthStart = scratch->bspLodDistanceThreshold + MAIN_RENDER_LEVEL_GEOMETRY_FULL_DYNAMIC_FADE_OFFSET;
		}

		// every non-cutscene,
		// except for Crash Bandicoot intro
		else
		{
			// 0x1c2 in 1P mode
			distToScreen = pushBuffer->distanceToScreen_PREV;

			scratch->depthScale = RenderAllLevelGeometry_ScaleDistanceShift8(distToScreen, 0x2080);
			scratch->bspLodDistanceThreshold = CTR_MipsMulLo(distToScreen, 0x1a);
			scratch->textureLodDepthThreshold0 = CTR_MipsMulLo(distToScreen, 0x18);
			scratch->textureLodDepthThreshold1 = CTR_MipsMulLo(distToScreen, 0xc);
			scratch->topLevelNearDepthThreshold = CTR_MipsMulLo(distToScreen, 7);
			scratch->recursiveNearDepthThreshold = RenderAllLevelGeometry_ScaleDistanceShift8(distToScreen, 0x380);
			scratch->fullDynamicFadeDepthStart = CTR_MipsAddLo(scratch->bspLodDistanceThreshold, MAIN_RENDER_LEVEL_GEOMETRY_FULL_DYNAMIC_FADE_OFFSET);

#if defined(CTR_NATIVE)
			/* Native performance baseline: keep retail LOD distances. The previous
			   2x distance profile roughly doubled how long high-detail level buckets
			   stayed active, which feeds substantially more quads into DrawLevelOvr1P
			   and then through the PS1 command parser. Perspective-correct/subpixel
			   rendering already removes the main visual reason for that amplification. */
			if ((gGT->gameMode1 & (MAIN_MENU | GAME_CUTSCENE)) == 0)
			{
				scratch->fullDynamicFadeDepthStart = CTR_MipsAddLo(
					scratch->bspLodDistanceThreshold,
					MAIN_RENDER_LEVEL_GEOMETRY_FULL_DYNAMIC_FADE_OFFSET);
			}
#endif
		}

#if defined(CTR_NATIVE)
		if (!NativeObj_CustomTrack_IsActive())
#endif
		{
			MAINFRAME_PERF_BEGIN(NATIVE_PERF_BUCKET_LEVEL_RENDERLISTS);
			RenderLists_PreInit();
			gGT->bspLeafsDrawn = 0;

			gGT->bspLeafsDrawn += RenderLists_Init1P2P(ptr_mesh_info->bspRoot, gGT->visMem1->visLeafList[0], pushBuffer, (u32)&gGT->LevRenderLists[0],
			                                           gGT->visMem1->bspList[0], numPlyrCurrGame);
			MAINFRAME_PERF_END(NATIVE_PERF_BUCKET_LEVEL_RENDERLISTS);

			// 226-229
			MAINFRAME_PERF_BEGIN(NATIVE_PERF_BUCKET_LEVEL_DRAW_OVR);
			NPR_WORLD_BEGIN(gGT); /* pista (el cielo queda afuera) */
			DrawLevelOvr1P(&gGT->LevRenderLists[0], pushBuffer, (struct BSP *)ptr_mesh_info, &gGT->backBuffer->primMem, gGT->visMem1->visFaceList[0],
			               level1->ptr_tex_waterEnvMap); // waterEnvMap?
			NPR_WORLD_END(gGT);
			MAINFRAME_PERF_END(NATIVE_PERF_BUCKET_LEVEL_DRAW_OVR);
		}
#if defined(CTR_NATIVE)
		else
		{
			gGT->bspLeafsDrawn = 0;
		}
#endif

		MAINFRAME_PERF_BEGIN(NATIVE_PERF_BUCKET_LEVEL_SKY);
		DrawSky_Full(level1->ptr_skybox, pushBuffer, &gGT->backBuffer->primMem);
		MAINFRAME_PERF_END(NATIVE_PERF_BUCKET_LEVEL_SKY);

		// skybox gradient
		if ((level1->configFlags & 1) != 0)
		{
			goto SkyboxGlow;
		}

		return;
	}

	if (numPlyrCurrGame == 2)
	{
		CTR_ClearRenderLists_1P2P(gGT, 2);

		// if no SCVert
		if ((level1->configFlags & 4) == 0)
		{
			// assume OVert (no primitives generated here)
			AnimateWater2P(gGT->timer, level1->numWaterVertices, level1->ptr_water, level1->ptr_tex_waterEnvMap, gGT->visMem1->visOVertList[0],
			               gGT->visMem1->visOVertList[1]);
		}

		RenderLists_PreInit();
		gGT->bspLeafsDrawn = 0;

		for (i = 0; i < numPlyrCurrGame; i++)
		{
			gGT->bspLeafsDrawn += RenderLists_Init1P2P(ptr_mesh_info->bspRoot, gGT->visMem1->visLeafList[i], &gGT->pushBuffer[i], (u32)&gGT->LevRenderLists[i],
			                                           gGT->visMem1->bspList[i], numPlyrCurrGame);
		}

		// 226-229
		NPR_WORLD_BEGIN(gGT);
		DrawLevelOvr2P(&gGT->LevRenderLists[0], &gGT->pushBuffer[0], (struct BSP *)ptr_mesh_info, &gGT->backBuffer->primMem, gGT->visMem1->visFaceList[0],
		               gGT->visMem1->visFaceList[1],
		               level1->ptr_tex_waterEnvMap); // waterEnvMap?
		NPR_WORLD_END(gGT);

		goto SkyboxGlow;
	}

	// 3P or 4P
	CTR_ClearRenderLists_3P4P(gGT, numPlyrCurrGame);

	// if no SCVert
	if ((level1->configFlags & 4) == 0)
	{
		if (numPlyrCurrGame == 3)
		{
			// assume OVert (no primitives generated here)
			AnimateWater3P(gGT->timer, level1->numWaterVertices, level1->ptr_water, level1->ptr_tex_waterEnvMap, gGT->visMem1->visOVertList[0],
			               gGT->visMem1->visOVertList[1], gGT->visMem1->visOVertList[2]);
		}

		else // 4P mode
		{
			// assume OVert (no primitives generated here)
			AnimateWater4P(gGT->timer, level1->numWaterVertices, level1->ptr_water, level1->ptr_tex_waterEnvMap, gGT->visMem1->visOVertList[0],
			               gGT->visMem1->visOVertList[1], gGT->visMem1->visOVertList[2], gGT->visMem1->visOVertList[3]);
		}
	}

	RenderLists_PreInit();
	gGT->bspLeafsDrawn = 0;

	for (i = 0; i < numPlyrCurrGame; i++)
	{
		gGT->bspLeafsDrawn += RenderLists_Init3P4P(ptr_mesh_info->bspRoot, gGT->visMem1->visLeafList[i], &gGT->pushBuffer[i], (u32)&gGT->LevRenderLists[i],
		                                           gGT->visMem1->bspList[i]);
	}

	NPR_WORLD_BEGIN(gGT);
	if (numPlyrCurrGame == 3)
	{
		// 226-229
		DrawLevelOvr3P(&gGT->LevRenderLists[0], &gGT->pushBuffer[0], (struct BSP *)ptr_mesh_info, &gGT->backBuffer->primMem, gGT->visMem1->visFaceList[0],
		               gGT->visMem1->visFaceList[1], gGT->visMem1->visFaceList[2],
		               level1->ptr_tex_waterEnvMap); // waterEnvMap?
	}

	else // 4P mode
	{
		// 226-229
		DrawLevelOvr4P(&gGT->LevRenderLists[0], &gGT->pushBuffer[0], (struct BSP *)ptr_mesh_info, &gGT->backBuffer->primMem, gGT->visMem1->visFaceList[0],
		               gGT->visMem1->visFaceList[1], gGT->visMem1->visFaceList[2], gGT->visMem1->visFaceList[3],
		               level1->ptr_tex_waterEnvMap); // waterEnvMap?
	}
	NPR_WORLD_END(gGT);

SkyboxGlow:

	// skybox gradient
	for (i = 0; i < numPlyrCurrGame; i++)
	{
		pushBuffer = &gGT->pushBuffer[i];
		CAM_SkyboxGlow(&level1->glowGradient[0], pushBuffer, &gGT->backBuffer->primMem, &pushBuffer->ptrOT[0x3ff]);
	}

	return;
}

void WindowBoxLines(struct GameTracker *gGT)
{
	int i;

	// only battle and 3P4P mode allowed
	if ((gGT->gameMode1 & BATTLE_MODE) == 0)
	{
		return;
	}
	if (gGT->numPlyrCurrGame < 3)
	{
		return;
	}

	for (i = 0; i < gGT->numPlyrCurrGame; i++)
	{
		Color color;
		color.self = *data.ptrColor[gGT->drivers[i]->BattleHUD.teamID + PLAYER_BLUE];
		RECTMENU_DrawOuterRect_LowLevel(

		    // dimensions, thickness
		    &gGT->pushBuffer[i].rect, 4, 2,

		    // color data
		    color,

		    0,

		    // pushBuffer_UI = 0x1388
		    &gGT->pushBuffer_UI.ptrOT[3]);
	}
}

void WindowDivsionLines(struct GameTracker *gGT)
{
	POLY_F4 *p;
	int numPlyrCurrGame;

	numPlyrCurrGame = gGT->numPlyrCurrGame;

	// horizontal bar: retail 2P 4:3, 3P/4P both aspects.
	// Widescreen two-player games divide VERTICALLY instead.
	if (numPlyrCurrGame > 1
#if defined(CTR_NATIVE)
		&& !(numPlyrCurrGame==2 && Platform_GetWideMode())
#endif
	)
	{
		p = gGT->backBuffer->primMem.cursor;

		// set R, G, B, CODE, all to zero,
		// this makes black color, and invalid CODE
		CtrGpu_WriteColorCode(&p->r0, 0);

		// this sets CODE to the proper value
		setPolyF4(p);

		// Make four (x,y) coordinates
		p->y0 = 0x6a;
		p->y1 = 0x6a;
		p->x0 = 0;
		p->x1 = 0x200;

		p->x2 = 0;
		p->y2 = 0x6e;
		p->x3 = 0x200;
		p->y3 = 0x6e;

		// Draw a bar from left to right,
		// dividing the screen in half on top and bottom
		AddPrim(&gGT->pushBuffer_UI.ptrOT[3], p);

		gGT->backBuffer->primMem.cursor = (void *)(p + 1);
	}

	// vertical bar: standard 3P/4P plus widescreen 2P.
	if (numPlyrCurrGame > 2
#if defined(CTR_NATIVE)
		|| (numPlyrCurrGame==2 && Platform_GetWideMode())
#endif
	)
	{
#if 0
		gGT->drivers[0]->numWumpas = DRIVER_WUMPA_JUICED_COUNT;
		gGT->drivers[0]->heldItemID = HELD_ITEM_TNT;
		gGT->drivers[1]->numWumpas = DRIVER_WUMPA_JUICED_COUNT;
		gGT->drivers[1]->heldItemID = HELD_ITEM_TNT;
#endif

		p = gGT->backBuffer->primMem.cursor;

		// set R, G, B, CODE, all to zero,
		// this makes black color, and invalid CODE
		CtrGpu_WriteColorCode(&p->r0, 0);

		// this sets CODE to the proper value
		setPolyF4(p);

		// Make four (x,y) coordinates
		p->x0 = 0xfd;
		p->x2 = 0xfd;
		p->y0 = 0;
		p->x1 = 0x103;

		p->y1 = 0;
		p->y2 = 0xd8;
		p->x3 = 0x103;
		p->y3 = 0xd8;

		// Draw a bar from left to right,
		// dividing the screen in half on top and bottom
		AddPrim(&gGT->pushBuffer_UI.ptrOT[3], p);

		// backBuffer->primMem.cursor
		gGT->backBuffer->primMem.cursor = (void *)(p + 1);
	}

	// if numPlyrCurrGame is 3
	if (numPlyrCurrGame == '\x03')
	{
		// This is useless, cause it gets cleared
		// to black anyway, even without this block,
		// at least it does it Crash Cove, does it always?

		p = gGT->backBuffer->primMem.cursor;

		// set R, G, B, CODE, all to zero,
		// this makes black color, and invalid CODE
		CtrGpu_WriteColorCode(&p->r0, 0);

		// this sets CODE to the proper value
		setPolyF4(p);

		// xy0
		p->x0 = 0x100;
		p->x2 = 0x100;
		p->y0 = 0x6c;
		p->y1 = 0x6c;
		p->x1 = 0x200;
		p->y2 = 0xd8;
		p->x3 = 0x200;
		p->y3 = 0xd8;

		// Draw a bar from left to right,
		// dividing the screen in half on top and bottom
		AddPrim(&gGT->pushBuffer_UI.ptrOT[3], p);

		// backBuffer->primMem.cursor
		gGT->backBuffer->primMem.cursor = (void *)(p + 1);
	}
}

void RenderDispEnv_UI(struct GameTracker *gGT)
{
	struct PushBuffer *pb = &gGT->pushBuffer_UI;

	PushBuffer_SetDrawEnv_Normal(&pb->ptrOT[4], pb, gGT->backBuffer, 0, 0);
}

CTR_GCC_OPTIMIZE_O0 int ReadyToFlip(struct GameTracker *gGT)
{
	return
	    // two VSYNCs passed, 30fps lock
	    (sdata->vsyncTillFlip < 1) &&

	    // if DrawOTag finished
	    (gGT->bool_DrawOTag_InProgress == 0);
}

CTR_GCC_OPTIMIZE_O0 int ReadyToBreak(struct GameTracker *gGT)
{
	return

	    // if more than 6 VSYNCs passed since
	    // the last successful draw, FPS < 10fps
	    gGT->vSync_between_drawSync > 6;
}

void RenderVSYNC(struct GameTracker *gGT)
{
	gGT->clockDurationStall = Timer_GetTime_Total();

#ifdef CTR_NATIVE
	if (Platform_GetHighRefreshMode())
	{
		static int s_loggedDisplayRateBranch = 0;
		if (!s_loggedDisplayRateBranch)
		{
			s_loggedDisplayRateBranch = 1;
			Platform_Log("[CTR Native] V70: DISPLAY-RATE RenderVSYNC branch entered\n");
		}

		// Real high-refresh mode: wait only for the previous native draw to
		// finish, then pace the actual game/render loop to the active display
		// refresh rate. Do not wait for two 60 Hz VBlanks as retail does.
		while (gGT->bool_DrawOTag_InProgress != 0)
		{
			DrawSync(0);
			Platform_PollHostEvents();
		}
		Platform_WaitForHighRefreshFrame();
		return;
	}
#endif

	// render checkered flag
	if ((gGT->renderFlags & RENDER_FLAG_CHECKERED_FLAG) != 0)
	{
		// Wait until "next" vsync,
		// Main Menu at 45fps will cap to 30fps
		// Levels+RaceFlag at 25fps will cap to 20fps
		VSync(0);
	}


	while (1)
	{
#ifdef CTR_NATIVE
		// NOTE(aalhendi): Native host sync needs DrawSync polling here; retail
		// falls through to the BreakDraw guard below instead.
		// must be called in the loop,
		// or else it wont properly sync
		DrawSync(0);
#endif

		if (ReadyToFlip(gGT))
		{
			// quit, end of stall
			return;
		}

#ifdef CTR_NATIVE
		// NOTE(aalhendi): Retail waits on GPU/vblank hardware here. Native
		// owns that wait in VSync(), which also emits the VBlank callback.
		VSync(0);
#endif

#ifndef CTR_NATIVE
		if (ReadyToBreak(gGT))
		{
			// just quit and try the next frame
			BreakDraw();
			return;
		}
#endif
	}
}

#ifndef CTR_NATIVE
void RenderFMV()
{
	if (sdata->boolPlayVideoSTR == 1)
	{
		MM_Video_CheckIfFinished(1);

		MoveImage(&sdata->videoSTR_src_vramRect, sdata->videoSTR_dst_vramX, sdata->videoSTR_dst_vramY);

		DrawSync(0);
	}
}
#endif

void RenderSubmit(struct GameTracker *gGT)
{
	// 1 VSYNC = 60fps
	// 2 VSYNCs = 30fps

#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
	NativePerf_BeginScope(NATIVE_PERF_BUCKET_RENDER_SUBMIT);
#endif

	gGT->clockDurationStall = Timer_GetTime_Elapsed(gGT->clockDurationStall, 0);

#if defined(CTR_NATIVE)

	sdata->vsyncTillFlip = Platform_GetHighRefreshMode() ? 0 : 2;

	// Native still renders immediately through PsyCross, so keep the host GPU's
	// active draw/display envs in step with the retail DB selected this frame.
	PutDrawEnv(&gGT->backBuffer->drawEnv);
	gGT->frontBuffer = &gGT->db[1 - gGT->swapchainIndex];
	PutDispEnv(&gGT->frontBuffer->dispEnv);

#else

	// do I need the "if"? will it ever be nullptr?
	if (gGT->frontBuffer != 0)
	{
		sdata->vsyncTillFlip = 2;
		gGT->unk1cc4[5] = gGT->unk1cc4[0];

		if ((sdata->boolDebugDispEnv & 1) != 0)
			PutDispEnv(&sdata->blank_debug_DispEnv);
		else
			PutDispEnv(&gGT->frontBuffer->dispEnv);
		PutDrawEnv(&gGT->frontBuffer->drawEnv);
		gGT->frontBuffer = 0;
	}

	// swap=0, get db[1]
	// swap=1, get db[0]
	gGT->frontBuffer = &gGT->db[1 - gGT->swapchainIndex];
#endif

	gGT->bool_DrawOTag_InProgress = 1;

	void *ot = &gGT->pushBuffer[0].ptrOT[0x3ff];

	DrawOTag(ot);

	gGT->frameTimer_notPaused = gGT->frameTimer_VsyncCallback;

#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
	NativePerf_EndScope(NATIVE_PERF_BUCKET_RENDER_SUBMIT);
#endif
}
