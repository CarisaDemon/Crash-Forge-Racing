"""Assembly Lane-only angle visibility and offroad fall recovery.
No runtime / other track / general renderer setting is changed.
"""
from pathlib import Path
from datetime import datetime
import shutil

root = Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
targets = {
    "clip": root / "game" / "RenderBucket" / "assembly_lane_clip.inc",
    "coll": root / "game" / "COLL.c",
    "obj": root / "platform" / "native_obj.c",
}
source = {key: path.read_text(encoding="utf-8") for key,path in targets.items()}
edited = dict(source)

def once(which, old, new):
    count=edited[which].count(old)
    if count != 1:
        raise RuntimeError(f"{which} expected 1 match, found {count}: {old[:90]!r}")
    edited[which]=edited[which].replace(old,new,1)

once("clip", """    const s64 determinant=
        (s64)view->m[0][0]*((s64)view->m[1][1]*view->m[2][2]-(s64)view->m[1][2]*view->m[2][1])
       -(s64)view->m[0][1]*((s64)view->m[1][0]*view->m[2][2]-(s64)view->m[1][2]*view->m[2][0])
       +(s64)view->m[0][2]*((s64)view->m[1][0]*view->m[2][1]-(s64)view->m[1][1]*view->m[2][0]);

""", "")
once("clip", """            if (area==0.0 || (determinant!=0 && ((area>0.0)==(determinant>0))))
                continue;""", """            /* Unlike a kart, a large static level has floors, ramps and thin
             * barriers whose back sides must remain visible when the camera
             * changes elevation or crosses a surface. The legacy OBJ NCLIP
             * rejection could hide a full stretch of track at some angles.
             * Only reject zero-area triangles; the camera frustum and PSY-X
             * depth buffer already constrain the visible surface. */
            if (area == 0.0)
                continue;""")
once("coll", """#if defined(CTR_NATIVE)
	/* The temporary TT shell still owns Crash Cove's BSP bounds. Those bounds
	   are meaningless for Assembly Lane and can request a mask grab even while
	   the kart is standing on valid custom geometry. */
	if (!NativeObj_CustomTrack_IsActive() &&
	    d->posCurr.y < CTR_MipsSll(CTR_MipsSubLo(level->ptr_mesh_info->bspRoot->box.min.y, 0x40), 8))
#else
	if (d->posCurr.y < CTR_MipsSll(CTR_MipsSubLo(level->ptr_mesh_info->bspRoot->box.min.y, 0x40), 8))
#endif""", """#if defined(CTR_NATIVE)
    /* Assembly Lane's original N-Gage mesh is independent of Crash Cove's
     * retail BSP, whose kill bound cannot be used as a track floor.
     * At 1x native scale its lowest OBJ vertex is around Y=-147.
     * If the kart leaves a driveable surface and drops below -256, request
     * the normal mask grab and custom spawn rather than falling forever.
     * A valid floor hit always keeps the driver far above this cutoff. */
    if (NativeObj_CustomTrack_IsActive()
            ? d->posCurr.y < CTR_MipsSll(-256, 8)
            : d->posCurr.y < CTR_MipsSll(CTR_MipsSubLo(level->ptr_mesh_info->bspRoot->box.min.y, 0x40), 8))
#else
	if (d->posCurr.y < CTR_MipsSll(CTR_MipsSubLo(level->ptr_mesh_info->bspRoot->box.min.y, 0x40), 8))
#endif""")
once("obj", """/* World-space recenter: N-Gage Assembly Lane spans Z [-53000,+3600].
 * CTR's PushBuffer camera stores position as SVec3 (signed 16-bit), so
 * reaching the far part of the unshifted track wraps the camera. The
 * entire road now fits in [-28423,+28140] with a 4k camera margin.
 * Move the presentation instance, its physical surface, the spawn and
 * the checkpoint test as a single rigid body. No OBJ geometry changed. */
#define ASSEMBLY_LANE_WORLD_OFFSET_Z 0""", """/* The prepared Assembly Lane OBJ is centered on its start line.
 * At native userScale 1.0 the full mesh stays in signed-16 camera space,
 * so presentation, collision, spawn and checkpoints share zero translation. */
#define ASSEMBLY_LANE_WORLD_OFFSET_Z 0""")

folder = root / "backups" / ("assembly_lane_angles_fall_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
folder.mkdir(parents=True,exist_ok=False)
for key,p in targets.items():
    shutil.copy2(p, folder / p.name)
for key,p in targets.items():
    p.write_text(edited[key],encoding="utf-8",newline="")
    print("PATCHED",p,"len",len(source[key]),"->",len(edited[key]))
print("BACKUP",folder)
