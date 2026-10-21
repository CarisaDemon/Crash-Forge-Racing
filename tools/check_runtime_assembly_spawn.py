from pathlib import Path
p=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\assets\mods\tracks\assembly_lane\model.obj")
verts=[]
tris=[]
mat=""
lo=[1e30]*3
hi=[-1e30]*3
for line in p.open(encoding="utf-8",errors="ignore"):
    s=line.strip()
    if s.startswith("v "):
        a=s.split()
        v=tuple(map(float,a[1:4]))
        verts.append(v)
        for i in range(3):
            lo[i]=min(lo[i],v[i]); hi[i]=max(hi[i],v[i])
    elif s.startswith("usemtl "):
        mat=s[7:].strip()
    elif s.startswith("f "):
        ids=[int(x.split("/")[0])-1 for x in s.split()[1:]]
        for i in range(1,len(ids)-1):
            tris.append((mat,verts[ids[0]],verts[ids[i]],verts[ids[i+1]]))
ext=[hi[i]-lo[i] for i in range(3)]
print("path",p)
print("verts",len(verts),"tris",len(tris))
print("lo",lo)
print("hi",hi)
print("extent",ext)

# Current game mapping: normalized*4, then extent*1000/4096.
# Algebraically this is source-preprocessed position * 1016*4*1000/4096.
factor=1016.0*4.0*1000.0/4096.0
print("world_per_obj_unit",factor)
wx,wz=-880.0,0.0
px,pz=wx/factor,wz/factor
print("spawn_obj_coords",px,pz)

def bary(px,pz,a,b,c):
    den=(b[2]-c[2])*(a[0]-c[0])+(c[0]-b[0])*(a[2]-c[2])
    if abs(den)<1e-9: return None
    u=((b[2]-c[2])*(px-c[0])+(c[0]-b[0])*(pz-c[2]))/den
    v=((c[2]-a[2])*(px-c[0])+(a[0]-c[0])*(pz-c[2]))/den
    w=1-u-v
    if min(u,v,w) < -0.0025: return None
    return u,v,w
hits=[]
for mat,a,b,c in tris:
    if "NotSolid" in mat or "Pit" in mat or "Wall" in mat:
        continue
    bc=bary(px,pz,a,b,c)
    if bc:
        u,v,w=bc
        y=(u*a[1]+v*b[1]+w*c[1])*factor
        hits.append((y,mat,a,b,c))
print("solid_hits",len(hits))
for h in sorted(hits,reverse=True)[:12]:
    print("hit_y",h[0],"mat",h[1])
