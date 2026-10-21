from pathlib import Path
import math
p=Path(r"C:\Crash Team Racing\GameCube - Crash Nitro Kart - Characters in Karts - Coco Bandicoot\N-Gage - Crash Nitro Kart - Tracks - Assembly Lane\Assembly Lane.obj")
verts=[]
cur=""
tris=[]
for line in p.open(encoding="utf-8",errors="ignore"):
    s=line.strip()
    if s.startswith("v "):
        a=s.split()
        verts.append(tuple(map(float,a[1:4])))
    elif s.startswith("usemtl "):
        cur=s[7:].strip()
    elif s.startswith("f "):
        refs=s.split()[1:]
        ids=[int(r.split("/")[0])-1 for r in refs]
        for i in range(1,len(ids)-1):
            tris.append((cur,(verts[ids[0]],verts[ids[i]],verts[ids[i+1]])))
for mat,t in tris:
    if mat.startswith("mtl_Tex8__"):
        cx=sum(v[0] for v in t)/3
        cy=sum(v[1] for v in t)/3
        cz=sum(v[2] for v in t)/3
        ax,ay,az=t[0]; bx,by,bz=t[1]; cxv,cyv,czv=t[2]
        ux,uy,uz=bx-ax,by-ay,bz-az
        vx,vy,vz=cxv-ax,cyv-ay,czv-az
        nx=uy*vz-uz*vy; ny=uz*vx-ux*vz; nz=ux*vy-uy*vx
        l=math.sqrt(nx*nx+ny*ny+nz*nz) or 1
        print(mat,"centroid",round(cx,2),round(cy,2),round(cz,2),"n",round(nx/l,3),round(ny/l,3),round(nz/l,3),"verts",t)
