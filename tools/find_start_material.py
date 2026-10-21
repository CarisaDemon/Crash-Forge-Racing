from pathlib import Path
src=Path(r"C:\Crash Team Racing\GameCube - Crash Nitro Kart - Characters in Karts - Coco Bandicoot\N-Gage - Crash Nitro Kart - Tracks - Assembly Lane")
mtl=(src/"Assembly Lane.mtl").read_text(encoding="utf-8",errors="ignore").splitlines()
cur=None
for line in mtl:
    s=line.strip()
    if s.startswith("newmtl "): cur=s[7:].strip()
    elif s.lower().startswith("map_kd ") and "start.png" in s.lower():
        print(cur, "=>", s[7:].strip())
