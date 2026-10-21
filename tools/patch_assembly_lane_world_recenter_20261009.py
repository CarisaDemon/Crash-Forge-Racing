from pathlib import Path
import shutil,datetime
root=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
target=root/"platform"/"native_obj.c"
b=root/"backups"/"assembly_lane_world_recenter_20261009"
b.mkdir(parents=True,exist_ok=True)
shutil.copy2(target,b/"native_obj_before.c")
s=target.read_text(encoding="utf-8")
pairs=[
("static struct Model *s_customTrackModel;",
 "/* World-space recenter: N-Gage Assembly Lane spans Z [-53000,+3600].\n"
 " * CTR's PushBuffer camera stores position as SVec3 (signed 16-bit), so\n"
 " * reaching the far part of the unshifted track wraps the camera. The\n"
 " * entire road now fits in [-28423,+28140] with a 4k camera margin.\n"
 " * Move the presentation instance, its physical surface, the spawn and\n"
 " * the checkpoint test as a single rigid body. No OBJ geometry changed. */\n"
 "#define ASSEMBLY_LANE_WORLD_OFFSET_Z 24576\n\n"
 "static struct Model *s_customTrackModel;"),
("    NativeObj_CustomTrack_SetIdentity(&s_customTrackInstance->matrix);\n",
 "    NativeObj_CustomTrack_SetIdentity(&s_customTrackInstance->matrix);\n"
 "    s_customTrackInstance->matrix.t[2] = ASSEMBLY_LANE_WORLD_OFFSET_Z;\n"),
("    if (z) *z = 0;\n",
 "    if (z) *z = ASSEMBLY_LANE_WORLD_OFFSET_Z;\n"),
("    int z = CTR_MipsSra(d->posCurr.z, 8);\n",
 "    /* Checkpoints were authored relative to the original start line.\n"
 "       Remove the same global Z translation used by renderer/collider. */\n"
 "    int z = CTR_MipsSra(d->posCurr.z, 8) - ASSEMBLY_LANE_WORLD_OFFSET_Z;\n"),
("        out[1] += (float)s_customTrackInstance->matrix.t[1];\n"
 "        out[2] += (float)s_customTrackInstance->matrix.t[2];\n"
 "    }\n}\n",
 "        out[1] += (float)s_customTrackInstance->matrix.t[1];\n"
 "    }\n"
 "    /* Spawn collision queries run before the presentation instance exists.\n"
 "       Thus both pre-birth and live probes must use the SAME Z shift. */\n"
 "    out[2] += s_customTrackInstance != NULL\n"
 "        ? (float)s_customTrackInstance->matrix.t[2]\n"
 "        : (float)ASSEMBLY_LANE_WORLD_OFFSET_Z;\n"
 "}\n")
]
for a,z in pairs:
  assert s.count(a)>=1,(a,s.count(a))
  s=s.replace(a,z,1)
target.write_text(s,encoding="utf-8",newline="")
print("PATCHED:",target)
print("BACKUP:",b/"native_obj_before.c")
print("REPLACEMENTS:",len(pairs))
