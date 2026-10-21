from pathlib import Path
import shutil
import sys

ROOT = Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
BACKUP = ROOT / "audits" / "CNK_Tornado_Prototype_Backup_20261016"
changes = {}
def patch(rel, old, new):
    path = ROOT / rel
    if rel not in changes:
        changes[rel] = path.read_text(encoding="utf-8")
    text = changes[rel]
    if old not in text:
        raise RuntimeError(f"MARKER MISSING: {rel}: {old[:100]!r}")
    if text.count(old) != 1:
        raise RuntimeError(f"NOT UNIQUE: {rel}: {old[:100]!r}: {text.count(old)}")
    changes[rel] = text.replace(old, new, 1)
    print("patch:", rel)

patch("CMakeLists.txt",
      'option(CTR_CSEQ_TEST_BUILD "Legacy CSEQ diagnostic build; implies liberation + practice fast-start" OFF)\n',
      'option(CTR_CSEQ_TEST_BUILD "Legacy CSEQ diagnostic build; implies liberation + practice fast-start" OFF)\noption(CTR_CNK_TORNADO_QA "CNK Tornado Top isolated QA hotkey (never used in release)" OFF)\n')
patch("CMakeLists.txt",
      'if(CTR_CSEQ_TEST_BUILD)\n    target_compile_definitions(ctr_native PRIVATE CTR_CSEQ_TEST_BUILD)\nendif()\n',
      'if(CTR_CSEQ_TEST_BUILD)\n    target_compile_definitions(ctr_native PRIVATE CTR_CSEQ_TEST_BUILD)\nendif()\nif(CTR_CNK_TORNADO_QA)\n    target_compile_definitions(ctr_native PRIVATE CTR_CNK_TORNADO_QA)\nendif()\n')
patch("include/namespace_Vehicle.h",
      '\tHELD_ITEM_SUPER_ENGINE = 0xd,\n\tHELD_ITEM_NONE = 0xf,',
      '\tHELD_ITEM_SUPER_ENGINE = 0xd,\n#if defined(CTR_NATIVE)\n\tHELD_ITEM_CNK_TORNADO = 0xe,\n#endif\n\tHELD_ITEM_NONE = 0xf,')
patch("include/ovr_231.h",
      '\tTRACKER_FLAG_WARPBALL_BACKTRACKING = 0x0200,\n',
      '\tTRACKER_FLAG_WARPBALL_BACKTRACKING = 0x0200,\n#if defined(CTR_NATIVE)\n\tTRACKER_FLAG_CNK_TORNADO = 0x0400,\n#endif\n')
patch("include/platform/native_audio.h",
      'void NativeAudio_CNKChargeShutdown(void);\n',
      'void NativeAudio_CNKChargeShutdown(void);\n/* CNK Tornado Top SFX: 0=launch/death, 1=lift/impact, 2=travel loop. */\nvoid NativeAudio_CNKTornadoPlay(int effect);\nvoid NativeAudio_CNKTornadoStop(void);\n')
patch("game/Vehicle/VehPickupItem.c",
      '\tWEAPON_ID_WARPBALL = 9,\n',
      '\tWEAPON_ID_WARPBALL = 9,\n#if defined(CTR_NATIVE)\n\tWEAPON_ID_CNK_TORNADO = HELD_ITEM_CNK_TORNADO,\n#endif\n')
patch("game/Vehicle/VehPickupItem.c",
      '\t// Warpball\n\tcase WEAPON_ID_WARPBALL:\n\n\t\tdInst = d->instSelf;',
      '\t// Warpball path engine, shared with the native-only CNK Tornado Top.\n\tcase WEAPON_ID_WARPBALL:\n#if defined(CTR_NATIVE)\n\tcase WEAPON_ID_CNK_TORNADO:\n#endif\n\n\t\tdInst = d->instSelf;\n#if defined(CTR_NATIVE)\n\t\tint isCNKTornado = (weaponID == WEAPON_ID_CNK_TORNADO);\n#endif')
patch("game/Vehicle/VehPickupItem.c",
      '\t\tweaponInst = INSTANCE_BirthWithThread(WARPBALL_MODEL, warpballName, MEDIUM, TRACKING, RB_Warpball_ThTick, sizeof(struct TrackerWeapon), 0);\n\n\t\tweaponInst->matrix',
      '\t\tweaponInst = INSTANCE_BirthWithThread(WARPBALL_MODEL, warpballName, MEDIUM, TRACKING, RB_Warpball_ThTick, sizeof(struct TrackerWeapon), 0);\n\t\tif (weaponInst == NULL) return;\n\n\t\tweaponInst->matrix')
patch("game/Vehicle/VehPickupItem.c",
      '\t\tweaponInst->matrix.t[2] = CTR_MipsSra(d->posCurr.z, WARPBALL_POS_SHIFT);\n\n\t\tweaponTh',
      '\t\tweaponInst->matrix.t[2] = CTR_MipsSra(d->posCurr.z, WARPBALL_POS_SHIFT);\n#if defined(CTR_NATIVE)\n\t\t/* Placeholder funnel silhouette until the original CNK 3D asset is decoded. */\n\t\tif (isCNKTornado)\n\t\t{\n\t\t\tweaponInst->scale.x = 0xc00;\n\t\t\tweaponInst->scale.y = 0x2400;\n\t\t\tweaponInst->scale.z = 0xc00;\n\t\t}\n#endif\n\n\t\tweaponTh')
patch("game/Vehicle/VehPickupItem.c",
      '\t\tPlaySound3D(SOUND_WARPBALL, weaponInst);\n',
      '#if defined(CTR_NATIVE)\n\t\tif (isCNKTornado)\n\t\t{\n\t\t\tNativeAudio_CNKTornadoPlay(0);\n\t\t\tNativeAudio_CNKTornadoPlay(2);\n\t\t}\n\t\telse\n#endif\n\t\t\tPlaySound3D(SOUND_WARPBALL, weaponInst);\n')
patch("game/Vehicle/VehPickupItem.c",
      '\t\ttw->flags = TRACKER_FLAG_WARPBALL_FALLBACK_PATH;\n',
      '\t\ttw->flags = TRACKER_FLAG_WARPBALL_FALLBACK_PATH;\n#if defined(CTR_NATIVE)\n\t\tif (isCNKTornado) tw->flags |= TRACKER_FLAG_CNK_TORNADO;\n#endif\n')
patch("game/UI/UI_Weapon.c",
      '\t\ticonID = itemID + UI_WEAPON_ICON_BASE;\n\n\t\t// character ID',
      '\t\ticonID = itemID + UI_WEAPON_ICON_BASE;\n#if defined(CTR_NATIVE)\n\t\t/* QA placeholder until CNK Tornado Top HUD sprite is extracted. */\n\t\tif (itemID == HELD_ITEM_CNK_TORNADO)\n\t\t\ticonID = UI_WEAPON_ITEM_WARPBALL + UI_WEAPON_ICON_BASE;\n#endif\n\n\t\t// character ID')
patch("game/231/RB_Warpball.c",
      '\t\t// remove active warpball flag\n\t\tgGT->gameMode1 &= ~(WARPBALL_HELD);\n',
      '\t\t// Tornado does not own retail warpball inventory flag.\n#if defined(CTR_NATIVE)\n\t\tif ((tw->flags & TRACKER_FLAG_CNK_TORNADO) == 0)\n#endif\n\t\t\tgGT->gameMode1 &= ~(WARPBALL_HELD);\n')
patch("game/231/RB_Warpball.c",
      '\ttw->ptrParticle->framesLeftInLife = 0;\n\ttw->fadeFrame = 0;',
      '\tif (tw->ptrParticle != NULL)\n\t\ttw->ptrParticle->framesLeftInLife = 0;\n\ttw->fadeFrame = 0;')
patch("game/231/RB_Warpball.c",
      '\tPlaySound3D(0x4f, inst);\n\n\t// stop audio of moving',
      '#if defined(CTR_NATIVE)\n\tif ((tw->flags & TRACKER_FLAG_CNK_TORNADO) != 0)\n\t{\n\t\tNativeAudio_CNKTornadoStop();\n\t\tNativeAudio_CNKTornadoPlay(0);\n\t}\n\telse\n#endif\n\t\tPlaySound3D(0x4f, inst);\n\n\t// stop audio of moving')
patch("game/231/RB_Warpball.c",
      '\tif ((tw->flags & TRACKER_FLAG_POWERED_UP) == 0)\n\t{\n\t\tfor (int i = 0; i < 8; i++)',
      '\tif ((tw->flags & TRACKER_FLAG_POWERED_UP) == 0\n#if defined(CTR_NATIVE)\n\t    || (tw->flags & TRACKER_FLAG_CNK_TORNADO) != 0\n#endif\n\t)\n\t{\n\t\tfor (int i = 0; i < 8; i++)')
patch("game/231/RB_Warpball.c",
      '\telapsedTime = gGT->elapsedTimeMS;\n\n\tif (target != NULL)',
      '\telapsedTime = gGT->elapsedTimeMS;\n#if defined(CTR_NATIVE)\n\t/* Velocity stays delta-time based, including 200Hz/unlimited mode. */\n\tif ((tw->flags & TRACKER_FLAG_CNK_TORNADO) != 0)\n\t\telapsedTime = (elapsedTime * ((tw->flags & TRACKER_FLAG_POWERED_UP) ? 7 : 5)) / 4;\n#endif\n\n\tif (target != NULL)')
patch("game/231/RB_Warpball.c",
      '\tPlaySound3D_Flags(&tw->soundIDCount, 0x4e, inst);\n',
      '#if defined(CTR_NATIVE)\n\tif ((tw->flags & TRACKER_FLAG_CNK_TORNADO) == 0)\n#endif\n\t\tPlaySound3D_Flags(&tw->soundIDCount, 0x4e, inst);\n')
patch("game/231/RB_Warpball.c",
      '\t\t\tRB_Hazard_HurtDriver(hitDriver, 2, tw->driverParent, 0);\n\t\t\thitDriver->damageColorTimer = 0x1e;',
      '\t\t\tRB_Hazard_HurtDriver(hitDriver, 2, tw->driverParent, 0);\n#if defined(CTR_NATIVE)\n\t\t\tif ((tw->flags & TRACKER_FLAG_CNK_TORNADO) != 0)\n\t\t\t\tNativeAudio_CNKTornadoPlay(1);\n#endif\n\t\t\thitDriver->damageColorTimer = 0x1e;')
patch("platform/native_platform.c",
      '\t\t\tif (NativeHangout_HandleHostKey(key, down, event.key.repeat))\n\t\t\t\tbreak;\n\n\t\t\tif (key == SDL_SCANCODE_RETURN)',
      '\t\t\tif (NativeHangout_HandleHostKey(key, down, event.key.repeat))\n\t\t\t\tbreak;\n\n#if defined(CTR_CNK_TORNADO_QA)\n\t\t\t/* Only enabled in separate Tornado Top QA executable. */\n\t\t\tif (key == SDL_SCANCODE_T && down != 0 && event.key.repeat == 0 &&\n\t\t\t    (event.key.mod & (SDL_KMOD_CTRL | SDL_KMOD_ALT | SDL_KMOD_SHIFT)) ==\n\t\t\t        (SDL_KMOD_CTRL | SDL_KMOD_ALT | SDL_KMOD_SHIFT))\n\t\t\t{\n\t\t\t\tstruct GameTracker *gt = sdata ? sdata->gGT : NULL;\n\t\t\t\tif (gt != NULL && gt->drivers[0] != NULL &&\n\t\t\t\t    (gt->gameMode1 & BATTLE_MODE) == 0)\n\t\t\t\t{\n\t\t\t\t\tstruct Driver *d = gt->drivers[0];\n\t\t\t\t\td->heldItemID = HELD_ITEM_CNK_TORNADO;\n\t\t\t\t\td->numHeldItems = 0;\n\t\t\t\t\td->itemRollTimer = 0;\n\t\t\t\t\td->noItemTimer = 0;\n\t\t\t\t\tPlatform_LogWarn("[CNK TORNADO QA] Tornado Top ready for player 1 (press fire)\\n");\n\t\t\t\t}\n\t\t\t\tbreak;\n\t\t\t}\n#endif\n\n\t\t\tif (key == SDL_SCANCODE_RETURN)')
# All original projectile behavior is untouched when the CNK flag is absent.
audio = r"""
/* GameCube CNK Tornado Top clips, decoded on the gameplay thread and mixed
 * without allocations in the existing SDL audio callback. All clips are
 * optional: absence must not break ordinary CTR gameplay. */
#define NATIVE_CNK_TORNADO_SOUND_COUNT 3
static struct NativeEnginePcm s_nativeCNKTornadoClips[NATIVE_CNK_TORNADO_SOUND_COUNT];
static uint64_t s_nativeCNKTornadoPhases[NATIVE_CNK_TORNADO_SOUND_COUNT];
static uint32_t s_nativeCNKTornadoSteps[NATIVE_CNK_TORNADO_SOUND_COUNT];
static u8 s_nativeCNKTornadoPlaying[NATIVE_CNK_TORNADO_SOUND_COUNT];
static int s_nativeCNKTornadoPreloaded = 0;
"""
patch("platform/native_engine_audio.c",
      'static uint32_t s_nativeCNKChargeStep;\n',
      'static uint32_t s_nativeCNKChargeStep;\n'+audio)
audio_impl = r"""
static void NativeAudio_CNKTornadoEnsureLoaded(void)
{
    static const char *paths[NATIVE_CNK_TORNADO_SOUND_COUNT] = {
        "assets/audio/cnk_tornado/topfire.wav",
        "assets/audio/cnk_tornado/toplift.wav",
        "assets/audio/cnk_tornado/topspin2.wav"
    };
    struct NativeEnginePcm loaded[NATIVE_CNK_TORNADO_SOUND_COUNT] = {{0}};
    if (s_nativeCNKTornadoPreloaded) return;
    for (int i = 0; i < NATIVE_CNK_TORNADO_SOUND_COUNT; ++i)
    {
        if (!NativeEngine_LoadClip(paths[i], &loaded[i]))
            Platform_LogWarn("[CNK TORNADO] Missing original SFX: %s\n", paths[i]);
    }
    NativeAudio_LockOutput();
    if (!s_nativeCNKTornadoPreloaded)
    {
        for (int i = 0; i < NATIVE_CNK_TORNADO_SOUND_COUNT; ++i)
        {
            s_nativeCNKTornadoClips[i] = loaded[i];
            s_nativeCNKTornadoSteps[i] = NativeEngine_GetStep(&loaded[i], 1.0f);
            loaded[i].data = NULL;
        }
        s_nativeCNKTornadoPreloaded = 1;
    }
    NativeAudio_UnlockOutput();
    for (int i = 0; i < NATIVE_CNK_TORNADO_SOUND_COUNT; ++i)
        free(loaded[i].data);
}

void NativeAudio_CNKTornadoPlay(int effect)
{
    if (effect < 0 || effect >= NATIVE_CNK_TORNADO_SOUND_COUNT) return;
    NativeAudio_CNKTornadoEnsureLoaded();
    NativeAudio_LockOutput();
    if (s_nativeCNKTornadoClips[effect].data &&
        s_nativeCNKTornadoClips[effect].frames >= 2)
    {
        s_nativeCNKTornadoPhases[effect] = 0;
        s_nativeCNKTornadoPlaying[effect] = 1;
    }
    NativeAudio_UnlockOutput();
}

void NativeAudio_CNKTornadoStop(void)
{
    NativeAudio_LockOutput();
    s_nativeCNKTornadoPlaying[2] = 0; /* stop traveling wind loop */
    NativeAudio_UnlockOutput();
}

static void NativeEngine_MixCNKTornadoNoLock(int *mixL, int *mixR,
                                             int masterL, int masterR)
{
    for (int i = 0; i < NATIVE_CNK_TORNADO_SOUND_COUNT; ++i)
    {
        struct NativeEnginePcm *clip = &s_nativeCNKTornadoClips[i];
        uint64_t limit;
        int l = 0, r = 0;
        float gain;
        if (!s_nativeCNKTornadoPlaying[i] || !clip->data ||
            clip->frames < 2 || !s_nativeCNKTornadoSteps[i]) continue;
        limit = (uint64_t)clip->frames << 16;
        if (s_nativeCNKTornadoPhases[i] >= limit)
        {
            if (i == 2) s_nativeCNKTornadoPhases[i] %= limit;
            else { s_nativeCNKTornadoPlaying[i] = 0; continue; }
        }
        NativeEngine_ReadSample(clip, s_nativeCNKTornadoPhases[i], &l, &r);
        gain = (float)s_nativeEngineGlobalFxVolume / 255.0f *
               0.38f * clip->loudnessTrim;
        *mixL += (int)((float)l * gain *
                       ((float)masterL / 32768.0f));
        *mixR += (int)((float)r * gain *
                       ((float)masterR / 32768.0f));
        s_nativeCNKTornadoPhases[i] += s_nativeCNKTornadoSteps[i];
        if (s_nativeCNKTornadoPhases[i] >= limit && i != 2)
            s_nativeCNKTornadoPlaying[i] = 0;
    }
}
"""
patch("platform/native_engine_audio.c",
      'static float NativeEngine_Clamp01(float amount)\n',
      audio_impl+'\nstatic float NativeEngine_Clamp01(float amount)\n')
patch("platform/native_engine_audio.c",
      '    memset(s_nativeCNKChargePhase,0,sizeof(s_nativeCNKChargePhase));\n    NativeAudio_UnlockOutput();\n    for (int i = 0; i < NATIVE_ENGINE_PLAYERS; i++)',
      '    memset(s_nativeCNKChargePhase,0,sizeof(s_nativeCNKChargePhase));\n    memset(s_nativeCNKTornadoPlaying,0,sizeof(s_nativeCNKTornadoPlaying));\n    NativeAudio_UnlockOutput();\n    for (int i = 0; i < NATIVE_ENGINE_PLAYERS; i++)')
patch("platform/native_engine_audio.c",
      '    NativeEngine_MixCNKChargeNoLock(mixLeft,mixRight,masterLeft,masterRight);\n',
      '    NativeEngine_MixCNKChargeNoLock(mixLeft,mixRight,masterLeft,masterRight);\n    NativeEngine_MixCNKTornadoNoLock(mixLeft,mixRight,masterLeft,masterRight);\n')

# Validate all replacements up front before writing anything.
BACKUP.mkdir(parents=True,exist_ok=True)
for rel, new_content in changes.items():
    origin = ROOT / rel
    original_copy = BACKUP / rel
    original_copy.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(origin, original_copy)
for rel, new_content in changes.items():
    (ROOT / rel).write_text(new_content, encoding="utf-8", newline="")
print(f"SUCCESS: {len(changes)} patched source files. Backups: {BACKUP}")
