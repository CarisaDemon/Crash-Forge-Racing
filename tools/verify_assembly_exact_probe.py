from pathlib import Path
p=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\assets\mods\tracks\assembly_lane\model.obj")
verts=[]; tris=[]; cur=""
lo=[1e30]*3; hi=[-1e30]*3
for line in p.open(encoding="utf-8",errors="ignore"):
    s=line.strip()
    if s.startswith("v "):
        a=s.split(); v=tuple(map(float,a[1:4])); verts.append(v)
        for i in range(3): lo[i]=min(lo[i],v[i]); hi[i]=max(hi[i],v[i])
    elif s.startswith("usemtl "):
        cur=s[7:].strip()
    elif s.startswith("f "):
        ids=[int(t.split("/")[0])-1 for t in s.split()[1:]]
        for i in range(1,len(ids)-1):
            tris.append((cur,verts[ids[0]],verts[ids[i]],verts[ids[i+1]]))
extent=[hi[i]-lo[i] for i in range(3)]
mh=[int(max(1,e*1000)) for e in extent]
user=8.0
factor=[1016.0*user*mh[i]/4096.0/extent[i] for i in range(3)]
print("extent",extent)
print("mh",mh)
print("factor",factor)
print("world bbox approx",[(lo[i]*factor[i],hi[i]*factor[i]) for i in range(3)])

px=-880.0/factor[0]
pz=0.0/factor[2]
def bary(px,pz,a,b,c):
    den=(b[2]-c[2])*(a[0]-c[0])+(c[0]-b[0])*(a[2]-c[2])
    if abs(den)<1e-12: return None
    u=((b[2]-c[2])*(px-c[0])+(c[0]-b[0])*(pz-c[2]))/den
    v=((c[2]-a[2])*(px-c[0])+(a[0]-c[0])*(pz-c[2]))/den
    w=1-u-v
    return (u,v,w) if min(u,v,w)>=-0.0025 else None
hits=[]
for mat,a,b,c in tris:
    if "NotSolid" in mat or "Pit" in mat or "Wall" in mat: continue
    bc=bary(px,pz,a,b,c)
    if bc:
        u,v,w=bc
        y=(u*a[1]+v*b[1]+w*c[1])*factor[1]
        # normal y in world coords
        aw=[a[i]*factor[i] for i in range(3)]
        bw=[b[i]*factor[i] for i in range(3)]
        cw=[c[i]*factor[i] for i in range(3)]
        ab=[bw[i]-aw[i] for i in range(3)]
        ac=[cw[i]-aw[i] for i in range(3)]
        n=[ab[1]*ac[2]-ab[2]*ac[1],ab[2]*ac[0]-ab[0]*ac[2],ab[0]*ac[1]-ab[1]*ac[0]]
        import math
        L=math.sqrt(sum(q*q for q in n))
        ny=abs(n[1]/L) if L else 0
        hits.append((y,ny,mat))
print("spawn obj xz",px,pz)
print("solid hits",len(hits))
for h in sorted(hits, reverse=True)[:20]: print(h)
