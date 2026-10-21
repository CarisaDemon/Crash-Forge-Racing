from pathlib import Path
from collections import Counter
from math import sqrt
p=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\assets\mods\tracks\assembly_lane\model.obj")
verts=[]
tri=[]
mat=""
use=Counter()
for line in p.open(encoding="utf-8", errors="replace"):
    if line.startswith("v "):
        f=line.split()
        verts.append(tuple(float(v)*248.046875 for v in f[1:4]))
    elif line.startswith("usemtl "): mat=line[7:].strip()
    elif line.startswith("f "):
        ids=[int(s.split("/")[0])-1 for s in line.split()[1:]]
        for k in range(1,len(ids)-1):
            a,b,c=[verts[j] for j in (ids[0],ids[k],ids[k+1])]
            tri.append((mat,a,b,c))
            use[mat]+=1

def hits(x,z):
    found=[]
    for mat,a,b,c in tri:
        if "NotSolid" in mat or "Pit" in mat or "Wall" in mat: continue
        if x<min(a[0],b[0],c[0])-1 or x>max(a[0],b[0],c[0])+1:continue
        if z<min(a[2],b[2],c[2])-1 or z>max(a[2],b[2],c[2])+1:continue
        denom=(b[2]-c[2])*(a[0]-c[0])+(c[0]-b[0])*(a[2]-c[2])
        if abs(denom)<0.00001:continue
        u=((b[2]-c[2])*(x-c[0])+(c[0]-b[0])*(z-c[2]))/denom
        v=((c[2]-a[2])*(x-c[0])+(a[0]-c[0])*(z-c[2]))/denom
        w=1-u-v
        if min(u,v,w)<-0.0025:continue
        ab=[b[i]-a[i] for i in range(3)]
        ac=[c[i]-a[i] for i in range(3)]
        ny=ab[2]*ac[0]-ab[0]*ac[2]
        nx=ab[1]*ac[2]-ab[2]*ac[1]
        nz=ab[0]*ac[1]-ab[1]*ac[0]
        n=sqrt(nx*nx+ny*ny+nz*nz) or 1
        if abs(ny/n)<.2:continue
        y=u*a[1]+v*b[1]+w*c[1]
        found.append((round(y,2),mat,round(ny/n,3)))
    return sorted(found,reverse=True)
print("VERTICES",len(verts),"TRIANGLES",len(tri),"MATERIALS",use.most_common(12))
for x,z in [(-110,0),(-110,-60),(-110,60),(-50,0),(-220,0),(0,0),(50,0),(100,0),(-440,0),(-880,0),(-110,240),(-110,-240),(-400,100),(-100,100)]:
    print(f"SPOT ({x},{z}):",hits(x,z)[:7])
print("GRID near origin:")
for z in (300,200,100,0,-100,-200,-300):
    print("z",z,[(x,[(h[0],h[1][:17]) for h in hits(x,z)[:1]]) for x in range(-400,401,100)])
