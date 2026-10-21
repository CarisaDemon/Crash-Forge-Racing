from pathlib import Path
import shutil

ROOT = Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
TEST = Path(r"C:\Crash Team Racing\Crash Forge Racing Test")
BACKUP = ROOT / "audits" / "CNK_Tornado_GroundHold_Winding_Before_20261017"
changes = {}

def patch(path, old, new):
    path = Path(path)
    if path not in changes:
        changes[path] = path.read_text(encoding="utf-8")
    n = changes[path].count(old)
    if n != 1:
        raise RuntimeError(f"Expected 1 marker, got {n}: {path} {old[:96]!r}")
    changes[path] = changes[path].replace(old, new, 1)
    print("PATCH",path.name)

warp = ROOT / "game" / "231" / "RB_Warpball.c"
bot = ROOT / "game" / "BOTS.c"
physics = ROOT / "game" / "Vehicle" / "VehPhysForce.c"
head = ROOT / "include" / "functions.h"
model = TEST / "assets" / "cnk_tornado" / "model.obj"
exporter = TEST / "debug" / "CNK_Tornado_IGBResearch" / "export_cnk_tornado_mesh.py"

patch(warp,
    """    int startPosY;
    int lastLoggedStage;""",
    """    int startPosY;
    int startPosX;
    int startPosZ;
    int tornadoGroundY;
    int lastLoggedStage;""")

patch(warp,
    """static void RB_CNKTornado_BeginCapture(struct Driver *d)
{""",
    """/* Only active on victims actually grabbed by the new CNK Tornado.
 * Never affects idle racers or the original CTR Warp Orb. */
int RB_CNKTornado_IsCapturing(struct Driver *d)
{
    return RB_CNKTornado_CaptureFor(d) != NULL;
}

/* Lock the victim to its exact X/Z at impact, with the original collision
 * solver still responsible for movement in Y. This removes forward momentum
 * as soon as the Tornado grabs the kart, including at 200+ FPS. */
void RB_CNKTornado_HoldHorizontal(struct Driver *d)
{
    struct CNKTornadoCapture *c = RB_CNKTornado_CaptureFor(d);
    if (c == NULL) return;

    d->posCurr.x = c->startPosX;
    d->posCurr.z = c->startPosZ;
    d->velocity.x = 0;
    d->velocity.z = 0;
    d->accel.x = 0;
    d->accel.z = 0;
    d->xSpeed = 0;
    d->zSpeed = 0;
    d->baseSpeed = 0;
    d->speedApprox = 0;
    d->speed = 0;
    d->forwardAccelImpulse = 0;
    d->forwardAccelVector.x = 0;
    d->forwardAccelVector.z = 0;

    if ((d->actionsFlagSet & ACTION_BOT) != 0)
    {
        d->botData.aiPhysics.speedLinear = 0;
        /* Bot position = AI positionBackup + AI velocity offset. Keep the
         * integrator synchronized so there is no snap on release. */
        d->botData.positionBackup.x =
            c->startPosX - d->botData.aiPhysics.velocity.x;
        d->botData.positionBackup.z =
            c->startPosZ - d->botData.aiPhysics.velocity.z;
    }
}

static void RB_CNKTornado_BeginCapture(struct Driver *d)
{""")

patch(warp,
    """    state->startPosY = d->posCurr.y;
    state->lastLoggedStage = 0;""",
    """    state->startPosY = d->posCurr.y;
    state->startPosX = d->posCurr.x;
    state->startPosZ = d->posCurr.z;
    /* Anchor the tornado funnel to the track, never to the kart as it
     * rises. quadBlockHeight is the ground under the victim (24.8). */
    state->tornadoGroundY = d->posCurr.y >> 8;
    if (d->underDriver != NULL && d->quadBlockHeight <= d->posCurr.y &&
        d->posCurr.y - d->quadBlockHeight < (600 << 8))
        state->tornadoGroundY = d->quadBlockHeight >> 8;
    state->lastLoggedStage = 0;
    d->posPrev.x = state->startPosX;
    d->posPrev.z = state->startPosZ;
    RB_CNKTornado_HoldHorizontal(d);
    Platform_Log("[CNK TORNADO QA] HOLD_GROUND driver=%d x=%d z=%d groundY=%d\\n",
        d->driverID, state->startPosX >> 8, state->startPosZ >> 8,
        state->tornadoGroundY);""")

patch(warp,
    """    if (capture == NULL || elapsedMS <= 0) return velocityY;
    if (elapsedMS > 64) elapsedMS = 64;""",
    """    if (capture == NULL) return velocityY;
    /* Freeze X/Z before collision integration without changing the vertical
     * lift force or ordinary gravity after release. */
    RB_CNKTornado_HoldHorizontal(d);
    if (elapsedMS <= 0) return velocityY;
    if (elapsedMS > 64) elapsedMS = 64;""")

patch(warp,
    """/* Unlike CTR's Orb impact, CNK holds the victim for the complete 3-second
 * lift. Tornado follows the rising kart and keeps spinning until release,
 * then plays its own fizzle. No position writes to the victim. */""",
    """/* Unlike CTR's Orb impact, CNK holds the victim for the complete 3-second
 * lift. The funnel remains grounded at the impact point while the kart
 * rises in its own Y-only physics. It fades out after releasing the kart. */""")

patch(warp,
    """    inst->matrix.t[0] = driver->posCurr.x >> 8;
    inst->matrix.t[2] = driver->posCurr.z >> 8;
    /* Funnel base trails behind kart height rather than jumping with it. */
    inst->matrix.t[1] = (capture->startPosY >> 8) +
        ((driver->posCurr.y - capture->startPosY) >> 9);""",
    """    /* Grounded funnel: fixed X/Z and constant floor Y for the entire
     * capture, even if the kart is hundreds of units above it. */
    inst->matrix.t[0] = capture->startPosX >> 8;
    inst->matrix.t[2] = capture->startPosZ >> 8;
    inst->matrix.t[1] = capture->tornadoGroundY;""")

patch(head,
    """int RB_CNKTornado_TickLiftVelocity(struct Driver *d, int velocityY, int elapsedMS);""",
    """int RB_CNKTornado_TickLiftVelocity(struct Driver *d, int velocityY, int elapsedMS);
int RB_CNKTornado_IsCapturing(struct Driver *d);
void RB_CNKTornado_HoldHorizontal(struct Driver *d);""")

patch(physics,
    """void VehPhysForce_TranslateMatrix(struct Thread *thread, struct Driver *driver)
{
\tstruct Instance *inst = thread->inst;

\tVehPhysForce_TranslateMatrix_UpdateSquashStretch""",
    """void VehPhysForce_TranslateMatrix(struct Thread *thread, struct Driver *driver)
{
\tstruct Instance *inst = thread->inst;

#if defined(CTR_NATIVE)
\t/* End-of-step lock prevents extra horizontal motion from surface
\t * collisions or the bot AI before updating kart visuals/camera. */
\tRB_CNKTornado_HoldHorizontal(driver);
#endif

\tVehPhysForce_TranslateMatrix_UpdateSquashStretch""")

patch(bot,
    """\tint navFrameFlags = navFrameCurr->flags;
\tint navFrameSpecialBits = navFrameCurr->specialBits;""",
    """#if defined(CTR_NATIVE)
\tif (RB_CNKTornado_IsCapturing(botDriver))
\t{
\t\t/* AI advancement is separate from the human physics solver:
\t\t * stop following navigation frames while the Tornado lifts it. */
\t\tbotDriver->botData.aiPhysics.speedLinear = 0;
\t\tbotDriver->botData.navProgressRemainder = 0;
\t\tdeltaPosThisFrame = 0;
\t}
#endif

\tint navFrameFlags = navFrameCurr->flags;
\tint navFrameSpecialBits = navFrameCurr->specialBits;""")

# The IGB mesh was transformed Z-up -> Y-up with a rotation of determinant
# +1. Its exporter inverted the triangle order unnecessarily: measuring
# face normals showed 155/156 triangles pointing INTO the tornado.
data = model.read_text(encoding="ascii")
if "o cnk_tornado_top" not in data:
    raise RuntimeError("Incorrect model: not standalone CNK Tornado")
out_lines = []
faces = 0
for line in data.splitlines():
    if line.startswith("f "):
        tokens = line.split()
        if len(tokens) != 4:
            raise RuntimeError("Unexpected OBJ nontriangle face")
        out_lines.append("f " + " ".join((tokens[1], tokens[3], tokens[2])))
        faces += 1
    else:
        out_lines.append(line)
if faces != 156:
    raise RuntimeError(f"Unexpected tornado face count {faces}")
changes[model] = "\n".join(out_lines) + "\n"
print("WINDING corrected",faces,"triangles",model)

patch(exporter,
    """        # flip winding to preserve outward faces after axis conversion
        f.write(f"f {a+1}/{a+1} {c+1}/{c+1} {b+1}/{b+1}\\n")""",
    """        # Z-up to Y-up is a proper rotation (determinant +1).
        # Preserve winding: the old swap inverted 155/156 funnel normals.
        f.write(f"f {a+1}/{a+1} {b+1}/{b+1} {c+1}/{c+1}\\n")""")

# Validate all markers first, make isolated backups, then commit edits.
for p in changes:
    if p.is_relative_to(ROOT):
        destination = BACKUP / p.relative_to(ROOT)
    elif p.is_relative_to(TEST):
        destination = BACKUP / "test" / p.relative_to(TEST)
    else:
        raise RuntimeError(f"Unexpected path outside test+source: {p}")
    destination.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(p, destination)
for p,txt in changes.items():
    p.write_text(txt, encoding="ascii" if p==model else "utf-8", newline="")
print("SUCCESS",len(changes),"files. Backups at",BACKUP)
