from pathlib import Path
import math
p=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\build\assets\mods\tracks\assembly_lane\model.obj")
verts=[]; cur=""; tris=[]
lo=[1e9]*3; hi=[-1e9]*3
for line in p.open(encoding="utf-8",errors="ignore"):
    s=line.strip()
    if s.startswith("v "):
        a=s.split(); v=tuple(map(float,a[1:4])); verts.append(v)
        for i in range(3): lo[i]=min(lo[i],v[i]); hi[i]=max(hi[i],v[i])
    elif s.startswith("usemtl "): cur=s[7:].strip()
    elif s.startswith("f "):
        ids=[int(t.split("/")[0])-1 for t in s.split()[1:]]
        for i in range(1,len(ids)-1): tris.append((cur,verts[ids[0]],verts[ids[i]],verts[ids[i+1]]))
print("bbox",lo,hi,[hi[i]-lo[i] for i in range(3)])
# Loader/world conversion factor after normalize+mh scale+userScale 4.
extent=[hi[i]-lo[i] for i in range(3)]
factor=[1016*4*(extent[i]*1000)/4096/extent[i] for i in range(3)]
print("world factor per preprocessed OBJ unit",factor)
# find solid surfaces around requested spawn world (-880,0) => object coords
px=-880/factor[0]
pz=0/factor[2]
def bary(px,pz,a,b,c):
    den=(b[2]-c[2])*(a[0]-c[0])+(c[0]-b[0])*(a[2]-c[2])
    if abs(den)<1e-9:return None
    u=((b[2]-c[2])*(px-c[0])+(c[0]-b[0])*(pz-c[2]))/den
    v=((c[2]-a[2])*(px-c[0])+(a[0]-c[0])*(pz-c[2]))/den
    w=1-u-v
    return (u,v,w) if min(u,v,w)>=-1e-5 else None
hits=[]
for mat,a,b,c in tris:
    if "NotSolid" in mat or "Wall" in mat or "Pit" in mat: continue
    bc=bary(px,pz,a,b,c)
    if bc:
        u,v,w=bc; y=(u*a[1]+v*b[1]+w*c[1])*factor[1]
        hits.append((y,mat))
print("spawn obj",px,pz,"hits",len(hits),sorted(hits,reverse=True)[:10])
