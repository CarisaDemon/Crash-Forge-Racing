#include <common.h>
#if defined(CTR_NATIVE)
#include <NativeRacerVisual.h>
#include <NativeHangout.h>

/* 2P widescreen is genuinely PORTRAIT (each image 253x216), NOT a
 * 4-player quadrant stretched to full height. Keep pristine 2P tables so
 * switching back to 4:3 restores every retail pixel and every 3D slot. */
static struct UiElement2D s_nativeRetailTwoPlayerHud[2][UI_HUD_SLOT_COUNT];
static int s_nativeRetailTwoPlayerHudSaved;
static int s_nativeTwoPlayerAppliedAspect = -1;

/* Positions are in the game's 512x216 coordinate system. Both players
 * receive identical relative positions inside their independent panes.
 * This is separate from the four-player HUD, which has half the height. */
static void MainInit_NativeSetTwoPlayerHudLayout(int numPlyr)
{
	struct UiElement2D *dst[2]={data.hud_2P_P1,data.hud_2P_P2};
	if(!s_nativeRetailTwoPlayerHudSaved)
	{
		for(int p=0;p<2;p++)
			memcpy(s_nativeRetailTwoPlayerHud[p],dst[p],
			       sizeof(s_nativeRetailTwoPlayerHud[p]));
		s_nativeRetailTwoPlayerHudSaved=1;
	}
	for(int p=0;p<2;p++)
	{
		struct UiElement2D *h=dst[p];
		memcpy(h,s_nativeRetailTwoPlayerHud[p],sizeof(s_nativeRetailTwoPlayerHud[p]));
		if(numPlyr!=2 || !Platform_GetWideMode())
			continue;
		const int x=p?259:0;
		/* Top bar: item and fruit; race lap below top-right. */
		h[UI_HUD_SLOT_WEAPON].x=x+18;
		h[UI_HUD_SLOT_WEAPON].y=9;
		h[UI_HUD_SLOT_WEAPON].scale=3072;
		h[UI_HUD_SLOT_WUMPA_COUNT].x=x+124;
		h[UI_HUD_SLOT_WUMPA_COUNT].y=13;
		h[UI_HUD_SLOT_FRUIT_MODEL].x=x+162;
		h[UI_HUD_SLOT_FRUIT_MODEL].y=14;
		h[UI_HUD_SLOT_LAP_COUNT].x=x+237;
		h[UI_HUD_SLOT_LAP_COUNT].y=37;
		h[UI_HUD_SLOT_BATTLE_SCORE].x=x+174;
		h[UI_HUD_SLOT_BATTLE_SCORE].y=38;
		h[UI_HUD_SLOT_RACING_WEAPON_BG].x=x+20;
		h[UI_HUD_SLOT_RACING_WEAPON_BG].y=5;
		h[UI_HUD_SLOT_BATTLE_WEAPON_BG].x=x+20;
		h[UI_HUD_SLOT_BATTLE_WEAPON_BG].y=5;

		/* Bottom: rank at outer edge; drift/meter and speed on same
		 * player's pane, never on the shared central separator. */
		h[UI_HUD_SLOT_BIG1].x=x+18;
		h[UI_HUD_SLOT_BIG1].y=174;
		h[UI_HUD_SLOT_BIG1].z=256;
		h[UI_HUD_SLOT_BIG1].scale=3072;
		h[UI_HUD_SLOT_RANK].x=x+52;
		h[UI_HUD_SLOT_RANK].y=182;
		h[UI_HUD_SLOT_JUMP_METER].x=x+208;
		h[UI_HUD_SLOT_JUMP_METER].y=174;
		h[UI_HUD_SLOT_SLIDE_METER].x=x+153;
		h[UI_HUD_SLOT_SLIDE_METER].y=188;
		h[UI_HUD_SLOT_SPEEDOMETER].x=x+198;
		h[UI_HUD_SLOT_SPEEDOMETER].y=185;
		h[UI_HUD_SLOT_TIMEBOX].x=x+211;
		h[UI_HUD_SLOT_TIMEBOX].y=49;
	}
}

/* Executed at the start of a frame so changes in Options > Graphics are
 * applied immediately. PushBuffer_Init rebuilds rectangles, projection
 * and aspect for both cameras; the following camera tick keeps the normal
 * smooth camera follow. No loading stage or track restart is required. */
void MainInit_NativeSyncTwoPlayerLayout(struct GameTracker *gGT)
{
	if(gGT==NULL || gGT->numPlyrCurrGame!=2 ||
	   (gGT->gameMode1 & MAIN_MENU)!=0 ||
	   gGT->level1==NULL)
		return;
	/* Live reflow only after MainInit_FinalizeInit built THIS 2P level (it
	 * stores the applied aspect; -1 for menu and other player counts) and
	 * while no load runs. On menu->race numPlyrCurrGame is already 2 while
	 * drivers[]/instBigNum still belong to the freed previous scene:
	 * 0xC0000005 at RVA 0x85371, 2026-10-19. */
	if(s_nativeTwoPlayerAppliedAspect<0 || sdata->Loading.stage!=LOAD_IDLE)
		return;
	const int wide=Platform_GetWideMode()!=0;
	if(s_nativeTwoPlayerAppliedAspect==wide)
		return;

	for(int p=0;p<2;p++)
		PushBuffer_Init(&gGT->pushBuffer[p],p,2);
	MainInit_NativeSetTwoPlayerHudLayout(2);
	s_nativeTwoPlayerAppliedAspect=wide;

	/* Big rank digits are 3D UI instances initialized only at load;
	 * update their transforms on layout changes, too. */
	for(int p=0;p<2;p++)
	{
		struct Driver *d=gGT->drivers[p];
		const struct UiElement2D *ui=&data.hud_2P_P1[
			p*UI_HUD_SLOT_COUNT+UI_HUD_SLOT_BIG1];
		if(d!=NULL && d->instBigNum!=NULL)
		{
			d->instBigNum->matrix.t[0]=UI_ConvertX_2(ui->x,ui->z);
			d->instBigNum->matrix.t[1]=UI_ConvertY_2(ui->y,ui->z);
			d->instBigNum->matrix.t[2]=ui->z;
			d->instBigNum->scale.x=ui->scale;
			d->instBigNum->scale.y=ui->scale;
			d->instBigNum->scale.z=ui->scale;
		}
	}
	Platform_Log("[SPLIT 2P] live aspect=%s layout=%s HUD=reflow cameras=refreshed\\n",
	             wide?"16:9":"4:3",wide?"LEFT/RIGHT":"TOP/BOTTOM");
}
#endif

#ifdef CTR_NATIVE
static void MainInit_InitVisMemBspListNodes(struct VisMem *visMem, struct mesh_info *mesh)
{
	if (mesh == NULL || mesh->bspRoot == NULL)
	{
		return;
	}

	for (int playerIndex = 0; playerIndex < 4; playerIndex++)
	{
		struct VisMemBspListNode *bspList = visMem->bspList[playerIndex];

		if (bspList == NULL)
		{
			continue;
		}

		for (int bspIndex = 0; bspIndex < mesh->numBspNodes; bspIndex++)
		{
			// NOTE(aalhendi): Native 226 reads the retained BSP pointer; RenderLists only rewrites the link word.
			bspList[bspIndex].next = NULL;
			bspList[bspIndex].bsp = &mesh->bspRoot[bspIndex];
		}
	}
}

// Custom LEVs only ship player 1's VisMem lists, but the 2P-4P paths of MainFrame and RenderFrame write and read the
// lists of every player and crashed on NULL. Missing lists get heap buffers of the size MainFrame expects. They live
// for the whole process, because a race can restart without reloading the LEV (mempack memory would be popped under
// them), and a slot that still holds one of them is reused.
static void *s_nativeVisMemFallback[4][5];
static int s_nativeVisMemFallbackBytes[4][5];

static void *MainInit_NativeVisMemFallback(void *current, int playerIndex, int listIndex, int bytes, int *created)
{
	void *buffer = s_nativeVisMemFallback[playerIndex][listIndex];

	if (current != NULL && current != buffer)
	{
		return current;
	}

	if (bytes < 4)
	{
		bytes = 4;
	}

	if (bytes > s_nativeVisMemFallbackBytes[playerIndex][listIndex])
	{
		void *grown = realloc(buffer, (size_t)bytes);

		if (grown == NULL)
		{
			return current;
		}

		s_nativeVisMemFallback[playerIndex][listIndex] = grown;
		s_nativeVisMemFallbackBytes[playerIndex][listIndex] = bytes;
		buffer = grown;
	}

	memset(buffer, 0, (size_t)bytes);
	*created += (current == NULL);
	return buffer;
}

// The level renderers append the quadblocks that need a finer pass to a per-player "rendered" list, with no bound
// check. Retail gives each player 64 entries of sdata_static.quadBlocksRendered[0x100] in 2P-4P (256 in 1P), and the
// gamepad system and the GameTracker follow that array: custom tracks with many near quads overran it, which dropped
// quads from the previous player's view (black holes) and wrote over the gamepads (crashes). A pass appends each
// quadblock at most once, so native lists hold one entry per quadblock plus the NULL terminator. Lists replaced by
// bigger ones are not freed: the render lists of the frame in flight may still point at them.
static struct QuadBlock * P32 *s_nativeRenderedLists[4];
static int s_nativeRenderedListEntries;

static void MainInit_NativeRenderedLists(struct GameTracker *gGT)
{
	struct mesh_info *mesh = gGT->level1->ptr_mesh_info;
	int entries = (mesh != NULL) ? mesh->numQuadBlock + 1 : 0;

	if (entries < 0x106)
	{
		entries = 0x106;
	}

	if (entries > s_nativeRenderedListEntries)
	{
		struct QuadBlock * P32 *lists[4];

		for (int i = 0; i < 4; i++)
		{
			lists[i] = (struct QuadBlock * P32 *)calloc((size_t)entries, sizeof(*lists[i]));
			if (lists[i] == NULL)
			{
				while (i-- > 0)
				{
					free(lists[i]);
				}
				return;
			}
		}

		for (int i = 0; i < 4; i++)
		{
			s_nativeRenderedLists[i] = lists[i];
		}
		s_nativeRenderedListEntries = entries;
		Platform_Log("[RENDERED LISTS] %d entries per player (retail: 64 per player in 2P-4P)\n", entries);
	}

	for (int i = 0; i < 4; i++)
	{
		data.ptrRenderedQuadblockDestination_forEachPlayer[i] = s_nativeRenderedLists[i];
		data.ptrRenderedQuadblockDestination_again[i] = s_nativeRenderedLists[i];
	}
}

static void MainInit_NativeFillMissingVisMem(struct GameTracker *gGT, struct VisMem *visMem)
{
	struct Level *level = gGT->level1;
	struct mesh_info *mesh = level->ptr_mesh_info;

	if (mesh == NULL)
	{
		return;
	}

	for (int i = 0; i < gGT->numPlyrCurrGame && i < 4; i++)
	{
		int created = 0;

		visMem->visLeafList[i] = MainInit_NativeVisMemFallback(visMem->visLeafList[i], i, 0, ((mesh->numBspNodes + 0x1f) >> 5) << 2, &created);
		visMem->visFaceList[i] = MainInit_NativeVisMemFallback(visMem->visFaceList[i], i, 1, ((mesh->numQuadBlock + 0x1f) >> 5) << 2, &created);
		visMem->visOVertList[i] = MainInit_NativeVisMemFallback(visMem->visOVertList[i], i, 2, ((level->numWaterVertices + 0x1f) >> 5) << 2, &created);
		visMem->visSCVertList[i] = MainInit_NativeVisMemFallback(visMem->visSCVertList[i], i, 3, ((level->numSCVert + 0x1f) >> 5) << 2, &created);
		visMem->bspList[i] = MainInit_NativeVisMemFallback(visMem->bspList[i], i, 4, mesh->numBspNodes * (int)sizeof(struct VisMemBspListNode), &created);

		if (created != 0)
		{
			Platform_Log("[CUSTOM 2P] player %d: %d missing VisMem lists created\n", i + 1, created);
		}
	}
}
#endif

// NOTE(aalhendi): ASM-verified NTSC-U 926 0x8003af84-0x8003b008 for the retail path.
void MainInit_VisMem(struct GameTracker *gGT)
{
	struct VisMem *visMem = gGT->level1->visMem;
	gGT->visMem1 = visMem;

#ifdef CTR_NATIVE
	MainInit_NativeRenderedLists(gGT);
#endif

	if (visMem == NULL)
	{
		return;
	}

	for (int i = 0; i < gGT->numPlyrCurrGame; i++)
	{
		visMem->visLeafSrc[i] = NULL;
		visMem->visFaceSrc[i] = NULL;
		visMem->visOVertSrc[i] = NULL;
		visMem->visSCVertSrc[i] = NULL;
	}

#ifdef CTR_NATIVE
	MainInit_NativeFillMissingVisMem(gGT, visMem);
	MainInit_InitVisMemBspListNodes(visMem, gGT->level1->ptr_mesh_info);
#endif
}

// NOTE(aalhendi): ASM-verified NTSC-U 926 0x8003b008-0x8003b0f0
void MainInit_RainBuffer(struct GameTracker *gGT)
{
	u8 numPlyr = gGT->numPlyrCurrGame;

	if (numPlyr == 0)
	{
		return;
	}

	for (int i = 0; i < numPlyr; i++)
	{
		struct RainBuffer *dst = &gGT->rainBuffer[i];
		const u32 *srcWords = (const u32 *)(const void *)&gGT->level1->rainBuffer;
		u32 *dstWords = (u32 *)(void *)dst;

		for (int word = 0; word < (int)(sizeof(struct RainBuffer) / sizeof(u32)); word += 4)
		{
			dstWords[word + 0] = srcWords[word + 0];
			dstWords[word + 1] = srcWords[word + 1];
			dstWords[word + 2] = srcWords[word + 2];
			dstWords[word + 3] = srcWords[word + 3];
		}

		dst->numParticles_curr /= numPlyr;
		dst->numParticles_max = (s16)((u16)dst->numParticles_max / numPlyr);
	}
}

static int MainInit_GetPrimMemSize(struct GameTracker *gGT)
{
	int levelID;

	// adv garage
	if (gGT->levelID == ADVENTURE_GARAGE)
	{
		return 0x1b800;
	}

	// main menu
	if ((gGT->gameMode1 & MAIN_MENU) != 0)
	{
		return 0x17c00;
	}

	levelID = gGT->levelID;

	switch (gGT->numPlyrCurrGame)
	{
	case 0:
		return 0x25800;

	case 1:
		if ((gGT->gameMode1 & ADVENTURE_ARENA) != 0)
		{
			return 0x1c000;
		}

		if ((u32)(levelID - INTRO_RACE_TODAY) < 9)
		{
			return 0x1e000;
		}

		if (levelID < GEM_STONE_VALLEY)
		{
			return data.primMem_SizePerLEV_1P[levelID] << 10;
		}

		return 0x17c00;

	case 2:
		if (levelID < GEM_STONE_VALLEY)
		{
			return data.primMem_SizePerLEV_2P[levelID] << 10;
		}

		return 0x1e000;

	case 3:
	case 4:
		if (levelID < GEM_STONE_VALLEY)
		{
			return data.primMem_SizePerLEV_4P[levelID] << 10;
		}

		return 0x25800;

	default:
		return 0;
	}
}

// NOTE(aalhendi): ASM-verified NTSC-U 926 0x8003b0f0-0x8003b2d4.
void MainInit_PrimMem(struct GameTracker *gGT)
{
	int size = MainInit_GetPrimMemSize(gGT);
#ifdef CTR_NATIVE
	/* Native PC render packet arena. HD modular racers can saturate the
	 * former 8x retail arena before the track geometry has been emitted.
	 * Keep non-race/menu allocations at 8x; use 16x in a real race or battle.
	 * This is allocated at level load (not per frame), remains below the
	 * 24-bit OT token budget, and preserves 32-bit memory layouts. */
	if (size > 0)
	{
		const u32 raceModes = TIME_TRIAL | BATTLE_MODE | ARCADE_MODE;
		const int scale = (gGT->gameMode1 & raceModes) ? 16 : 8;
		size *= scale;
	}
    /* The Assembly Lane prototype occupies a much larger visible world
     * than Crash Cove. Reserve enough space for clipped faces and nearby
     * karts without silently truncating the track's drawing packets.
     * Two 2-MiB buffers fit the 32-MiB native mempack arena. */
    if (gGT->levelID == CRASH_COVE &&
        (gGT->gameMode1 & TIME_TRIAL) != 0 &&
        size < 0x200000)
        size = 0x200000;
#endif

	if (size == 0)
	{
		return;
	}

	MainDB_PrimMem(&gGT->db[0].primMem, size);
	MainDB_PrimMem(&gGT->db[1].primMem, size);
}

// NOTE(aalhendi): ASM-verified NTSC-U 926 0x8003b2d4-0x8003b334.
void MainInit_JitPoolsReset(struct GameTracker *gGT)
{
#if defined(CTR_NATIVE)
	NativeObj_CustomTrack_ResetRuntime();
#endif
	JitPool_Clear(&gGT->JitPools.thread);
	JitPool_Clear(&gGT->JitPools.instance);
	JitPool_Clear(&gGT->JitPools.smallStack);
	JitPool_Clear(&gGT->JitPools.mediumStack);
	JitPool_Clear(&gGT->JitPools.largeStack);
	JitPool_Clear(&gGT->JitPools.particle);
	JitPool_Clear(&gGT->JitPools.oscillator);
	JitPool_Clear(&gGT->JitPools.rain);
}

// NOTE(aalhendi): ASM-verified NTSC-U 926 0x8003b334-0x8003b43c.
void MainInit_OTMem(struct GameTracker *gGT)
{
	int size;
	u32 gameMode = gGT->gameMode1;

	if ((gameMode & MAIN_MENU) != 0)
	{
		size = 0x1800;
		goto EndFunc;
	}

	if ((gameMode & ADVENTURE_ARENA) != 0)
	{
		size = 0x2c00;
		goto EndFunc;
	}

	if ((gameMode & BATTLE_MODE) != 0)
	{
		size = 0x8000;
		goto EndFunc;
	}

	// 1P/2P mode
	if (gGT->numPlyrCurrGame < 3)
	{
		size = 0x2000;
		goto EndFunc;
	}

	// 3P/4P mode
	size = 0x3000;

EndFunc:
#ifdef CTR_NATIVE
	/* Ordering-table backing is cheap on PC. Preserve the retail layout/indices,
	   but increase the backing allocation so native packets and links have room. */
	size *= 4;
#endif

	MainDB_OTMem(&gGT->db[0].otMem, size);
	MainDB_OTMem(&gGT->db[1].otMem, size);

	// 0x1000 per player, plus 0x18 for linking
	size = ((gGT->numPlyrCurrGame) << 0xC) | 0x18;
	gGT->otSwapchainDB[0] = MEMPACK_AllocMem(size); // "ot1"
	gGT->otSwapchainDB[1] = MEMPACK_AllocMem(size); // "ot2"
}

void MainInit_JitPoolsNew(struct GameTracker *gGT)
{
	// NOTE(aalhendi): ASM-verified NTSC-U 926 0x8003b43c-0x8003b6d0 for the retail path.
	u32 gameMode = gGT->gameMode1;
	int poolScale = 0x800;
	if ((gameMode & ADVENTURE_ARENA) == 0)
	{
		poolScale = 0x1000;
		if ((gameMode & MAIN_MENU) != 0)
		{
			poolScale = 0x400;
		}
	}

	int renderBucketSize = 0x800;
	if ((gameMode & ADVENTURE_ARENA) == 0)
	{
		renderBucketSize = 0x1000;
		if ((gameMode & MAIN_MENU) != 0)
		{
			renderBucketSize = 0x400;
			if (gGT->levelID == ADVENTURE_GARAGE)
			{
				renderBucketSize = 0x800;
			}
		}
	}

#ifdef CTR_NATIVE
	/* Native PC profile: double dynamic gameplay pools. This removes PS1-era
	   pressure without changing any logical maxima such as driver count. */
	poolScale *= 2;
	renderBucketSize *= 2;
#endif

	MEMPACK_PushState();

	JitPool_Init(&gGT->JitPools.thread, (renderBucketSize * 3) >> 7, sizeof(struct Thread), rdata.s_ThreadPool);
	JitPool_Init(&gGT->JitPools.instance, renderBucketSize >> 5, sizeof(struct Instance) + (sizeof(struct InstDrawPerPlayer) * gGT->numPlyrCurrGame),
	             rdata.s_InstancePool);
	JitPool_Init(&gGT->JitPools.smallStack, (poolScale * 0x19) >> 10, 0x48, rdata.s_SmallStackPool);
	JitPool_Init(&gGT->JitPools.mediumStack, poolScale >> 7, 0x88, rdata.s_MediumStackPool);

	int numDriver = poolScale >> 9;
	if ((gameMode & MAIN_MENU) != 0)
	{
		numDriver = 4;
	}
	JitPool_Init(&gGT->JitPools.largeStack, numDriver, 0x670, rdata.s_LargeStackPool);

	int numParticle = poolScale >> 5;
	JitPool_Init(&gGT->JitPools.particle, numParticle, sizeof(struct Particle), rdata.s_ParticlePool);
	JitPool_Init(&gGT->JitPools.oscillator, numParticle, 0x18, rdata.s_OscillatorPool);
	JitPool_Init(&gGT->JitPools.rain, poolScale >> 9, sizeof(struct RainLocal), rdata.s_RainPool);

	gGT->ptrRenderBucketInstance = MEMPACK_AllocMem(renderBucketSize);

	for (int i = 0; i < 3; i++)
	{
		struct JitPool *pool = (struct JitPool *)((char *)&gGT->JitPools.smallStack + (sizeof(struct JitPool) * i));
		int *pointer = (int *)pool->free.first;
		while (pointer != (int *)0x0)
		{
			*(int * P32 *)(pointer + 2) = pointer + 2;
			pointer = (int *)*pointer;
		}
	}

	for (int i = 0; i < gGT->numPlyrCurrGame; i++)
	{
		int clipBytes = MainDB_GetClipSize(gGT->levelID, gGT->numPlyrCurrGame) << 2;
#ifdef CTR_NATIVE
		/* PC clip-record pool: the retail buffer is tiny because PVS pruning on
		 * PS1 hid most geometry before clipping. Native camera/frustum rendering
		 * can legitimately feed far more visible faces, so remove that legacy
		 * pressure without changing any gameplay or polygon semantics. */
		clipBytes *= 8;
#endif
		data.PtrClipBuffer[i] = MEMPACK_AllocMem(clipBytes);
	}
}

// NOTE(aalhendi): ASM-verified NTSC-U 926 0x8003b6d0-0x8003b934; CTR_NATIVE gates TT ghost model publication.
void MainInit_Drivers(struct GameTracker *gGT)
{
	u8 numPlyrCurrGame = gGT->numPlyrCurrGame;
	u8 numDrivers;
	int gameMode = gGT->gameMode1;

	for (int i = 0; i < 8; i++)
	{
		gGT->drivers[i] = NULL;
	}

	gGT->numBotsNextGame = 0;

	if ((gameMode & (GAME_CUTSCENE | ADVENTURE_ARENA | MAIN_MENU)) == 0)
	{
		BOTS_Adv_AdjustDifficulty();
	}

	GhostReplay_Init1();

	if (LOAD_IsOpen_RacingOrBattle())
	{
		RB_MinePool_Init();
	}

	// Spawn all players,
	// This MUST be in reverse order,
	// because of threadBucket linked list order
	for (int i = numPlyrCurrGame - 1; i >= 0; i--)
	{
		gGT->drivers[i] = VehBirth_Player(i);
	}

	// spawn all AIs
	if ((
	        // exclude cutscene, relic, Time Trial,
	        // Adventure Hub, Main Menu, Battle
	        ((gameMode & 0x2c122020) == 0) &&

	        // numPlyrCurrGame requires AIs
	        (numPlyrCurrGame < 3)) &&
	    (
	        // in Arcade or Adventure
	        (gameMode & (ARCADE_MODE | ADVENTURE_MODE)) != 0))
	{
		// If you're in Boss Mode
		// 0x80000000
		if (gameMode < 0)
		{
			numDrivers = numPlyrCurrGame + 1;
		}

		// Purple Gem Cup
		else if (

		    // If you are in Adventure cup
		    ((gameMode & ADVENTURE_CUP) != 0) &&

		    // purple gem cup
		    (gGT->cup.cupID == 4))
		{
			numDrivers = numPlyrCurrGame + 4;
		}

		else if (numPlyrCurrGame == 1)
		{
			numDrivers = 8;
		}

		else // if (numPlyrCurrGame == 2)
		{
			numDrivers = 6;
		}

		// Spawn AIs
		for (int i = numPlyrCurrGame; i < numDrivers; i++)
		{
			// spawn an AI at this character index
			BOTS_Driver_Init(i);
		}
	}

	// If number of AIs is not zero
	// NOTE(aalhendi): ASM-verified NTSC-U 926 0x8003b868-0x8003b894 for AI engine-audio init side effects.
	if (gGT->numBotsNextGame != 0)
	{
		// Init AI engine sounds
		EngineAudio_InitOnce(0x10, HOWL_SFX_CENTER_NO_DISTORTION);
		EngineAudio_InitOnce(0x11, HOWL_SFX_CENTER_NO_DISTORTION);
	}

	// if this is main menu
	if ((gameMode & MAIN_MENU) != 0)
	{
		// fill up 4 players
		for (int i = numPlyrCurrGame; i < 4; i++)
		{
			gGT->drivers[i] = VehBirth_Player(i);
		}
	}

	// if you're in time trial, not main menu, not cutscene.
	// basically, if you're in time trial gameplay
	if ((gameMode & GAME_MODE_TIME_TRIAL_GAMEPLAY_MASK) == TIME_TRIAL)
	{
		GhostReplay_Init2();

		GhostTape_Start();

#if defined(CTR_NATIVE)
		struct Thread *humanThread = gGT->threadBuckets[PLAYER].thread;
		if ((humanThread != NULL) && (humanThread->inst != NULL))
		{
			int characterID = data.characterIDs[0];
			struct Model *selectedModel =
				NativeRacerVisual_ResolveModel(characterID);

			if (selectedModel != NULL)
				humanThread->inst->model = selectedModel;
		}
#endif
	}
}

void MainInit_FinalizeInit(struct GameTracker *gGT)
{
	int i;
	int numPlyr;
	struct Driver *d;
	struct Level *lev1;
	struct Instance *inst;

	// === Naughty Dog Bug ===
	// Quitting a race while heldItem is warpball,
	// never resets this flag, and then the game
	// can not give warpball again until you reboot
	gGT->gameMode1 &= ~(WARPBALL_HELD);

	// enable collisions with all temporary walls
	// (adv hub doors, tiger temple teeth, etc)
	sdata->doorAccessFlags = 0;

	// add a bookmark
	MEMPACK_PushState();

	gGT->pushBuffer[0].distanceToScreen_PREV = 0x100;
	gGT->pushBuffer[0].distanceToScreen_CURR = 0x100;

	// reset root thread for each bucket
	for (int i = 0; i < NUM_BUCKETS; i++)
	{
		gGT->threadBuckets[i].thread = 0;
	}

	// particles
	gGT->particleList_ordinary = NULL;
	gGT->particleList_heatWarp = NULL;
	gGT->numParticles = 0;

	// deadc0ed, FUN_8006c684
	// RNG stuff
	gGT->deadcoed_struct.state0 = 0x30215400;
	gGT->deadcoed_struct.state1 = 0x493583fe;

	for (i = 0; i < 12; i++)
	{
		gGT->DecalMP[i].inst = NULL;
		*(s16 *)&gGT->DecalMP[i].data[0] = 1000;

		gGT->DecalMP[i].ptrOT1 = 0;
		gGT->DecalMP[i].ptrOT2 = 0;
	}

	MainInit_JitPoolsReset(gGT);
#if defined(CTR_NATIVE)
	/* Every Instance of the previous scene died in the pool reset above;
	 * drop native caches that would still point into it. AH_SaveObj
	 * re-binds the save screen when the new hub spawns it. */
	NativeHangout_BindSaveScreen(NULL);
#endif

	lev1 = gGT->level1;

#if defined(CTR_NATIVE)
	// NOTE(aalhendi): Native menu LEVs may publish no restart table.
	if (lev1->ptr_restart_points != NULL)
#endif
	// 0x1d7c
	{
		gGT->trackLength_x_numLaps_x_8 = lev1->ptr_restart_points[0].distToFinish * gGT->numLaps * 8;
	}

	MainInit_Drivers(gGT);

	// assume 1P fov
	numPlyr = 1;

	// if you are not in main menu
	if ((gGT->gameMode1 & MAIN_MENU) == 0)
	{
		numPlyr = gGT->numPlyrCurrGame;
	}

	// Initialize four PushBuffer, 4 main screens
	PushBuffer_Init(&gGT->pushBuffer[0], 0, numPlyr);
	PushBuffer_Init(&gGT->pushBuffer[1], 1, numPlyr);
	PushBuffer_Init(&gGT->pushBuffer[2], 2, numPlyr);
	PushBuffer_Init(&gGT->pushBuffer[3], 3, numPlyr);
#if defined(CTR_NATIVE)
	MainInit_NativeSetTwoPlayerHudLayout(numPlyr);
	s_nativeTwoPlayerAppliedAspect=(numPlyr==2)?(Platform_GetWideMode()!=0):-1;
	if(numPlyr==2)
		Platform_Log("[SPLIT 2P] aspect=%s layout=%s (Arcade/VS/Battle)\n",
		             Platform_GetWideMode()?"16:9":"4:3",
		             Platform_GetWideMode()?"LEFT/RIGHT":"TOP/BOTTOM");
#endif

	struct PushBuffer *pb;

	pb = &gGT->pushBuffer_UI;
	PushBuffer_Init(pb, 0, 1);

	pb->rot.x = 0x800;
	PushBuffer_SetPsyqGeom(pb);
	PushBuffer_SetMatrixVP(pb);

	if ((gGT->hudFlags & HUD_FLAG_INIT_UI_INSTANCES) != 0)
	{
		UI_INSTANCE_InitAll();
	}

	gGT->unk1cac[4] = 2;

	for (i = 0; i < 8; i++)
	{
		// get pointer to player structure of each driver
		d = gGT->drivers[i];

		// if pointer is not nullptr
		if (d == NULL)
		{
			continue;
		}

		inst = d->instSelf;
		if (inst != 0)
		{
			inst->scale = (SVec3){{0xccc, 0xccc, 0xccc}};
		}

		if (i < gGT->numPlyrCurrGame)
		{
			CAM_Init(&gGT->cameraDC[i], i, d, &gGT->pushBuffer[i]);

			// freeze camera of P1, only in main menu
			if (((gGT->gameMode1 & MAIN_MENU) == 0) || (i < 1))
			{
				// remove frozen camera flag
				gGT->cameraDC[i].flags &= ~CAMERA_FLAG_FROZEN;
			}
			else
			{
				gGT->cameraDC[i].flags |= CAMERA_FLAG_FROZEN;
			}
		}
	}

	if (gGT->levelID == MAIN_MENU_LEVEL)
	{
		// 30 seconds
		gGT->demoCountdownTimer = 900;
	}

	// copy InstDef to InstancePool
	INSTANCE_LevInitAll(lev1->ptrInstDefs, lev1->numInstances);

	// Debug_ToggleNormalSpawn == normal spawn
	if (gGT->Debug_ToggleNormalSpawn != 0)
	{
		MainGameStart_Initialize(gGT, 1);

		if (gGT->boolDemoMode != 0)
		{
			for (i = 0; i < gGT->numPlyrCurrGame; i++)
			{
				BOTS_Driver_Convert(gGT->drivers[i]);
			}
		}
	}

	// execute all camera thread update functions
	ThTick_RunBucket(gGT->threadBuckets[CAMERA].thread);

// dont write unused variables
#if 0
    // lev -> clearColor rgb
    sdata->LevClearColorRGB[0] = (u32)(char *)(lev1->clearColorRGBA)[0];
    sdata->LevClearColorRGB[1] = (u32)(char *)(lev1->clearColorRGBA)[1];
    sdata->LevClearColorRGB[2] = (u32)(char *)(lev1->clearColorRGBA)[2];
#endif

	// Used in Coco Park, encoded as Blue
	*(int *)&gGT->db[0].drawEnv.isbg = lev1->clearColorRGBA << 8;
	*(int *)&gGT->db[1].drawEnv.isbg = lev1->clearColorRGBA << 8;

	if ((gGT->numPlyrCurrGame == 1) && (lev1->clearColor[0].enable != 0) && (lev1->clearColor[1].enable != 0))
	{
		// set isbg of both DBs to false
		gGT->db[0].drawEnv.isbg = 0;
		gGT->db[1].drawEnv.isbg = 0;
	}
	else
	{
		// set isbg of both DBs to true
		gGT->db[0].drawEnv.isbg = 1;
		gGT->db[1].drawEnv.isbg = 1;
	}

	if (lev1 != NULL)
	{
		if (lev1->ptr_mesh_info != NULL)
		{
			LevInstDef_UnPack(lev1->ptr_mesh_info);
		}
	}

	MainInit_VisMem(gGT);

	MainInit_RainBuffer(gGT);

	// animates water, 1P mode
	AnimateWater1P(gGT->timer, lev1->numWaterVertices, lev1->ptr_water, lev1->ptr_tex_waterEnvMap, lev1->visOVertSrc);

	gGT->pushBuffer_UI.fadeFromBlack_desiredResult = 0x1000;
	gGT->pushBuffer_UI.fade_step = 0x200;

	numPlyr = gGT->numPlyrCurrGame;

	// stars
	gGT->stars.numStars = (s16)(lev1->stars.numStars / numPlyr);
	gGT->stars.spread = lev1->stars.spread;
	gGT->stars.seed = lev1->stars.seed;
	gGT->stars.distance = lev1->stars.distance;

	// confetti
	gGT->confetti.numParticles_curr = 0;
	gGT->confetti.numParticles_max = 0;
	gGT->confetti.vanishRate = 0;
	gGT->confetti.velY = -10;

	for (i = 0; i < 4; i++)
	{
		gGT->winnerIndex[i] = 0;
	}

#if 0
    BOTS_EmptyFunc();
#endif

	if ((gGT->gameMode1 & GAME_CUTSCENE) != 0)
	{
		// freecam mode
		gGT->cameraDC[0].cameraMode = CAMERA_MODE_FREECAM;

		// disable all HUD flags
		gGT->hudFlags = 0;

		CS_Cutscene_Start();
	}

	if ((gGT->gameMode1 & ADVENTURE_ARENA) != 0)
	{
		// 0
		if (gGT->podiumRewardID != NOFUNC)
		{
			CS_Podium_FullScene_Init();
		}
	}

	PickupBots_Init();
}

// NOTE(aalhendi): ASM-verified NTSC-U 926 0x8003c1d4-0x8003c248.
int MainInit_StringToLevID(char *str)
{
	for (int levelID = 0; levelID < 0x41; levelID++)
	{
		char *debugName = data.metaDataLEV[levelID].name_Debug;

		if (strncmp(debugName, str, strlen(debugName)) == 0)
		{
			return levelID;
		}
	}

	return 0;
}

// NOTE(aalhendi): ASM-verified NTSC-U 926 0x8003c248-0x8003c310 for the retail path.
void MainInit_VRAMClear()
{
	DRAWENV drawEnv;

	struct
	{
		int a;
		s16 b1, b2, c, d, e, f;
	} commands;

	SetDefDrawEnv(&drawEnv, 0, 0, 0x400, 0x200);
	drawEnv.dfe = '\x01';
	PutDrawEnv(&drawEnv);

	commands.a = 0x3ffffff;
	commands.b1 = 0;
	commands.b2 = 0x200;
	commands.c = 0;
	commands.d = 0;
	commands.e = 0x3ff;
	commands.f = 0x1ff;
	DrawOTag(&commands);

	commands.d = 0x1ff;
	commands.f = 1;
	DrawOTag(&commands);
}

// NOTE(aalhendi): ASM-verified NTSC-U 926 0x8003c310-0x8003c41c; native wraps
// the VRAM page moves in a platform frame for presentation.
void MainInit_VRAMDisplay()
{
	RECT r;
	DR_MOVE move;

	s16 x[2];
	s16 y[2];

	x[0] = 0;
	x[1] = 0x100;

	y[0] = 0;
	y[1] = 0x128;

	for (int i = 0; i < 2; i++)
	{
		for (int j = 0; j < 2; j++)
		{
			r.x = x[i] + 0x200;
			r.y = 0x10c;
			r.w = 0x100;
			r.h = 0xd8;

			SetDrawMove(&move, &r, x[i], y[j]);

			move.tag |= 0xffffff;

			DrawOTag(&move);
			DrawSync(0);
		}
	}

#ifdef CTR_NATIVE
	Platform_PresentVRAMDisplay();
#endif
}
