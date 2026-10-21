"""Crash Forge: native-only landing-boost dedup and fractional high-Hz reserve decay.
NO UI_JumpMeter_Update, meter or HUD code changed.
Always backup and validate exact existing source before writes.
"""
from pathlib import Path
import hashlib
root=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
reserve=root/"game"/"NativeReserves.c"
fire=root/"game"/"Vehicle"/"VehFire.c"
original={p:p.read_bytes() for p in (reserve,fire)}
source={p:original[p].decode("utf-8").replace("\r\n","\n") for p in (reserve,fire)}
output=dict(source)
def patch(p,old,new,label):
 s=output[p]
 c=s.count(old)
 if c!=1:raise RuntimeError("%s expected one match, found %s"%(label,c))
 output[p]=s.replace(old,new,1)
patch(reserve,
'''struct NativeReservesSlot
{
    struct Driver *driver;
    s32 value;
};
''',
'''struct NativeReservesSlot
{
    struct Driver *driver;
    s32 value;
    /* Fractional 24/25 units preserve a real 30 Hz burn rate at any
     * presentation FPS. Keep this independent from the legacy s16 mirror. */
    s32 highRefreshFraction;
};
''',"fraction sidecar")
patch(reserve,
'''        slot->driver = driver;
        slot->value = mirror;
        return slot;
''',
'''        slot->driver = driver;
        slot->value = mirror;
        slot->highRefreshFraction = 0;
        return slot;
''',"reset when driver switches")
patch(reserve,
'''        slot->value = 0;
        return slot;
''',
'''        slot->value = 0;
        slot->highRefreshFraction = 0;
        return slot;
''',"external clear fraction")
patch(reserve,
'''    if (driver->reserves > 0 && driver->reserves != expectedMirror)
        slot->value = mirror;
''',
'''    if (driver->reserves > 0 && driver->reserves != expectedMirror)
    {
        slot->value = mirror;
        slot->highRefreshFraction = 0;
    }
''',"external state update fraction")
patch(reserve,
'''    if (slot != NULL)
        slot->value = value;

    NativeReserves_Mirror(driver, value);
''',
'''    if (slot != NULL)
    {
        slot->value = value;
        if (value == 0)
            slot->highRefreshFraction = 0;
    }

    NativeReserves_Mirror(driver, value);
''',"explicit zero reset")
patch(reserve,
'''void NativeReserves_Decrement(struct Driver *driver, int elapsed)
{
    s32 value;

    if (driver == NULL || elapsed <= 0)
        return;

    value = NativeReserves_Get(driver);
    if (value <= 0)
        return;

    value -= elapsed;
    if (value < 0)
        value = 0;

    NativeReserves_Set(driver, value);
}
''',
'''void NativeReserves_Decrement(struct Driver *driver, int elapsed)
{
    s32 value;

    if (driver == NULL || elapsed <= 0)
        return;

    value = NativeReserves_Get(driver);
    if (value <= 0)
        return;

#if defined(CTR_NATIVE)
    if (Platform_GetHighRefreshMode())
    {
        /* Retail drains 32 reserve units per 30 Hz logic tick = 960/sec.
         * Host clock is ~1000 units/sec; draining its unscaled delta ran
         * ~4.17% faster at unlimited FPS. The coherent fixed-step world
         * consumes 32-unit ticks at 31.25 Hz; the SAME conversion applies.
         * Carry fractional units so 5ms render frames never round to zero
         * or overcharge high-refresh gameplay. 30 FPS remains bit-exact. */
        struct NativeReservesSlot *slot = NativeReserves_Ensure(driver);
        if (slot != NULL)
        {
            const long long scaled =
                (long long)elapsed * 24LL + slot->highRefreshFraction;
            elapsed = (int)(scaled / 25LL);
            slot->highRefreshFraction = (s32)(scaled % 25LL);
        }
    }
#endif
    if (elapsed <= 0)
        return;

    value -= elapsed;
    if (value < 0)
        value = 0;

    NativeReserves_Set(driver, value);
}
''',"scale reserve drain only, preserve 30fps")
patch(fire,
'''// param1 - driver
// param2 - reserves to add
// param3 - add type
// param4 - fire level
void VehFire_Increment(struct Driver *driver, int reserves, u32 type, int fireLevel)
''',
'''/* UI jump-meter rendering runs at monitor FPS, while the coherent world
 * clock updates airborne flags at the original 30 Hz. At 200+ FPS the same
 * airborne->grounded transition used to award the 960-unit hangtime boost
 * once per render, often 6+ times per real landing. Ignore duplicate awards
 * within a single original logic tick, without changing the jump-meter HUD,
 * the display timer or legitimate later jumps/drift boosts. */
#if defined(CTR_NATIVE)
static const struct Driver *s_landingBoostDriver[8];
static u32 s_landingBoostFrame[8];
static u32 s_landingBoostSkipped[8];
static int VehFire_NativeLandingGrantIsDuplicate(
    const struct Driver *driver,int reserves,u32 type)
{
    int i;
    u32 frame;
    if (!driver || !sdata || !sdata->gGT ||
        type != POWER_SLIDE_HANG_TIME || reserves != 960 ||
        driver->jumpMeter < 640 ||
        (driver->actionsFlagSet & ACTION_AIRBORNE) != 0 ||
        (driver->actionsFlagSetPrevFrame & ACTION_AIRBORNE) == 0)
        return 0;
    i=(int)driver->driverID;
    if(i<0 || i>=8)return 0;
    frame=sdata->frameCounter;
    if(s_landingBoostDriver[i]==driver && s_landingBoostFrame[i]==frame)
    {
        /* First duplicate is useful to diagnose, later ones summarized. */
        if(++s_landingBoostSkipped[i]==1 ||
           (s_landingBoostSkipped[i]%64u)==0)
            Platform_Log("[RESERVE FIX] rejected duplicate landing boost id=%d tick=%u repeats=%u\\n",
                i,(unsigned)frame,(unsigned)s_landingBoostSkipped[i]);
        return 1;
    }
    s_landingBoostDriver[i]=driver;
    s_landingBoostFrame[i]=frame;
    return 0;
}
#endif

// param1 - driver
// param2 - reserves to add
// param3 - add type
// param4 - fire level
void VehFire_Increment(struct Driver *driver, int reserves, u32 type, int fireLevel)
''',"landing dedup helper")
# Replace the first actual tab-indented occurrence, not whitespace normalized.
patch(fire,
'''\tstruct GameTracker *gGT = sdata->gGT;
#if defined(CTR_NATIVE)
\tif ((type & FREEZE_RESERVES_ON_TURBO_PAD) != 0 &&
''',
'''\tstruct GameTracker *gGT = sdata->gGT;
#if defined(CTR_NATIVE)
    if (VehFire_NativeLandingGrantIsDuplicate(driver,reserves,type))
        return;
\tif ((type & FREEZE_RESERVES_ON_TURBO_PAD) != 0 &&
''',"early skip duplicate before FX or ghost")

for p in output:
 if output[p]==source[p]:raise RuntimeError("No change: "+str(p))
 if p.read_bytes()!=original[p]:raise RuntimeError("Concurrent file update: "+str(p))
backup=root/"backups"/"reserves_hzfix_20261010"
backup.mkdir(parents=True,exist_ok=True)
for p in output:
 dest=backup/(p.name+".before_"+hashlib.sha256(original[p]).hexdigest()[:12]+".bak")
 if not dest.exists():dest.write_bytes(original[p])
 print("BACKUP",dest)
for p,s in output.items():
 nl="\r\n" if b"\r\n" in original[p] else "\n"
 p.write_bytes(s.replace("\n",nl).encode("utf-8"))
 print("PATCHED",p.name)
print("DONE; HUD UI_Meter.c UNCHANGED; no installed executable modified")
