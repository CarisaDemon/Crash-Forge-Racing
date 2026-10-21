from pathlib import Path
from PIL import Image,ImageChops,ImageOps,ImageDraw
import numpy as np
root=Path(r"C:\Crash Team Racing\Crash Forge GPU Stage1 QA 20261010\debug")
paths=[root/"level_pc_snapshot_before.ppm",root/"level_pc_snapshot_after.ppm"]
if not all(p.exists() for p in paths): raise SystemExit("Missing screenshot")
a=Image.open(paths[0]).convert('RGB')
b=Image.open(paths[1]).convert('RGB')
if a.size!=b.size:raise SystemExit("Mismatched dimensions")
aa=np.asarray(a,dtype=np.int16);bb=np.asarray(b,dtype=np.int16)
d=np.abs(aa-bb)
n=np.max(d,axis=2)
print("SIZE",a.size,"MEAN_ABS_RGB",round(float(np.mean(d)),2),"CHANGED_GT4",round(float(np.mean(n>4))*100,2),"%","GT30",round(float(np.mean(n>30))*100,2),"%")
ys,xs=np.where(n>4)
if len(xs):print("DIFF_BOUND",int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max()))
targetWidth=900
scale=min(1,targetWidth/a.width)
if scale<1:
  sz=(round(a.width*scale),round(a.height*scale))
  a=a.resize(sz,Image.Resampling.LANCZOS)
  b=b.resize(sz,Image.Resampling.LANCZOS)
width=a.width
sheet=Image.new('RGB',(width*2,a.height+37),(20,20,20))
sheet.paste(a,(0,37)); sheet.paste(b,(width,37))
draw=ImageDraw.Draw(sheet)
draw.text((12,12),"Before native 3D pass (retail parts)",fill=(255,255,255))
draw.text((width+12,12),"After native 3D pass (GPU static overlay)",fill=(255,255,255))
out=root/"native_static_qa_before_after.jpg"
sheet.save(out,quality=88)
print("CONTACT_SHEET",out)
