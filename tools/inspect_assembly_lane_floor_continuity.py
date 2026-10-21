from pathlib import Path
from collections import Counter
import math
p=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\assets\mods\tracks\assembly_lane\model.obj")
verts=[]; faces=[]; current=''; count=Counter()
for ln in p.open(encoding='utf-8',errors='ignore'):
    s=ln.split()
    if not s: continue
    if s[0]=='v' and len(s)>=4: verts.append(tuple(float(z)*992.1875 for z in s[1:4]))
    elif s[0]=='usemtl': current=' '.join(s[1:])
    elif s[0]=='f':
        ids=[int(x.split('/')[0])-1 for x in s[1:]]
        for j in range(1,len(ids)-1):
            a,b,c=(verts[ids[k]] for k in (0,j,j+1))
            faces.append((current,a,b,c))
            count[current]+=1
print('MODEL',p,'vertices',len(verts),'triangles',len(faces))
print('MATERIALS:',count.most_common(16))
def hits(x,z):
    result=[]
    for m,a,b,c in faces:
        if 'NotSolid' in m or 'Pit' in m or 'Wall' in m: continue
        minx=min(a[0],b[0],c[0]);maxx=max(a[0],b[0],c[0])
        minz=min(a[2],b[2],c[2]);maxz=max(a[2],b[2],c[2])
        if not (minx-1<=x<=maxx+1 and minz-1<=z<=maxz+1): continue
        den=(b[2]-c[2])*(a[0]-c[0])+(c[0]-b[0])*(a[2]-c[2])
        if abs(den)<0.00001:continue
        u=((b[2]-c[2])*(x-c[0])+(c[0]-b[0])*(z-c[2]))/den
        v=((c[2]-a[2])*(x-c[0])+(a[0]-c[0])*(z-c[2]))/den
        w=1-u-v
        if min(u,v,w)<-0.0025:continue
        ax,ay,az=a;bx,by,bz=b;cx,cy,cz=c
        nx=(by-ay)*(cz-az)-(bz-az)*(cy-ay)
        ny=(bz-az)*(cx-ax)-(bx-ax)*(cz-az)
        nz=(bx-ax)*(cy-ay)-(by-ay)*(cx-ax)
        norm=math.sqrt(nx*nx+ny*ny+nz*nz)
        if norm==0 or abs(ny/norm)<.2: continue
        result.append((round(u*ay+v*by+w*cy,1),m))
    return sorted(result,reverse=True)
for z in [-600,-300,0,300,600]:
    print('PATH Z=',z)
    for x in range(-1500,10001,500):
        h=hits(x,z)
        if x%1000==0 or (not h):print(x,len(h),h[:1])
