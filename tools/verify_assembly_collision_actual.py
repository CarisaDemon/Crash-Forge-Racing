from pathlib import Path
import math,re
root=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\assets\mods\tracks\assembly_lane")
obj=root/"model.obj"
mtl=root/"model.mtl"

# Material names only; same semantic checks as native_obj.c.
positions=[]
tris=[]
cur=""
for line in obj.open(encoding="utf-8",errors="ignore"):
    s=line.strip()
    if not s: continue
    if s.startswith("v "):
        a=s.split()
        positions.append(tuple(map(float,a[1:4])))
    elif s.startswith("usemtl "):
        cur=s[7:].strip()
    elif s.startswith("f "):
        ids=[]
        for tok in s.split()[1:]:
            idx=int(tok.split("/")[0])
            if idx<0: idx=len(positions)+idx+1
            ids.append(idx-1)
        for i in range(1,len(ids)-1):
            tris.append((cur,positions[ids[0]],positions[ids[i]],positions[ids[i+1]]))

lo=[min(p[i] for p in positions) for i in range(3)]
hi=[max(p[i] for p in positions) for i in range(3)]
ext=[hi[i]-lo[i] for i in range(3)]
# Obj_Read normalizes each axis to 1016 then userScale 4, WorldVertex multiplies extent*1000/4096.
# This simplifies to authored_preprocessed_position * (1016*4*1000/4096).
factor=1016*4*1000/4096
print("factor",factor,"ext",ext)

def world(v):
    return tuple(v[i]*factor for i in range(3))

def normal(a,b,c):
    ab=[b[i]-a[i] for i in range(3)]
    ac=[c[i]-a[i] for i in range(3)]
    n=[ab[1]*ac[2]-ab[2]*ac[1],ab[2]*ac[0]-ab[0]*ac[2],ab[0]*ac[1]-ab[1]*ac[0]]
    L=math.sqrt(sum(x*x for x in n))
    if L<1e-7:return None
    n=[x/L for x in n]
    if n[1]<0:n=[-x for x in n]
    return n

def bary(x,z,a,b,c):
    den=(b[2]-c[2])*(a[0]-c[0])+(c[0]-b[0])*(a[2]-c[2])
    if abs(den)<1e-5:return None
    u=((b[2]-c[2])*(x-c[0])+(c[0]-b[0])*(z-c[2]))/den
    v=((c[2]-a[2])*(x-c[0])+(a[0]-c[0])*(z-c[2]))/den
    w=1-u-v
    if u < -0.0025 or v < -0.0025 or w < -0.0025:return None
    return u,v,w

x,z=-880,0
hits=[]
for mat,A,B,C in tris:
    if "NotSolid" in mat or "Pit" in mat or "Wall" in mat: continue
    a,b,c=map(world,(A,B,C))
    n=normal(a,b,c)
    if not n or n[1]<0.20: continue
    bc=bary(x,z,a,b,c)
    if bc:
        u,v,w=bc
        y=u*a[1]+v*b[1]+w*c[1]
        hits.append((y,mat,n))
print("hits at spawn",len(hits))
for h in sorted(hits,reverse=True)[:20]: print(h)

# scan a small grid around start for solid ground heights
for xx in [-1600,-1200,-880,-600,-300,0,300,600]:
    hs=[]
    for mat,A,B,C in tris:
        if "NotSolid" in mat or "Pit" in mat or "Wall" in mat: continue
        a,b,c=map(world,(A,B,C)); n=normal(a,b,c)
        if not n or n[1]<0.20: continue
        bc=bary(xx,0,a,b,c)
        if bc:
            u,v,w=bc; hs.append((u*a[1]+v*b[1]+w*c[1],mat))
    print(xx, sorted(hs,reverse=True)[:3])
