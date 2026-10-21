from pathlib import Path
p=Path(r"C:\Crash Team Racing\GameCube - Crash Nitro Kart - Characters in Karts - Coco Bandicoot\N-Gage - Crash Nitro Kart - Tracks - Assembly Lane\Assembly Lane.obj")
verts=[]
cur=""
used=[]
for line in p.open(encoding="utf-8",errors="ignore"):
    s=line.strip()
    if s.startswith("v "):
        a=s.split(); verts.append(tuple(map(float,a[1:4])))
    elif s.startswith("usemtl "):
        cur=s[7:].strip()
    elif s.startswith("f ") and cur.startswith("mtl_Tex8__"):
        ids=[int(tok.split("/")[0])-1 for tok in s.split()[1:]]
        used.extend(verts[i] for i in ids)
lo=[min(v[i] for v in used) for i in range(3)]
hi=[max(v[i] for v in used) for i in range(3)]
center=[(lo[i]+hi[i])/2 for i in range(3)]
print("count",len(used))
print("lo",lo)
print("hi",hi)
print("center",center)
