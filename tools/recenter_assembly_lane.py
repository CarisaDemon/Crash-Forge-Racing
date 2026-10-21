from pathlib import Path
import shutil, re

src = Path(r"C:\Crash Team Racing\GameCube - Crash Nitro Kart - Characters in Karts - Coco Bandicoot\N-Gage - Crash Nitro Kart - Tracks - Assembly Lane")
targets = [
    Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\build\assets\mods\tracks\assembly_lane"),
    Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\assets\mods\tracks\assembly_lane"),
]

# Exact centre of the two start.png materials (measured from the original OBJ).
origin = (-2338.5, 0.0, -336.4996185)
pre_scale = 0.008

for dst in targets:
    dst.mkdir(parents=True, exist_ok=True)
    out = dst / "model.obj"

    with (src / "Assembly Lane.obj").open("r", encoding="utf-8", errors="ignore") as fin, out.open("w", encoding="utf-8", newline="\n") as fout:
        for line in fin:
            if line.startswith("mtllib "):
                fout.write("mtllib model.mtl\n")
            elif line.startswith("v "):
                a=line.strip().split()
                if len(a) >= 4:
                    x=(float(a[1])-origin[0])*pre_scale
                    y=(float(a[2])-origin[1])*pre_scale
                    z=(float(a[3])-origin[2])*pre_scale
                    rest=a[4:]
                    fout.write(f"v {x:.8f} {y:.8f} {z:.8f}" + ((" "+" ".join(rest)) if rest else "") + "\n")
                else:
                    fout.write(line)
            else:
                fout.write(line)

    shutil.copy2(src / "Assembly Lane.mtl", dst / "model.mtl")

    mtl=(src / "Assembly Lane.mtl").read_text(encoding="utf-8",errors="ignore")
    for tex in set(re.findall(r"(?im)^map_Kd\s+(.+?)\s*$", mtl)):
        f=src/tex.strip()
        if f.exists():
            shutil.copy2(f,dst/f.name)

    ini = """[track]
name = Assembly Lane
slug = assembly_lane
source = Crash Nitro Kart N-Gage
test_mode = time_trial
base_level = crash_cove
asset = model
scale_preprocess = 0.008
origin_mode = start_line
origin_source = start.png
bots = false
collision = material_flags
"""
    (dst/"track.ini").write_text(ini,encoding="utf-8",newline="\n")
    print("recentered", out)
