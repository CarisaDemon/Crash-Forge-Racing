from PIL import Image,ImageChops,ImageStat,ImageDraw
from pathlib import Path
p=Path(r"C:\Crash Team Racing\Crash Forge GPU Stage1 QA 20261010\debug\qa_sweeps")
imgs={
 "PS1 full frame":Image.open(p/"baseline_after.ppm").convert("RGB"),
 "GPU affine full frame":Image.open(p/"strict_after.ppm").convert("RGB"),
 "PS1 before":Image.open(p/"baseline_before.ppm").convert("RGB"),
 "GPU affine before":Image.open(p/"strict_before.ppm").convert("RGB")
}
def diff(a,b,name):
 d=ImageChops.difference(a,b)
 pix=d.convert("L").point(lambda v:255 if v>=5 else 0).histogram()[255]
 print(name,'changed_pixels',pix,'pct',round(100*pix/(a.width*a.height),3),'meanRGB',list(map(lambda n:round(n,3),ImageStat.Stat(d).mean)),'bbox',d.getbbox())
diff(imgs["PS1 full frame"],imgs["GPU affine full frame"],"PS1_vs_GPU")
diff(imgs["PS1 before"],imgs["GPU affine before"],"PS1_vs_GPU_before")
diff(imgs["PS1 before"],imgs["PS1 full frame"],"PS1_endScene_no_effect")
diff(imgs["GPU affine before"],imgs["GPU affine full frame"],"GPU_endScene_no_effect")
w=590
h=round(next(iter(imgs.values())).height*w/next(iter(imgs.values())).width)
sheet=Image.new("RGB",(2*w,h+28))
draw=ImageDraw.Draw(sheet)
for i,key in enumerate(["PS1 full frame","GPU affine full frame"]):
 draw.text((i*w+12,8),key,fill="white")
 sheet.paste(imgs[key].resize((w,h)),(i*w,28))
out=p/"PS1_full_vs_GPU_affine_20261011.jpg"
sheet.save(out,quality=86,optimize=True)
print('OUTPUT',out)
