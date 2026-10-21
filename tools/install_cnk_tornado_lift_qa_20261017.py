from pathlib import Path
import shutil

ROOT = Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
BACKUP = ROOT / "audits" / "CNK_Tornado_GrabLift_Before_20261017"
edits = {}
def patch(rel, old, new):
    p = ROOT / rel
    if rel not in edits:
        edits[rel] = p.read_text(encoding="utf-8")
    data = edits[rel]
    count = data.count(old)
    if count != 1:
        raise RuntimeError(f"PATCH FAILED {rel}: matching anchors={count}; anchor={old[:110]!r}")
    edits[rel] = data.replace(old, new, 1)
    print("PATCHED", rel)

patch("platform/native_obj.c",
"""    /* CNK's source units are much larger than CTR item scale.
     * Leave original geometry intact; only adjust native display scale. */
    c->mesh.userScale = 0.19f;""",
"""    /* Approx 3.1x the previous QA size so a kart can visibly fit inside
     * the funnel. Modifies this CNK effect alone, NEVER the retail Warp Orb. */
    c->mesh.userScale = 0.59f;""")

patch("include/functions.h",
"""void RB_Warpball_TurnAround(struct Thread *t);
""",
"""void RB_Warpball_TurnAround(struct Thread *t);
#if defined(CTR_NATIVE)
/* Physical CNK Tornado capture: takes real dt and modifies upward velocity
 * before player or bot collision/translation. No instant position teleports. */
int RB_CNKTornado_TickLiftVelocity(struct Driver *d, int velocityY, int elapsedMS);
#endif
""")

physics = r"""
/* Separate per-racer capture state. Do NOT store in Player1, the Warp Orb,
 * or recycled kart state: the leader may be a human OR a bot. */
enum
{
    CNK_TORNADO_CAPTURE_MS = 3000,         /* original CNK tornado.csv */
    CNK_TORNADO_CAPTURE_LIFT_FORCE = 30,   /* original CNK tornado.csv */
    CNK_TORNADO_CAPTURE_RISE_MS = 1350,
    CNK_TORNADO_CAPTURE_HEIGHT_FP8 = 470 * 256,
    CNK_TORNADO_CAPTURE_SPEED_UP = 0x2900,
    CNK_TORNADO_CAPTURE_SPEED_DOWN = -0x1500
};

struct CNKTornadoCapture
{
    struct Driver *victim;
    int ageMS;
    int startPosY;
    int lastLoggedStage;
};

static struct CNKTornadoCapture s_cnkTornadoCapture[8];

static struct CNKTornadoCapture *RB_CNKTornado_CaptureFor(struct Driver *d)
{
    struct CNKTornadoCapture *state;
    if (d == NULL || d->driverID >= 8 || sdata == NULL ||
        sdata->gGT == NULL || sdata->gGT->drivers[d->driverID] != d)
        return NULL;
    state = &s_cnkTornadoCapture[d->driverID];
    if (state->victim != d || state->ageMS >= CNK_TORNADO_CAPTURE_MS)
        return NULL;
    if (d->kartState == KS_MASK_GRABBED ||
        (d->actionsFlagSet & ACTION_RACE_FINISHED) != 0)
    {
        state->victim = NULL;
        return NULL;
    }
    return state;
}

static void RB_CNKTornado_BeginCapture(struct Driver *d)
{
    struct CNKTornadoCapture *state;
    if (d == NULL || d->driverID >= 8) return;
    state = &s_cnkTornadoCapture[d->driverID];
    state->victim = d;
    state->ageMS = 0;
    state->startPosY = d->posCurr.y;
    state->lastLoggedStage = 0;
    Platform_LogWarn("[CNK TORNADO QA] CAPTURE_BEGIN driver=%d bot=%d startY=%d liftMS=%d sourceForce=%d\n",
        d->driverID, (d->actionsFlagSet & ACTION_BOT) != 0,
        state->startPosY, CNK_TORNADO_CAPTURE_MS, CNK_TORNADO_CAPTURE_LIFT_FORCE);
}

/* This acts on velocity in the existing physical movement/collision solver.
 * Cubic ease-in/out defines the target altitude, while a limited vertical
 * force moves the kart there. Collision, gravity, and camera remain native.
 * Capture lasts 3s (CNK), then the kart falls under regular gravity.
 * Using elapsedMS rather than 30Hz frames works at 200Hz/Unlimited. */
int RB_CNKTornado_TickLiftVelocity(struct Driver *d, int velocityY, int elapsedMS)
{
    struct CNKTornadoCapture *capture = RB_CNKTornado_CaptureFor(d);
    int age, rise, desiredHeight, difference, desiredSpeed, accelerationLimit;
    int64_t diff64;
    if (capture == NULL || elapsedMS <= 0) return velocityY;
    if (elapsedMS > 64) elapsedMS = 64;
    age = capture->ageMS + elapsedMS;
    if (age >= CNK_TORNADO_CAPTURE_MS)
    {
        capture->ageMS = CNK_TORNADO_CAPTURE_MS;
        capture->victim = NULL;
        Platform_LogWarn("[CNK TORNADO QA] CAPTURE_RELEASE driver=%d altitude=%d ms=%d\n",
            d->driverID, (d->posCurr.y - capture->startPosY) >> 8,
            age);
        return velocityY;
    }
    capture->ageMS = age;
    rise = age < CNK_TORNADO_CAPTURE_RISE_MS ?
        age : CNK_TORNADO_CAPTURE_RISE_MS;
    /* 3t^2 - 2t^3 smoothstep; 64bit prevents overflow in fixed point. */
    desiredHeight = (int)((int64_t)CNK_TORNADO_CAPTURE_HEIGHT_FP8 *
        rise * rise * (3 * CNK_TORNADO_CAPTURE_RISE_MS - 2 * rise) /
        ((int64_t)CNK_TORNADO_CAPTURE_RISE_MS *
         CNK_TORNADO_CAPTURE_RISE_MS * CNK_TORNADO_CAPTURE_RISE_MS));
    diff64 = (int64_t)capture->startPosY + desiredHeight - d->posCurr.y;
    if (diff64 > 500000) diff64 = 500000;
    if (diff64 < -500000) diff64 = -500000;
    difference = (int)diff64;
    desiredSpeed = difference / 15;
    if (desiredSpeed > CNK_TORNADO_CAPTURE_SPEED_UP)
        desiredSpeed = CNK_TORNADO_CAPTURE_SPEED_UP;
    if (desiredSpeed < CNK_TORNADO_CAPTURE_SPEED_DOWN)
        desiredSpeed = CNK_TORNADO_CAPTURE_SPEED_DOWN;
    accelerationLimit = CNK_TORNADO_CAPTURE_LIFT_FORCE * elapsedMS;
    if (desiredSpeed - velocityY > accelerationLimit)
        velocityY += accelerationLimit;
    else if (desiredSpeed - velocityY < -accelerationLimit)
        velocityY -= accelerationLimit;
    else
        velocityY = desiredSpeed;
    if (age > 400 && capture->lastLoggedStage == 0)
    {
        capture->lastLoggedStage = 1;
        Platform_Log("[CNK TORNADO QA] LIFT_RISING driver=%d altitude=%d velocityY=%d\n",
            d->driverID, (d->posCurr.y - capture->startPosY) >> 8, velocityY);
    }
    else if (age > 1700 && capture->lastLoggedStage == 1)
    {
        capture->lastLoggedStage = 2;
        Platform_Log("[CNK TORNADO QA] LIFT_FLOAT driver=%d altitude=%d velocityY=%d\n",
            d->driverID, (d->posCurr.y - capture->startPosY) >> 8, velocityY);
    }
    return velocityY;
}
"""
patch("game/231/RB_Warpball.c",
"static const s16 s_warpballParticleHeight = 0xff;\n\n#if defined(CTR_NATIVE)\nenum",
"static const s16 s_warpballParticleHeight = 0xff;\n\n#if defined(CTR_NATIVE)\n"+physics+"\nenum")

carry = r"""
/* Unlike CTR's Orb impact, CNK holds the victim for the complete 3-second
 * lift. Tornado follows the rising kart and keeps spinning until release,
 * then plays its own fizzle. No position writes to the victim. */
static void RB_Warpball_TornadoCarryTick(struct Thread *t)
{
    struct TrackerWeapon *tw = t->object;
    struct Instance *inst = t->inst;
    struct Driver *driver = tw->driverTarget;
    struct CNKTornadoCapture *capture = RB_CNKTornado_CaptureFor(driver);
    int elapsedMS = sdata->gGT->elapsedTimeMS;
    if (capture == NULL || driver == NULL || driver->instSelf == NULL)
    {
        RB_Warpball_Death(t);
        return;
    }
    if (elapsedMS < 0) elapsedMS = 0;
    if (elapsedMS > 64) elapsedMS = 64;
    tw->framesSeekTargetTnt += elapsedMS;
    inst->matrix.t[0] = driver->posCurr.x >> 8;
    inst->matrix.t[2] = driver->posCurr.z >> 8;
    /* Funnel base trails behind kart height rather than jumping with it. */
    inst->matrix.t[1] = (capture->startPosY >> 8) +
        ((driver->posCurr.y - capture->startPosY) >> 9);
    RB_Warpball_TornadoVisualTransform(inst,
        tw->framesSeekTargetTnt, 0x1000);
}
"""
patch("game/231/RB_Warpball.c",
"}\n#endif\n\nstatic void RB_Warpball_AdvanceStraight",
"}\n"+carry+"\n#endif\n\nstatic void RB_Warpball_AdvanceStraight")

patch("game/231/RB_Warpball.c",
"""		if (age >= 667)
		{""",
"""		/* Original CNK tornado.csv: 1000ms fizzle time. */
		if (age >= 1000)
		{""")

patch("game/231/RB_Warpball.c",
"""		    ((667 - age) * 0x1000) / 667);""",
"""		    ((1000 - age) * 0x1000) / 1000);""")

hit_old = """			if (damaged)
			{
				if ((hitDriver->actionsFlagSet & ACTION_BOT) != 0)
				{
					/* Bot spin runs through its own AI physics, not the
					 * player's VehPhysProc callbacks. ~2.3s at 30Hz. */
					if (hitDriver->botData.aiPhysics.squishCooldown < 0x360)
						hitDriver->botData.aiPhysics.squishCooldown = 0x360;
				}
				else
					VehPhysProc_CNKTornadoMarkSpin(hitDriver);
			}
			NativeAudio_CNKTornadoPlay(1);
"""
hit_new = """			if (damaged)
			{
				/* Separate CNK grab/throw stage. The victim rises by
				 * applied force, not by instantly teleporting posCurr. */
				RB_CNKTornado_BeginCapture(hitDriver);
				if ((hitDriver->actionsFlagSet & ACTION_BOT) != 0)
				{
					/* 30Hz AI spin cooldown of roughly 3.0 sec. */
					if (hitDriver->botData.aiPhysics.squishCooldown < 0x560)
						hitDriver->botData.aiPhysics.squishCooldown = 0x560;
				}
				else
					VehPhysProc_CNKTornadoMarkSpin(hitDriver);
			}
			NativeAudio_CNKTornadoPlay(1);
"""
patch("game/231/RB_Warpball.c",hit_old,hit_new)

patch("game/231/RB_Warpball.c",
"""			if (tw->driverParent != NULL)
				tw->driverParent->instBombThrow = NULL;
			RB_Warpball_Death(t);
			return;
		}
#endif
		if (hitDriver != tw->driverParent)""",
"""			if (tw->driverParent != NULL)
				tw->driverParent->instBombThrow = NULL;
			if (damaged)
			{
				/* Keep effect alive around lifted kart until it is dropped. */
				tw->framesSeekTargetTnt = 0;
				ThTick_SetAndExec(t, &RB_Warpball_TornadoCarryTick);
			}
			else
				RB_Warpball_Death(t);
			return;
		}
#endif
		if (hitDriver != tw->driverParent)""")

patch("game/Vehicle/VehPhysForce.c",
"""	driver->velocity.z = CTR_MipsAddLo(driver->velocity.z, driver->accel.z);
	driver->velocity.y = CTR_MipsAddLo(driver->velocity.y, driver->accel.y);
}""",
"""	driver->velocity.z = CTR_MipsAddLo(driver->velocity.z, driver->accel.z);
	driver->velocity.y = CTR_MipsAddLo(driver->velocity.y, driver->accel.y);
#if defined(CTR_NATIVE)
	/* Gameplay physics (not visual Y offset). Collision sweeps this
	 * velocity before it moves the kart, including at high refresh. */
	driver->velocity.y = RB_CNKTornado_TickLiftVelocity(
	    driver, driver->velocity.y, sdata->gGT->elapsedTimeMS);
#endif
}""")

patch("game/BOTS.c",
"""	if (botDriver->botData.aiPhysics.speedY < -0x5000)
	{
		botDriver->botData.aiPhysics.speedY = -0x5000;
	}

	botDriver->botData.positionBackup.y =""",
"""	if (botDriver->botData.aiPhysics.speedY < -0x5000)
	{
		botDriver->botData.aiPhysics.speedY = -0x5000;
	}

#if defined(CTR_NATIVE)
	/* Bots have their own Y integrator. Apply the SAME CNK lift force
	 * before vertical integration, so bot leaders rise smoothly too. */
	botDriver->botData.aiPhysics.speedY = RB_CNKTornado_TickLiftVelocity(
	    botDriver, botDriver->botData.aiPhysics.speedY, elapsedMilliseconds);
#endif

	botDriver->botData.positionBackup.y =""")

patch("game/Vehicle/VehPhysProc.c",
"""	/* 2.30s versus fire's 2.00s; visibly faster spin than drift/fire. */
	CNK_TORNADO_SPIN_NO_INPUT_TIMER = 0x8a0,""",
"""	/* CNK file specifies a 3000ms grab/lift, including faster spin. */
	CNK_TORNADO_SPIN_NO_INPUT_TIMER = 3000,""")

# The patch's state must be all-or-nothing. Backups already exist from
# the authorized test source tree. Never touch the launcher-linked game.
for rel in edits:
    backup = BACKUP / rel
    if not backup.is_file():
        raise RuntimeError(f"Expected authorized backup missing {backup}")
for rel, content in edits.items():
    (ROOT / rel).write_text(content, encoding="utf-8", newline="")
print("SUCCESS", len(edits), "files edited; original backup", BACKUP)
