#include <common.h>
#include <NativeRandomizer.h>
#include <RacerLoadout.h>
#include <CharacterRegistry.h>
#include <VehiclePartRegistry.h>

#define RANDOMIZER_RETAIL_CHARACTERS 15 /* Crash..Fake Crash; Oxide excluded */
#define RANDOMIZER_TRACKS 18            /* level IDs 0..17 are the race tracks */

static int s_randomizerEnabled;
static u32 s_randomizerState;

void NativeRandomizer_ConfigureFromArgs(int argc, char **argv)
{
	u32 seed = (u32)SDL_GetPerformanceCounter();
	for (int i = 1; i < argc; i++)
	{
		if (strcmp(argv[i], "--randomizer") == 0)
			s_randomizerEnabled = 1;
		else if (strncmp(argv[i], "--randomizer-seed=", 18) == 0)
			seed = (u32)strtoul(argv[i] + 18, NULL, 10);
	}
	if (!s_randomizerEnabled)
		return;
	/* xorshift cannot leave state 0 */
	s_randomizerState = seed ? seed : 0x6d2b79f5u;
	printf("[RANDOMIZER] enabled, seed=%u\n", (unsigned)seed);
}

int NativeRandomizer_IsEnabled(void)
{
	return s_randomizerEnabled;
}

/* Private generator: the race RNG is never touched. */
static int NativeRandomizer_Range(int count)
{
	u32 x = s_randomizerState;
	x ^= x << 13;
	x ^= x >> 17;
	x ^= x << 5;
	s_randomizerState = x;
	return count > 1 ? (int)(x % (u32)count) : 0;
}

/* Random loadable custom part, or ORIGINAL. */
static int NativeRandomizer_Part(int kind)
{
	const int count = VehiclePartRegistry_GetCount(kind);
	const int start = NativeRandomizer_Range(count);
	for (int i = 0; i < count; i++)
	{
		const struct VehiclePartDef *part =
			VehiclePartRegistry_GetByIndex(kind, (start + i) % count);
		struct Model *model = part ? NativeObj_LoadVehiclePart(kind, part->id) : NULL;
		const struct NativeObjMesh *mesh = model ? NativeObj_GetMesh(model) : NULL;
		if (mesh == NULL || mesh->triangleCount < 1 ||
		    (kind == VEHICLE_PART_WHEELS && (mesh->wheelMask & 0xfu) != 0xfu))
			continue;
		return part->id;
	}
	return RACER_LOADOUT_ORIGINAL;
}

static int NativeRandomizer_Character(void)
{
	const int mods = CharacterRegistry_GetModCount();
	const int pick = NativeRandomizer_Range(RANDOMIZER_RETAIL_CHARACTERS + mods);
	const struct CharacterDef *custom;
	struct Model *model;

	if (pick < RANDOMIZER_RETAIL_CHARACTERS)
		return pick;

	custom = CharacterRegistry_GetByRosterIndex(16 + (pick - RANDOMIZER_RETAIL_CHARACTERS));
	if (custom != NULL && !(custom->flags & CHARACTER_REGISTRY_FLAG_RETAIL))
	{
		model = NativeRacerVisual_ResolveModel(custom->id);
		if (model != NULL && (NativeObj_GetMesh(model) != NULL || NativeGltf_IsModel(model)))
			return custom->id;
	}
	return NativeRandomizer_Range(RANDOMIZER_RETAIL_CHARACTERS);
}

static void NativeRandomizer_Player(int driverID)
{
	const int characterID = NativeRandomizer_Character();
	const struct CharacterDef *character = CharacterRegistry_GetByID(characterID);
	const int modular = CharacterRegistry_IsModularBody(characterID);
	const int retail = character && (character->flags & CHARACTER_REGISTRY_FLAG_RETAIL);
	int kartID = RACER_LOADOUT_ORIGINAL;
	int wheelID = RACER_LOADOUT_ORIGINAL;

	data.characterIDs[driverID] = characterID;
	RacerLoadout_ResetSlot(driverID, characterID);

	/* Legacy combined mods keep the kart baked into their model. */
	if (!retail && !modular)
		return;

	if (modular)
		kartID = NativeRandomizer_Part(VEHICLE_PART_KART);
	wheelID = NativeRandomizer_Part(VEHICLE_PART_WHEELS);
	RacerLoadout_SetKart(driverID, kartID);
	RacerLoadout_SetWheels(driverID, wheelID);
	if (kartID >= 0)
		RacerLoadout_SetKartColor(driverID,
			NativeRandomizer_Range(VehiclePartRegistry_GetColorCount(kartID)));

	Platform_Log("[RANDOMIZER] player=%d character=%d kart=%d wheels=%d\n",
	             driverID + 1, characterID, kartID, wheelID);
}

int NativeRandomizer_OnLoadRequest(int levelID)
{
	struct GameTracker *gGT = sdata->gGT;
	const u32 excluded = TIME_TRIAL | BATTLE_MODE | RELIC_RACE | CRYSTAL_CHALLENGE |
	                     ADVENTURE_MODE | ADVENTURE_BOSS | ADVENTURE_CUP | ADVENTURE_ARENA;
	int track;

	/* Roll only when a single race starts from the menu, so Restart/Retry
	   keeps the same track and loadout. */
	if (!s_randomizerEnabled || gGT == NULL ||
	    gGT->levelID != MAIN_MENU_LEVEL ||
	    levelID < 0 || levelID >= RANDOMIZER_TRACKS ||
	    gGT->boolDemoMode ||
	    (gGT->gameMode1 & excluded) != 0 ||
	    (gGT->gameMode2 & CUP_ANY_KIND) != 0 ||
	    NativeSession_IsHangout() ||
	    NativePerf_IsStressTestActive())
		return levelID;

	for (int i = 0; i < gGT->numPlyrNextGame; i++)
		NativeRandomizer_Player(i);

	/* A custom track was chosen on purpose and lives in a retail slot. */
	track = levelID;
	if (!NativeCustomTracks_IsSelected())
		track = NativeRandomizer_Range(RANDOMIZER_TRACKS);

	gGT->currLEV = track;
	Platform_Log("[RANDOMIZER] track=%d (menu picked %d)\n", track, levelID);
	return track;
}
