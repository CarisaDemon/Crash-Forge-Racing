from pathlib import Path
import shutil, re

src = Path(r"C:\Crash Team Racing\GameCube - Crash Nitro Kart - Characters in Karts - Coco Bandicoot\N-Gage - Crash Nitro Kart - Tracks - Assembly Lane")
dst = Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\build\assets\mods\tracks\assembly_lane")
dst.mkdir(parents=True, exist_ok=True)

scale = 0.008
obj_src = src / "Assembly Lane.obj"
obj_dst = dst / "model.obj"

with obj_src.open("r", encoding="utf-8", errors="ignore") as fin, obj_dst.open("w", encoding="utf-8", newline="\n") as fout:
    for line in fin:
        if line.startswith("mtllib "):
            fout.write("mtllib model.mtl\n")
        elif line.startswith("v "):
            parts = line.strip().split()
            if len(parts) >= 4:
                xyz = [float(parts[i]) * scale for i in range(1,4)]
                rest = parts[4:]
                fout.write("v " + " ".join(f"{v:.8f}" for v in xyz) + ((" " + " ".join(rest)) if rest else "") + "\n")
            else:
                fout.write(line)
        else:
            fout.write(line)

mtl_text = (src / "Assembly Lane.mtl").read_text(encoding="utf-8", errors="ignore")
(dst / "model.mtl").write_text(mtl_text, encoding="utf-8", newline="\n")

textures = set(re.findall(r"(?im)^map_Kd\s+(.+?)\s*$", mtl_text))
for name in textures:
    source = src / name.strip()
    if source.exists():
        shutil.copy2(source, dst / source.name)

track_ini = """[track]
name = Assembly Lane
slug = assembly_lane
source = Crash Nitro Kart N-Gage
test_mode = time_trial
base_level = crash_cove
asset = model
scale_preprocess = 0.008
bots = false
collision = material_flags
"""
(dst / "track.ini").write_text(track_ini, encoding="utf-8", newline="\n")
print(f"Prepared {obj_dst}")
print(f"Textures: {len(textures)}")
