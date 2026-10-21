from pathlib import Path
import math,re
root=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\assets\mods\tracks\assembly_lane")
obj=root/"model.obj"
mtl=root/"model.mtl"
verts=[]; mats=[]; cur=""; tris=[]
for line in obj.open(encoding="utf-8",errors="ignore"):
    s=line.strip()
    if s.startswith("v "):
        a=s.split()
        verts.append(tuple(map(float,a[1:4])))
    elif s.startswith("usemtl "):
        cur=s[7:].strip()
    elif s.startswith("f "):
        ids=[int(t.split("/")[0])-1 for t in s.split()[1:]]
        for i in range(1,len(ids)-1):
            tris.append((cur,verts[ids[0]],verts[ids[i]],verts[ids[i+1]]))
lo=[min(v[i] for v in verts) for i in range(3)]
hi=[max(v[i] for v in verts) for i in range(3)]
ext=[hi[i]-lo[i] for i in range(3)]
factor=[1016*4*(ext[i]*1000)/4096 for i in range(3)]
print("extent",ext)
print("world extent approx",factor)
def world(v):
    # Obj_Read normalizes each axis to 1016/ext; renderP multiplies by 4.
    # WorldVertex multiplies by ext*1000/4096, so ext cancels.
    return tuple(v[i]/ext[i]*1016*4*(ext[i]*1000)/4096 for i in range(3))
def bary(px,pz,a,b,c):
    den=(b[2]-c[2])*(a[0]-c[0])+(c[0]-b[0])*(a[2]-c[2])
    if abs(den)<1e-9:return None
    u=((b[2]-c[2])*(px-c[0])+(c[0]-b[0])*(pz-c[2]))/den
    v=((c[2]-a[2])*(px-c[0])+(a[0]-c[0])*(pz-c[2]))/den
    w=1-u-v
    return (u,v,w) if min(u,v,w)>=-0.0025 else None
for px,pz,name in [(-880,0,"spawn"),(0,0,"start-center")]:
    hits=[]
    for mat,aa,bb,cc in tris:
        if "NotSolid" in mat or "Pit" in mat or "Wall" in mat: continue
        a,b,c=world(aa),world(bb),world(cc)
        bc=bary(px,pz,a,b,c)
        if bc:
            u,v,w=bc
            y=u*a[1]+v*b[1]+w*c[1]
            ux,uy,uz=b[0]-a[0],b[1]-a[1],b[2]-a[2]
            vx,vy,vz=c[0]-a[0],c[1]-a[1],c[2]-a[2]
            nx=uy*vz-uz*vy; ny=uz*vx-ux*vz; nz=ux*vy-uy*vx
            L=math.sqrt(nx*nx+ny*ny+nz*nz)
            if L: nx,ny,nz=nx/L,ny/L,nz/L
            if ny<0:nx,ny,nz=-nx,-ny,-nz
            hits.append((y,ny,mat))
    print(name,"hits",len(hits))
    for h in sorted(hits,reverse=True)[:10]: print(" ",h)
