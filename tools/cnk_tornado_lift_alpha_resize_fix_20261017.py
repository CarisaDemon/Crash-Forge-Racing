from pathlib import Path
import shutil

ROOT = Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
BACKUP = ROOT / "audits" / "CNK_Tornado_LiftAlphaScale_Before_20261017"
changes={}

def change(rel, old, new):
    p=ROOT/rel
    if p not in changes: changes[p]=p.read_text(encoding="utf-8")
    n=changes[p].count(old)
    if n != 1: raise RuntimeError(f"Anchor count={n}: {rel} old={old[:120]!r}")
    changes[p]=changes[p].replace(old,new,1)
    print("PATCH",rel)

change("game/231/RB_Warpball.c",
"""    int tornadoGroundY;
    int lastLoggedStage;""",
"""    int tornadoGroundY;
    /* Keep vertical velocity between physics frames. The original code
     * recreated it from a ground-reset velocity each tick (observed 60-75),
     * resulting in 0 real elevation after 3s. */
    int liftVelocityY;
    int lastLoggedStage;""")

change("game/231/RB_Warpball.c",
"""    state->lastLoggedStage = 0;
    d->posPrev.x = state->startPosX;""",
"""    state->lastLoggedStage = 0;
    state->liftVelocityY = d->velocity.y > 0 ? d->velocity.y : 0;
    d->posPrev.x = state->startPosX;""")

change("game/231/RB_Warpball.c",
"""    difference = (int)diff64;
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
        velocityY = desiredSpeed;""",
"""    difference = (int)diff64;
    desiredSpeed = difference / 15;
    if (desiredSpeed > CNK_TORNADO_CAPTURE_SPEED_UP)
        desiredSpeed = CNK_TORNADO_CAPTURE_SPEED_UP;
    if (desiredSpeed < CNK_TORNADO_CAPTURE_SPEED_DOWN)
        desiredSpeed = CNK_TORNADO_CAPTURE_SPEED_DOWN;
    accelerationLimit = CNK_TORNADO_CAPTURE_LIFT_FORCE * elapsedMS;

    /* Persist the physical upward force over the grab. In the old build
     * PhysLinear/ConvertSpeedToVec reconstructed velocity.y every frame and
     * ground collision brought it back to ~0; acceleration never accumulated.
     * All position changes still happen through CTR moved/fixed collision. */
    velocityY = capture->liftVelocityY;
    if (desiredSpeed - velocityY > accelerationLimit)
        velocityY += accelerationLimit;
    else if (desiredSpeed - velocityY < -accelerationLimit)
        velocityY -= accelerationLimit;
    else
        velocityY = desiredSpeed;
    capture->liftVelocityY = velocityY;""")

change("game/231/RB_Warpball.c",
"""        Platform_Log("[CNK TORNADO QA] LIFT_RISING driver=%d altitude=%d velocityY=%d\\n",
            d->driverID, (d->posCurr.y - capture->startPosY) >> 8, velocityY);""",
"""        Platform_Log("[CNK TORNADO QA] LIFT_RISING driver=%d altitude=%d velocityY=%d targetAltitude=%d\\n",
            d->driverID, (d->posCurr.y - capture->startPosY) >> 8,
            velocityY, desiredHeight >> 8);""")

change("game/231/RB_Warpball.c",
"""        Platform_Log("[CNK TORNADO QA] LIFT_FLOAT driver=%d altitude=%d velocityY=%d\\n",
            d->driverID, (d->posCurr.y - capture->startPosY) >> 8, velocityY);""",
"""        Platform_Log("[CNK TORNADO QA] LIFT_FLOAT driver=%d altitude=%d velocityY=%d targetAltitude=%d\\n",
            d->driverID, (d->posCurr.y - capture->startPosY) >> 8,
            velocityY, desiredHeight >> 8);""")

change("platform/native_obj.c",
"""    /* Approx 3.1x the previous QA size so a kart can visibly fit inside
     * the funnel. Modifies this CNK effect alone, NEVER the retail Warp Orb. */
    c->mesh.userScale = 0.59f;""",
"""    /* 20% smaller than prior QA (0.59 -> 0.47). CNK-only visual,
     * with no modifications to retail Warp Orb or racer models. */
    c->mesh.userScale = 0.47f;
    /* CNK original texture is 'tornadoadd.png': ADDITIVE blending keeps
     * the dark/black texels invisible instead of drawing dark opaque borders.
     * This tag is consumed only by this OBJ's primitive packets. */
    c->mesh.additiveEffect = 1;""")

change("include/platform/native_obj.h",
"""    float userScale;
    float userOffset[3];""",
"""    float userScale;
    float userOffset[3];
    /* Standalone CNK Tornado additive texture, not regular OBJ materials. */
    unsigned char additiveEffect;""")

change("game/RenderBucket/RenderBucket_QueueExecute.c",
"""            p->pad2 = 0;
            setPolyGT3(p);
            CtrGpu_WritePackedXY(&p->x0, projectedSxy[0]);""",
"""            p->pad2 = 0;
            setPolyGT3(p);
#if defined(CTR_NATIVE)
            if (mesh->additiveEffect)
            {
                /* Original CNK TornadoAdd uses additive transparency.
                 * Opaque B3 ignores the PNG's soft alpha and made almost
                 * black texels appear as dark outlines. PSX ABR=1 additive
                 * leaves black invisible while keeping its bright gusts.
                 * Never applies to another OBJ or the CTR Warp Orb. */
                p->tpage = 0x20;
                setSemiTrans(p, 1);
            }
#endif
            CtrGpu_WritePackedXY(&p->x0, projectedSxy[0]);""")

for p in changes:
    b=BACKUP/p.relative_to(ROOT)
    if not b.is_file():raise RuntimeError("Missing backup "+str(b))
for p,text in changes.items():
    p.write_text(text,encoding="utf-8",newline="")
print("SUCCESS",len(changes),"source files edited; backups:",BACKUP)
