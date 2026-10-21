"""Correct the accidental 8x Assembly Lane native size. No source OBJ rewrite."""
from pathlib import Path
from datetime import datetime
import shutil

root = Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
source = root / "platform" / "native_obj.c"
text = source.read_text(encoding="utf-8")
changes = [
    (
        """    /* Assembly Lane must keep each authored extent below the signed-s16
       ModelHeader scale limit. The prepared OBJ uses 0.004 source scale
       (roughly 30 units max extent), then 8x native user scale restores the
       intended final world size without overflowing ModelHeader.scale. */
    c->mesh.userScale =
        !SDL_strcasecmp(slug, "assembly_lane") ? 8.0f : 1.0f;""",
        """    /* Assembly Lane's source OBJ is already pre-scaled by 0.008.
       The normalized native OBJ renderer maps that file to ~5413 x 7070
       CTR units with userScale=1.0. Applying another 8x made the kart
       tiny and the track ~43k x 56k, far beyond normal CTR road scale.
       Leave all static tracks at the same 1.0 native unit scale. */
    c->mesh.userScale = 1.0f;""",
    ),
    (
        """/* World-space recenter: N-Gage Assembly Lane spans Z [-53000,+3600].
 * CTR's PushBuffer camera stores position as SVec3 (signed 16-bit), so
 * reaching the far part of the unshifted track wraps the camera.
 * the entire road now fits in [-28423,+28140] with a 4k camera margin.
 * Move the presentation instance, its physical surface, the spawn and
 * the checkpoint test as a single rigid body. No OBJ geometry changed. */
#define ASSEMBLY_LANE_WORLD_OFFSET_Z 24576""",
        """/* With native userScale=1, the track is entirely inside signed-s16
 * camera coordinates. It needs no previous +24576 world translation:
 * presentation, collision, spawn and checkpoint coordinates all use
 * the OBJ's original recentered start-line origin. */
#define ASSEMBLY_LANE_WORLD_OFFSET_Z 0""",
    ),
    (
        """    if (x) *x = -880;
    if (y) *y = 96;
    if (z) *z = ASSEMBLY_LANE_WORLD_OFFSET_Z;""",
        """    if (x) *x = -110;
    if (y) *y = 96;
    if (z) *z = ASSEMBLY_LANE_WORLD_OFFSET_Z;""",
    ),
    ("    const int finishHalfWidthZ = 920;", "    const int finishHalfWidthZ = 115;"),
    ("        if (state->stage == 0 && x > 5760)", "        if (state->stage == 0 && x > 720)"),
    ("        if (state->stage == 1 && z < -17328)", "        if (state->stage == 1 && z < -2166)"),
    ("        if (state->stage == 2 && x < -5840)", "        if (state->stage == 2 && x < -730)"),
    ("        if (state->stage == 3 && z > -6528)", "        if (state->stage == 3 && z > -816)"),
]
# Fix comment anchor punctuation exactly as it exists in the file.
changes[1] = ('#define ASSEMBLY_LANE_WORLD_OFFSET_Z 24576', '#define ASSEMBLY_LANE_WORLD_OFFSET_Z 0')
for old, new in changes:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"Expected one anchor, got {count}: {old[:95]}")
    text = text.replace(old, new, 1)

backup = root / "backups" / ("assembly_lane_native_scale_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
backup.mkdir(parents=True, exist_ok=False)
shutil.copy2(source, backup / "native_obj.c")
source.write_text(text, encoding="utf-8", newline="")
print("CHANGED", source)
print("BACKUP", backup)
print("REPLACEMENTS", len(changes))
print("RENDER_AND_COLLISION_SCALE", 1.0)
print("WORLD_OFFSET_Z", 0)
print("SPAWN", (-110, 96, 0))
