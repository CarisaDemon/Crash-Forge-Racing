from pathlib import Path
files=[
("original",Path(r"C:\Crash Team Racing\GameCube - Crash Nitro Kart - Characters in Karts - Coco Bandicoot\N-Gage - Crash Nitro Kart - Tracks - Assembly Lane\Assembly Lane.obj")),
("runtime",Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\assets\mods\tracks\assembly_lane\model.obj")),
("build",Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\build\assets\mods\tracks\assembly_lane\model.obj")),
]
for name,p in files:
    lo=[1e30]*3;hi=[-1e30]*3;n=0
    if not p.exists():
        print(name,"MISSING",p); continue
    for line in p.open(encoding="utf-8",errors="ignore"):
        s=line.split()
        if len(s)>=4 and s[0]=="v":
            v=list(map(float,s[1:4]));n+=1
            for i in range(3): lo[i]=min(lo[i],v[i]);hi[i]=max(hi[i],v[i])
    print(name,"verts",n,"lo",lo,"hi",hi,"ext",[hi[i]-lo[i] for i in range(3)],"bytes",p.stat().st_size,"mtime",p.stat().st_mtime)
