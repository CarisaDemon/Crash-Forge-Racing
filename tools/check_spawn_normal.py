from pathlib import Path
import math
p=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\assets\mods\tracks\assembly_lane\model.obj")
verts=[]; tris=[]; mat=""
for line in p.open(encoding="utf-8",errors="ignore"):
 s=line.strip()
 if s.startswith("v "):
  a=s.split(); verts.append(tuple(map(float,a[1:4])))
 elif s.startswith("usemtl "): mat=s[7:].strip()
 elif s.startswith("f "):
  ids=[int(x.split("/")[0])-1 for x in s.split()[1:]]
  for i in range(1,len(ids)-1): tris.append((mat,verts[ids[0]],verts[ids[i]],verts[ids[i+1]]))
factor=1016*4*1000/4096
px=-880/factor; pz=0
def bary(px,pz,a,b,c):
 den=(b[2]-c[2])*(a[0]-c[0])+(c[0]-b[0])*(a[2]-c[2])
 if abs(den)<1e-9:return None
 u=((b[2]-c[2])*(px-c[0])+(c[0]-b[0])*(pz-c[2]))/den
 v=((c[2]-a[2])*(px-c[0])+(a[0]-c[0])*(pz-c[2]))/den
 w=1-u-v
 return (u,v,w) if min(u,v,w)>=-0.0025 else None
for mat,a,b,c in tris:
 if "NotSolid" in mat or "Pit" in mat or "Wall" in mat: continue
 bc=bary(px,pz,a,b,c)
 if not bc: continue
 A=[x*factor for x in a]; B=[x*factor for x in b]; C=[x*factor for x in c]
 ab=[B[i]-A[i] for i in range(3)]; ac=[C[i]-A[i] for i in range(3)]
 n=[ab[1]*ac[2]-ab[2]*ac[1], ab[2]*ac[0]-ab[0]*ac[2], ab[0]*ac[1]-ab[1]*ac[0]]
 L=math.sqrt(sum(x*x for x in n)); n=[x/L for x in n]
 if n[1]<0:n=[-x for x in n]
 u,v,w=bc
 y=(u*a[1]+v*b[1]+w*c[1])*factor
 print("material",mat,"y",y,"normal",n,"passes",n[1]>=0.20,"bary",bc)
