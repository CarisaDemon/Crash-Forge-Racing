from pathlib import Path
from PIL import Image, ImageDraw
import math
p=Path(r"C:\Crash Team Racing\GameCube - Crash Nitro Kart - Characters in Karts - Coco Bandicoot\N-Gage - Crash Nitro Kart - Tracks - Assembly Lane\Assembly Lane.obj")
verts=[]; cur=""; tris=[]
lo=[1e9,1e9]; hi=[-1e9,-1e9]
for line in p.open(encoding="utf-8",errors="ignore"):
    s=line.strip()
    if s.startswith("v "):
        a=s.split(); v=tuple(map(float,a[1:4])); verts.append(v)
        lo[0]=min(lo[0],v[0]); hi[0]=max(hi[0],v[0]); lo[1]=min(lo[1],v[2]); hi[1]=max(hi[1],v[2])
    elif s.startswith("usemtl "): cur=s[7:].strip()
    elif s.startswith("f "):
        ids=[int(r.split("/")[0])-1 for r in s.split()[1:]]
        for i in range(1,len(ids)-1):
            tri=[verts[ids[0]],verts[ids[i]],verts[ids[i+1]]]
            ax,ay,az=tri[0]; bx,by,bz=tri[1]; cx,cy,cz=tri[2]
            ux,uy,uz=bx-ax,by-ay,bz-az; vx,vy,vz=cx-ax,cy-ay,cz-az
            nx=uy*vz-uz*vy; ny=uz*vx-ux*vz; nz=ux*vy-uy*vx
            l=math.sqrt(nx*nx+ny*ny+nz*nz) or 1
            if "NotSolid" in cur or "Wall" in cur or abs(ny/l)<.45: continue
            tris.append((cur,tri))
W=1000; H=1000; pad=30
sx=(W-2*pad)/(hi[0]-lo[0]); sz=(H-2*pad)/(hi[1]-lo[1]); scale=min(sx,sz)
def pt(v):
    x=pad+(v[0]-lo[0])*scale
    y=pad+(v[2]-lo[1])*scale
    return (int(x),int(y))
im=Image.new("RGB",(W,H),(18,18,20)); d=ImageDraw.Draw(im,"RGBA")
for mat,tri in tris:
    if mat.startswith("mtl_Tex8__"): col=(255,60,30,255)
    elif "Jump" in mat: col=(255,150,20,200)
    else: col=(120,125,130,100)
    d.polygon([pt(v) for v in tri],fill=col)
# start center mark
sc=(-2338.5,0,-336.5)
x,y=pt(sc); d.ellipse((x-8,y-8,x+8,y+8),fill=(0,255,255,255))
im.save(r"C:\Crash Team Racing\CTR v2.0.0 Source\assembly_lane_topdown.png")
print("saved",len(tris),lo,hi)
