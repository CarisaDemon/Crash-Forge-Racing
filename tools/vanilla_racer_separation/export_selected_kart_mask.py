# Run inside Blender after importing a Crash Forge vanilla debug OBJ.
# Select only the original kart faces, then run this script.
import bpy
import bmesh
from pathlib import Path


def selected_face_indices(obj):
    if obj.mode == "EDIT":
        bm = bmesh.from_edit_mesh(obj.data)
        bm.faces.ensure_lookup_table()
        return sorted(face.index for face in bm.faces if face.select)

    return sorted(poly.index for poly in obj.data.polygons if poly.select)


def compress_ranges(indices):
    if not indices:
        return []

    result = []
    start = previous = indices[0]

    for value in indices[1:]:
        if value == previous + 1:
            previous = value
            continue

        result.append((start, previous))
        start = previous = value

    result.append((start, previous))
    return result


obj = bpy.context.active_object
if obj is None or obj.type != "MESH":
    raise RuntimeError("Select the imported vanilla racer mesh first")

indices = selected_face_indices(obj)
if not indices:
    raise RuntimeError("No kart faces are selected")

custom = obj.get("ctr_mask_output", "")
if custom:
    output = Path(bpy.path.abspath(custom))
else:
    base = Path(bpy.path.abspath("//"))
    output = base / (obj.name + ".mask")

with output.open("w", encoding="utf-8", newline="\n") as f:
    f.write("# Crash Forge Racing retail kart primitive mask\n")
    for first, last in compress_ranges(indices):
        if first == last:
            f.write(f"{first}\n")
        else:
            f.write(f"{first}-{last}\n")

print(f"CTR mask: {len(indices)} selected faces -> {output}")
