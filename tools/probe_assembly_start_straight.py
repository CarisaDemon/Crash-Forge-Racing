from pathlib import Path
p=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\assets\mods\tracks\assembly_lane\model.obj")
verts=[]; tris=[]; cur=""
for line in p.open(errors="ignore"):
    s=line.strip()
    if s.startswith("v "):
        a=s.split(); verts.append(tuple(float(x)*992.1875 for x in a[1:4]))
    elif s.startswith("usemtl "): cur=s[7:]
    elif s.startswith("f "):
        ids=[int(t.split("/")[0])-1 for t in s.split()[1:]]
        for i in range(1,len(ids)-1):
            tris.append((cur,verts[ids[0]],verts[ids[i]],verts[ids[i+1]]))
def hits(x,z):
    out=[]
    for mat,a,b,c in tris:
        if "NotSolid" in mat or "Pit" in mat or "Wall" in mat: continue
        den=(b[2]-c[2])*(a[0]-c[0])+(c[0]-b[0])*(a[2]-c[2])
        if abs(den)<1e-7: continue
        u=((b[2]-c[2])*(x-c[0])+(c[0]-b[0])*(z-c[2]))/den
        v=((c[2]-a[2])*(x-c[0])+(a[0]-c[0])*(z-c[2]))/den
        w=1-u-v
        if min(u,v,w)<-0.0025: continue
        # normal y magnitude
        ab=(b[0]-a[0],b[1]-a[1],b[2]-a[2]); ac=(c[0]-a[0],c[1]-a[1],c[2]-a[2])
        ny=ab[2]*ac[0]-ab[0]*ac[2]
        nx=ab[1]*ac[2]-ab[2]*ac[1]; nz=ab[0]*ac[1]-ab[1]*ac[0]
        l=(nx*nx+ny*ny+nz*nz)**0.5
        if l<1e-6 or abs(ny/l)<0.20: continue
        y=u*a[1]+v*b[1]+w*c[1]
        out.append((y,mat))
    return sorted(out)
for x in range(-1000,8001,500):
    h=hits(x,0)
    print(x, len(h), h[:2], h[-2:])
