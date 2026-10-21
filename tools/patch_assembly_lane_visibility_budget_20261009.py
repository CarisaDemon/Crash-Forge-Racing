from pathlib import Path
import shutil

ROOT = Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
BACKUP = ROOT / "backups" / "assembly_lane_visibility_budget_20261009"
targets = {
    "queue": ROOT / "game" / "RenderBucket" / "RenderBucket_QueueExecute.c",
    "mem": ROOT / "game" / "MAIN" / "MainInit.c",
    "clip": ROOT / "game" / "RenderBucket" / "assembly_lane_clip.inc",
}
before = {k: p.read_text(encoding="utf-8").replace("\r\n", "\n") for k, p in targets.items()}
after = dict(before)

def replace_once(key, old, new):
    count = after[key].count(old)
    expected = 2 if key == "clip" and "ctx->primMem->cursor+bytes" in old else 1
    if count != expected:
        raise RuntimeError(f"{key}: expected {expected} anchor(s), found {count}: {old[:100]!r}")
    after[key] = after[key].replace(old, new, expected)

replace_once(
    "queue",
    "\tRenderBucket_ProjectFrameBounds(frame, nextFrame, pb, projectionMvp, &bounds, &geomScreenHalf);\n",
    """#if defined(CTR_NATIVE)
    if (inst != NULL && inst->model != NULL &&
        !strcmp(inst->model->name, "assembly_lane"))
    {
        /* Assembly Lane covers tens of thousands of world units. The retail
         * 1016-unit frame bbox cannot represent it. If we cull the entire
         * mesh by that small bbox, large visible road sections disappear.
         *
         * This special OBJ path clips every face against the real camera
         * frustum and writes directly into the camera's OT. It needs no
         * private per-Instance OT allocation and must always be queued. */
        idpp->depthOffset[0] = 0;
        idpp->depthOffset[1] = 0;
        idpp->otRangeNormal = NULL;
        idpp->otRangeSecondary = NULL;
        *instFlags |= RB_INSTANCE_SKIP_OT_RANGE;
        return 1;
    }
#endif

\tRenderBucket_ProjectFrameBounds(frame, nextFrame, pb, projectionMvp, &bounds, &geomScreenHalf);
"""
)
replace_once(
    "mem",
    """\tif (size > 0) size *= 8;
#endif
""",
    """\tif (size > 0) size *= 8;
    /* The Assembly Lane prototype occupies a much larger visible world
     * than Crash Cove. Reserve enough space for clipped faces and nearby
     * karts without silently truncating the track's drawing packets.
     * Two 2-MiB buffers fit the 32-MiB native mempack arena. */
    if (gGT->levelID == CRASH_COVE &&
        (gGT->gameMode1 & TIME_TRIAL) != 0 &&
        size < 0x200000)
        size = 0x200000;
#endif
"""
)
replace_once(
    "clip",
    """    /* Camera rotation and perspective are now separate. Identity GTE
       consumes clipped camera-space points, no s16 world-coordinate overflow. */
    MATRIX identity={0};
""",
    """    /* Set the viewport explicitly: QueueDraw bypasses the retail one-OBJ
     * bounding-box projection for this giant static world. */
    gte_SetGeomOffset(ctx->pb->rect.w >> 1, ctx->pb->rect.h >> 1);
    gte_SetGeomScreen(ctx->pb->distanceToScreen_PREV);

    /* Camera rotation and perspective are now separate. Identity GTE
       consumes clipped camera-space points, no s16 world-coordinate overflow. */
    MATRIX identity={0};
"""
)
replace_once(
    "clip",
    "    for (int i=0; i<mesh->triangleCount; ++i)\n",
    "    unsigned int submittedFaces=0;\n    unsigned int cameraVisibleFaces=0;\n    for (int i=0; i<mesh->triangleCount; ++i)\n"
)
replace_once(
    "clip",
    "        if (count<3) continue;\n",
    "        if (count<3) continue;\n        ++cameraVisibleFaces;\n"
)
replace_once(
    "clip",
    """                if ((char *)ctx->primMem->cursor+bytes >=
                    (char *)ctx->primMem->guardEnd) return;
""",
    """                if ((char *)ctx->primMem->cursor+bytes >=
                    (char *)ctx->primMem->guardEnd)
                {
                    static unsigned int warnings=0;
                    if (warnings++ < 6)
                        Platform_Log("[CTR AssemblyLane] PRIMMEM_FULL: face=%d submitted=%u cap=%u\\n",
                                     i, submittedFaces, ctx->primMem->capacityBytes);
                    return;
                }
"""
)
# The same capacity check is used once for textured and once for plain faces.
# The previous anchor occurs twice; replacing them one-by-one is intentional.
replace_once(
    "clip",
    """                RenderBucket_LinkPrimRaw(
                    ot,packet,((u32)(sizeof(*packet)/sizeof(u32)-1))<<24);
                ctx->primMem->cursor=(char *)packet+bytes;
""",
    """                RenderBucket_LinkPrimRaw(
                    ot,packet,((u32)(sizeof(*packet)/sizeof(u32)-1))<<24);
                ctx->primMem->cursor=(char *)packet+bytes;
                ++submittedFaces;
"""
)
replace_once(
    "clip",
    """                RenderBucket_LinkPrimRaw(ot,p,0x06000000);
                ctx->primMem->cursor=(char *)p+bytes;
""",
    """                RenderBucket_LinkPrimRaw(ot,p,0x06000000);
                ctx->primMem->cursor=(char *)p+bytes;
                ++submittedFaces;
"""
)
replace_once(
    "clip",
    """        }
    }
}
#endif /* CTR_NATIVE */
""",
    """        }
    }
    if (assemblyDrawCount==1 || (assemblyDrawCount%250)==0)
        Platform_Log("[CTR AssemblyLane] face clip: frame=%u candidates=%u submitted=%u total=%d prim_capacity=%u\\n",
                     assemblyDrawCount, cameraVisibleFaces, submittedFaces,
                     mesh->triangleCount, ctx->primMem->capacityBytes);
}
#endif /* CTR_NATIVE */
"""
)

BACKUP.mkdir(parents=True, exist_ok=True)
for key, p in targets.items():
    shutil.copy2(p, BACKUP / p.name)
for key, p in targets.items():
    p.write_text(after[key], encoding="utf-8", newline="")
    print(f"PATCHED {p}: {len(before[key])} -> {len(after[key])} chars")
print("BACKUP", BACKUP)
