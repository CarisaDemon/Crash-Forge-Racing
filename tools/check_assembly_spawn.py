from pathlib import Path
import math
obj=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\build\assets\mods\tracks\assembly_lane\model.obj")
verts=[]; cur=""; hits=[]
def inside(px,pz,a,b,c):
    den=(b[2]-c[2])*(a[0]-c[0])+(c[0]-b[0])*(a[2]-c[2])
    if abs(den)<1e-9:return None
    u=((b[2]-c[2])*(px-c[0])+(c[0]-b[0])*(pz-c[2]))/den
    v=((c[2]-a[2])*(px-c[0])+(a[0]-c[0])*(pz-c[2]))/den
    w=1-u-v
    if min(u,v,w)>=-1e-6:return (u,v,w)
    return None
pts=[("old_spawn",-4860/248.046875,-668/248.046875),("finish_center",-4640/248.046875,-668/248.046875)]
tris=[]
for line in obj.open(encoding="utf-8",errors="ignore"):
    s=line.strip()
    if s.startswith("v "):
        a=s.split(); verts.append(tuple(map(float,a[1:4])))
    elif s.startswith("usemtl "): cur=s[7:].strip()
    elif s.startswith("f "):
        ids=[int(t.split("/")[0])-1 for t in s.split()[1:]]
        for i in range(1,len(ids)-1): tris.append((cur,verts[ids[0]],verts[ids[i]],verts[ids[i+1]]))
for name,px,pz in pts:
    found=[]
    for mat,a,b,c in tris:
        bc=inside(px,pz,a,b,c)
        if bc:
            u,v,w=bc
            y=u*a[1]+v*b[1]+w*c[1]
            found.append((y,mat,a,b,c))
    print(name,px,pz,"hits",len(found))
    for row in sorted(found,reverse=True)[:10]:
        print(" ",round(row[0],6),row[1])
